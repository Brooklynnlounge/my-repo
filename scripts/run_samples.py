"""Run the sample tickets through the live agent and score the answers.

This calls the Claude API (and web search) once per ticket, so it costs money.

    python scripts/run_samples.py                  # all samples
    python scripts/run_samples.py --only teams     # samples whose id contains "teams"
    python scripts/run_samples.py --no-research    # cheaper, no web research

Scoring is a rough check, not a grade: each sample lists keyword groups that a
good answer should mention (one keyword per group is enough), and whether the
product area matches. Full answers are saved to samples/results/ for reading.
"""

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from m365_concierge import Concierge, ConciergeError  # noqa: E402
from m365_concierge.render import to_markdown  # noqa: E402


def score(sample, result) -> dict:
    text = (result.resolution.model_dump_json() if result.resolution else result.research_notes).lower()
    groups = sample["expected_keywords"]
    hits = [any(k.lower() in text for k in group) for group in groups]
    return {
        "keyword_groups_hit": sum(hits),
        "keyword_groups_total": len(groups),
        "missed": [g for g, h in zip(groups, hits) if not h],
        "area_match": (result.resolution.product_area.value == sample["expected_product_area"]
                       if result.resolution else None),
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--only", help="Only run samples whose id contains this text.")
    p.add_argument("--no-research", action="store_true")
    p.add_argument("--json", action="store_true", help="Also structure each answer (extra Haiku call).")
    p.add_argument("--effort", default="low", choices=["low", "medium", "high", "xhigh", "max"])
    args = p.parse_args()

    samples = json.loads((ROOT / "samples" / "tickets.json").read_text(encoding="utf-8"))
    if args.only:
        samples = [s for s in samples if args.only in s["id"]]
    out_dir = ROOT / "samples" / "results"
    out_dir.mkdir(exist_ok=True)

    concierge = Concierge(research=not args.no_research, effort=args.effort)
    total_hit = total = 0
    for s in samples:
        print(f"- {s['id']}: ", end="", flush=True)
        try:
            result = concierge.resolve(s["ticket"], structured=args.json)
        except ConciergeError as e:
            print(f"ERROR {e}")
            continue
        sc = score(s, result)
        total_hit += sc["keyword_groups_hit"]
        total += sc["keyword_groups_total"]
        body = (to_markdown(result.resolution) + "\n---\n# Research notes\n\n") if result.resolution else ""
        (out_dir / f"{s['id']}.md").write_text(body + result.research_notes, encoding="utf-8")
        area = "" if sc["area_match"] is None else (
            ", area ok" if sc["area_match"] else f", area differs: {result.resolution.product_area.value}")
        print(f"{sc['keyword_groups_hit']}/{sc['keyword_groups_total']} keyword groups{area}"
              + (f", missed {sc['missed']}" if sc["missed"] else ""))

    if total:
        print(f"\nOverall: {total_hit}/{total} keyword groups ({100 * total_hit // total}%). "
              f"Answers saved in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
