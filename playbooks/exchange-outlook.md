# Playbook: Exchange Online and Outlook

## Follow-up questions

- Which Outlook: classic Outlook for Windows, new Outlook for Windows,
  Outlook for Mac, Outlook on the web, or mobile?
- Does Outlook on the web (outlook.office.com) show the same problem?
- For mail flow: sender, recipient, approximate send time (with time zone),
  subject, and the full non-delivery report (NDR) text.
- Is the mailbox on-premises, in Exchange Online, or mid-migration (hybrid)?
- Shared mailbox, delegate access, or the user's own mailbox?

## Triage map

| Symptom | First place to look |
|---------|--------------------|
| Mail not arriving / bounces | Message trace, NDR code |
| Outlook won't connect / keeps asking for password | Client and auth (OWA works?) |
| Missing or duplicate items, calendar wrong | Client cache vs server (check OWA) |
| Mailbox full | Mailbox and archive size, Recoverable Items |
| Can't open shared mailbox / send as | Permissions and propagation delay |
| Outlook slow or crashing | Add-ins, OST size, Office update channel |

## Common issues

### 1. Mail not delivered (inbound or outbound)

1. [Admin] Run **message trace** (Exchange admin center > Mail flow >
   Message trace) for the sender/recipient and time window. Status tells
   you Delivered, Failed, Quarantined, Pending, or Filtered as spam.
2. If **Quarantined**: Microsoft Defender portal > Email & collaboration >
   Review > Quarantine. Release if legitimate; check which policy caught it.
3. If **Failed**: read the NDR code. Common ones:
   - `550 5.1.1` / `5.1.10`: recipient not found. Check the address and,
     in hybrid, directory sync.
   - `550 5.7.1` / `5.7.133`: sender not allowed (restricted distribution
     group, or rule).
   - `5.7.708` / `5.7.750`: tenant is blocked from sending, usually because
     of suspected spam or unverified domains. **Escalate** if not obvious.
   - `5.2.2`: recipient mailbox full.
   - `5.4.1`: relay access denied, often a recipient domain or connector
     problem.
   Look up any other code on Microsoft Learn ("Email non-delivery reports
   in Exchange Online").
4. If the message never appears in trace: it never reached Microsoft 365.
   Check MX records point to `<domain>.mail.protection.outlook.com`, and
   test with the Remote Connectivity Analyzer inbound SMTP test.
5. Outbound to external domains landing in spam: check SPF, DKIM and DMARC
   for the sending domain (Defender portal > Email authentication settings).

### 2. Outlook keeps prompting for credentials / can't connect

1. [End user] Confirm Outlook on the web works with the same account. If not,
   go to the Entra sign-in playbook.
2. [End user] Sign out of all Office apps, close them, and sign back in.
   On Windows, check **Settings > Accounts > Access work or school** for a
   stale or duplicate account.
3. [End user] Classic Outlook: remove cached credentials in Windows
   Credential Manager (entries containing "MicrosoftOffice" or "Outlook"),
   then reopen.
4. [Admin] Check Entra sign-in logs for the user's Outlook sign-ins: an
   AADSTS code or a Conditional Access failure explains most prompt loops.
5. [End user] Classic Outlook: create a new Outlook profile (Control Panel >
   Mail > Show Profiles > Add). Not applicable to new Outlook.
6. [Admin] Run the Remote Connectivity Analyzer **Outlook Connectivity**
   test.

### 3. Shared mailbox or delegate access not working

1. [Admin] Check permissions:
   `Get-MailboxPermission -Identity shared@contoso.com`
   and `Get-RecipientPermission -Identity shared@contoso.com` (Send As).
2. Permission changes can take up to about an hour to apply
   **[GUESS: Microsoft quotes "up to 60 minutes" in some docs; verify]**.
3. Automapping: if added with automapping, classic Outlook adds it after
   restart. If not showing, remove and re-add with `-AutoMapping $true`, or
   add manually (File > Account settings > More settings > Advanced).
4. Shared mailboxes over 50 GB, or with an archive, need a license.

### 4. Mailbox full

1. [Admin] `Get-MailboxStatistics user@contoso.com | fl TotalItemSize,ItemCount`
   and `Get-MailboxFolderStatistics user@contoso.com -FolderScope RecoverableItems`.
2. [End user] Empty Deleted Items, archive old mail, use the Online Archive.
3. [Admin] If Recoverable Items is full (often because of litigation hold
   or retention), enable auto-expanding archiving or review holds. Do not
   remove holds without the compliance owner's approval.

### 5. Missing email or calendar items

1. [End user] Check Outlook on the web. If items are there, it's the local
   cache: in classic Outlook, rebuild the OST (close Outlook, rename the
   `.ost` file, reopen). Warn: unsent items in the Outbox are lost.
2. If missing in OWA too: check inbox rules
   (`Get-InboxRule -Mailbox user`), Deleted Items, Recoverable Items
   ("Recover deleted items" in OWA), and mobile devices that might be
   deleting items.
3. [Admin] For calendar issues in classic Outlook, run the Outlook
   Calendar diagnostic (Support and Recovery Assistant, `aka.ms/sara-calcheck`).
4. [Admin] Audit log search (Purview portal > Audit) to see who deleted or
   moved items.

## Escalate to Microsoft when

- Message trace shows mail stuck in a pending or deferred state on
  Microsoft's side for hours with no matching incident.
- Tenant blocked from sending (5.7.708 / 5.7.750) and the cause is not
  clear.
- Mailbox move or migration stuck or failed with a server-side error.
- Items lost beyond the Recoverable Items retention window.
