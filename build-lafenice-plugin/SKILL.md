---
name: build-lafenice-plugin
description: Build, upload, test, and export a LaFenice product plugin against a deployed production system when no backend or frontend source repository is available. Use when Codex must turn requirements into one API-managed plugin containing MDC collections, generated CRUD/history code, custom Code Registry Python or HTML, Gateway routes, menu entries, roles, Language Pack entries, schedulers, or App Env settings. Requires the deployed project URL and an authorized API Key or role-ai account/password, and must deliver an untouched plugin export archive plus a requirements document.
---

# Build a Production LaFenice Plugin

**禁止自動更新。** LaFenice 平台與官方 Skills 各自需要使用者在本次任務明確指定操作及對象。未獲授權不得主動查新、下載、安裝或升級；查詢不含下載，下載不含安裝。依[更新授權規則](../manage-lafenice-skill-extensions/references/update-policy.md)判斷。

Follow the [native extension workflow](../manage-lafenice-skill-extensions/SKILL.md)
for `build-lafenice-plugin` using built-in file access only. Reuse the outer scope
and perform [review](../manage-lafenice-skill-extensions/references/review.md) once at completion.
Never request software installation for Skills. Script examples are optional maintainer
references. Preserve authorization and validation requirements. If a specialized action
cannot be safely verified with existing capabilities, report only that gap.

涉及文字檔案、shell 管線或 API 寫入時，先讀[UTF-8 文字契約](../get-plugin-edit-access/references/utf8-text-contract.md)；寫入後讀回比對原文，不能只以 HTTP 成功判定中文完整。

For authorized remote mutations, use [development activity tracking](../get-plugin-edit-access/references/change-activities.md)
to group this build's API changes into one task. Reuse an existing task for the same
owner, environment and active tenant; close it with the actual validation outcome.

## Keep existing project specifications current

When the authorized environment has a project in the knowledge center, use
[manage-project-knowledge](../manage-project-knowledge/SKILL.md) to read the relevant
effective requirements, data lifecycles and role boundaries before changes. Update
affected specifications and work handoffs afterward. Data lifecycles describe Plugin
business data states and transitions; development progress belongs in handoff documents.
If the API is unavailable, preserve established document locations and report that
synchronization was unavailable. Do not create a project merely to run this skill.

## Use the production-only operating model

Assume the agent has only this skill bundle, the user's requirements, network access to the deployed system, and optional browser control. Do not require or inspect application source code, a Git repository, Docker image contents, container volumes, source maps, build artifacts, database access, or deployment configuration.

Treat the API contracts and examples bundled with these skills as the development specification. Perform every inventory, create, edit, Generate Code, test, and export operation through the deployed LaFenice APIs. If the deployed API rejects a documented endpoint or response shape, stop that operation, record the compatibility mismatch in the requirements document, and do not guess an undocumented storage or filesystem workaround.

## Enforce the connection gate

Before remote work, use `get-plugin-edit-access` with the exact environment URL and either an authorized API Key or the existing role: `ai` account/password login. Verify identity and required endpoint capabilities using its selected authentication method. API Keys do not require an additional password or `ai` owner role; owner permissions, tenant binding, and endpoint rules still apply. Keep secrets in secure environment variables or process memory and never silently switch credentials after failure.

For transfers, verify each environment separately and keep credentials separate. Browser acceptance uses an authorized interactive login; an API Key is not a browser session. `/admin-users` remains a separately authorized administrator workflow.

## Load the bundled contract and templates

- Read [references/plugin-contract.md](references/plugin-contract.md) before planning or changing remote resources. It is the source-independent production contract.
- Read [references/examples.md](references/examples.md) when translating requirements or choosing MDC versus custom code.
- If any custom Python module is required, read [../develop-plugin-code/references/python-runtime-contract.md](../develop-plugin-code/references/python-runtime-contract.md) completely before designing imports, MongoDB access, or integrations.
- Copy [assets/plugin-requirements-template.md](assets/plugin-requirements-template.md) for the required requirements deliverable.
- Use `transfer-lafenice-plugin` to preview, download, and inspect the final archive.
- Load only the specialist skills needed by the requirement.

## Produce exactly two primary deliverables

Create a versioned output directory and return both files:

```text
<plugin>-<version>/
  <plugin>-<version>.tar.gz
  <plugin>-<version>-requirements.md
```

The archive must be the unchanged response from `/plugin-export/download`, not a reconstructed directory or hand-authored tarball. The requirements document must describe the requested and actually deployed plugin, resource identities, permissions, acceptance criteria, verification evidence, export selection/counts/warnings, archive SHA-256, assumptions, and unresolved items. Never include credentials, tokens, secret App Env values, or sensitive business records.

## Build workflow

1. Authenticate to the deployed project and record only the confirmed deployment URL, API base, API version, and verified `ai` capability.
2. Copy the requirements template. Establish the stable plugin name, semantic version, purpose, actors/roles, functional requirements, data model, pages, APIs, localization, schedules, settings, exclusions, and acceptance tests. Assign requirement ids such as `REQ-001` and test ids such as `TEST-001`.
3. Inventory only the named plugin and directly referenced resources through APIs. Read current versions before replacement updates; do not inventory containers, source code, unrelated plugins, users, or business data.
4. Classify each requirement:
   - Use `manage-metadata-driven-collection` plus Generate Code for conventional CRUD, history, validation, reference, file-id, and master-detail behavior.
   - Use `develop-plugin-code` for calculations, integrations, workflows, or UX not expressible by metadata.
   - Use `configure-language-settings`, `configure-website-entry`, `manage-plugin-schedulers`, and `manage-plugin-settings` for supporting resources.
5. Apply one stable `plugin` value to every owned collection, module, Gateway method, menu node, role, Language Pack row, scheduler, and App Env record. Use namespaced collision-resistant identities.
6. Build the conventional baseline first: save collection metadata, invoke Generate Code once for the selected data-management/history groups, and read back generated modules, endpoints, menu entries, and language rows. Treat this as the baseline boundary; later Generate Code can replace custom latest versions.
7. Add advanced behavior as companion Code Registry modules or, only when required, complete new versions of generated modules. For Python, use only the bundled baseline packages and preferred platform helpers, honor the deployed version's `validation.blocked_imports`, and record runtime dependencies in the requirements document. Read the latest remote version before editing, use unique wrapper markers/symbols when extending a handler, test Python versions, and verify materialized Gateway routes. Never install packages or edit generated deployment files directly. If metadata must be regenerated after this step, preserve and reapply every custom diff before continuing.
8. Publish and bind all HTML Code Registry versions before the final Access Control write. Then re-read the latest menu, reconcile each `gateway.menu_key` with the intended leaf key, remove only plugin-owned automatic duplicates under `codePages`, and preserve unrelated/protected nodes.
9. Read back every write and exercise success, validation, authentication, authorization, conflict behavior, and each actual routed endpoint. Do not treat a successful write, Code Registry `validation.ok`, or version-test result as sufficient verification. Clean up temporary business test records when safe and record any intentionally retained fixtures.
10. If the plugin has a UI, perform browser acceptance testing against the exact user-provided project URL. Sign in explicitly, verify the origin before entering credentials, open the plugin from the App Shell menu, and test runtime auth, primary flows, master-detail scoped/direct behavior, locale/Language Pack, theme, error states, and responsive usability. Never read browser storage for tokens. If a requirement needs a non-AI role, request an authorized test account instead of assigning users through `/admin-users`; if unavailable, mark that role test unverified rather than simulating it with the AI JWT.
11. Query export candidates, explicitly select all owned identities, including the menu category and each leaf route, and preview. Resolve every unexpected warning. Accept an exact known warning set only after `transfer-lafenice-plugin` evidence checks pass and the reason is recorded; then download the archive and inspect its schema, checksums, counts, code versions, Gateway routes, and warning set without modifying it.
12. Finalize the requirements document with a requirement-to-resource-to-test traceability table, actual test results, browser evidence summary, role-account limitations, test-data cleanup, export counts/accepted warnings, archive filename and SHA-256, and any accepted limitations.

## Definition of done

For requirements involving API registration, custom user profile maintenance UI,
or optional tenant-scoped management by a super-authorized custom App Shell role,
include [`manage-plugin-users`](../manage-plugin-users/SKILL.md) in the workflow.
Do not assume a role named `tenant_admin` exists or is built in. Provisioning
grants/accounts requires the corresponding authorized runtime identity, separate
from AI code development. Document destination-local grant setup in delivery;
Plugin Export/Import does not transfer these security grants.

Report completion only when:

- The deployed plugin inventory satisfies every accepted requirement or the document clearly marks an unresolved blocker.
- Generated and custom modules are versioned, routed, and tested through production APIs.
- Backend authorization is verified; UI hiding alone is never treated as security.
- Role-matrix claims are backed by actual authorized accounts; unavailable non-AI roles are clearly marked unverified.
- Every UI route is tested in the deployed App Shell when browser control is available. If browser control is unavailable, mark UI acceptance as unverified and do not claim full UI completion.
- Export preview counts match the explicit selection and no warning is unexplained.
- The downloaded archive passes local schema/checksum inspection and contains the expected latest code versions.
- Both primary deliverables exist, are version-matched, contain no secrets, and are returned to the user.

Do not return loose Python/HTML files as the plugin deliverable. They are drafts uploaded into Code Registry; the authoritative plugin deliverable is the production export archive.

## Core 原生 SEO

SEO 由 Core 提供，不依賴 lfx_seo 或 Cloudflare Worker。涉及公開頁面 SEO 時，使用 [configure-public-pages-seo](../configure-public-pages-seo/SKILL.md) 先探測部署能力，再綁定既有內容、檢查、發布與匿名驗證正式網址。第一版 registry-html-v1 只接受固定完整 HTML，不會自動渲染動態 iframe／JS builder；不可把 metadata 設定成功寫成正文可索引或 Google 已收錄。Core 站台設定與發布記錄不在第一版 Plugin archive，搬站後重新綁定與驗證。完整包或分離部署均須確認前端接入與根 robots／Sitemap；不要修改 generated 或新增 SEO Plugin 來替代缺少的 Core 能力。
