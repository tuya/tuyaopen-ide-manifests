# Direct `tyutool_cli` reference (fallback path)

Use the installed SDK tool only for a requested, supported operation. A denied confirmation must never trigger a fallback.

> **SDK root:** All tool paths use `$OPEN_SDK_ROOT` (Linux/macOS/PowerShell) or `%OPEN_SDK_ROOT%` (Windows CMD).

## Tool Location & Install

| Platform | Binary |
|----------|--------|
| Linux / macOS | `$OPEN_SDK_ROOT/tools/tyutool/tyutool_cli` |
| Windows PowerShell | `$env:OPEN_SDK_ROOT\tools\tyutool\tyutool_cli.exe` |
| Windows CMD | `%OPEN_SDK_ROOT%\tools\tyutool\tyutool_cli.exe` |

```bash
tos.py update -t   # install or force-update (--tyutool flag)
tos.py update      # also updates tyutool if already installed

$OPEN_SDK_ROOT/tools/tyutool/tyutool_cli --version   # verify
```

## Global Flag: `--plain`

Always add `--plain` — disables ANSI/spinner, produces stable parseable output for agents.

## Chip parameters

Check the installed tool's `--help` and subcommand help for supported device IDs, flags, units and defaults. Confirm the chip and link settings against the board configuration. Check the build's image type, byte length, offsets and partition layout before any write. A family name alone does not establish flash size, UART settings or the correct address. Stop on missing or conflicting evidence.

## Port Selection (Do First)

```bash
$OPEN_SDK_ROOT/tools/tyutool/tyutool_cli --plain list-ports
```

Output (tab-separated): `path  vid:pid  usb_interface  port_role  display_name`

Prefer `list-ports --json` to inspect port roles and USB metadata. Confirm board identity and interface role against the current hardware documentation or a verified connection. Numbers and enumeration order do not establish a port role. A failed handshake is a reason to stop and recheck the target.

### Shared serial ports

Confirm that the port is available. If a monitor owns the same port, release it with the owner's permission. Pass `-p <port>` explicitly even if the tool offers automatic detection. Never share a port between concurrent operations.

## `write` — Flash Firmware

```bash
$OPEN_SDK_ROOT/tools/tyutool/tyutool_cli --plain write \
    -d <chip> -f <firmware.bin> -p <flash_port> \
    [-b <baud>] [-s <start_hex>] [--end <end_hex>]
```

Check exit status and the result reported by the installed tool. A successful write does not verify that the application boots.

## `read` — Dump Flash to File

```bash
$OPEN_SDK_ROOT/tools/tyutool/tyutool_cli --plain read \
    -d <chip> -f <output.bin> -p <flash_port> \
    [-s <start_hex>] [-l <length_hex>]
```

Only read the requested range, verified against the device's actual layout. Pass start and length explicitly after checking units in `read --help`.

## `reset` — Hardware Reset via DTR/RTS

Use the **flash port** (same as `write`).

```bash
$OPEN_SDK_ROOT/tools/tyutool/tyutool_cli --plain reset \
    -d <chip> -p <flash_port>
```

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `tyutool_cli: not found` | `tos.py update -t` |
| `No serial ports found` | Re-plug USB cable |
| `PermissionError 13` / `Access is denied` / `Device or resource busy` | Port held by something else — stop the serial monitor (the IDE's panel counts). Routine on single-serial boards, where log and flash share one port |
| Handshake fails / timeout | Stop and verify the selected board and port role |
| Flash unstable / fails | Ask developer whether to use lower baud (`-b 460800`) |
| Garbled serial monitor output | Ask developer for firmware's UART log baud rate |
| Interactive port prompt appears | Always pass `-p <port>` explicitly |

## Diagnostic Logs

On failure, check the tool's own log file:
- Linux: `~/.local/share/tyutool/tyutool.log`
- macOS: `~/Library/Application Support/tyutool/tyutool.log`
- Windows: `%APPDATA%\tyutool\tyutool.log`
