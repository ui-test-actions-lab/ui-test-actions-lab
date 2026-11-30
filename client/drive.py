#!/usr/bin/env python3
"""Unattended ui-test-actions client.

Waits for the live session connection file, drives the app through the Python SDK,
writes evidence, and closes the session so the workflow job can finish.
"""

from __future__ import annotations

import argparse
import base64
import glob
import json
import os
import sys
import time
import traceback
from pathlib import Path
from uuid import uuid4

UNICODE = "CI • ١٢٣ مرحبا 🌍"


def find_connection(pattern: str, timeout_s: int) -> Path:
    deadline = time.monotonic() + timeout_s
    last = ""
    while time.monotonic() < deadline:
        for hit in sorted(glob.glob(pattern, recursive=True)):
            try:
                data = json.loads(Path(hit).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                last = f"{hit}: {exc}"
                continue
            if data.get("session_id"):
                return Path(hit)
        time.sleep(0.5)
    raise SystemExit(f"no live connection file matched {pattern!r} within {timeout_s}s ({last})")


def wait_text_anywhere(ui, needle: str, timeout_ms: int = 15000) -> None:
    """Wait until any element in the tree carries `needle`, however the platform splits label/value."""
    try:
        ui.wait({"text_contains": needle}, state="present", timeout_ms=timeout_ms)
        return
    except Exception as first_error:  # noqa: BLE001 - fall back to scanning a fresh snapshot
        deadline = time.monotonic() + timeout_ms / 1000
        while time.monotonic() < deadline:
            snap = ui.inspect(format="compact", interactive_only=False)["result"]
            if needle in json.dumps(snap, ensure_ascii=False):
                return
            time.sleep(0.5)
        raise RuntimeError(f"{needle!r} never appeared in the tree: {first_error}") from None


def batch_with_evidence(ui, steps, request_id, summary):
    """Run a batch and keep the server's per-step report even when a step fails.

    A batch that fails a step answers with that step's HTTP status and a body shaped
    like a normal batch result (no `error` object), so the SDK reports only
    "HTTP 408 (http_error)" and the step detail is lost. The body still names the
    step that failed, so record it before re-raising.
    """
    try:
        return ui.batch(steps, request_id=request_id, timeout_ms=60000, timeout=120)
    except Exception as exc:  # noqa: BLE001 - evidence first, then re-raise
        payload = getattr(exc, "payload", None)
        if isinstance(payload, dict) and isinstance(payload.get("steps"), list):
            summary["steps"]["batch_completed_before_failure"] = payload.get("completed")
            summary["steps"]["batch_failed_step"] = next(
                (
                    {"step": s.get("step_id"), "command": s.get("command"), "error": s.get("error")}
                    for s in payload["steps"]
                    if not s.get("ok")
                ),
                None,
            )
        raise


def connect_with_retry(ui, attempts: int = 60, delay: float = 1.0):
    """The connection file can appear before the in-job server answers requests."""
    last = None
    for _ in range(attempts):
        try:
            ui.device_info()
            return
        except Exception as exc:  # noqa: BLE001 - retry until the server is up
            last = exc
            time.sleep(delay)
    raise RuntimeError(f"session never answered: {last}")


def supports(commands, name: str) -> bool:
    """Targets differ: a driver may not implement every command the SDK offers."""
    return any(c == name or c.endswith("." + name) or c.endswith(name) for c in commands)


def first_match(ui, selectors, timeout_ms=8000):
    errors = []
    for selector in selectors:
        try:
            ui.wait(selector, state="present", timeout_ms=timeout_ms)
            return selector
        except Exception as exc:  # noqa: BLE001 - try the next candidate
            errors.append(f"{selector}: {exc}")
    raise RuntimeError("no selector matched -> " + " | ".join(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-connection", required=True, help="glob for the connection file")
    parser.add_argument("--token-file", required=True)
    parser.add_argument("--evidence", default="evidence")
    parser.add_argument("--wait-seconds", type=int, default=900)
    parser.add_argument("--note-selectors", default='[{"label":"Note"},{"name":"Note"},{"role":"text_field"},{"role":"textbox"}]')
    parser.add_argument("--apply-selectors", default='[{"label":"Apply"},{"name":"Apply"},{"text_contains":"Apply"}]')
    parser.add_argument("--status-selectors", default='[{"accessibility_id":"Status"},{"id":"Status"},{"label":"Status"},{"name":"Status"}]')
    args = parser.parse_args()

    evidence = Path(args.evidence)
    evidence.mkdir(parents=True, exist_ok=True)
    summary: dict = {"steps": {}, "ok": False}

    connection = find_connection(args.wait_connection, args.wait_seconds)
    summary["connection"] = str(connection)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vendor" / "ui-test-actions"))
    from ui_sdk import LiveUI  # noqa: E402 - needs the vendored path first

    ui = LiveUI.open(connection, args.token_file)
    try:
        connect_with_retry(ui)
        info = ui.device_info()["result"]
        summary["device"] = {k: info[k] for k in ("platform", "name", "target") if k in info}
        caps = ui.capabilities()
        commands = caps.get("commands") or caps.get("result", {}).get("commands") or []
        summary["steps"]["capabilities"] = len(commands)

        snap = ui.inspect(format="compact", interactive_only=False)["result"]
        baseline = snap.get("snapshot_id")
        (evidence / "snapshot.json").write_text(json.dumps(snap, indent=2) + "\n", encoding="utf-8")
        summary["steps"]["snapshot_elements"] = len(snap.get("elements") or snap.get("nodes") or [])
        (evidence / "before.png").write_bytes(ui.screenshot())

        note = first_match(ui, json.loads(args.note_selectors))
        ui.action("element.set_value", {"selector": note, "value": UNICODE})
        apply_btn = first_match(ui, json.loads(args.apply_selectors))
        click = ui.click(apply_btn, settle="fast", return_diff=True)["result"]
        summary["steps"]["click"] = click.get("action") or click.get("status") or "ok"

        status = first_match(ui, json.loads(args.status_selectors))
        # The status text is asserted against the whole tree, not the labelled node: on
        # Windows/UIA the label and the value are separate nodes, so the node labelled
        # "Status" never carries the new text. text_contains matches any element, which
        # holds on Linux (AT-SPI), Windows (UIA) and macOS (AX) alike.
        wait_text_anywhere(ui, "AFTER", timeout_ms=15000)
        summary["steps"]["status_after_apply"] = True
        summary["steps"]["status_selector"] = status
        (evidence / "after.png").write_bytes(ui.screenshot())

        settled = ui.settle(mode="fast", return_format="compact")["result"]
        summary["steps"]["settled"] = bool(settled)
        if baseline:
            diff = ui.diff(from_snapshot_id=baseline, format="compact")["result"]
            summary["steps"]["diff_counts"] = diff.get("counts")
            summary["steps"]["diff_unchanged"] = diff.get("unchanged")
            summary["steps"]["diff_text"] = diff.get("text")
            (evidence / "diff.txt").write_text((diff.get("text") or "") + "\n", encoding="utf-8")

        # Optional capabilities: the Android driver has no clipboard or file-exchange
        # commands. Record those as unsupported instead of failing the whole run, so the
        # evidence shows what each target actually offers.
        if supports(commands, "clipboard.set") and supports(commands, "clipboard.get"):
            ui.action("clipboard.set", {"text": UNICODE})
            summary["steps"]["clipboard_roundtrip"] = ui.action("clipboard.get", {})["result"]["text"] == UNICODE
        else:
            summary["steps"]["clipboard_roundtrip"] = "unsupported"

        if supports(commands, "files.stage") and supports(commands, "files.read"):
            name = "lab-" + uuid4().hex[:8] + ".txt"
            payload = base64.b64encode(UNICODE.encode("utf-8")).decode("ascii")
            ui.action("files.stage", {"name": name, "base64": payload})
            summary["steps"]["file_exchange_roundtrip"] = (
                ui.action("files.read", {"name": name})["result"]["base64"] == payload
            )
            summary["steps"]["file_listed"] = any(
                item.get("name") == name for item in ui.action("files.list", {})["result"]["entries"]
            )
        else:
            summary["steps"]["file_exchange_roundtrip"] = "unsupported"
            summary["steps"]["file_listed"] = "unsupported"
        summary["steps"]["unsupported_optional"] = [
            name for name in ("clipboard.set", "files.stage") if not supports(commands, name)
        ]

        # A batch carries a click plus a blocking wait: the use case that first failed on
        # Windows. The two timeouts are separate. `timeout_ms` is the server's batch budget
        # (automation.py reads request["timeout_ms"], default 30s); `timeout` is the
        # client's HTTP request timeout. Leaving the HTTP timeout at its default makes a
        # slow but legal batch surface as HTTP 408 http_error, so both are set here.
        # The wait targets the text itself, not the node labelled "Status": on Windows/UIA
        # the label and the value are sibling nodes, so a wait scoped to the label never
        # sees the new text (the same reason wait_text_anywhere scans the whole tree).
        status_text = {"text_contains": "AFTER"}
        steps = [
            {"command": "element.focus", "params": {"selector": note}},
            {"command": "element.set_value", "params": {"selector": note, "value": "batch"}},
            {"command": "element.click", "params": {"selector": apply_btn}},
            {"command": "element.wait", "params": {"selector": status_text, "state": "present",
                                                   "expected": {"text_contains": "AFTER"}, "timeout_ms": 10000}},
        ]
        request_id = "lab-" + uuid4().hex
        # A batch runs its steps server-side; on Windows the click plus the 10s wait can
        # outlive the client's default request timeout, so allow it room.
        first = batch_with_evidence(ui, steps, request_id, summary)
        replay = batch_with_evidence(ui, steps, request_id, summary)
        summary["steps"]["batch_completed"] = first.get("completed")
        summary["steps"]["batch_replay_idempotent"] = first == replay
        # The structural diff is informational: for a small tree it legitimately comes
        # back empty, so it cannot gate the result. Required steps are the live UI
        # assertion and the batch replay; optional capabilities may report "unsupported".
        summary["ok"] = bool(
            summary["steps"].get("status_after_apply")
            and summary["steps"].get("clipboard_roundtrip") in (True, "unsupported")
            and summary["steps"].get("file_exchange_roundtrip") in (True, "unsupported")
            and summary["steps"].get("batch_replay_idempotent")
        )
    except Exception as exc:  # noqa: BLE001 - evidence first, then re-raise
        summary["error"] = f"{type(exc).__name__}: {exc}"
        summary["traceback"] = traceback.format_exc()
        try:
            (evidence / "failure.png").write_bytes(ui.screenshot())
        except Exception:  # noqa: BLE001
            pass
    finally:
        (evidence / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))
        try:
            ui.close_session()
        except Exception as exc:  # noqa: BLE001
            print(f"close_session failed: {exc}", file=sys.stderr)
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
