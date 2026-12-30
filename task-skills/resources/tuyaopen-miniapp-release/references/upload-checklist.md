# MiniApp upload checklist

Run these checks through the IDE surfaces and Broker Agent Tools before a P2
upload. The checklist does not authorize a platform write by itself.

## Local checks

- Check the build evidence for the selected archive. Do not start an unrelated build or preview.
- Resolve the actual miniapp.upload input schema. The current provider requires packagePath, biz, sign, random, miniappId, versionCode and lowestJssdk. Use the real local package path and the supported signing flow; a digest alone is insufficient. Do not print signing material or fabricate a signature.
- The MiniApp ID and version are returned by the resolved project/platform
  context or explicitly confirmed by the developer.

## Independent actions

Each row is a separate `capability.invoke` call with the shared envelope:

| Stage | Capability | Completion condition |
|---|---|---|
| Upload | `miniapp.upload` | typed `uploaded` and `versionId` |
| Submit | `miniapp.review.submit` | typed `submitted` and `versionId` |
| Publish | `miniapp.release.publish` | typed `published` and `versionId` |
| Bind | `miniapp.binding.bind` | typed `bound` and `bindingId` |

All four are P2 operations. A confirmation, URL or in-progress state is not a
completion condition; resume the operation and retain its owner binding.

## Failure handling

- Permission or expired-authentication errors go to the IDE account surface.
- Revision conflicts require a fresh context resolve and readback.
- Timeout or malformed-response errors stop the action; do not repeat a
  platform write with a new operation identity.
- If the remote result is ambiguous, use the Broker reconciliation path and
  report the unresolved state to the developer.
