---
name: tuyaopen-core-development
description: Use for TuyaOpen Core integration (集成 Core), platform porting (平台移植) and IoT, Agent or P2P development with the host SDK.
license: Apache-2.0
compatibility: TuyaOpen Core projects using their own host SDK and build tools
metadata:
  version: 1.0.0
  owner: core-team
  deprecated: false
---

# Develop against TuyaOpen Core

Read the local architecture and actual pinned Core revision. Trace from the application's entry point to the Core initialization and platform port. Follow the host project's build and configuration conventions. Never assume the IDE's full SDK or tos.py is installed.

- Integration: locate tuyaopen-core.cmake or the component declaration. Distinguish a library checkout from a runnable target. Inspect required submodules, shared example components and configuration dependencies before proposing minimal changes. Do not copy a standalone demo without its dependencies.
- Porting: compare the checked-out port contracts with the host's implementation. List missing hooks and ownership of timers, tasks, networking, storage and cleanup. Do not replace the user's SDK.
- IoT: trace activation, DP definitions, callbacks and reporting using the matching iot-core headers and examples.
- Agent: verify session lifecycle, audio format and MCP registration against agent-core and application sources.
- P2P: verify media source, stream lifecycle and resource cleanup against p2p-core. Do not enable capture or transmission without permission.

Show a minimal plan with evidence and confirm changes before editing. Keep credentials out of source, shell arguments, logs and tracked files. Use the project's verified build instructions. Report build, hardware and cloud checks separately. If the SDK is missing ask for the local path or desired revision before downloading anything.

No `tuyaopen-cli` CLI coverage. Use the host project tools.
