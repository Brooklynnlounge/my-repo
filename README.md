# M365 Concierge agent

An AI agent that acts as a Microsoft 365 concierge engineer and tech support.
Paste a customer's issue; it researches it and returns the likely cause,
ordered resolution steps (end-user vs admin), and when to escalate to
Microsoft.

## Contents

- `agent/system-prompt.md`: the agent's system prompt (method, answer layout,
  escalation rules, safety rules).
- `playbooks/00-intake.md`: how to gather symptoms before diagnosing.
- `playbooks/exchange-outlook.md`
- `playbooks/teams.md`
- `playbooks/sharepoint-onedrive.md`
- `playbooks/entra-signin.md`
- `playbooks/licensing.md`

Lines marked **[GUESS]** are assumptions or facts not yet verified against
current Microsoft documentation. Review them before relying on the agent.

## Status

Version 0.1: prompt and playbooks only. No runtime code yet.
