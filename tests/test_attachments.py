import io
import json
import zipfile

import pytest

from m365_concierge import attachments as att


def write(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data if isinstance(data, bytes) else data.encode())
    return str(p)


def zipped(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, d in files.items():
            z.writestr(n, d)
    return buf.getvalue()


def test_image_and_pdf_become_blocks(tmp_path):
    block, _ = att.load(write(tmp_path, "shot.PNG", b"\x89PNG fake"))
    assert block["type"] == "image" and block["source"]["media_type"] == "image/png"
    block, _ = att.load(write(tmp_path, "case.pdf", b"%PDF-1.4 fake"))
    assert block["type"] == "document" and block["source"]["media_type"] == "application/pdf"


def test_docx_and_pptx_text(tmp_path):
    docx = zipped({"word/document.xml": "<w:p><w:t>Error 0x80180014</w:t></w:p><w:p><w:t>at enrol</w:t></w:p>"})
    block, note = att.load(write(tmp_path, "t.docx", docx))
    assert "Error 0x80180014\nat enrol" in block["text"] and "Word" in note
    pptx = zipped({"ppt/slides/slide2.xml": "<a:p><a:t>Second</a:t></a:p>",
                   "ppt/slides/slide10.xml": "<a:p><a:t>Tenth</a:t></a:p>",
                   "ppt/slides/slide1.xml": "<a:p><a:t>First &amp; best</a:t></a:p>"})
    block, _ = att.load(write(tmp_path, "d.pptx", pptx))
    t = block["text"]
    assert t.index("First & best") < t.index("Second") < t.index("Tenth")


def test_long_log_is_cut_to_error_lines(tmp_path):
    lines = ["Received,Sender,Status"] + [f"2026-12-01,a@b.com,Delivered {i}" for i in range(2000)]
    lines.insert(900, "2026-12-01,x@y.com,Failed 550 5.7.708 Access denied")
    block, note = att.load(write(tmp_path, "trace.csv", "\n".join(lines)))
    assert "5.7.708" in block["text"] and len(block["text"]) < 3000
    assert "kept" in note


def test_har_keeps_failures_and_strips_secrets(tmp_path):
    har = {"log": {"entries": [
        {"request": {"method": "GET", "url": "https://outlook.office.com/ok?x=1", "headers": []},
         "response": {"status": 200, "headers": []}, "time": 50},
        {"request": {"method": "POST", "url": "https://login.microsoftonline.com/common/oauth2/token?code=SECRET",
                     "headers": [{"name": "Cookie", "value": "ESTSAUTH=abc"}]},
         "response": {"status": 400, "statusText": "Bad Request",
                      "headers": [{"name": "x-ms-request-id", "value": "rid-1"},
                                  {"name": "Set-Cookie", "value": "s=1"}],
                      "content": {"text": '{"error":"invalid_grant","error_description":"AADSTS50126", "access_token":"zzz"}'}},
         "time": 120},
    ]}}
    block, note = att.load(write(tmp_path, "s.har", json.dumps(har)))
    t = block["text"]
    assert "AADSTS50126" in t and "rid-1" in t
    assert "SECRET" not in t and "ESTSAUTH" not in t and "zzz" not in t and "outlook.office.com/ok" not in t
    assert "1 of 2" in note


def test_recordings_point_to_transcripts(tmp_path):
    with pytest.raises(att.AttachmentError, match="transcript"):
        att.load(write(tmp_path, "meeting.mp4", b"x"))
