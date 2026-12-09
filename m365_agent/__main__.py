"""Command line: paste an issue, get a cited answer, then ask follow-ups.

    python -m m365_agent                  # paste the issue, end with Ctrl-D (Ctrl-Z Enter on Windows)
    python -m m365_agent issue.txt        # read the issue from a file
    python -m m365_agent --community ...  # also search well-known community sites
"""

from __future__ import annotations

import argparse
import sys

import anthropic

from .agent import SupportAgent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="m365_agent", description=__doc__.splitlines()[0])
    parser.add_argument("file", nargs="?", help="file with the pasted customer issue (default: stdin)")
    parser.add_argument("--community", action="store_true", help="also search community sites (off by default)")
    parser.add_argument("--no-roadmap", action="store_true", help="skip the Microsoft 365 Roadmap source")
    parser.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--once", action="store_true", help="answer and exit, no follow-up prompt")
    args = parser.parse_args(argv)

    if args.file:
        with open(args.file, encoding="utf-8") as f:
            issue = f.read()
    else:
        if sys.stdin.isatty():
            print("Paste the customer issue, then press Ctrl-D (Ctrl-Z then Enter on Windows):", file=sys.stderr)
        issue = sys.stdin.read()
    if not issue.strip():
        parser.error("no issue text given")

    agent = SupportAgent(
        include_roadmap=not args.no_roadmap,
        include_community=args.community,
        effort=args.effort,
        on_event=lambda m: print(f"  · {m}", file=sys.stderr),
    )
    try:
        print(agent.ask(issue).render())
        if args.once or not sys.stdin.isatty():
            return 0
        while True:
            try:
                more = input("\nFollow-up (Enter to quit): ").strip()
            except EOFError:
                return 0
            if not more:
                return 0
            print(agent.follow_up(more).render())
    except anthropic.AuthenticationError:
        print("Not signed in to the Claude API. Run `ant auth login` or set ANTHROPIC_API_KEY.", file=sys.stderr)
        return 2
    except anthropic.RateLimitError:
        print("Rate limited by the Claude API. Wait a minute and try again.", file=sys.stderr)
        return 3
    except anthropic.APIStatusError as exc:
        print(f"Claude API error {exc.status_code}: {exc.message}", file=sys.stderr)
        return 4
    except anthropic.APIConnectionError as exc:
        print(f"Could not reach the Claude API: {exc}", file=sys.stderr)
        return 5


if __name__ == "__main__":
    raise SystemExit(main())
