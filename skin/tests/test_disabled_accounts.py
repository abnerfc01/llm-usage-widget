"""Contas desativadas (enabled=false / state=disabled) não aparecem nem contam alertas."""
from __future__ import annotations

import json
import unittest
from skin.tests.runtime_qa import Harness, provider, quota, snapshot


class DisabledAccountTests(unittest.TestCase):
    def _snap(self, providers):
        return snapshot(providers)

    def test_enabled_false_nao_aparece(self):
        off = provider("cursor", quotas=[quota(pct=50)])
        off["enabled"] = False
        h = Harness(self._snap([provider("codex", quotas=[quota(pct=20)]), off]))
        h.call("Initialize")
        self.assertEqual(h.option("Row1Col1Text", "Text"), "20%")
        self.assertFalse(h.visible("Row2Col1Text"))

    def test_state_disabled_nao_aparece(self):
        off = provider("cursor", quotas=[quota(pct=50)])
        off["state"] = "disabled"
        h = Harness(self._snap([off, provider("codex", quotas=[quota(pct=20)])]))
        h.call("Initialize")
        self.assertEqual(h.option("Row1Col1Text", "Text"), "20%")
        self.assertFalse(h.visible("Row2Col1Text"))

    def test_desativada_nao_conta_alerta(self):
        off = provider("cursor", quotas=[quota()], freshness="stale", error={"code": "x", "message": "x"})
        off["enabled"] = False
        h = Harness(self._snap([provider("codex", quotas=[quota(pct=20)]), off]))
        h.call("Initialize")
        self.assertNotIn("alerta", h.option("MeterFooterAlert", "Text") or "")

    def test_ativa_stale_ainda_conta_alerta(self):
        st = provider("codex", quotas=[quota()], freshness="stale")
        h = Harness(self._snap([st]))
        h.call("Initialize")
        self.assertIn("alerta", h.option("MeterFooterAlert", "Text") or "")


if __name__ == "__main__":
    unittest.main()
