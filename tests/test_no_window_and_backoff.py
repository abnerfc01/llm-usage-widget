"""Sem janela de console em subprocessos do coletor + backoff por tipo de erro."""
import os
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

os.environ["LLM_USAGE_WIDGET_TEST_MODE"] = "1"

from collector import proc_util, runner
from collector.contract import to_iso, validate_snapshot
from collector.providers import antigravity_agm as agm
from collector.providers import orca_source

WIN = sys.platform == "win32"


class _Done:
    returncode = 0
    stdout = b"{}"


class HiddenKwargsTests(unittest.TestCase):
    def _check_win(self, kw):
        self.assertTrue(kw["creationflags"] & subprocess.CREATE_NO_WINDOW)
        si = kw["startupinfo"]
        self.assertTrue(si.dwFlags & subprocess.STARTF_USESHOWWINDOW)
        self.assertEqual(si.wShowWindow, subprocess.SW_HIDE)

    @unittest.skipUnless(WIN, "Windows only")
    def test_helper_windows(self):
        self._check_win(proc_util.hidden_run_kwargs())

    def test_helper_non_windows_empty(self):
        with mock.patch.object(sys, "platform", "linux"):
            self.assertEqual(proc_util.hidden_run_kwargs(), {})

    @unittest.skipUnless(WIN, "Windows only")
    def test_agm_run_hidden(self):
        with mock.patch.object(agm.subprocess, "run", return_value=_Done()) as r:
            agm._run_agm(Path("C:/x/agm.exe"), "a@b.c", 5)
        kw = r.call_args.kwargs
        self._check_win(kw)
        self.assertIs(kw["shell"], False)

    def test_agm_run_non_windows_no_flags(self):
        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(agm.subprocess, "run", return_value=_Done()) as r:
            agm._run_agm(Path("/x/agm"), "a@b.c", 5)
        self.assertNotIn("creationflags", r.call_args.kwargs)
        self.assertNotIn("startupinfo", r.call_args.kwargs)

    @unittest.skipUnless(WIN, "Windows only")
    def test_orca_source_hidden(self):
        p = mock.Mock(returncode=1, stdout="")
        with mock.patch.object(orca_source.shutil, "which", return_value="orca"), \
                mock.patch.object(orca_source.subprocess, "run", return_value=p) as r:
            orca_source._fetch_uncached()
        self._check_win(r.call_args.kwargs)

    def test_orca_source_non_windows_no_flags(self):
        p = mock.Mock(returncode=1, stdout="")
        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(orca_source.shutil, "which", return_value="orca"), \
                mock.patch.object(orca_source.subprocess, "run", return_value=p) as r:
            orca_source._fetch_uncached()
        self.assertNotIn("creationflags", r.call_args.kwargs)


NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
MIN = 60


def _cfg(provider, interval=600):
    return {"id": "p", "plugin": "x", "display_name": "P", "kind": "quota", "enabled": True,
            "visible": True, "collection_interval_seconds": interval,
            "_test_provider": f"tests.helpers:{provider}"}


def _delay(entry, now):
    return (datetime.fromisoformat(entry["next_attempt_at"].replace("Z", "+00:00")) - now).total_seconds()


class BackoffTests(unittest.TestCase):
    def _step(self, prov, prev, now, **kw):
        # chama run_provider em processo (sem spawn) para ser rápido
        res = {"auth_expired_provider": {"ok": False, "error": {"code": "auth_expired", "message_key": "auth_expired"}, "data": None},
               "fail_network_provider": {"ok": False, "error": {"code": "network", "message_key": "network"}, "data": None},
               "ok_provider": None}[prov]
        if res is None:
            from tests import helpers
            res = helpers.ok_provider({}, None)
        with mock.patch.object(runner, "_run_isolated", return_value=res):
            return runner.run_provider(_cfg(prov), prev, now, **kw)

    def test_auth_expired_doubles_to_cap(self):
        prev, now, delays = None, NOW, []
        for _ in range(9):
            e = self._step("auth_expired_provider", prev, now)
            delays.append(_delay(e, now) / MIN)
            prev, now = e, datetime.fromisoformat(e["next_attempt_at"].replace("Z", "+00:00"))
        self.assertEqual(delays, [30, 60, 120, 240, 360, 360, 360, 360, 360])
        self.assertEqual(prev["consecutive_failures"], 9)

    def test_network_stays_short_and_success_resets(self):
        e = self._step("fail_network_provider", None, NOW)
        self.assertEqual(_delay(e, NOW), 200)
        e2 = self._step("fail_network_provider", e, NOW + timedelta(seconds=300))
        self.assertEqual(_delay(e2, NOW + timedelta(seconds=300)), 200)
        a = self._step("auth_expired_provider", None, NOW)
        a = self._step("auth_expired_provider", a, NOW + timedelta(hours=1))
        self.assertEqual(a["consecutive_failures"], 2)
        ok = self._step("ok_provider", a, NOW + timedelta(hours=3))
        self.assertNotIn("consecutive_failures", ok)
        again = self._step("auth_expired_provider", ok, NOW + timedelta(hours=4))
        self.assertEqual(_delay(again, NOW + timedelta(hours=4)) / MIN, 30)

    def test_skipped_before_next_attempt_without_restart(self):
        e = self._step("auth_expired_provider", None, NOW)
        with mock.patch.object(runner, "_run_isolated") as r:
            runner.run_provider(_cfg("auth_expired_provider"), e, NOW + timedelta(minutes=10))
        r.assert_not_called()

    def test_restart_forces_immediate_attempt_and_resets_counter(self):
        e = self._step("auth_expired_provider", None, NOW)
        e = self._step("auth_expired_provider", e, NOW + timedelta(hours=1))
        t = NOW + timedelta(hours=1, minutes=5)  # ainda dentro do backoff
        e2 = self._step("auth_expired_provider", e, t, first_cycle=True)
        self.assertEqual(e2["last_attempt_at"], to_iso(t))
        self.assertEqual(e2["consecutive_failures"], 1)
        self.assertEqual(_delay(e2, t) / MIN, 30)

    def test_restart_does_not_bypass_transient_schedule(self):
        e = self._step("fail_network_provider", None, NOW)
        with mock.patch.object(runner, "_run_isolated") as r:
            runner.run_provider(_cfg("fail_network_provider"), e, NOW + timedelta(seconds=10), first_cycle=True)
        r.assert_not_called()

    def test_origin_signature_change_forces_attempt(self):
        e = self._step("auth_expired_provider", None, NOW)
        cfg = _cfg("auth_expired_provider")
        cfg["agm_account"] = "novo@x.com"  # muda origin_signature
        with mock.patch.object(runner, "_run_isolated", return_value={"ok": False, "error": {"code": "auth_expired", "message_key": "auth_expired"}, "data": None}) as r:
            e2 = runner.run_provider(cfg, e, NOW + timedelta(minutes=1))
        r.assert_called_once()
        self.assertEqual(e2["consecutive_failures"], 1)

    def test_snapshot_with_counter_stays_valid(self):
        e = self._step("auth_expired_provider", None, NOW)
        self.assertIn("consecutive_failures", e)
        validate_snapshot({"schema_version": "1.0", "generated_at": to_iso(NOW + timedelta(seconds=5)), "providers": [e]})


if __name__ == "__main__":
    unittest.main()
