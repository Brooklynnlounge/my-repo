"""Build web/index.html from web/template.html.

The web page carries the same system prompt, playbooks and sample tickets as the
command-line app. Run this after editing any of them:

    python scripts/build_web.py
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from m365_concierge.prompts import PLAYBOOK_DIR, PLAYBOOK_KEYWORDS, _system_prompt_body  # noqa: E402


def as_script_json(value) -> str:
    # Inside <script>, a literal "</script>" would end the block early.
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def build() -> pathlib.Path:
    template = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    samples = json.loads((ROOT / "samples" / "tickets.json").read_text(encoding="utf-8"))
    playbooks = {p.stem: p.read_text(encoding="utf-8").strip() for p in sorted(PLAYBOOK_DIR.glob("*.md"))}
    knowledge = {"system": _system_prompt_body(), "playbooks": playbooks, "keywords": PLAYBOOK_KEYWORDS}
    page = template.replace("/*__KNOWLEDGE__*/", as_script_json(knowledge)).replace(
        "/*__SAMPLES__*/", as_script_json([{"id": s["id"], "ticket": s["ticket"]} for s in samples])
    )
    out = ROOT / "web" / "index.html"
    out.write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"Wrote {build()}")
