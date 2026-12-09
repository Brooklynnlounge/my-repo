"""Command line: paste a ticket, get a resolution.

    python -m m365_concierge                 # paste, then Ctrl-D (Ctrl-Z Enter on Windows)
    python -m m365_concierge --file t.txt    # read the ticket from a file
    python -m m365_concierge --json          # structured JSON (one extra, cheap call)
    python -m m365_concierge --no-research   # skip web research (faster, cheaper, less reliable)
    python -m m365_concierge -a shot.png -a trace.csv -a session.har   # attach files
"""

import argparse
import sys

import anthropic

from . import attachments
from .agent import Concierge, ConciergeError


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="m365_concierge", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", help="Read the ticket from this file instead of stdin.")
    p.add_argument("-a", "--attach", action="append", default=[], metavar="FILE",
                   help="Attach a screenshot, PDF, Word, PowerPoint, log, transcript or HAR file "
                        "(repeatable).")
    p.add_argument("--json", action="store_true",
                   help="Print structured JSON (adds one small Haiku call).")
    p.add_argument("--no-research", action="store_true", help="Don't search Microsoft docs.")
    p.add_argument("--effort", default="low", choices=["low", "medium", "high", "xhigh", "max"],
                   help="How hard Claude thinks. Default low (cheapest); try high for a hard ticket.")
    p.add_argument("--roadmap", action="store_true",
                   help="Also search the Microsoft 365 Roadmap (more tokens).")
    p.add_argument("--community", action="store_true",
                   help="Also search community sites (practical365.com, Stack Overflow, Reddit...).")
    args = p.parse_args(argv)

    blocks = []
    for path in args.attach:
        try:
            block, note = attachments.load(path)
        except attachments.AttachmentError as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        blocks.append(block)
        print(f"Attached {note}", file=sys.stderr)

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            ticket = f.read()
    else:
        if sys.stdin.isatty():
            print("Paste the customer ticket" + (" (optional with attachments)" if blocks else "")
                  + ", then press Ctrl-D (Ctrl-Z then Enter on Windows):\n", file=sys.stderr)
        ticket = sys.stdin.read()

    concierge = Concierge(research=not args.no_research, effort=args.effort,
                          include_roadmap=args.roadmap,
                          include_community=args.community,
                          on_event=lambda msg: print(f"  ... {msg}", file=sys.stderr))
    print("Researching...", file=sys.stderr)
    try:
        result = concierge.resolve(ticket, structured=args.json, attachments=blocks)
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
        print(result.research_notes)
    if result.unverified_links:
        print("\n> Link check: these links did not appear in the research results; verify them "
              "before sharing:\n" + "\n".join(f"> - {u}" for u in result.unverified_links))
    return 0


if __name__ == "__main__":
    sys.exit(main())
