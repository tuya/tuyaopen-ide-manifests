# Standalone TuyaOpen development

Use this route in a standalone TuyaOpen project. In an IDE session keep using
the available Broker tools and its account. Do not route TuyaOS through this CLI.
Run commands from the project root. Inspect the installed command schema before
using a flag. A dry run reports a plan, never proof of a completed operation.

## Third-party libraries

Use the owner, name, version and tarball URL from the same
`tuyaopen-cli dependency search` result. Confirm the destination before
`tuyaopen-cli dependency install`. A registry HTTP 403 can mean that the
download requires PlatformIO Core. Install Core in its default penv or
activate the Python virtual environment with Core, then restart the CLI.
Keep the registry checksum check enabled. If it fails, refresh search
results and check the exact package version. Verify the installed files
and `tuyaopen-cli dependency list` before changing build settings.

## Product and data points

1. Run `tuyaopen-cli credential status` and `tuyaopen-cli project info --json`.
   Local credential status cannot guarantee live access. On an expired session
   or a rejected API key, ask the user to complete `tuyaopen-cli credential login --emit-url`
   in a browser. Keep secrets out of prompts, arguments and logs.
2. Check the intended account, region and product. For an unbound project ask
   for the intended PID, then inspect `tuyaopen-cli project bind-product --help`.
   Bind only with explicit approval. Do not invent a PID.
   If the user needs a **new** test product, confirm the category. For an AI
   hardware product, preview the operation with
   `tuyaopen-cli devplat exec --yes -- product create-custom --name <name> --tuyaopen-ai-hardware --dry-run --format json`.
   Remove the inner `--dry-run` only for an authorized creation. Read back
   the new product before binding it locally. A local binding does not
   associate a published panel with a product in the cloud.
3. Compare `tuyaopen-cli product info` and `tuyaopen-cli dp list` with the intended
   device. A local snapshot can be stale. Preview `tuyaopen-cli product sync --dry-run`
   before refreshing it. After a cloud DP change run
   `tuyaopen-cli product sync --force --yes` then `tuyaopen-cli dp list`.
   If the readback fails, retry the read before considering another write.
   With both source trees ready use `tuyaopen-cli dp generate --target embedded,miniapp --yes`
   for local generation. Verify the selected DP IDs, types and ranges
   against the generated header and the panel schema. Treat cloud writes and
   removals as separate operations requiring approval and readback.

## MiniApp

Check `node --version` (22+) and `npm --version`. The CLI launcher alone does
not supply npm. Inspect the existing `source/miniapp/project.tuya.json`
fields `appid` and `projectId` and the local product binding first.
For a new panel inspect the template and its destination.

```sh
tuyaopen-cli miniapp template list
tuyaopen-cli miniapp template create --id PanelCommon --dry-run
```

`PanelCommon` demonstrates page navigation. For a device panel prefer a template
with `devicePanel: true`. Generating a DP schema alone does not wire up DeviceKit.
If adapting the demo, add the panel SDK, initialize the device model, mount
its provider and verify that a page consumes the generated DP properties.

After confirming the destination is safe and dependencies are trusted, create
the panel once. Skip creation for an existing panel.

```sh
tuyaopen-cli miniapp template create --id PanelCommon --yes
tuyaopen-cli miniapp install --yes
tuyaopen-cli miniapp build --yes
tuyaopen-cli miniapp preview --yes --emit-url
```

Open the emitted local URL. Check actual content and navigation, including the
return path. Check the page-config and service requests if only a title renders.
A PNG file alone does not verify content. Simulated DP activity cannot establish
physical device behavior.

If no container exists, confirm the target PID and get approval before
`tuyaopen-cli devplat exec --yes -- panel create-miniapp --product-id <pid> --format json`.
Use the returned miniProgramId with
`tuyaopen-cli miniapp meta set-appid <appid> --yes` on the intended local panel.
Check both fields in `project.tuya.json` again. Never print signing keys.

Before upload verify appid, product, version, login and a user-provided release
description. Inspect `tuyaopen-cli miniapp upload --help`. Obtain separate
approval for cloud mutations. Upload preflight does not run the signer.
If signing or upload fails, read back the exact version before retrying.
On `E_INVALID_KEY` check the installed runtime and report a signing issue.
Never disable signing or export the key as a workaround. Follow the installed upload response's
`webSteps.order` when available. Read back upload, review, publication and
product binding independently. Stop on pending review or missing permission.

### Review and binding checks

Use the following DevPlat commands only within the approved scope via
`tuyaopen-cli devplat exec --yes -- <command> --format json`. A preview of
the outer wrapper does not contact the platform. Place the inner `--dry-run`
after the separator to run the real submission pre-check.

1. Check the exact version ID with `panel miniapp-version-status`. For a new
   panel upload a reviewed screenshot using
   `agent icon-upload --file <preview.png> --biz PRODUCT_ICON`. Use its relative
   `smart/…` bizUrl for the preview fields. A full CDN URL can get prefixed twice.
   Run `miniapp ui-info-set` once per field and confirm the returned app ID,
   field and value for iotUiName, iotUiEnName, iotUiPreviewPicture and
   iotUiEnPreviewPicture.
2. Preview `miniapp submit-review --miniapp-id <appid> --version-id <id> --dry-run`.
   Submit only once with the approved description. A submitted receipt is
   separate from approval. Wait for reviewStatus 2 on this version before
   `panel miniapp-release`. Verify versionType 3 and the same version ID.
3. In `panel ui-list --product-id <pid> --code PRIVATE` require a unique
   ONLINE match for miniappId and version. Read `product ui-property` first.
   A new binding can replace the current one. Check authorization for the
   exact pair, then preview `panel bind`. A desktop session may have no
   sandbox PROJECT_ID. Never use the PID as that ID or automatically force
   a bind on a failed pre-check. If blocked, use the returned bindProductUrl
   with the same account. Verify isSelected and matching uiId in product
   detail and ui-property before pairing a device.
