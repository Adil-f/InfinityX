# Security

## Trust boundaries

- Application login is independent of Instagram.
- Instagram passwords, OTPs, session cookies, backup codes, and tokens are rejected if submitted as form fields and are never stored.
- Diagnostics use only the username, category, and text the owner types.
- Appeal generation creates drafts. Status `SUBMITTED BY USER` is recorded only when the owner says they submitted on an official page.
- `ACCOUNT RESTORED — USER VERIFIED` requires an explicit owner confirmation.

## Controls

- Argon2id password hashing
- CSRF tokens on POST forms
- HttpOnly SameSite=Lax session cookies; Secure cookies in production
- 8-hour session lifetime
- Login rate limiting and failed-attempt tracking
- Evidence MIME and magic-byte checks, randomized storage names, owner-only download
- Security headers: CSP, nosniff, frame deny, no-referrer
- Development server binds to localhost only

## Password reset

There is no email reset flow. An operator with filesystem access runs:

```bash
flask --app app reset-password
```

The new password is not written to logs. User `revision` increments so existing sessions die.

## Backup

Backups contain case notes and evidence. Store them privately. Restore replaces the database.
