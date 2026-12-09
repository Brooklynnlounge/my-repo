# Microsoft 365 concierge support agent

Paste a customer's Microsoft 365 issue; get back whether it's a known issue, the
resolution or troubleshooting steps, and a link for every claim. Answers are
grounded in Microsoft Learn (via the official Learn MCP Server), Microsoft's
known-issue pages, the Microsoft 365 Roadmap and, optionally, the customer
tenant's own service health.

How it researches and cites: [docs/research-design.md](docs/research-design.md).

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ant auth login        # or set ANTHROPIC_API_KEY
```

If you use Claude Code and it warns that its own `/login` is expiring, run `/login`
first, so Claude Code doesn't switch to this sign-in and bill the Console account.

## Use

```bash
python -m m365_agent                 # paste the issue, then Ctrl-D (Windows: Ctrl-Z, Enter)
python -m m365_agent ticket.txt      # read the issue from a file
python -m m365_agent --community     # also search community sites
python -m m365_agent --effort medium # faster and cheaper
```

After the answer you can ask follow-ups ("customer is on Outlook for Mac", "that
didn't work, here's the new error").

### Optional: tenant service health

To let the agent check incidents in a specific tenant, create an Entra app
registration with the **ServiceHealth.Read.All** application permission (admin
consent granted) and set:

```bash
export M365_TENANT_ID=...
export M365_CLIENT_ID=...
export M365_CLIENT_SECRET=...
```

The tool is read-only. Without these variables it's simply left out.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests run the agent against a fake Claude API, so they need no key or network.
