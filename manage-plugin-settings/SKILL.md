---
name: manage-plugin-settings
description: Manage exportable supporting settings for a LaFenice product plugin, specifically custom role definitions and encrypted App Env records. Use when Codex must create or update plugin-tagged roles, configuration values, feature flags, or environment settings and preserve safe export/import behavior. Require the exact project URL and an authorized API Key or role-ai account/password before development; AI sessions may maintain roles but not user assignments.
---

# Manage LaFenice Plugin Settings

**禁止自動更新。** LaFenice 平台與官方 Skills 各自需要使用者在本次任務明確指定操作及對象。未獲授權不得主動查新、下載、安裝或升級；查詢不含下載，下載不含安裝。依[更新授權規則](../manage-lafenice-skill-extensions/references/update-policy.md)判斷。

Follow the [native extension workflow](../manage-lafenice-skill-extensions/SKILL.md)
for `manage-plugin-settings` using built-in file access only. Reuse the outer scope
and perform [review](../manage-lafenice-skill-extensions/references/review.md) once at completion.
Never request software installation for Skills. Script examples are optional maintainer
references. Preserve authorization and validation requirements. If a specialized action
cannot be safely verified with existing capabilities, report only that gap.

涉及文字檔案、shell 管線或 API 寫入時，先讀[UTF-8 文字契約](../get-plugin-edit-access/references/utf8-text-contract.md)；寫入後讀回比對原文，不能只以 HTTP 成功判定中文完整。

## Keep existing project specifications current

When the authorized environment has a project in the knowledge center, use
[manage-project-knowledge](../manage-project-knowledge/SKILL.md) to read the relevant
effective requirements, data lifecycles and role boundaries before changes. Update
affected specifications and work handoffs afterward. Data lifecycles describe Plugin
business data states and transitions; development progress belongs in handoff documents.
If the API is unavailable, preserve established document locations and report that
synchronization was unavailable. Do not create a project merely to run this skill.

## Enforce the connection gate

Before remote work, use `get-plugin-edit-access` with the exact environment URL and either an authorized API Key or the existing role: `ai` account/password login. Verify identity and required endpoint capabilities using its selected authentication method. API Keys do not require an additional password or `ai` owner role; owner permissions, tenant binding, and endpoint rules still apply. Keep secrets in secure environment variables or process memory and never silently switch credentials after failure.

Use the in-memory API Key or AI JWT for App Env, Plugin Export, and `/admin-roles` operations. The verified AI session may list, create, edit, and delete custom role definitions. `/admin-users` remains admin-only, so do not assign roles to users or otherwise modify accounts unless the user explicitly authorizes a separate admin workflow.

## Manage custom roles

For public registration, plugin user-maintenance forms with custom profile fields,
or optional super-granted tenant account management, use
[`manage-plugin-users`](../manage-plugin-users/SKILL.md). A custom role definition
does not itself grant account management. Only super may configure delegation;
AI role maintenance must not write grants. Grants are deployment-local and are
not transferred with role definitions in Plugin Export/Import.

Role definitions are plugin resources; user assignments are environment-specific and are not exported.

Run the endpoints below with the verified API Key or AI JWT. Keep role-definition maintenance separate from user-role assignment, which still requires `admin` through `/admin-users`.

```http
GET    /admin-roles
POST   /admin-roles
PATCH  /admin-roles/{role_name}
DELETE /admin-roles/{role_name}
```

Create example:

```json
{
  "name": "customer-feedback-support",
  "label": "Customer Feedback Support",
  "description": "May triage customer feedback.",
  "plugin": "customer-feedback"
}
```

Rules:

- Normalize the name to lowercase; start with a letter; use only letters, numbers, underscore, or hyphen; maximum 64 characters.
- Apply `plugin` only to custom roles. Never tag `admin`, `ai`, `user`, or another system role.
- Do not assign the role to users unless the user explicitly requests account changes; assignments are not transferred with the plugin.
- Do not delete a role still assigned to users.
- Read back the role and verify `system: false` and the exact plugin identity.

## Manage App Env

App Env stores encrypted values under a unique `app + name` pair and allows plugin metadata:

```http
GET    /app-env
POST   /app-env
PATCH  /app-env/{id}
DELETE /app-env/{id}
```

Non-secret setting example:

```json
{
  "app": "lafenice",
  "name": "customer_feedback.summary_window_days",
  "value": "30",
  "plugin": "customer-feedback",
  "description": "Summary lookback window."
}
```

Rules:

- Treat every `value` as secret material even when it is a feature flag. List/get responses contain decrypted values; never print or persist them during inventory.
- Do not read a value merely to prove the record exists. Request/filter metadata narrowly and redact output.
- Keep environment-specific credentials out of plugin source, scheduler payloads, and example archives.
- Prefer stable namespaced keys. Preserve the existing `app` unless the user explicitly changes it.
- Read by `app + name`, then update by immutable document `id` when possible.
- Add the same stable `plugin` value used by the rest of the package.

When exporting, use `value_mode: "redacted"` by default. Redacted App Env rows are intentionally skipped on import and must be configured on the target. Use `plain` only with explicit authorization and only for values confirmed safe and portable.

## Verify and hand off

1. Read back custom roles without changing user assignments.
2. Confirm App Env identity and metadata without exposing its value.
3. Confirm Plugin Export candidates list the expected role names and App Env ids under the plugin.
4. Report target-environment setup requirements for redacted values.
