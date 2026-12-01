
---
name: get-plugin-edit-access
description: Establish authorized LaFenice plugin-development access using an API Key (preferred) or an ai-role account/password. Verify the deployed URL, authenticate, and preflight required endpoints before remote operations.
---

# Get LaFenice Plugin Edit Access

## 1. Required Access

Before remote development, require:

1. Exact deployed project URL and environment name.
2. One authentication method:
   - **API Key (preferred):** A valid LaFenice API Key.
   - **Account/password:** A LaFenice account with the `ai` role and its password.

A valid API Key has the full combined permissions of `ai`, `admin`, and `super`. It requires no additional account, password, or role verification.

Prefer `LAFENICE_API_KEY`, `LAFENICE_AI_ACCOUNT`, and `LAFENICE_AI_PASSWORD` environment variables.

If required information is missing, ask the user and stop remote operations.

Do not substitute a repository URL, guessed project root, previous environment, default account, or inherited browser session.

Offline planning is allowed without authentication. Remote API access and mutations require successful authentication.

## 2. Credential Security

- Never expose or log API Keys, passwords, ciphertexts, or tokens.
- Never embed secrets in source code, generated artifacts, browser scripts, URLs, or final responses.
- Use HTTPS and verify TLS certificates.
- Keep credentials separated by environment.
- Prefer process-scoped secrets and keep session tokens in memory.
- Never reuse credentials across environments without authorization.

## 3. Verify the Exact Project URL

Preserve the exact scheme, host, port, and project root provided by the user.

Check:

1. DNS/IP and TCP connectivity.
2. TLS certificate validity.
3. Project root and `/ping`.
4. Browser UI reachability when required.

Do not replace a user-provided IP or hostname with `localhost` or another address.

Browser connectivity failures do not necessarily indicate API connectivity failures.

For local TLS/proxy repair, identify the actual port-owning process before changing configuration. Never bypass TLS verification or expose private keys.

## 4. Authenticate and Preflight

### Method A: API Key (preferred)

1. Obtain the API Key securely.
2. Use the API Key authentication mechanism supported by the LaFenice backend.
3. Verify authentication against a protected endpoint.
4. Confirm required API endpoints are accessible.
5. Continue development after successful verification.

A valid API Key grants all `ai`, `admin`, and `super` permissions.

Do not require `/auth-login`, `/auth-me`, account credentials, or RSA encryption for API Key authentication.

Do not guess the authentication header or invent endpoints. Follow the backend's actual API Key contract.

If authentication fails, stop and report the failure.

### Method B: Account and Password

Use `scripts/preflight_ai_login.mjs` with Node.js 18+.

Example:

```powershell
node plugin_skills/get-plugin-edit-access/scripts/preflight_ai_login.mjs `
  --project-url 'https://example.test/lafenice' `
  --probe 'collection-config' `
  --probe '_code/modules'
```

The script must:

1. Verify `/ping`.
2. Fetch `/auth-password-public-key`.
3. Encrypt the password using RSA-OAEP/SHA-256.
4. Login through `/auth-login`.
5. Verify that `/auth-me` includes `ai`.
6. Probe required protected endpoints.

Use `Authorization: Bearer <access_token>` for account-based API calls.

If `password_ciphertext is invalid`, fetch a fresh public key and retry once.

Never print credentials or tokens.

## 5. Session and Development Operations

After successful authentication, use the selected authentication method for all protected API calls.

For account/password sessions, refresh expired access tokens once through `/auth-refresh`. Stop if refresh fails.

For API Key sessions, use the backend's API Key mechanism. Do not require a refresh-token workflow unless explicitly supported.

Follow [development activity tracking](references/change-activities.md) for authorized remote mutations. Create an owner-bound task when supported.

Available development operations include:

- Collection configuration and Generate Code.
- Code Registry and Gateway.
- Access Control and Language Pack.
- Scheduler and App Env.
- Custom-role management.
- Plugin Export/Import.

API Keys additionally have full `admin` and `super` permissions, including user-management operations where supported by the backend.

Account/password sessions remain limited to their verified roles.

Use browser sessions only for UI acceptance testing. Never reuse an inherited browser session as API authorization or extract browser tokens.

## 6. Return Access Summary

Before handing off to another plugin skill, report:

- Confirmed environment and API base.
- Authentication method and verification result.
- Verified protected endpoints.
- Available operations and any failures.

Never include API Keys, accounts, passwords, ciphertexts, or tokens in the response.

See [manage-plugin-users](../manage-plugin-users/SKILL.md) for optional account-management workflows.
