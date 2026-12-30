# Panel release and binding

Use the authenticated Host for the active project and revision. Confirm the existing panel identity, requested action and endpoint. Inspect capability.describe for that action. Missing authorization, uncertain identity or a conflicting revision stops the write.

- For `miniapp.upload` use the [upload checklist](references/upload-checklist.md) and actual build/signing outputs. Never invent or disclose signing material. An upload ends with the verified version identifier.
- For `miniapp.review.submit` or `miniapp.release.publish` verify the chosen version and its current platform state first. Do not upload a second copy.
- To bind, inspect `miniapp.binding.candidates.list` for the requested product, confirm the panel, then use `miniapp.binding.bind`. Do not publish as a side effect.

Each write needs its own Broker confirmation and operation handle. Resume or reconcile an uncertain operation using its existing identity. Never retry it under a new request ID. Report typed readback for the requested stage only. Stop on refusal, failure or cancellation. Never advance to an unrequested stage.
