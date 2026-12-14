---
name: orchestrate-lafenice-plugin-lifecycle
description: Orchestrate staged LaFenice Plugin product development while keeping PRD, feasibility, design, implementation, tests, packaging, and user documentation aligned. Use when Codex is asked to create a Plugin, produce only one lifecycle deliverable such as a PRD or design, resume a partially completed Plugin at any stage, implement a targeted feature or bug fix in an existing Plugin, or assess whether a requested change requires updates to existing requirements or design documents. Preserve user checkpoints, enter at the current stage instead of restarting from PRD, and load only the relevant specialist plugin skills.
---

# Orchestrate LaFenice Plugin Development

**禁止自動更新。** LaFenice 平台與官方 Skills 各自需要使用者在本次任務明確指定操作及對象。未獲授權不得主動查新、下載、安裝或升級；查詢不含下載，下載不含安裝。依[更新授權規則](../manage-lafenice-skill-extensions/references/update-policy.md)判斷。

Follow the [native extension workflow](../manage-lafenice-skill-extensions/SKILL.md)
for `orchestrate-lafenice-plugin-lifecycle` using built-in file access only. Reuse the outer scope
and perform [review](../manage-lafenice-skill-extensions/references/review.md) once at completion.
Never request software installation for Skills. Script examples are optional maintainer
references. Preserve authorization and validation requirements. If a specialized action
cannot be safely verified with existing capabilities, report only that gap.

涉及文字檔案、shell 管線或 API 寫入時，先讀[UTF-8 文字契約](../get-plugin-edit-access/references/utf8-text-contract.md)；寫入後讀回比對原文，不能只以 HTTP 成功判定中文完整。

## Establish the current truth

Before planning or changing anything:

1. Read repository instructions and inspect the smallest relevant set of existing PRD, feasibility, design, code, tests, package, release-history, and user-guide artifacts.
2. Determine the requested entry point and stopping point. Classify the request as:
   - new end-to-end Plugin;
   - one requested phase or artifact;
   - continuation from an existing phase;
   - targeted feature, behavior change, or bug fix;
   - review or feasibility assessment only.
3. Determine the execution mode:
   - local source repository;
   - deployed, API-managed LaFenice with no source access;
   - documentation-only planning with no implementation environment.
4. Summarize the current state, requested result, affected artifacts, known decisions, and blockers before doing material work. Ask only when an undiscoverable decision would materially change the product or authorize external/destructive action.

Do not restart from PRD merely because PRD is phase 1. Enter at the earliest phase affected by the request. Do not continue beyond the user's requested checkpoint.

## Preserve resumability

When the authorized deployment has a development project in the Core knowledge center,
use [manage-project-knowledge](../manage-project-knowledge/SKILL.md) to read its effective
specifications, relevant data lifecycles and work handoffs before edits, and update affected
documents and work handoffs afterward. A knowledge `lifecycle` document describes Plugin
business data states and transitions, not these development stages. Preserve the outer
Project identity even when it spans multiple Plugins.
If the API is unavailable, keep existing local document conventions; do not invent a remote
project or claim local notes were synchronized.

For an authorized deployed-API implementation, preserve its Change Activity task ID
and follow [development activity tracking](../get-plugin-edit-access/references/change-activities.md).
Reuse the task only for the same owner, environment and active tenant; closed tasks
remain historical. Local repository and documentation-only work does not require a
remote activity session.

Use the repository's existing project tracker or document conventions. If work is intentionally split across sessions and no equivalent tracker exists, copy [assets/plugin-lifecycle-state-template.md](assets/plugin-lifecycle-state-template.md) into the Plugin's documentation area and maintain it as a compact handoff record.

Record:

- Plugin identity and execution mode;
- requested checkpoint;
- phase status as `not-started`, `in-progress`, `ready-for-review`, `accepted`, `blocked`, or `not-applicable`;
- artifact paths and authoritative versions;
- accepted decisions, open questions, blockers, and next permitted action.

Treat `ready-for-review` as a stop when the user wants to confirm the output. Never silently promote it to `accepted`.

## Perform impact analysis before edits

Classify the requested change and update only affected artifacts:

| Change type | PRD | Feasibility | Design | Code and tests | Product docs |
| --- | --- | --- | --- | --- | --- |
| Fix implementation that violates accepted behavior | Usually unchanged | Reopen only if the fix exposes a constraint | Update only if the design is inaccurate | Update | Update only if observed usage changes |
| Intentional product behavior or scope change | Update if present | Re-evaluate affected requirements | Update affected contracts and flows | Update | Update affected guidance/history |
| Internal refactor with unchanged contracts | Unchanged | Unchanged | Update only if architecture/operations change | Update | Usually unchanged |
| New role, data, API, page, schedule, or integration | Update if present | Evaluate the addition | Update all affected sections | Update | Update when user-visible |

When an existing PRD conflicts with an explicitly requested behavior change, update the PRD before or in the same change set as downstream artifacts. When code is merely wrong relative to the PRD, fix the code instead of rewriting the requirement. If no PRD exists during a narrow midstream fix, do not invent a complete retrospective PRD unless the user requests one; capture the changed contract in the nearest existing authoritative artifact.

Preserve stable requirement IDs. Add new IDs rather than renumbering existing ones, and trace changed requirements through design, implementation, and verification.

## Apply lifecycle gates

Read [references/phases-and-gates.md](references/phases-and-gates.md) only for the phase being entered or reviewed.

1. **PRD**: Define data, roles and permissions, administrator maintenance, role-specific workflows, acceptance criteria, and selected optional capabilities. Use [assets/prd-template.md](assets/prd-template.md) when no project template exists.
2. **Feasibility**: Classify every requirement as feasible, conditional, infeasible, or unresolved, with evidence and alternatives. Proceed to design only when every required requirement is feasible or the user explicitly accepts a revised scope. Do not reinterpret silence as approval. Use [assets/feasibility-template.md](assets/feasibility-template.md) when no project template exists.
3. **Design**: Define roles, MDC structures, APIs, non-API backend support, and web behavior including menu/category/route, theme, localization, and page functions. Use [assets/design-template.md](assets/design-template.md) when needed.
4. **Development**: Implement the accepted design. Cover backend permissions, MDC, APIs, other code and schedules; cover frontend menu, HTML/pages, and language packs. Perform proportionate verification even when a formal test report is optional. Use [assets/test-report-template.md](assets/test-report-template.md) when a report is selected.
5. **Integration**: When requested, package the Plugin and test deployment/import without treating a successful package operation as functional proof.
6. **Documentation**: When requested or affected by user-visible behavior, maintain the functional overview, version-fix history, and product usage guide. Use [assets/plugin-documentation-template.md](assets/plugin-documentation-template.md) when needed.

Optional phases and sections remain optional. Mark them `not-applicable` or leave them unstarted with the reason; do not fabricate content.

## Select specialist skills lazily

Do not read every sibling skill. Load only a specialist whose capability is needed in the current phase:

- Use `convert-external-schema-to-mdc` to normalize external schemas during PRD or data design without mutating a deployment.
- Use `manage-metadata-driven-collection` for deployed MDC creation or changes.
- Use `develop-plugin-code` for deployed custom Python/HTML modules and advanced behavior.
- Use `configure-website-entry` for deployed menu, route, and Gateway configuration.
- Use `configure-language-settings` for deployed locale and Language Pack work.
- Use `manage-plugin-schedulers` for deployed schedules.
- Use `manage-plugin-settings` for deployed custom roles and App Env.
- Use `transfer-lafenice-plugin` for export, import, archive inspection, and deployment verification.
- Use `build-lafenice-plugin` only for an authorized end-to-end build against a deployed system with no source repository.
- Use `develop-lafenice-pwa` only when the user explicitly requests PWA behavior.

Invoke `get-plugin-edit-access` only when remote inspection or mutation is now required. Do not require deployment credentials for PRD, feasibility, or design-only work.

For local source work, follow repository instructions and inspect the local contracts. Do not apply production-only API assumptions or request deployed credentials unless remote verification is in scope.

## Maintain change discipline

- Reuse existing document locations, terminology, identifiers, and templates before introducing new ones.
- Keep planning artifacts separate from implementation artifacts; never claim planned resources are deployed.
- Preserve unrelated user changes and avoid broad rewrites for a narrow fix.
- Update upstream and downstream artifacts in one coherent change when authorization covers them.
- If the requested checkpoint ends before an affected downstream artifact, record it as pending rather than silently editing past the checkpoint.
- Treat backend authorization as authoritative; menu visibility alone is not permission enforcement.
- Never place credentials, tokens, secrets, sensitive records, or environment-specific secret values in lifecycle artifacts.

## Finish the requested checkpoint

At the end of each invocation, report:

1. the entry point and checkpoint reached;
2. artifacts created or updated;
3. requirements or decisions changed;
4. verification performed and evidence;
5. unresolved items and the next permitted phase.

Declare the whole Plugin complete only when all accepted required phases and acceptance criteria are satisfied. Otherwise declare only the requested checkpoint complete or ready for review.

When the user asks how to invoke this skill or structure staged work, read [references/prompt-examples.md](references/prompt-examples.md) and adapt the smallest relevant example.

## Core 原生 SEO

SEO 由 Core 提供，不依賴 lfx_seo 或 Cloudflare Worker。涉及公開頁面 SEO 時，使用 [configure-public-pages-seo](../configure-public-pages-seo/SKILL.md) 先探測部署能力，再綁定既有內容、檢查、發布與匿名驗證正式網址。第一版 registry-html-v1 只接受固定完整 HTML，不會自動渲染動態 iframe／JS builder；不可把 metadata 設定成功寫成正文可索引或 Google 已收錄。Core 站台設定與發布記錄不在第一版 Plugin archive，搬站後重新綁定與驗證。完整包或分離部署均須確認前端接入與根 robots／Sitemap；不要修改 generated 或新增 SEO Plugin 來替代缺少的 Core 能力。
