# M365 Concierge

Paste a Microsoft 365 customer ticket and get back a researched, structured
resolution: likely causes, ordered troubleshooting steps (with PowerShell where
it helps), the most likely fix, when to escalate to Microsoft, references, and a
ready-to-send reply to the customer.

Built on the Claude API (`claude-opus-5-5`).

## How it works

1. **Research.** Claude reads the ticket and searches Microsoft's own documentation
   (Microsoft Learn, Microsoft Support, Tech Community) with web search and web
   fetch, limited to `microsoft.com` by default. It writes research notes.
2. **Structure.** A second call turns the ticket and notes into a validated
   `Resolution` (see `m365_concierge/schema.py`). References may only come from
   pages found during research.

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
python -m m365_concierge --json           # structured JSON instead of Markdown
python -m m365_concierge --notes          # also show the raw research notes
python -m m365_concierge --no-research    # skip web research (faster, cheaper, less reliable)
python -m m365_concierge --domain microsoft.com --domain office.com   # change allowed domains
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
