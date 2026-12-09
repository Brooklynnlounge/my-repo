# Playbook: Microsoft Teams

## Follow-up questions

- Desktop (Windows/Mac), web (teams.microsoft.com), or mobile? Does the web
  version have the same problem?
- Chat, channel, meeting, calling, presence, or files?
- Internal users only, or guests/external (federated) users?
- For meetings and calls: is it one meeting or all of them? Audio, video,
  screen share, or joining?
- Any error code shown?

## Triage map

| Symptom | Likely area |
|---------|-------------|
| Can't sign in / sign-in loop | Entra sign-in, cached credentials |
| Teams tab or channel missing | Team membership, Microsoft 365 group, policy |
| Calendar tab missing / can't schedule meetings | Exchange mailbox, license |
| Files tab errors | SharePoint site behind the team |
| Can't chat with external people | External access / guest settings |
| Poor call quality | Network, device; Call Quality Dashboard |
| Feature missing (e.g. recording, apps) | Teams policies assigned to user |
| Presence wrong | Client, Exchange calendar, Out of office |

## Common issues

### 1. Teams client won't sign in or behaves oddly

1. [End user] Try teams.microsoft.com in a private window. If that fails,
   go to the Entra sign-in playbook.
2. [End user] Quit Teams fully, sign out, and sign back in.
3. [End user] Clear the Teams cache. For new Teams on Windows: Settings >
   Apps > Installed apps > Microsoft Teams > Advanced options > **Reset**.
   **[GUESS]** Microsoft also documents a cache folder path under
   `%LocalAppData%\Packages\MSTeams_8wekyb3d8bbwe\LocalCache`; verify before
   giving it.
4. [Admin] Check Entra sign-in logs for "Microsoft Teams" sign-ins.

### 2. Calendar / meetings missing in Teams

The Teams calendar comes from the Exchange mailbox.

1. [Admin] Confirm the user has an Exchange Online license and mailbox
   (Exchange admin center > Recipients > Mailboxes).
2. [Admin] Confirm Exchange Web Services (EWS) is not blocked for the user
   or for Teams: `Get-CASMailbox user | fl EwsEnabled,EwsAllowList,EwsBlockList`.
   **[GUESS]** Teams may move off EWS to Microsoft Graph; check current docs.
3. [Admin] Check the meeting policy allows scheduling (Teams admin center >
   Meetings > Meeting policies).
4. Hybrid with on-premises mailboxes: needs OAuth between Exchange
   on-premises and Exchange Online. This is a common cause of a missing
   calendar.

### 3. Can't chat or call external organizations / guests

1. [Admin] Teams admin center > Users > External access: check the other
   domain is not blocked and that external access is on.
2. [Admin] The other organization must allow your domain too.
3. For guests: Entra ID > External Identities > External collaboration
   settings, and Teams admin center > Users > Guest access.
4. Changes can take hours to apply **[GUESS on exact time]**.

### 4. Meeting audio/video quality

1. [End user] Check the device in Teams Settings > Devices; make a test
   call.
2. [End user] Wired connection, close VPN if the org allows split
   tunnelling, close bandwidth-heavy apps.
3. [Admin] Call analytics for the user (Teams admin center > Users > the
   user > Meetings & calls) shows network, device, and packet loss.
4. [Admin] VPN: Microsoft recommends split tunnelling for Teams media.
5. [Admin] Firewalls must allow the Microsoft 365 endpoints for Teams
   (UDP 3478–3481).

### 5. A feature is missing (recording, transcription, apps, etc.)

1. [Admin] Teams admin center > Users > the user > Policies. Check the
   assigned meeting, messaging, app permission, and app setup policies.
2. Policy changes can take several hours to reach the client **[GUESS: up
   to 24 hours is often quoted]**.
3. Recording/transcription also depends on the license and on where the
   recording is stored (OneDrive/SharePoint).

## Escalate to Microsoft when

- Teams-wide outage not shown in service health, or a service-side error
  that persists across clients and users.
- Team or channel data lost and not recoverable by restoring the Microsoft
  365 group (deleted groups can be restored for 30 days).
- Calling/PSTN issues with Microsoft Calling Plans (numbers, porting).
