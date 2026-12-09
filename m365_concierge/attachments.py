"""Turn files attached to a ticket into content Claude can read, as cheaply as possible.

- Screenshots (PNG, JPEG, GIF, WebP): sent as images.
- PDF: sent as a PDF document (Claude reads text and page images).
- Word (.docx) and PowerPoint (.pptx): text is pulled out locally, no extra library.
- Logs (.txt, .log, .csv message traces, .json, Teams transcripts .vtt/.srt): sent as
  text; long logs are cut down to the header plus the lines that look like errors.
- HAR files: reduced to the failing, slow or sign-in requests, with headers, cookies,
  request bodies and tokens removed before anything leaves the machine.
- Video and audio recordings can't be read by the API: export the Teams transcript
  (.vtt or .docx) or take screenshots instead.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import pathlib
import re
import zipfile
from html import unescape
from urllib.parse import urlsplit

MAX_TEXT_CHARS = 12_000  # per text attachment, roughly 3,000 tokens
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_PDF_BYTES = 20 * 1024 * 1024

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".webp": "image/webp"}
TEXT_EXTS = {".txt", ".log", ".csv", ".tsv", ".json", ".xml", ".vtt", ".srt", ".md", ".eml", ".etl.txt"}
MEDIA_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".wmv", ".m4a", ".mp3", ".wav", ".wma"}

SIGNAL_RE = re.compile(
    r"fail|error|denied|deny|reject|blocked|quarantin|spam|drop|defer|timeout|timed out|"
    r"exception|warn|invalid|unauthori[sz]ed|forbidden|AADSTS\d+|\b[45]\.\d{1,3}\.\d{1,3}\b|"
    r"\b(?:HTTP|status)[ /:=]*[45]\d\d\b|0x8[0-9a-f]{7}|caa[0-9a-f]{5}",
    re.IGNORECASE,
)
JWT_RE = re.compile(r"eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]*")
SECRET_RE = re.compile(
    r"(?i)\b(access_token|refresh_token|id_token|client_secret|password|passwd|code|sig|"
    r"signature|assertion|cookie|set-cookie|authorization)([\"']?\s*[:=]\s*[\"']?)[^\s\"'&,;]+"
)


class AttachmentError(ValueError):
    pass


def redact(text: str) -> str:
    """Remove tokens, passwords and cookies before text leaves the machine."""
    text = JWT_RE.sub("[token removed]", text)
    return SECRET_RE.sub(lambda m: m.group(1) + m.group(2) + "[removed]", text)


def trim_log(text: str, limit: int = MAX_TEXT_CHARS) -> tuple[str, str]:
    """Keep short logs whole; cut long ones to the header plus lines that signal trouble."""
    text = redact(text)
    if len(text) <= limit:
        return text, ""
    lines = text.splitlines()
    head = lines[:15]
    hits = [ln for ln in lines[15:] if SIGNAL_RE.search(ln)]
    kept = "\n".join(head + ["...", *hits])
    if len(kept) > limit:
        kept = kept[:limit] + "\n... (cut to save tokens)"
    note = f"kept {len(head) + len(hits)} of {len(lines)} lines (header plus lines with errors)"
    return kept, note


def reduce_har(raw: str, limit: int = MAX_TEXT_CHARS) -> tuple[str, str]:
    """Summarise a HAR: failing, slow or sign-in requests only; no headers, cookies or bodies sent."""
    try:
        entries = json.loads(raw)["log"]["entries"]
    except (ValueError, KeyError, TypeError) as e:
        raise AttachmentError(f"not a valid HAR file ({e})") from e
    keep_headers = {"x-ms-request-id", "request-id", "client-request-id", "x-ms-correlation-id",
                    "x-ms-ags-diagnostic", "www-authenticate", "x-ms-diagnostics"}
    rows = []
    for e in entries:
        req, res = e.get("request", {}), e.get("response", {})
        status = res.get("status", 0)
        url = req.get("url", "")
        parts = urlsplit(url)
        signin = re.search(r"login\.|oauth|token|authorize|sts|adfs", parts.netloc + parts.path, re.I)
        slow = (e.get("time") or 0) > 3000
        if not (status >= 400 or status == 0 or slow or signin):
            continue
        ids = {h["name"].lower(): h["value"] for h in res.get("headers", [])
               if h.get("name", "").lower() in keep_headers}
        body = ""
        if status >= 400:
            body = redact(str((res.get("content") or {}).get("text") or ""))[:300]
        rows.append({"method": req.get("method"), "url": f"{parts.scheme}://{parts.netloc}{parts.path}",
                     "status": status, "statusText": res.get("statusText", ""),
                     "ms": round(e.get("time") or 0), "started": e.get("startedDateTime", ""),
                     **({"ids": ids} if ids else {}), **({"error_body": body} if body else {})})
    out = json.dumps(rows, indent=0)
    if len(out) > limit:
        out = out[:limit] + "\n... (cut to save tokens)"
    note = (f"kept {len(rows)} of {len(entries)} requests (failed, slow over 3 s, or sign-in); "
            "headers, cookies, request bodies and tokens removed")
    return out, note


def _zip_text(data: bytes, pattern: str, label: str) -> str:
    with zipfile.ZipFile(_bytes_io(data)) as z:
        names = sorted((n for n in z.namelist() if re.fullmatch(pattern, n)),
                       key=lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)])
        chunks = []
        for i, name in enumerate(names, 1):
            xml = z.read(name).decode("utf-8", "replace")
            xml = re.sub(r"</w:p>|</a:p>", "\n", xml)
            words = unescape(re.sub(r"<[^>]+>", "", xml)).strip()
            if words:
                chunks.append(f"[{label} {i}]\n{words}" if label else words)
        return "\n\n".join(chunks)


def _bytes_io(data: bytes):
    import io
    return io.BytesIO(data)


def load(path: str) -> tuple[dict, str]:
    """Read one file. Returns (content block, short note for the engineer)."""
    p = pathlib.Path(path)
    if not p.is_file():
        raise AttachmentError(f"{path}: file not found")
    name, ext = p.name, "".join(p.suffixes[-1:]).lower()
    data = p.read_bytes()

    if ext in MEDIA_EXTS:
        raise AttachmentError(
            f"{name}: recordings can't be read directly. In Teams, download the meeting "
            "transcript (.vtt or .docx) and attach that, or attach screenshots of the problem.")
    if ext in IMAGE_TYPES:
        if len(data) > MAX_IMAGE_BYTES:
            raise AttachmentError(f"{name}: image is over 5 MB; crop or resize it")
        return ({"type": "image", "source": {"type": "base64", "media_type": IMAGE_TYPES[ext],
                                              "data": base64.b64encode(data).decode()}},
                f"{name}: screenshot")
    if ext == ".pdf":
        if len(data) > MAX_PDF_BYTES:
            raise AttachmentError(f"{name}: PDF is over 20 MB")
        return ({"type": "document", "title": name,
                 "source": {"type": "base64", "media_type": "application/pdf",
                            "data": base64.b64encode(data).decode()}},
                f"{name}: PDF")
    if ext == ".docx":
        text = _zip_text(data, r"word/document\.xml", "")
        kind = "Word document"
    elif ext == ".pptx":
        text = _zip_text(data, r"ppt/slides/slide\d+\.xml", "Slide")
        notes = _zip_text(data, r"ppt/notesSlides/notesSlide\d+\.xml", "Notes")
        text += ("\n\n" + notes) if notes else ""
        kind = "PowerPoint"
    elif ext == ".har":
        text, note = reduce_har(data.decode("utf-8", "replace"))
        return _text_block(name, "HAR log", text), f"{name}: HAR, {note}"
    elif ext in TEXT_EXTS or (mimetypes.guess_type(name)[0] or "").startswith("text/"):
        text = data.decode("utf-8-sig", "replace")
        kind = "transcript" if ext in {".vtt", ".srt"} else "log"
    else:
        raise AttachmentError(f"{name}: unsupported file type {ext or '(none)'}")

    text, note = trim_log(text)
    return _text_block(name, kind, text), f"{name}: {kind}" + (f", {note}" if note else "")


def _text_block(name: str, kind: str, text: str) -> dict:
    return {"type": "text", "text": f'<attachment name="{name}" kind="{kind}">\n{text}\n</attachment>'}
