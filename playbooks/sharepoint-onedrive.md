# Playbook: SharePoint Online and OneDrive

## Follow-up questions

- Browser, OneDrive sync app, or a Teams Files tab?
- Exact URL of the site, library, or file (the engineer can redact the
  tenant name).
- Exact error text ("Access denied", "You need permission", a sync error
  code).
- Internal user or external guest?
- Did it work before? Any change to permissions, groups, or sharing
  settings?

## Common issues

### 1. "Access denied" / "You need permission"

1. [Admin] Check the user's effective access: on the site, Settings > Site
   permissions > Advanced permissions settings > **Check Permissions**.
2. If the site is behind a Team, check membership of the Microsoft 365
   group (Teams or admin center > Teams & groups).
3. If the item has unique permissions, permissions inherited from the site
   don't apply. Check the item's "Manage access".
4. Access could be blocked by Conditional Access, an unmanaged-device
   policy, or a sensitivity label. Check Entra sign-in logs for the
   SharePoint sign-in.
5. Permission changes can take a few minutes; group membership changes can
   take longer **[GUESS]**.

### 2. External sharing doesn't work

1. [Admin] SharePoint admin center > Policies > Sharing: tenant-level
   setting is the maximum; the site's own setting can only be more
   restrictive (Sites > Active sites > the site > Sharing).
2. Check domain allow/block lists in the same Sharing page.
3. For guests: Entra external collaboration settings may block the guest's
   domain.
4. Guest is signed in with a different account than the one invited: ask
   them to open the link in a private window and use the invited email.

### 3. OneDrive sync problems

1. [End user] Click the OneDrive cloud icon to read the error. Note any
   error code.
2. [End user] Check common causes: file path too long (limit is 400
   characters), invalid characters, file larger than the limit, disk
   full, or files open in another app.
3. [End user] Pause and resume sync, then sign out and back in to the
   OneDrive app.
4. [End user] Reset OneDrive (Windows): `%localappdata%\Microsoft\OneDrive\onedrive.exe /reset`.
   Files stay; sync restarts and may take time.
5. [Admin] If the library has "Require check out" or required metadata
   columns, those files won't sync.
6. [Admin] Check for a sync restriction policy (OneDrive allowed domains,
   blocked file types) in the SharePoint admin center > Settings > Sync.

### 4. Deleted files or site

1. [End user] Site recycle bin, then the second-stage (site collection)
   recycle bin. Items are kept for 93 days total.
2. [End user] OneDrive: **Restore your OneDrive** (Settings > Restore your
   OneDrive) rolls back the whole OneDrive to a point in the last 30 days.
   Same for SharePoint libraries ("Restore this library").
3. [Admin] Deleted site: SharePoint admin center > Sites > Deleted sites.
   Restorable for 93 days.
4. [Admin] Deleted user's OneDrive: kept for the retention period set in
   SharePoint admin center (default 30 days) after the user is deleted.
   Give another user access before it expires.
5. Beyond these windows: **escalate**, but Microsoft can usually only
   restore within 14 days from backup **[GUESS: verify current backup
   policy]**.

### 5. Storage full

1. [Admin] SharePoint admin center > Sites > Active sites shows storage per
   site; check tenant storage on the home page.
2. Large version histories often eat space. Review version limits in the
   library settings or the tenant version-history settings.

## Escalate to Microsoft when

- Data must be restored from Microsoft's backups (outside recycle bins).
- A site is stuck in a locked, read-only, or provisioning state.
- Sync errors persist on clean devices for many users with no client-side
  cause.
