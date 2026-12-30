# Local panel development

1. Resolve the active Host project, actual panel directory and revision. Preserve existing sources, app identity and device integration. Consult [architecture](references/architecture.md) or [conventions](references/conventions.md) only for the relevant change.
2. For a new panel, select an available template with `miniapp.template.list` and create it via `miniapp.template.create` after confirming the target. Skip scaffolding for an existing app.
3. For a requested schema refresh, confirm the product and synchronize with `cloud.dp.sync` before `miniapp.schema.generate`. Local UI changes do not require creating a cloud product.
4. Inspect the installed dependency versions and implement the change. For specific questions consult [Kit](references/kit-acquisition.md) or [theme](references/theme-design.md).
5. Use `miniapp.build` and, when requested, `miniapp.preview.start` and `miniapp.preview.status.get`. Clean up only sessions owned by this operation with `miniapp.preview.stop`. Workspace changes invalidate handles.
6. Report build and preview evidence separately. A successful build alone does not verify the UI. Stop here without uploading or publishing.

Use capability.describe for current inputs and respect Broker confirmations and revision conflicts. For local diagnostics consult the help of `scripts/validate.mjs`, `scripts/fetch_doc.py` or `scripts/search_help.py` as needed. Local thresholds are not platform approval.
