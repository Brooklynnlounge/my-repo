# Playbook: Microsoft 365 licensing

## Follow-up questions

- Which license (product name as shown in the admin center) and which
  feature or app is missing?
- Is the license assigned directly or through a group?
- When was it assigned? (Provisioning can take time.)
- Any error shown in the admin center next to the user's licenses?
- Does the tenant have enough available licenses?

## Common issues

### 1. User has a license but the app/service isn't available

1. [Admin] Admin center > Users > Active users > the user > **Licenses and
   apps**. Expand the license and check the individual **apps (service
   plans)** are switched on (for example "Exchange Online (Plan 1)",
   "Microsoft Teams").
2. Teams: some newer licenses don't include Teams (e.g. "no Teams"
   suites sold in the EU and later worldwide). The user may need a separate
   Teams license. **[GUESS: verify current offer names]**
3. Wait for provisioning: usually minutes, can be up to 24 hours for a
   mailbox or OneDrive **[GUESS on exact timing]**.
4. [Admin] Check the license via PowerShell:
   ```powershell
   Connect-MgGraph -Scopes "User.Read.All"
   Get-MgUserLicenseDetail -UserId user@contoso.com |
     Select-Object SkuPartNumber -ExpandProperty ServicePlans
   ```
5. [End user] Sign out and back in to the app to refresh the license
   state. For Office apps showing "Unlicensed product", see section 3.

### 2. Group-based licensing errors

1. [Admin] Entra admin center > Groups > the group > **Licenses**. Look for
   users "with errors".
2. Common errors:
   - **Not enough licenses**: buy more or remove from other users.
   - **Conflicting service plans**: two licenses that include
     incompatible plans (e.g. two Exchange plans). Disable one plan.
   - **Missing dependent service**: a plan needs another plan that is
     turned off.
   - **Usage location not set**: set the user's usage location (required
     before any license can be assigned).
   - **Duplicate proxy addresses**: another object uses the same email
     address. Fix the conflict.
3. Reprocess the user after fixing (button in the group's license page).

### 3. Office apps say "Unlicensed product" or ask to activate

1. [End user] File > Account: check which account is signed in. Sign in
   with the work account that holds the license.
2. [Admin] Confirm the license includes **Microsoft 365 Apps** desktop
   apps (Business Basic and some frontline licenses are web/mobile only).
3. [Admin] Check the user hasn't hit the install limit (5 PCs/Macs, 5
   tablets, 5 phones): user's Microsoft 365 account page > Devices, or
   admin center > the user > Microsoft 365 apps.
4. [End user] Shared computers need **shared computer activation**; a
   normal install on a shared PC will fail to activate for many users.
5. [End user] Clear activation state with the Office "reset activation"
   steps on Microsoft Learn, then sign in again.

### 4. Removing or changing licenses safely

- **Warn:** removing an Exchange, SharePoint, or OneDrive license starts a
  grace period, after which data can be deleted (mailbox data after about
  30 days). Convert to a shared mailbox, or move data, first.
- When switching between plans, assign the new license before removing
  the old one to avoid a gap.

## Escalate to Microsoft when

- A license or subscription shows as active in billing but not in the
  tenant, or a purchase didn't add licenses.
- Service provisioning stays in an error or "pending" state well past 24
  hours **[GUESS on threshold]**.
- Billing, invoice, or subscription-state questions (these go to billing
  support, also through the admin center).
