# Task skill discovery

This is an explicitly selected task catalogue, not a default replacement for legacy clients. Use a compatible IDE/CLI with safe retirement and effective-payload resolution.

The project AGENTS locates its CLI; the IDE Host provides authenticated skills.list/skills.resolve/skills.read. Choose a task by its whenToUse. For CLI use skills list and skills resolve; skills read intentionally reads the official cache. Resolve project, then global, then catalogue and keep body/attachments/scripts on one root and contentHash. Missing or broken high-priority copies are errors, not permission to ignore local edits.

A raw external SDK session with no CLI, installed skills or Host has no automatic catalogue discovery. Use the actual SDK help for supported local work or establish IDE/CLI integration. Do not silently download software to manufacture a discovery path.

For an ordinary question use no skill. For a known task resolve its id directly. Otherwise request skills.list with compact=true and the current locale, then resolve just the selected task. Request compact reads and includeFiles only for resource lookup. Read one matching attachment when needed.

For a multi-step request track only the requested steps. Pass verified results such as the actual build artifact and confirmed device identity to the next step. Stop at the requested endpoint, on cancellation, on failure or when evidence conflicts. Never infer permission to flash, reset, authorize, publish or bind from completion of an earlier step. After resuming, verify project, version and source before reusing results.
