# Plugin package contract

## Export request

```json
{
  "plugin": {
    "name": "customer-feedback",
    "version": "1.2.0",
    "source_plugin": "customer-feedback"
  },
  "include": {
    "collections": {"enabled": true, "keys": ["customer_feedback"]},
    "code": {"enabled": true, "module_keys": ["customer_feedback_api"]},
    "menu": {"enabled": true, "node_keys": ["customerFeedbackCategory", "customerFeedback"]},
    "roles": {"enabled": true, "names": ["customer-feedback-support"]},
    "language_pack": {"enabled": true, "keys": ["collection.customer_feedback"]},
    "schedulers": {"enabled": true, "ids": []},
    "app_env": {"enabled": true, "ids": [], "value_mode": "redacted"}
  }
}
```

Candidate endpoint:

```http
GET /plugin-export/candidates?section=code&plugin=customer-feedback
```

The `plugin.name` is package identity only. It does not automatically filter candidates. `source_plugin` is used only when a section omits explicit keys/ids. Prefer explicit selection. For menu export, include the owned category key and each owned leaf route key explicitly, and compare the preview count with the flattened selected subtree rather than assuming the parent implies its children.

## Archive layout

```text
manifest.json
payload/collections.json
payload/code_modules.json
payload/code_versions.json
payload/menu_routes.json
payload/roles.json
payload/language_pack.json
payload/schedulers.json
payload/app_env.json
payload/gateway_routes.json
code/{module_key}/latest.py
code/{module_key}/latest.html
README.md
checksums.json
```

`manifest.schema_version` is currently `1`. `checksums.json` maps each included file path except itself to the SHA-256 of its UTF-8 bytes.

## Export boundary

Included:

- Collection metadata, not business rows.
- Latest code source snapshots and module metadata.
- Selected menu subtree, custom roles, Language Pack rows, scheduler definitions, and App Env metadata.
- Gateway methods whose `plugin` matches `source_plugin` or whose handler points to a selected generated module.

Excluded:

- Business records, users and assignments, uploaded file bytes, scheduler run history, execution logs, and runtime locks/state.
- Product-managed skills and tools, despite their optional plugin metadata.

This skill defaults to an explicit `value_mode: "redacted"`. Current Core exports each entry's `export_default` (or an empty string if unset) for `export_default` and legacy `plain` requests; neither exports live values. Redacted requests omit values. On current Core, redacted metadata can create empty destination settings and preserves existing running values even with overwrite. An `export_default` payload initializes new entries with its default; overwrite updates the default while preserving an existing running value. Older deployments may skip redacted entries or handle legacy plain payloads differently; inspect the response and verify required destination settings before declaring readiness.

Export preview/download accept `source_url_mode` (`prefix` or `root`) and `encrypted` (default `false`). The backend supplies the source project root. New manifests include `source_environment: {"version": 1, "project_root": "...", "url_mode": "prefix"}`. Use the verified frontend URL mode, which may differ from the backend default.

Encrypted downloads use `.lfxplugin`; standard downloads use `.tar.gz` (imports also accept `.tgz`). Preserve the response filename and bytes. Both import endpoints detect encryption by bytes and need no password or encryption form field. They decrypt and validate the same archive contract. Responses include `encrypted`. The bundled archive inspector only supports standard gzip tar archives; encrypted packages require authorized server preview validation, not renaming or local extraction with that helper.

## Warning semantics

Preview warnings do not technically block download, but the workflow must block on any unexplained warning. Resolve or explicitly accept warnings for:

- A selected collection referencing unselected API/page modules.
- A selected collection referencing unselected Language Pack keys.
- An HTML module lacking a selected menu route.
- A selected code module lacking a latest saved version.

An exact warning set may be accepted as a deployed-version false positive only when all of the following evidence is true:

1. Preview counts match the explicit collection/code/menu/role/language/scheduler/App Env selections.
2. The selected menu keys include the plugin category and every owned leaf; the menu count matches the expected flattened nodes.
3. Every HTML module has a saved latest version, its `gateway.menu_key` exactly matches the intended leaf key, and the corresponding HTML Gateway method is materialized.
4. The final Access Control tree contains the intended category/routes without plugin-owned duplicates, and every UI route opens successfully in the exact deployed App Shell.
5. The warning text and affected module set are recorded verbatim enough to compare without exposing source/secrets, together with the acceptance reason, in the requirements document.

For example, some deployed previews may still emit `HTML code module ... has no selected menu route` after explicit category/leaf selection and exact `gateway.menu_key` binding. Treat this as acceptable only if the evidence above passes for every named module. A different module, count mismatch, missing route, missing version, or any new warning remains blocking. The local archive inspector may reproduce the accepted manifest warnings; compare sets and report them rather than editing the archive to hide them.

## Import behavior

- Existing resources are skipped by default.
- `overwrite=true` updates conflicts.
- Intended behavior is to activate imported code versions through Code Registry, materializing Python/HTML handlers.
- Gateway routes merge into active config and publish a reload event.
- Menu routes merge into the configurable Access Control tree.
- System roles are skipped; custom roles are recreated.
- Schedulers receive fresh owner, next-run, lock, and run-state fields.
- App Env handling follows the export boundary above; verify required running values separately.

### Import request contract

All paths below are relative to the verified target API base (typically `https://host/<project_root>/api`). Use the target's authorized credentials. Preview is read-only; apply writes. Both endpoints take `multipart/form-data`; let the HTTP client generate its boundary.

| Form field | Preview | Apply |
| --- | --- | --- |
| `file` | Original package bytes | Same package bytes |
| `overwrite` | Explicit `false` by default; `true` for authorized overwrite/sync | Same value as preview |
| `route_mode` | `merge` by default; `sync` only for authorized complete route synchronization | Same value |
| `source_project_root` | Required for archives lacking `manifest.source_environment`; use the verified original root | Same value if supplied |
| `source_url_mode` | Legacy source page mode: `prefix` (default) or `root` | Same value |
| `target_url_mode` | Verified destination frontend page mode: `prefix` or `root`; omission uses backend `URL_MODE`, default `prefix` | Same value |
| `environment_token` | Not needed | Required: exact string from this target preview's `environment.token` |
| `preview_token` | Not needed | For sync: exact string from `route_sync.token`; separate from the environment token |

The target root comes from the backend's `PROJECT_ROOT`, not a client override. New archives declare their source; conflicting source overrides are rejected. Do not infer a legacy root or URL mode from the package name. Read deployment configuration or obtain the missing environment facts.

Example merge exchange (illustrative values, not executable authorization):

```text
POST {target_api_base}/plugin-export/import/preview
multipart fields:
  file: <original package bytes>
  overwrite: false
  route_mode: merge
  target_url_mode: prefix
```

Relevant response fields (other preview fields omitted):

```json
{
  "environment": {
    "source": {"version": 1, "project_root": "source", "url_mode": "prefix"},
    "target": {"version": 1, "project_root": "destination", "url_mode": "prefix"},
    "legacy": false,
    "changes": [],
    "warnings": [],
    "blockers": [],
    "token": "<opaque string returned by target>"
  }
}
```

After reviewing the actual mapping, conflicts and warnings, and confirming no blockers, retain the preview response in memory and build the apply form:

```text
POST {target_api_base}/plugin-export/import/apply
multipart fields:
  file: <same original package bytes>
  overwrite: false
  route_mode: merge
  target_url_mode: prefix
  environment_token: <exact preview.environment.token value>
```

Copy the returned token verbatim; the angle-bracket text is a placeholder, never a value to send. Do not generate a token, send `true`, or substitute the plugin name. For a legacy archive, add the verified `source_project_root` and `source_url_mode` to both forms.

For sync, export a complete snapshot using `route_snapshot: true` and `plugin.name = plugin.source_plugin`. Preview with `route_mode=sync` and `overwrite=true`, review `route_sync.changes` including deletions, and require both blocker lists to be empty. Apply the same settings with **both** `environment_token=preview.environment.token` and `preview_token=preview.route_sync.token`. Merge does not remove absent routes; sync can. Old/partial archives cannot synchronize.

The environment token binds the archive, source/target environments, mapping policy, overwrite flag and route mode. Any change requires re-preview; sync also detects changes to the stored route/module snapshot. Missing/stale tokens produce HTTP 409 before import writes, with messages such as `Environment mapping was not previewed or changed. Preview again.` or `Route snapshot changed or was not previewed. Preview again.` Re-preview on the same target and review the new plan before retrying within the authorized scope. If this repeats, preserve the non-sensitive error and diagnose the changing settings/state rather than looping. Missing fields in a successful preview are a deployed-version compatibility issue, not permission to guess token formats or bypass checks.

Mapping is conservative: recognized local HTML URLs, menu/collection routes, and source-root App Env scopes can be mapped. Gateway endpoints/module names remain stable. Arbitrary Python/JavaScript/CSS, dynamic URLs and App Env values are not rewritten. Inspect unresolved-reference warnings; merge may result in a partial import, while sync blocks unresolved references. A preview token does not prove custom code is portable.

For synchronous apply, inspect `applied`, `summary`, `warnings`, and `installation.status`; `partial` or `failed` is not success. If opting into background apply with `job_id`, HTTP 202 only acknowledges acceptance: poll `/plugin-export/import/jobs/{job_id}` with the same user/tenant to terminal status. After a timeout or uncertain write outcome, inspect job/installation state before another apply; do not blindly replay a possibly partial import.

Maintainer source of truth: `LaFeniceBackend/docs/plugin_import.md`, `LaFeniceBackend/docs/plugin_export.md`, and `LaFeniceBackend/services/plugin_export.py`. This bundled contract supplies the fields needed by deployed-only users; backend source access is not required.

### Deployed-version compatibility caveat

Some deployed versions may create Code Registry module metadata without restoring executable/page source and report `Code module '<key>' has no version payload.` Treat this as an observable API compatibility problem; do not require backend source or container access to diagnose it.

Always verify every module's latest version after import. On an affected target, either:

1. Stop, record the target URL/API version and non-sensitive warning in the requirements document, and ask the user to upgrade or repair the deployment before re-preview/re-apply; or
2. If the user already authorized the code import and the target role: `ai` JWT is available, read the untouched `payload/code_versions.json` from the original archive and save each entry through `POST /_code/modules/{module_key}/versions`, then verify the published routes.

Never hand-edit the archive or silently report a partial code import as complete.

Do not rely on preview alone to detect every history dependency. When history generation is enabled, explicitly include and verify `api`, `page`, `history_api`, and `history_page` modules and endpoints.

Preview endpoints do not write:

```http
POST /plugin-export/preview
POST /plugin-export/import/preview
```

Apply/download endpoints:

```http
POST /plugin-export/download
POST /plugin-export/import/apply
```

## Native Core SEO v1

SEO belongs to Core. See [the deployed contract](../../configure-public-pages-seo/references/public-pages-contract.md). Probe capabilities before use; fixed complete Registry HTML is supported, dynamic JS/iframe rendering is not yet supported. Site SEO settings/publication records are not part of the current Plugin archive; do not invent an SEO archive section or copy source version IDs between deployments. No lfx_seo installation is required.
