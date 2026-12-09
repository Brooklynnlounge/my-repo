# How the agent researches and cites

## Goal

A support engineer pastes a customer's Microsoft 365 issue. The agent answers with
whether it's a known issue, a resolution or troubleshooting steps, and a link for
every claim. Because Microsoft 365 changes weekly, answers come from sources the
agent looked up during the conversation, not from the model's memory.

## Sources, in the order the agent uses them

| # | Source | How it's reached | What it's for | Needs setup? |
|---|--------|------------------|---------------|--------------|
| 1 | Microsoft Learn | [Learn MCP Server](https://learn.microsoft.com/training/support/mcp) at `https://learn.microsoft.com/api/mcp` via the Claude API MCP connector | Troubleshooting articles, admin how-tos, error-code pages, PowerShell reference | No (public, free) |
| 2 | Known and emerging issues | Claude web search + web fetch, limited to `microsoft.com`, `office.com`, `cloud.microsoft` and their subdomains | support.microsoft.com "Fixes or workarounds for recent issues", Tech Community, Microsoft Q&A | No |
| 3 | Tenant service health | Optional local tool calling Microsoft Graph `GET /admin/serviceAnnouncement/issues` | Incidents and advisories only visible inside the customer's admin center | Yes: app registration with `ServiceHealth.Read.All` |
| 4 | Microsoft 365 Roadmap | [Release Communications MCP Server](https://learn.microsoft.com/microsoft-365/admin/manage/mrc-mcp) | When the "bug" is really a rollout, change or retirement | No (public, free) |
| 5 | Community sites | Same web search, extra domains | Workarounds that show up before Microsoft documents them | Off by default (`--community`) |

Sources 1, 2 and 4 are server-side tools: the Claude API calls them inside the
request, so nothing runs locally and there are no keys to manage for them.

## Flow for one question

1. Pull out product, client, error codes and when it started.
2. Search Learn, then fetch the full article it will rely on.
3. Search for the exact error text on Microsoft's known-issue pages; call tenant
   service health if it's configured.
4. Check the roadmap if a change could explain it.
5. Answer in fixed sections: Summary, Known issue?, Resolution, If that doesn't
   work, Sources.

## How citations are kept honest

- The prompt asks for `[n]` after each sourced claim and a numbered Sources list,
  using only URLs that came back from tools in this conversation.
- Steps based on the model's own reasoning end in **(unverified)**.
- Risky steps (tenant-wide changes, deletions) start with **Caution:**.
- After the answer, `citations.py` collects every URL from the tool results and
  flags any link in the answer that never appeared there. Flagged links are listed
  under the answer as "verify before sharing".

## Model and API settings

- Model `claude-opus-5-5`, adaptive thinking, effort `high` (change with `--effort`).
- Server-side refusal fallback (`fallbacks: "default"`) so a rare safety decline is
  retried on another model inside the same call.
- Streaming, so long research turns don't hit HTTP timeouts.
- `pause_turn` is resumed automatically, up to 12 round trips per question.
- Prompt caching on the fixed system prompt and tool list.

## Guesses to check (marked GUESS in code)

1. **Community domain list** in `sources.py` is a starting point, not vetted.
2. **Admin center deep link** format for a service health issue in `service_health.py`.
3. **Learn MCP token budget** of 4000 per search: a balance between detail and cost, not measured.
4. **The MCP connector and server-side fallbacks together**: both betas are sent in
   one request; the unit tests confirm the SDK builds it, but it hasn't been run
   against the live API yet.
5. **Effort `high`** as the default: not measured against `medium` on real tickets yet.

## Not in this version

- A web or Teams front end (command line only).
- Evaluation set of real past tickets to measure answer quality.
- Message center posts (Graph `ServiceMessage.Read.All`) alongside service health.
