# M365 Wahala Solver

Paste a Microsoft 365 customer ticket and get back a researched, structured
resolution: likely causes, ordered troubleshooting steps (with PowerShell where
it helps), the most likely fix, when to escalate to Microsoft, references, and a
ready-to-send reply to the customer.

Built on the Claude API (`claude-opus-5-5`).

There are two ways to use it:

- **Web page** (`web/index.html`, published as a claude.ai artifact): paste a ticket
  in the browser, no setup or API key. It works from the playbooks and Claude's own
  knowledge and does not search the web, so steps it can't confirm are marked
  "(unverified)".
- **Command-line app** (`python -m m365_concierge`): also researches live Microsoft
  documentation and checks the links in its answer.

## Attaching files

Both the web page and the command-line app read files with the ticket:

| File | What is sent to Claude |
|---|---|
| Screenshots (PNG, JPEG, GIF, WebP; paste or drop them on the page) | the picture |
| PDF | the text (page: scanned PDFs as pictures of the first pages; CLI: the PDF itself) |
| Word (.docx), PowerPoint (.pptx) | the text, pulled out locally |
| Exchange message traces and other logs (.csv, .txt, .log, .json) | the text; long logs cut to the header plus error lines |
| Teams transcripts (.vtt, .srt, or the .docx download) | the text |
| HAR files | only failed, slow or sign-in requests; headers, cookies, bodies and tokens removed |
| Teams or screen recordings (web page only) | four still frames; audio is not transcribed, so attach the transcript too |

Tokens, passwords and cookies are removed on your machine before anything is sent.

```bash
python -m m365_concierge -a screenshot.png -a message_trace.csv -a session.har
```

## Keeping token use low

- One call per ticket by default: the answer is the research write-up itself. `--json`
  adds a second call on the small Haiku model.
- Only the one or two playbooks that match the ticket are sent, not all six.
- Effort defaults to `low` (`--effort high` or the page's "Hard ticket" box for tough
  cases). Research is capped at 3 searches and 2 page fetches of at most 6,000 tokens;
  the Roadmap search is off unless you pass `--roadmap`.
- The web page uses the everyday model at low effort and reuses an identical answer
  for five minutes instead of asking again.
- Logs and HAR files are trimmed to the lines that matter before they are sent.

## What the agent knows

- `agent/system-prompt.md`: who the agent is, facts that are easy to get wrong
  (retired PowerShell modules, new Outlook vs classic, and so on), when to escalate,
  safety rules. Lines marked **[GUESS]** still need the owner's confirmation.
- `playbooks/*.md`: troubleshooting playbooks for intake, Exchange/Outlook, Teams,
  SharePoint/OneDrive, Entra sign-in and licensing.

Both are loaded into the prompt of the web page and the command-line app. After
editing them, run `python scripts/build_web.py` to rebuild the web page.

## How the command-line app works

1. **Research.** Claude follows the system prompt and playbooks and looks things up
   in the Microsoft Learn MCP server, the Microsoft 365 Roadmap MCP server, and web
   search and web fetch limited to Microsoft's sites (`--community` adds community
   sites). If `M365_TENANT_ID`, `M365_CLIENT_ID` and `M365_CLIENT_SECRET` are set
   (an app registration with `ServiceHealth.Read.All`), it can also read that
   tenant's service health. See `m365_concierge/sources.py` and `service_health.py`.
2. **Structure (only with `--json`).** A second, cheap Haiku call turns the answer
   into a validated `Resolution` (see `m365_concierge/schema.py`).
3. **Link check.** Any link in the answer that never appeared in a research result
   is flagged so you can verify it before sharing (`m365_concierge/citations.py`).

Refusal fallbacks are on (`fallbacks: "default"`): if the model declines a ticket,
the API retries it on a fallback model automatically.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ant auth login        # or set ANTHROPIC_API_KEY
```

Web search must be enabled for your organization in the Claude Console.

## Use

```bash
python -m m365_concierge                  # paste the ticket, then Ctrl-D (Windows: Ctrl-Z, Enter)
python -m m365_concierge --file ticket.txt
python -m m365_concierge --json           # structured JSON (adds one small Haiku call)
python -m m365_concierge --no-research    # skip web research (faster, cheaper, less reliable)
python -m m365_concierge --community      # also search community sites
python -m m365_concierge --roadmap        # also search the Microsoft 365 Roadmap
```

From Python:

```python
from m365_concierge import Concierge
result = Concierge().resolve(ticket_text)
print(result.resolution.resolution)
```

## Sample tickets and tests

`samples/tickets.json` has 16 realistic tickets across Exchange Online, Outlook,
Teams, SharePoint/OneDrive, Entra ID, Intune, Microsoft 365 Apps, licensing,
Purview and Defender, plus one deliberately vague ticket. Each lists the expected
product area and keyword groups a good answer should mention.

```bash
pytest                                   # offline tests, no API key needed
python scripts/run_samples.py            # live run of every sample (costs money)
python scripts/run_samples.py --only teams
```

The live run saves each full answer to `samples/results/` and prints a rough
keyword score. The score is a smoke check, not a grade: read the answers.

## Limits

- Always confirm steps before running them in a customer tenant. The tool does
  not touch any tenant; it only suggests.
- Don't paste secrets or passwords into tickets. Ticket text is sent to the Claude API.
