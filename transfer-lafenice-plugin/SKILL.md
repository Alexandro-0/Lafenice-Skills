---
name: transfer-lafenice-plugin
description: Preview, export, inspect, import, and verify LaFenice product plugin tar.gz packages against deployed production systems with no source-code access. Use when Codex must move plugin-tagged collections, Code Registry modules, menu routes, custom roles, Language Pack entries, schedulers, App Env settings, and Gateway routes between LaFenice environments, resolve package warnings or conflicts, inspect a plugin archive, or record the final archive in a requirements document. Requires each exact project URL and separately authorized API Key or role-ai account/password credentials before remote transfer work begins.
---

# Transfer a LaFenice Plugin

**禁止自動更新。** LaFenice 平台與官方 Skills 各自需要使用者在本次任務明確指定操作及對象。未獲授權不得主動查新、下載、安裝或升級；查詢不含下載，下載不含安裝。依[更新授權規則](../manage-lafenice-skill-extensions/references/update-policy.md)判斷。

Follow the [native extension workflow](../manage-lafenice-skill-extensions/SKILL.md)
for `transfer-lafenice-plugin` using built-in file access only. Reuse the outer scope
and perform [review](../manage-lafenice-skill-extensions/references/review.md) once at completion.
Never request software installation for Skills. Script examples are optional maintainer
references. Preserve authorization and validation requirements. If a specialized action
cannot be safely verified with existing capabilities, report only that gap.

Keep the personal LaFenice Skills workspace outside all Plugin archives. Never
copy, rebind or delete local skills when exporting, importing or removing a
Plugin. For a separate user request to share skills, follow the
[local package workflow](../manage-lafenice-skill-extensions/references/native.md).

涉及文字檔案、shell 管線或 API 寫入時，先讀[UTF-8 文字契約](../get-plugin-edit-access/references/utf8-text-contract.md)；寫入後讀回比對原文，不能只以 HTTP 成功判定中文完整。

For a whole-system snapshot (Core source, all Registry modules, Plugins, and system settings without application data), use [transfer-lafenice-system](../transfer-lafenice-system/SKILL.md). System snapshots have a separate route and API; do not pass them to Plugin preview/apply or this skill's archive inspector. System restore requires a fresh environment, through the isolated web-import API when supported/configured or the offline Core CLI.

## Enforce the connection gate

Before remote work, use `get-plugin-edit-access` with the exact environment URL and either an authorized API Key or the existing role: `ai` account/password login. Verify identity and required endpoint capabilities using its selected authentication method. API Keys do not require an additional password or `ai` owner role; owner permissions, tenant binding, and endpoint rules still apply. Keep secrets in secure environment variables or process memory and never silently switch credentials after failure.

For transfers, verify each environment separately and keep credentials separate. Browser acceptance uses an authorized interactive login; an API Key is not a browser session. `/admin-users` remains a separately authorized administrator workflow.

## Read the package contract

Read [references/package-contract.md](references/package-contract.md) before creating or applying an archive, especially its self-contained import request contract and examples. Use built-in safe archive inspection and SHA-256 capabilities following the contract of `scripts/inspect_plugin_archive.py` for standard `.tar.gz` / `.tgz` archives without extracting them. If unavailable, stop before import and report the missing verification. Read the JSON `sha256` (compressed archive bytes), `counts`, `manifest_counts` and `warnings`. Exit 0 means inspection ran. Missing or partial checksums leave integrity unverified. Review count discrepancies and incomplete coverage before proceeding, even on exit 0. A digest mismatch fails inspection. Compare the archive hash with a trusted source when available.

This helper does not decrypt `.lfxplugin`; use the authorized target's read-only import preview to validate encrypted packages and report that local payload inspection was not performed.

## Export workflow

1. Confirm `plugin.name`, semantic/version string, and `source_plugin` identity.
2. Query candidates separately for `collections`, `code`, `menu`, `roles`, `language_pack`, `schedulers`, and `app_env`.
3. Select explicit keys/ids. Do not assume the package name filters candidates. For menu export, explicitly select the plugin category and every owned leaf route key, then compare preview menu count with the expected flattened node count; selecting only the parent is not sufficient evidence.
4. Default this workflow to App Env `value_mode: "redacted"` unless distributing configured export defaults is authorized. Use `value_mode: "export_default"` for those defaults; current Core never exports live values, even with legacy `plain`. See the contract for destination value preservation and older-version differences.
5. Call `/plugin-export/preview`. Compare counts with the selection and classify every dependency warning. Any unexpected warning blocks download. An exact, understood warning set may be explicitly accepted only after the evidence checks in the package contract pass and the acceptance reason is recorded in the requirements document; preview warnings are not automatically harmless or automatically fatal.
6. Call `/plugin-export/download` only after preview is acceptable and save the response bytes unchanged using its download filename (`.tar.gz`, or `.lfxplugin` when `encrypted: true` was requested). Send the verified source page `source_url_mode` consistently during export preview/download.
7. Inspect the downloaded archive, verify schema/checksums, compute SHA-256, and report the archive filename, hash, counts, and both accepted/unexpected warnings without exposing code or secrets unnecessarily. The inspection result must match the accepted preview warning set; any new warning reopens the review. When called from `build-lafenice-plugin`, write these facts into the version-matched requirements document.

## Import workflow

1. Inspect the local standard archive before upload; for encrypted packages use the preview validation described above. Preserve the original bytes.
2. Choose `route_mode=merge` and `overwrite=false` by default. Existing explicit authorization to overwrite remains valid; otherwise obtain it before `overwrite=true`. Sync additionally removes absent owned routes and requires authorized synchronization scope and a complete route-snapshot archive.
3. Call the exact target's `/plugin-export/import/preview` with multipart `file`, `overwrite`, `route_mode`, and verified `target_url_mode`. Legacy archives also need verified `source_project_root` and `source_url_mode`. See the contract for all fields; do not guess environment settings.
4. Review `environment.source`, `environment.target`, changes, unresolved references, conflicts, warnings, and blockers. Apply requires no environment blockers and the returned `environment.token`. Sync also requires no `route_sync.blockers` and `route_sync.token`.
5. Call `/plugin-export/import/apply` with the same file and settings, plus `environment_token=preview.environment.token`; sync also sends `preview_token=preview.route_sync.token`. These are opaque server-returned strings, not booleans, plugin names, credentials, or values to invent. Any file/settings change requires a new preview. For a stale-token 409, re-preview and review changes before retrying within existing authorization; do not bypass validation. If the target lacks the documented response, report the observed compatibility issue. Record created/updated/skipped counts and installation status; partial or failed is not completion.
6. Read back every imported Code Registry module and latest version. Some deployed versions may create module metadata but return `Code module '<key>' has no version payload.` If detected, do not claim success. With the user's existing import authorization and target API Key or AI JWT, restore each original version from the untouched archive's `payload/code_versions.json` through Code Registry, or stop and report a deployment compatibility issue.
7. Smoke-test protected runtime Gateway endpoints using the target AI access token.
8. If the plugin has UI, sign in explicitly through a browser at the exact target URL and verify its App Shell menu, page, locale/theme behavior, and primary flow. Never reuse an old signed-in tab as transfer authorization or extract tokens from browser storage.
9. Report environment-specific follow-up work, especially redacted App Env values, user-role assignments, uploaded files, and business data that are intentionally absent.

## Safety rules

- Never hand-edit an archive intended for import unless the user explicitly asks for archive repair and accepts that it is no longer an authentic export.
- Reject unsafe paths, unsupported schema versions, invalid JSON, and checksum mismatches.
- Preserve the original archive when repairing or comparing.
- Do not claim a transfer is complete when conflicts were skipped or required App Env values remain redacted.
- Do not treat a successful import summary as proof that code source was restored; verify `latest_version_id` and retrieve the latest version for each module.
- Do not edit archive metadata to suppress a preview or inspection warning. Preserve and explain a verified false positive instead.

## Core 原生 SEO

SEO 由 Core 提供，不依賴 lfx_seo 或 Cloudflare Worker。涉及公開頁面 SEO 時，使用 [configure-public-pages-seo](../configure-public-pages-seo/SKILL.md) 先探測部署能力，再綁定既有內容、檢查、發布與匿名驗證正式網址。第一版 registry-html-v1 只接受固定完整 HTML，不會自動渲染動態 iframe／JS builder；不可把 metadata 設定成功寫成正文可索引或 Google 已收錄。Core 站台設定與發布記錄不在第一版 Plugin archive，搬站後重新綁定與驗證。完整包或分離部署均須確認前端接入與根 robots／Sitemap；不要修改 generated 或新增 SEO Plugin 來替代缺少的 Core 能力。
