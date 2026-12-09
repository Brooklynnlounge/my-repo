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

from m365_concierge.prompts import _system_prompt_body, load_playbooks  # noqa: E402


def as_script_json(value) -> str:
    # Inside <script>, a literal "</script>" would end the block early.
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def build() -> pathlib.Path:
    template = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    samples = json.loads((ROOT / "samples" / "tickets.json").read_text(encoding="utf-8"))
    knowledge = {"system": _system_prompt_body(), "playbooks": load_playbooks()}
    page = template.replace("/*__KNOWLEDGE__*/", as_script_json(knowledge)).replace(
        "/*__SAMPLES__*/", as_script_json([{"id": s["id"], "ticket": s["ticket"]} for s in samples])
    )
    out = ROOT / "web" / "index.html"
    out.write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(f"Wrote {build()}")
