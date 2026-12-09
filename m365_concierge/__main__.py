"""Command line: paste a ticket, get a resolution.

    python -m m365_concierge                 # paste, then Ctrl-D (Ctrl-Z Enter on Windows)
    python -m m365_concierge --file t.txt    # read the ticket from a file
    python -m m365_concierge --json          # print the structured JSON instead of Markdown
    python -m m365_concierge --no-research   # skip web research (faster, cheaper, less reliable)
"""

import argparse
import sys

import anthropic

from .agent import Concierge, ConciergeError
from .render import to_markdown


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="m365_concierge", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", help="Read the ticket from this file instead of stdin.")
    p.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    p.add_argument("--no-research", action="store_true", help="Don't search Microsoft docs.")
    p.add_argument("--notes", action="store_true", help="Also print the raw research notes.")
    p.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--no-roadmap", action="store_true", help="Don't search the Microsoft 365 Roadmap.")
    p.add_argument("--community", action="store_true",
                   help="Also search community sites (practical365.com, Stack Overflow, Reddit...).")
    args = p.parse_args(argv)

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            ticket = f.read()
    else:
        if sys.stdin.isatty():
            print("Paste the customer ticket, then press Ctrl-D (Ctrl-Z then Enter on Windows):\n",
                  file=sys.stderr)
        ticket = sys.stdin.read()

    concierge = Concierge(research=not args.no_research, effort=args.effort,
                          include_roadmap=not args.no_roadmap,
                          include_community=args.community,
                          on_event=lambda msg: print(f"  ... {msg}", file=sys.stderr))
    print("Researching...", file=sys.stderr)
    try:
        result = concierge.resolve(ticket)
    except ConciergeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except anthropic.AuthenticationError:
        print("Error: no valid Claude API credentials. Run `ant auth login` or set "
              "ANTHROPIC_API_KEY.", file=sys.stderr)
        return 1
    except anthropic.RateLimitError:
        print("Error: still rate limited after retries. Try again in a minute.", file=sys.stderr)
        return 1
    except anthropic.APIStatusError as e:
        print(f"Error: Claude API returned {e.status_code}: {e.message}", file=sys.stderr)
        return 1
    except anthropic.APIConnectionError:
        print("Error: could not reach the Claude API. Check your network.", file=sys.stderr)
        return 1

    if args.json:
        print(result.resolution.model_dump_json(indent=2))
    else:
        print(to_markdown(result.resolution))
    if result.unverified_links:
        print("\n> Link check: these links did not appear in the research results; verify them "
              "before sharing:\n" + "\n".join(f"> - {u}" for u in result.unverified_links))
    if args.notes:
        print("\n---\n# Research notes\n\n" + result.research_notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
