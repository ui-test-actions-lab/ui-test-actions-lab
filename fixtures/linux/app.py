#!/usr/bin/env python3
"""Minimal GTK3 fixture with stable accessible names for the Linux use case."""

import json
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

READY = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("fixture-ready")
STATE = READY.with_name("fixture-state.json")


class Fixture(Gtk.Window):
    def __init__(self):
        super().__init__(title="Lab Fixture")
        self.set_default_size(520, 320)
        self.state = {"note": "", "applied": 0, "remember": False}

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_border_width(24)
        self.add(box)

        self.status = Gtk.Label(label="BEFORE")
        self.status.get_accessible().set_name("Status")
        box.pack_start(self.status, False, False, 0)

        self.note = Gtk.Entry()
        self.note.get_accessible().set_name("Note")
        self.note.set_placeholder_text("Type a note")
        box.pack_start(self.note, False, False, 0)

        self.remember = Gtk.CheckButton(label="Remember state")
        self.remember.get_accessible().set_name("Remember")
        box.pack_start(self.remember, False, False, 0)

        row = Gtk.Box(spacing=10)
        box.pack_start(row, False, False, 0)

        self.apply_button = Gtk.Button(label="Apply")
        self.apply_button.get_accessible().set_name("Apply")
        self.apply_button.connect("clicked", self.apply)
        row.pack_start(self.apply_button, False, False, 0)

        self.reset_button = Gtk.Button(label="Reset")
        self.reset_button.get_accessible().set_name("Reset")
        self.reset_button.connect("clicked", self.reset)
        row.pack_start(self.reset_button, False, False, 0)

    def persist(self):
        if self.state["remember"]:
            STATE.write_text(json.dumps(self.state) + "\n", encoding="utf-8")

    def apply(self, _button=None):
        self.state["note"] = self.note.get_text()
        self.state["applied"] += 1
        self.state["remember"] = self.remember.get_active()
        self.status.set_text("AFTER: " + (self.state["note"] or "no note"))
        self.persist()

    def reset(self, _button=None):
        self.state = {"note": "", "applied": 0, "remember": False}
        self.note.set_text("")
        self.remember.set_active(False)
        self.status.set_text("BEFORE")
        if STATE.exists():
            STATE.unlink()


if __name__ == "__main__":
    window = Fixture()
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    window.present()
    READY.touch()
    Gtk.main()
