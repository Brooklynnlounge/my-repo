# Intake: gathering symptoms

Use this before any workload playbook. The goal is to know **who**, **what**,
**where**, **when**, and **what changed**, without asking the customer for
things they already said.

## The core questions

| # | Question | Why it matters |
|---|----------|----------------|
| 1 | Exact error text, code, and a screenshot? | Codes (AADSTS, NDR 5.x.x, Teams/Office error numbers) usually point straight to the cause. |
| 2 | Who is affected: one user, a group, a location, everyone? | One user = account/device. Everyone = tenant config or a service incident. |
| 3 | Which app and client: desktop (Windows/Mac), web, mobile? New or classic Outlook? | If the web version works, the service and account are fine; look at the client. |
| 4 | When did it start? Did it ever work? | "Never worked" = setup/licensing. "Stopped working" = something changed. |
| 5 | What changed around then? (password reset, new device, license change, policy, migration, domain/DNS change, update) | Most incidents follow a change. |
| 6 | Can it be reproduced on demand? Steps? | Needed for logs and for escalation. |
| 7 | What has already been tried? | Avoid repeating steps. |
| 8 | Business impact and urgency? | Sets priority and whether to escalate now. |

## Quick checks the engineer can do in two minutes

1. **Service health**: Microsoft 365 admin center > Health > Service health.
   Check active incidents and advisories for the workload.
2. **Message center** for recent changes that match the symptom.
3. **User in admin center**: account enabled, sign-in not blocked, correct
   licenses and service plans switched on.
4. **Try the web version** (outlook.office.com, teams.microsoft.com,
   the SharePoint site URL) in a private browser window.
5. **Entra sign-in logs** if any sign-in or "access denied" is involved
   (entra.microsoft.com > Entra ID > Monitoring & health > Sign-in logs).

## Diagnostic tools to know

- **Microsoft Remote Connectivity Analyzer** (https://testconnectivity.microsoft.com):
  Autodiscover, Outlook connectivity, inbound/outbound SMTP tests.
- **Admin center diagnostics**: in the admin center, the Help & support pane
  runs built-in diagnostics for many common problems. **[GUESS]** The exact
  set of diagnostics changes often; check what the pane offers.
- **Microsoft Support and Recovery Assistant / Get Help troubleshooters**:
  for classic Outlook and Office client problems on Windows. Not available
  for new Outlook for Windows. **[GUESS]** Microsoft has been moving these
  scenarios into the Get Help app; confirm the current tool before
  recommending it.
- **Message trace**: Exchange admin center > Mail flow > Message trace.
- **HAR file / browser dev tools** for web client problems.
- **Fiddler or network trace** only when the engineer is comfortable; it
  can capture credentials, so warn before suggesting it.

## Severity guide **[GUESS]**

The owner has not set a severity scheme yet. Suggested:

- **Sev A**: whole tenant or a business-critical service down, or a
  security incident. Check service health and open a Microsoft case now.
- **Sev B**: a group of users or an important function degraded; a
  workaround exists.
- **Sev C**: one user, or a how-to question.
