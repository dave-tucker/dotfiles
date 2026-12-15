#!/usr/bin/env python3
"""Run with python3 scripts/test-usb-monitor-switch.py."""
import runpy
import unittest
from pathlib import Path

Watcher = runpy.run_path(str(Path(__file__).resolve().parents[1]
                            / "dot_local/bin/executable_usb-monitor-switch"))["Watcher"]


class WatcherTests(unittest.TestCase):
    def watcher(self, trigger="departure"):
        return Watcher(dict(trigger=trigger, debounce_seconds=2,
                            attempts=3, retry_seconds=2))

    def test_startup_does_not_switch(self):
        for state in (True, False):
            watcher = self.watcher()
            self.assertFalse(watcher.observe(state, 0))
            self.assertFalse(watcher.observe(state, 20))

    def test_departure_and_retry(self):
        watcher = self.watcher()
        watcher.observe(True, 0)
        self.assertFalse(watcher.observe(False, 1))
        self.assertTrue(watcher.observe(False, 3))
        watcher.completed(False, 3)
        self.assertFalse(watcher.observe(False, 4))
        self.assertTrue(watcher.observe(False, 5))
        watcher.completed(True, 5)
        self.assertFalse(watcher.observe(False, 10))

    def test_bounce_and_reversal_cancel(self):
        watcher = self.watcher()
        watcher.observe(True, 0)
        watcher.observe(False, 1)
        self.assertFalse(watcher.observe(True, 2))
        self.assertFalse(watcher.observe(True, 5))
        watcher.observe(False, 6)
        self.assertTrue(watcher.observe(False, 8))
        watcher.completed(False, 8)
        self.assertFalse(watcher.observe(True, 9))
        self.assertFalse(watcher.observe(True, 11))

    def test_arrival_and_exhaustion(self):
        watcher = self.watcher("arrival")
        watcher.observe(False, 0)
        watcher.observe(True, 1)
        for now in (3, 5, 7):
            self.assertTrue(watcher.observe(True, now))
            watcher.completed(False, now)
        self.assertFalse(watcher.observe(True, 20))


if __name__ == "__main__":
    unittest.main()
