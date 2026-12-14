---
name: get-plugin-edit-access
description: Establish and verify production access for LaFenice product-plugin development when no application source code or repository is available. Use before remote planning or implementation to verify the deployed project URL with an authorized API Key or role-ai account/password, discover the API base, and preflight plugin-development endpoints.
---

# Get LaFenice Plugin Edit Access

**禁止自動更新。** LaFenice 平台與官方 Skills 各自需要使用者在本次任務明確指定操作及對象。未獲授權不得主動查新、下載、安裝或升級；查詢不含下載，下載不含安裝。依[更新授權規則](../manage-lafenice-skill-extensions/references/update-policy.md)判斷。

Follow the [native extension workflow](../manage-lafenice-skill-extensions/SKILL.md)
for `get-plugin-edit-access` using built-in file access only. Reuse the outer scope
and perform [review](../manage-lafenice-skill-extensions/references/review.md) once at completion.
Never request software installation for Skills. Script examples are optional maintainer
references. Preserve authorization and validation requirements. If a specialized action
cannot be safely verified with existing capabilities, report only that gap.

涉及文字檔案、shell 管線或 API 寫入時，先讀[UTF-8 文字契約](references/utf8-text-contract.md)；寫入後讀回比對原文，不能只以 HTTP 成功判定中文完整。

## Apply the mandatory gate

Before remote plugin work, require the exact project URL and environment, plus either:

- An authorized API Key supplied by the user in the prompt, through a secure secret mechanism, or through `LAFENICE_API_KEY` (or a named environment variable).
- A user account and password through `LAFENICE_AI_ACCOUNT` and `LAFENICE_AI_PASSWORD`; this login must verify that `/auth-me` includes `ai`. Admin-only or super-only password logins do not replace this existing AI login workflow.

Use the method the user supplied or selected. API Key development does not require an additional account/password or an `ai` owner role: permissions come from the owner's current roles, Key status/expiry, tenant binding, and each endpoint's authorization. Verify `/auth-me` and the protected endpoints required by the task before proceeding. Do not infer write permission from a successful GET alone.

If required connection information is unavailable, ask for the missing information and stop remote work. A Key already supplied by the user for this target is available connection information; an unset environment variable does not make that Key missing. Use the exact supplied deployment URL; do not invent localhost, another environment, default credentials, or an inherited browser session. Offline source/documentation work does not require remote credentials. Never silently switch authentication methods after a failure.

## Use an API Key already supplied in the prompt

When the user supplies a Key for the requested target, Codex must select API Key authentication and use that Key for verification. Codex must not ask the user to provide the same Key again, configure `LAFENICE_API_KEY`, or open a Cloud environment settings screen merely because the variable is unset. The variable is an optional input mechanism, not a server requirement.

Use the host's authorized in-memory request capability with the same origin, encryption, tracking and permission checks. If unavailable, pause only remote actions. For maintainers using an existing JavaScript helper, pass the supplied Key directly to the helper's in-memory `credentials.apiKey` parameter in a JavaScript execution tool, or inject it through the execution tool's process-scoped environment facility. Codex may transfer the supplied Key as tool input for this authorized authentication; Codex must not echo it, embed it in a shell command or `node -e` argument, or save it in a file. Codex must keep the Key only in the active process and release its references when the task finishes.

For a JavaScript execution tool, import the helper by its actual local file URL and call the following pattern. `apiKeyFromUser` denotes the Key supplied for this target and held in memory; it is not an environment variable or a request for another user action.

```javascript
const { main } = await import(preflightScriptFileUrl);
const status = await main(
  ['--project-url', targetProjectUrl, '--auth', 'api-key', '--probe', '_code/modules'],
  {},
  { apiKey: apiKeyFromUser },
);
```

The helper gives the explicit Key precedence over environment variables and performs the same identity and protected-endpoint checks. Codex must stop on rejected authentication or permissions and report the observed status; Codex must not switch to another Key. If the available tools cannot accept the supplied Key without persisting it or putting it in shell arguments, Codex must explain that concrete tool limitation and request a supported credential transfer method, rather than claim the user has not supplied a Key. Codex must not claim verification succeeded until the helper or equivalent API checks actually succeed.

## Protect credentials and tokens

- Never write the API Key, account password, encrypted password, access token, or refresh token into a deliverable, skill, plugin source, scheduler payload, App Env example, log, diff, URL, command-line argument, or final response.
- Prefer a secure secret mechanism or process-scoped environment variables. Never echo, partially print, or return a secret.
- For account/password login, fetch the current public key and send only an RSA-OAEP/SHA-256 ciphertext to `/auth-login`; never send the plain password in a request body.
- Use HTTPS for non-local environments. Reject TLS errors rather than disabling certificate verification.
- Keep source and target credentials and tokens separate. Never reuse one environment's credentials on another environment without explicit authorization.
- Keep access and refresh tokens only in the active in-memory process. Clear them when work finishes.

## Preserve the exact origin and diagnose reachability by layer

Treat the user-provided scheme, hostname/IP, port, and project root as one exact origin. Do not replace an IP literal with `localhost`, a machine name, or another loopback spelling, even when they resolve to the same computer; TLS identity, cookies, origin policy, proxies, and browser isolation can differ.

Separate these checks instead of changing the URL:

1. Verify DNS/IP syntax and TCP reachability for the exact host and port.
2. Verify the TLS certificate chain and certificate identity for the exact host. Never bypass certificate verification.
3. Verify the project root and `/ping`/authentication API with the exact origin.
4. Verify UI reachability in the selected browser surface independently. An in-app browser can be network-isolated from host loopback even when Node, PowerShell, or the user's Chrome can reach it; that does not prove the hostname is wrong.

If one browser surface cannot reach a local exact origin, keep the same URL and use another supported browser surface that can reach it for UI acceptance, after following that browser skill. Continue API work only when the exact-origin API preflight succeeds, and record which UI surface was used.

When the user explicitly asks to repair a local TLS/reverse-proxy problem, first identify the process that actually owns the requested port before editing any Nginx or proxy configuration. A configured Nginx directory does not prove Nginx owns the listener; Docker, another proxy, or the application may own it. Trust/install only the public certificate needed by the client trust store. Do not copy, export, or expose the private key unless the user explicitly authorizes a server certificate change and the verified listener requires it. Re-run the exact-origin TCP, TLS, `/ping`, and browser checks after the repair.

## Normalize, authenticate, and preflight

Use the Agent's native secure request interface for the supplied URL. Follow the complete protocol in `scripts/preflight_ai_login.mjs` without requiring its execution. The command examples below are maintainer references only. Probe protected GET endpoints needed by the selected workflow, such as `collection-config`, `_code/modules`, `language-pack`, `access-control`, `scheduler`, `app-env`, `admin-roles`, or `plugin-export/candidates?section=code`.

```powershell
# LAFENICE_AI_ACCOUNT and LAFENICE_AI_PASSWORD are already populated by approved secure input.
node lfx_plugin_skills/get-plugin-edit-access/scripts/preflight_ai_login.mjs `
  --project-url 'https://example.test/lafenice' `
  --probe 'collection-config' `
  --probe '_code/modules'
```

In the default `--auth ai` mode, the script confirms `/ping`, fetches `/auth-password-public-key`, encrypts the UTF-8 password with RSA-OAEP/SHA-256, logs in through `/auth-login`, verifies `/auth-me`, and probes requested endpoints with `Authorization: Bearer <access_token>`. This mode fails closed unless `roles` includes `ai`.

For API Key development, select the mode explicitly (the historical filename remains compatible):

```powershell
# LAFENICE_API_KEY is already populated through secure input.
node lfx_plugin_skills/get-plugin-edit-access/scripts/preflight_ai_login.mjs `
  --project-url 'https://example.test/lafenice' `
  --auth api-key `
  --probe '_code/modules' `
  --probe 'collection-config'
```

Use `--api-key-env NAME` for a different variable name; never pass the Key value on the command line. API Key mode sends only `X-API-Key`, skips password login and refresh, verifies `/auth-me`, and probes the selected protected GET endpoints (default: `_code/modules`). It does not require the owner's roles to include `ai`. The summary reports `auth_method`, endpoint statuses, and `required_role_verified: null` for API Key mode. Both modes fail preflight on rejected probes. A public `/ping` success alone is insufficient.

The script uses only Node built-ins and needs no LaFenice source tree, Python environment, or installed package. It never prints the password or tokens. It intentionally discards its tokens when the process exits; account/password development should repeat the same login sequence inside one persistent in-memory process and retain tokens only there.

If login returns `400 password_ciphertext is invalid.`, fetch a fresh public key and retry encryption/login once. Do not retry invalid credentials repeatedly.

## Use the selected authentication method

For authorized remote mutations, follow [development activity tracking](references/change-activities.md)
after authentication. Create one owner-bound task when supported and use its header for
subsequent API operations. Report missing support explicitly; do not establish
a remote session solely for tracking offline or documentation-only work.

For account/password mode, send the access token on protected backend calls:

```http
Authorization: Bearer <ai_access_token>
```

In account/password mode, on the first `401` caused by access-token expiry, call `POST /auth-refresh` once with the in-memory refresh token, replace both rotated tokens in memory, and retry the original request once. If refresh fails, stop and request a fresh authorized login. Do not silently switch credentials or authentication methods.

For API Key mode, send `X-API-Key: <api_key>` on protected backend calls. The backend also supports `Authorization: ApiKey <api_key>`; choose one header, never combine it with Bearer or send both headers. API Keys have no refresh flow. On 401, stop the affected operation and report invalid, expired, revoked, or unsupported authentication; on 403, report insufficient owner/tenant/endpoint permissions. Do not weaken Gateway rules or elevate roles. Endpoints configured with `api_key_auth: false` still require their supported JWT workflow. API Key management itself requires an administrator JWT.

An API Key is not a browser login. If UI acceptance needs an interactive account, obtain a separately authorized test login; keep API work and any unverified UI checks clearly reported.

Use a browser session only for UI acceptance testing after API authentication succeeds. Open the exact user-provided deployment origin, verify it before entering credentials, and sign in explicitly; do not extract tokens from browser storage or treat an old signed-in tab as authorization for API mutation.

The verified `ai` session is sufficient for collection configuration and Generate Code, Code Registry source operations, Gateway configuration, access-control, Language Pack, scheduler, App Env, custom-role maintenance under `/admin-roles`, and Plugin Export/Import including code. User-account maintenance and assigning roles to users under `/admin-users` remain admin-only.

## Return a capability summary

Optional account workflows are documented in
[`manage-plugin-users`](../manage-plugin-users/SKILL.md): public registration,
custom profile forms, and super-granted `/tenant-users` access for a selected
custom role. They do not expand the AI development session's privileges.
`/admin-users` stays global admin/super-only; grant configuration is super-only.

Before handing off to another plugin skill, summarize without secrets:

- Confirmed environment and API base.
- Selected authentication method; verified `ai` role for password login, or verified API Key identity and endpoint capabilities for Key mode.
- Protected probes and their status.
- Any operation blocked by service rules, especially admin-only user-account maintenance under `/admin-users`.
- Never include the API Key, account, password, ciphertext, access token, or refresh token.

## Validate script changes

Maintainer checks only. Run `node --test lfx_plugin_skills/get-plugin-edit-access/scripts/*.test.mjs` from the bundle parent directory. Tests mock HTTP responses and do not contact a deployment.
