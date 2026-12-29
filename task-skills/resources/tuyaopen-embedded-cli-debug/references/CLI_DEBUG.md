# Device serial CLI (`tal_cli`) reference

Sends commands to the TuyaOpen device CLI over UART and returns the response.
Useful for inspecting device state (heap, KV, filesystem, threads) without
holding a foreground terminal open.

## Prerequisites

1. **pyserial installed:**

   ```bash
   pip install pyserial
   ```

2. **Inspect firmware command registration and initialization.** `tal_cli_init()` must run. In the audited SDK, `sys_reboot` and `sys_log_enable` register outside `CLI_CMD_SYS`; extended `sys_*`, `fs_*` and `kv_*` need their actual Kconfig switches. Probe `help` before assuming every command is present. Use the build task to change configuration; rebuilding or flashing requires the current task's authorization and endpoint.

3. **Serial port access (Linux):**

   ```bash
   sudo usermod -aG dialout $USER   # then re-login or: newgrp dialout
   ```

## Quick start

```bash
# Discover available CLI commands (confirm the port and baud first)
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py -p "$PORT" -b "$BAUD" --json help

# Send a single command
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py -p "$PORT" -b "$BAUD" --json send "sys_version"

# Use the confirmed port
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py -p "$PORT" -b "$BAUD" --json send "kv_list"

# List candidate serial ports (no connection)
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py list-ports

# JSON output for agent callers
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py -p "$PORT" -b "$BAUD" --json help
```

## Sub-commands

| Sub-command | Description |
|-------------|-------------|
| `help` | Send `help` to the device and list all available CLI commands |
| `send <cmd>` | Send a single CLI command and return the response |
| `list-ports` | List candidate serial ports (VID/PID scored, no connection) |
| `raw <text>` | Send raw bytes without newline handling |

## Options reference

| Option | Default | Description |
|--------|---------|-------------|
| `-p, --port <dev>` | required for commands | Confirmed console port |
| `-b, --baud <rate>` | required for commands | Confirmed console baud |
| `--timeout <sec>` | 3.0 | Seconds to wait for CLI response |
| `--json` | off | Output results as JSON (stable keys: `ok`, `output`, `error`, `hint`) |
| `-v, --verbose` | off | Print port discovery and timing details to stderr |

## Port and baud

Verify the console against board documentation and firmware initialization. Check the UART settings used by the active firmware. A log monitor or bootloader may use a different port or rate. Enumeration order, USB bridge ID and OS port numbers alone cannot identify a console. Stop if the evidence is incomplete or contradictory.

## Common CLI commands

Two tiers, and the distinction matters: **eight commands are compiled in
unconditionally**, and everything else needs a Kconfig option. An agent that
assumes "no `CONFIG_ENABLE_SERIAL_CLI_CMD` → no CLI" will skip a console that is
sitting right there — including the one command worth having on day one,
`sys_reboot`.

### Available once `tal_cli_init()` is called (no Kconfig needed)

**Two independent gates.** `tal_cli_init()` in the application's main decides
whether there is a `tuya> ` prompt at all; `CONFIG_ENABLE_SERIAL_CLI_CMD`
decides how many commands it has. A firmware that never calls
`tal_cli_init()` has no console regardless of Kconfig — see SKILL.md § 0.1.

With that call in place, these eight are compiled in unconditionally:

| Command | Description | Registered in |
|---------|-------------|---------------|
| `help` | List all available commands | `src/tal_cli/src/tal_cli.c` |
| `cmd` | Alias of `help` | `src/tal_cli/src/tal_cli.c` |
| `hello` | Print hello world (liveness probe) | `src/tal_cli/src/tal_cli.c` |
| `version` | Print version information | `src/tal_cli/src/tal_cli.c` |
| `sys_log_enable on\|off` | Enable/disable log output | `src/tal_cli/src/cli_cmd.c` |
| `sys_reboot` | Reboot the device | `src/tal_cli/src/cli_cmd.c` |
| `auth <uuid> <authkey>` | Write a device authorization code | `src/tuya_cloud_service/authorize/tuya_authorize.c` |
| `auth-read` / `read_mac` | Read authorization info / MAC | `src/tuya_cloud_service/authorize/tuya_authorize.c` |

`sys_log_enable` and `sys_reboot` sit **above** the `#if defined(CLI_CMD_SYS)`
line in `cli_cmd.c`'s command table — that placement is why they survive with
the option off. Verified live on an ESP32-S3 whose app calls `tal_cli_init()`
and whose config says `# CONFIG_ENABLE_SERIAL_CLI_CMD is not set`: `help`
listed exactly the eight rows above, and the firmware printed
`if you want to see more commands(sys_*, fs_*, kv_*), please turn on ENABLE_SERIAL_CLI_CMD in Kconfig`.

**Two of these are worth reaching for immediately:**

- `sys_reboot` — a *soft* restart that does not touch DTR/RTS. On a USB-JTAG
  board (ESP32-S3 and friends) a hardware reset re-enumerates USB and the first
  ~300 ms of the boot log is unrecoverable; a soft reboot keeps the port open
  and the capture runs straight through, `ESP-ROM:` banner included. This is
  what `tuyaopen-cli firmware monitor --reset` does first, falling back to
  DTR/RTS only when no CLI answers.
- `sys_log_enable off` — silences the log flood before you drive the device, so
  a `help` or a status reply is not buried under DP-report chatter.

### Needs `CONFIG_ENABLE_SERIAL_CLI_CMD=y`

Turning that option on adds three groups, each with its own sub-option
(`CLI_CMD_SYS` / `CLI_CMD_FS` / `CLI_CMD_KV`, all `default y` once the parent is
on). Enable it during bring-up and turn it off for production:

```
CONFIG_ENABLE_SERIAL_CLI_CMD=y
```

| Group | Commands |
|-------|----------|
| `sys_*` (`CLI_CMD_SYS`) | `sys_status`, `sys_heap`, `sys_thread`, `sys_tick`, `sys_version`, `sys_set_log_level`, `sys_timer_count`, `sys_iot_stop`, `sys_iot_restart`, `sys_iot_reset`, `sys_iot_get_devid`, `sys_iot_report_dp`, `sys_netmgr`, `sys_exec`, `sys_wifi_info`, `sys_wifi_scan` |
| `fs_*` (`CLI_CMD_FS`) | `fs_ls`, `fs_stat`, `fs_cat`, `fs_hexdump`, `fs_write`, `fs_append`, `fs_rm`, `fs_mkdir`, `fs_mv` |
| `kv_*` (`CLI_CMD_KV`) | `kv_get`, `kv_set`, `kv_del`, `kv_list` |

`sys_iot_report_dp` and `sys_wifi_*` are the two that change how bring-up feels:
you can report a DP and watch the panel react, or check what the device thinks
of the AP, without rebuilding anything.

**Names to not guess.** Until 2026-08-26 this table listed five commands that
do not exist, next to a claim that they were "typical built-ins":

| Was written | Actually |
|---|---|
| `sys_reset` | `sys_reboot` |
| `thread_list` | `sys_thread` |
| `heap_stats` | `sys_heap` |
| `wifi_info` | `sys_wifi_info` |
| `kv_dump` | `kv_list` |

Run `help` and read the answer. The tables above are a snapshot of
`src/tal_cli/src/cli_cmd.c`; that file is the authority.

Beyond these, your app can register its own with `tal_cli_register_cmd()`.

## Agent workflow example

```bash
# 1. Discover ports
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py --json list-ports

# 2. Check what commands are available
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py -p "$PORT" -b "$BAUD" --json help

# 3. Send a debug command
python .agents/skills/tuyaopen-embedded-cli-debug/scripts/cli_debug.py -p "$PORT" -b "$BAUD" --json send "sys_heap"

```

## No CLI response

First establish device identity, port, baud, port ownership and firmware boot. A silent port does not establish that extended command macros are disabled. Check that tal_cli_init runs and inspect actual command registration and resolved configuration. Basic reboot/log commands may exist without the extended command group.

If the requested command genuinely needs a disabled option, hand off to the build task with the relevant source evidence. Rebuild only within the requested scope; flashing is a separate device write and is not an automatic consequence of reading logs.

## JSON output (for agents)

All sub-commands support `--json`. Stable keys:

| Key | Type | Description |
|-----|------|-------------|
| `ok` | bool | True on success |
| `port` | str | Serial port used |
| `baud` | int | Baud rate used |
| `command` | str | CLI command sent |
| `output` | str | Cleaned response text (echo stripped) |
| `raw` | str | Full raw response bytes (decoded as UTF-8) |
| `error` | str | Error message (if `ok` is false) |
| `hint` | str | Actionable advice (if `ok` is false) |

## Port busy: detecting conflicts

If the port is held by another process (e.g. `tos.py monitor`, a foreground terminal):

```bash
# Find who's holding the port
fuser /dev/ttyACM1
lsof /dev/ttyACM1
```

Identify the process holding the verified port. Release your own monitor or obtain permission from its owner before connecting.

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `No response from device CLI` | Initialization, port, baud or registration unresolved | Check boot/port ownership and tal_cli_init, then inspect actual command registration |
| `Cannot open /dev/ttyACM1` | Port held by another process | Stop `tos.py monitor`; `fuser /dev/ttyACM1` |
| `Cannot open /dev/ttyACM1` | Permission denied | `sudo usermod -aG dialout $USER` then re-login |
| `No serial port found` | Device not connected | Re-plug USB (data cable, not power-only) |
| Garbled output | Wrong baud rate | Use `--baud` with the correct rate for your platform |
| Response looks truncated | Command takes >3s | Increase `--timeout 10` |
