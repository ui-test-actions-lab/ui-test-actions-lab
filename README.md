# ui-test-actions-lab

A consumer repository for [`ui-test-actions`](https://github.com/ui-test-actions/ui-test-actions):
one small app per target, driven end to end by an unattended client, so every
capability of the action is exercised in real CI instead of by hand.

The point of the lab is to use the action the way a real project would, and to
record exactly what worked, what needed a workaround, and what broke.

## How the unattended loop works

The action opens a live session and then *holds the job open* until a client
connects and closes it. Upstream expects a human (or an agent) outside CI to be
that client. The lab removes the human:

1. `Mint a fresh session token` writes a 256-bit token to `$RUNNER_TEMP/ui.token`
   (mode 600) and exports only its SHA-256 digest as `UI_TOKEN_SHA256`.
2. `Start the unattended client` launches `client/drive.py` in the background. It
   polls `$RUNNER_TEMP/ui-session-*/connection.json` until the session publishes it.
3. The action starts the app, waits for its readiness file, publishes the
   connection file, and holds.
4. The client picks the file up, drives the app through the Python SDK, writes
   `evidence/`, and calls `close_session()` — which releases the hold and lets the
   job finish successfully.

No secret leaves the job: the token is generated inside it, and only the digest
is passed to the action.

## What the client proves on every target

| Step | Command |
| --- | --- |
| Device metadata and capability schema | `device_info`, `capabilities` |
| Compact interactive snapshot with `@eN` refs | `ui.inspect(format="compact")` |
| Semantic text entry by accessible name | `element.set_value` |
| Semantic click plus settle and structural diff | `element.click(settle="fast", return_diff=True)` |
| Status assertion on the live UI | `element.wait` with expectations, snapshot fallback |
| Screenshots before and after | `/v1/screenshot` |
| Unicode clipboard round trip | `clipboard.set` / `clipboard.get` |
| Private file exchange round trip | `files.stage` / `files.read` / `files.list` |
| Server-side batch plus idempotent replay | `/v2/batch` with the same `request_id` |
| Clean session shutdown | `close_session` |

Evidence for each run is uploaded as a workflow artifact (`summary.json`,
`before.png`, `after.png`, `snapshot.json`, `client.log`).

## Targets

| Workflow | Runner | App | Transport |
| --- | --- | --- | --- |
| `desktop-linux.yml` | `ubuntu-24.04` | GTK3 fixture (`fixtures/linux/app.py`) | `auto` / `local` / `cloudflare-quick` |
| `desktop-windows.yml` | `windows-2025` | WinForms fixture (`fixtures/windows/app.ps1`) | `auto` / `local` |
| `desktop-macos.yml` | `macos-15` | AppKit fixture (`fixtures/macos/Fixture.swift`) | `auto` / `local` |
| `android.yml` | `ubuntu-24.04` + emulator | Java fixture (`fixtures/android`) | `auto` |
| `ios.yml` | `macos-15` + Simulator | UIKit fixture (`fixtures/ios`) | `auto` |
| `upstream-tests.yml` | `ubuntu-24.04` | upstream pytest suite | n/a |

The fixtures are deliberately boring: one text field, one checkbox, Apply and
Reset, and a status readout. Every control has a stable accessible name, so the
client can use semantic selectors instead of coordinates.

## Platform notes the lab has paid for

- **Windows (UIA):** a control's caption and its value can be two sibling nodes.
  The `Status` label and the `AFTER: ...` text are separate panes, so an
  assertion pinned to the labelled node times out even though the app updated
  correctly. Assert with a bare `{"text_contains": "..."}` selector, or scan a
  fresh snapshot, when the value may live in a different node than the label.
- **Android:** the fixture's `build.sh` creates its own output directory before
  packaging; `aapt package -F` will not create a missing parent path.

## Pinning

Workflows pin the action to a release tag (`v4.4.2`) and check the same revision
out into `vendor/ui-test-actions` so the client SDK always matches the action
that opened the session.

## Licence

MIT. See `LICENSE`.
