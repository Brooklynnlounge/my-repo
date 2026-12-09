# Playbook: Microsoft Entra ID sign-in and MFA

## Follow-up questions

- The full error text, especially the **AADSTS code**, **Correlation ID**,
  **Request ID**, and timestamp (all shown under "More details" on the error
  page).
- Which app or resource were they signing in to?
- Cloud-only account, or synced from on-premises Active Directory? Is the
  domain federated (AD FS or a third-party IdP)?
- Managed or personal device? Inside or outside the office network?
- Did anything change: password reset, new phone, new device, new
  Conditional Access policy?

## Start here, every time

1. [Admin] entra.microsoft.com > Entra ID > Monitoring & health >
   **Sign-in logs**. Filter by user, status = Failure.
   (Least-privileged role: **Reports Reader**.)
2. Open the failed sign-in. Note: Sign-in error code, Failure reason,
   Correlation ID. Check the **Conditional Access** tab (which policy
   applied, success/failure) and **Authentication Details**.
3. Look up the code at `https://login.microsoftonline.com/error?code=<number>`.
4. A user can see their own sign-ins at https://mysignins.microsoft.com.

## Common AADSTS codes

Verify against the Entra error-code reference before quoting; these change.

| Code | Meaning | Usual fix |
|------|---------|-----------|
| 50034 | User account not found in the directory | Wrong username, or wrong tenant; add as guest if external |
| 50053 | Account locked (too many attempts) or sign-in from malicious IP | Wait, check for password spray, check Identity Protection risk |
| 50055 | Password expired | Reset the password |
| 50057 | Account disabled | Re-enable (in AD if synced) |
| 50076 / 50079 | MFA required / MFA registration required | Complete MFA or register methods |
| 50126 | Invalid username or password | Reset password; in hybrid check sync / pass-through auth |
| 50158 | External security challenge (e.g. terms of use, third-party MFA) | Often expected; check if it later succeeded |
| 53003 | Blocked by Conditional Access | Read the CA tab to see which policy and why |
| 530032 | Blocked by security defaults / policy **[GUESS: verify]** | Check security defaults and CA |
| 700016 | Application not found in the directory | App not consented/registered in this tenant |
| 90072 | User account from an external tenant doesn't exist in this tenant | Invite as guest or use the right tenant |

## Common issues

### 1. Blocked by Conditional Access (53003)

1. [Admin] In the sign-in log's Conditional Access tab, find the policy with
   result **Failure**.
2. Read what it required: compliant device, hybrid joined device, approved
   app, location, MFA, risk level.
3. Fix the user's side (enroll device in Intune, use an approved app, sign
   in from an allowed location) or, if the policy is wrong, adjust it.
   Use **What If** (Conditional Access > Policies > What If) to test before
   changing.
4. Never disable a CA policy tenant-wide to fix one user without the
   security owner's approval.

### 2. MFA problems (lost phone, new phone, no prompt)

1. [Admin] Entra admin center > Users > the user > **Authentication
   methods**. Check registered methods.
2. [Admin] To let the user re-register: **Require re-register MFA**, or
   issue a **Temporary Access Pass** if enabled (Authentication methods >
   Policies > Temporary Access Pass). (Role: **Authentication
   Administrator**.)
3. [End user] Register at https://mysignins.microsoft.com/security-info.
4. Push notifications not arriving: check phone notifications, time sync,
   and that the Authenticator app account is the right one. Number
   matching is enforced, so the user must type the number shown.

### 3. Password and account problems

1. [Admin] Cloud-only: reset password in admin center or Entra.
2. Synced from on-premises: reset in on-premises AD (or with password
   writeback enabled, in the cloud). Check Entra Connect sync health
   (Entra admin center > Entra Connect > Connect Sync).
3. Account blocked from sign-in: admin center > Users > the user >
   "Block sign-in" setting. For synced users, the source is on-premises AD.
4. User at risk: Entra ID Protection > Risky users. Confirm safe or
   require password change.

### 4. Repeated sign-in prompts in Office apps

1. [End user] Windows: Settings > Accounts > Access work or school.
   Disconnect stale entries only if the device isn't Entra joined (warn:
   disconnecting a joined device removes it from management).
2. [Admin] Check the device state: `dsregcmd /status` on the device
   (AzureAdJoined, AzureAdPrt = YES expected for joined devices).
3. Check sign-in logs for token or device errors.

## Escalate to Microsoft when

- Sign-in fails with a server-side error (AADSTS codes that say to contact
  support, or 5xx-type errors) across users with no matching incident.
- Admin accounts are all locked out (break-glass accounts unavailable).
  Microsoft has a documented admin account recovery process.
- Suspected tenant compromise.
- Directory sync errors that can't be resolved from Entra Connect Health.
