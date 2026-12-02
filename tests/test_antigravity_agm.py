"""Testes do plugin antigravity_agm contra um `agm` FALSO (.cmd + script Python)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from collector.contract import normalize_provider_data, origin_signature
from collector.providers import antigravity_agm as agm
from collector.providers import get_provider

FAKE_PY = r'''
import json, sys, time
from pathlib import Path
here = Path(__file__).parent
args = sys.argv[1:]
with open(here / "argv.log", "a", encoding="utf-8") as f:
    f.write(json.dumps(args) + "\n")
cfg = json.loads((here / "behavior.json").read_text(encoding="utf-8"))
acct = args[args.index("--account") + 1] if "--account" in args else None
beh = cfg.get(acct) or cfg.get("*") or {}
sys.stderr.write("SEGREDO-STDERR refresh_token=abc123\n")
if beh.get("sleep"):
    time.sleep(beh["sleep"])
if beh.get("exit"):
    sys.exit(beh["exit"])
sys.stdout.write(beh["stdout"] if "stdout" in beh else json.dumps(beh["json"]))
'''


def _model(mid, used, reset="2026-12-02T03:00:00Z", label=None):
    return {"id": mid, "label": label or mid.title(), "remaining_fraction": round(1 - used / 100, 4),
            "used_percent": used, "reset_at": reset}


def _acct(email, models=None, ok=True, error=None, alias=None):
    return {"email": email, "alias": alias, "ok": ok, "error": error, "models": models or []}


def _doc(*accounts):
    return {"schema": 1, "generated_at": "2026-12-01T22:30:00Z", "accounts": list(accounts)}


class FakeAgmBase(unittest.TestCase):
    def setUp(self):
        self._env = mock.patch.dict(os.environ, {"LLM_USAGE_WIDGET_TEST_MODE": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        (self.dir / "fake_agm.py").write_text(FAKE_PY, encoding="utf-8")
        self.exe = self.dir / "agm.cmd"
        self.exe.write_text(f'@"{sys.executable}" "{self.dir / "fake_agm.py"}" %*\r\n', encoding="utf-8")

    def behave(self, **by_account):
        (self.dir / "behavior.json").write_text(json.dumps(by_account), encoding="utf-8")

    def cfg(self, account="a@x.com", **extra):
        c = {"id": "antigravity_2", "plugin": "antigravity_agm", "agm_path": str(self.exe), "agm_account": account}
        c.update(extra)
        return c

    def calls(self):
        return [json.loads(l) for l in (self.dir / "argv.log").read_text(encoding="utf-8").splitlines()]


class SucessoETest(FakeAgmBase):
    def test_sucesso_agrupa_e_separa(self):
        models = [_model("gemini-3-pro", 58), _model("gemini-3-flash", 58), _model("claude-sonnet", 10, reset=None)]
        self.behave(**{"*": {"json": _doc(_acct("a@x.com", models))}})
        r = agm.collect(self.cfg(), None)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["kind"], "quota")
        qs = r["data"]["quotas"]
        self.assertEqual(len(qs), 2)
        by_scope = {q["scope"]["type"]: q for q in qs}
        grp, single = by_scope["model_group"], by_scope["model"]
        self.assertEqual(grp["scope"]["id"], "gemini_3_flash")  # menor id do grupo
        self.assertTrue(grp["scope"]["label"].endswith("+1"))
        self.assertEqual(grp["used_percent"], 58.0)
        self.assertEqual(grp["window"]["reset_at"], "2026-12-02T03:00:00+00:00")
        self.assertNotIn("duration_seconds", grp["window"])
        self.assertEqual(single["scope"]["label"], "Claude-Sonnet")
        self.assertNotIn("reset_at", single["window"])
        self.assertEqual(len({q["id"] for q in qs}), 2)
        normalize_provider_data(r["data"], {})  # passa na allowlist do contrato
        self.assertEqual(self.calls(), [["json", "--account", "a@x.com"]])

    def test_mesmo_percentual_com_reset_diferente_nao_agrupa(self):
        models = [_model("m1", 5), _model("m2", 5, reset="2026-12-03T03:00:00Z")]
        self.behave(**{"*": {"json": _doc(_acct("a@x.com", models))}})
        self.assertEqual(len(agm.collect(self.cfg(), None)["data"]["quotas"]), 2)

    def test_ids_estaveis_entre_coletas(self):
        self.behave(**{"*": {"json": _doc(_acct("a@x.com", [_model("b", 1), _model("a", 2)]))}})
        a = agm.collect(self.cfg(), None)["data"]
        b = agm.collect(self.cfg(), None)["data"]
        self.assertEqual(a, b)

    def test_casa_por_alias(self):
        self.behave(**{"*": {"json": _doc(_acct("outra@x.com", [_model("m", 3)], alias="trab"))}})
        self.assertTrue(agm.collect(self.cfg(account="trab"), None)["ok"])


class ErrosTest(FakeAgmBase):
    def err(self, code):
        self.behave(**{"*": {"json": _doc(_acct("a@x.com", ok=False, error=code))}})
        r = agm.collect(self.cfg(), None)
        self.assertFalse(r["ok"])
        return r["error"]["code"]

    def test_codigos_de_erro(self):
        for agm_code, esperado in [("auth_expired", "auth_expired"), ("network", "network"), ("timeout", "timeout"),
                                   ("provider_unavailable", "provider_unavailable"),
                                   ("invalid_response", "invalid_response"), ("not_found", "missing_credential"),
                                   ("algo_novo", "invalid_response")]:
            with self.subTest(agm_code):
                self.assertEqual(self.err(agm_code), esperado)

    def test_json_invalido(self):
        self.behave(**{"*": {"stdout": "isto nao e json"}})
        self.assertEqual(agm.collect(self.cfg(), None)["error"]["code"], "invalid_response")

    def test_schema_inesperado(self):
        for doc in ({"schema": 2, "accounts": []}, [], {"schema": 1, "accounts": "x"},
                    _doc(_acct("a@x.com", [{"id": "m", "used_percent": "x"}])),
                    _doc(_acct("a@x.com", [_model("m", 1, reset="amanha")])),
                    _doc(_acct("a@x.com", [])), _doc(), _doc(_acct("a@x.com"), _acct("b@x.com"))):
            with self.subTest(doc=doc):
                self.behave(**{"*": {"json": doc}})
                self.assertEqual(agm.collect(self.cfg(), None)["error"]["code"], "invalid_response")

    def test_saida_nao_zero(self):
        self.behave(**{"*": {"exit": 3}})
        self.assertEqual(agm.collect(self.cfg(), None)["error"]["code"], "provider_unavailable")

    def test_executavel_ausente(self):
        r = agm.collect(self.cfg(agm_path=str(self.dir / "nao_existe.cmd")), None)
        self.assertEqual(r["error"]["code"], "missing_credential")

    def test_timeout(self):
        self.behave(**{"*": {"sleep": 3, "json": _doc(_acct("a@x.com", [_model("m", 1)]))}})
        r = agm._collect(self.cfg(), timeout=0.5)
        self.assertEqual(r["error"]["code"], "timeout")

    def test_conta_maliciosa_nunca_executa(self):
        self.behave(**{"*": {"json": _doc(_acct("a@x.com", [_model("m", 1)]))}})
        for bad in ("--x", "-a", "a b", ";calc", "a&calc", "a|b", "", None, 5, "x" * 255, "a\nb", "$(x)"):
            with self.subTest(bad=bad):
                r = agm.collect(self.cfg(account=bad), None)
                self.assertEqual(r["error"]["code"], "missing_credential")
        self.assertFalse((self.dir / "argv.log").exists())

    def test_nome_do_executavel_em_producao(self):
        with mock.patch.dict(os.environ, {"LLM_USAGE_WIDGET_TEST_MODE": "0"}):
            self.behave(**{"*": {"json": _doc(_acct("a@x.com", [_model("m", 1)]))}})
            r = agm.collect(self.cfg(), None)  # agm.cmd: nome fora de agm/agm.exe -> rejeitado
            self.assertEqual(r["error"]["code"], "missing_credential")
            with self.assertRaises(ValueError):
                agm.resolve_agm_path("relativo/agm.exe")
            with self.assertRaises(ValueError):
                agm.resolve_agm_path(str(self.dir / "powershell.exe"))
            self.assertEqual(agm.resolve_agm_path(str(self.dir / "AGM.EXE")).name, "AGM.EXE")

    def test_sem_vazamento_de_stderr_ou_segredo(self):
        self.behave(**{"*": {"json": _doc(_acct("a@x.com", [_model("m", 1)]))}})
        ok = agm.collect(self.cfg(), None)
        self.behave(**{"*": {"exit": 1}})
        falha = agm.collect(self.cfg(), None)
        self.behave(**{"*": {"stdout": "refresh_token=abc123 nao-json"}})
        lixo = agm.collect(self.cfg(), None)
        for r in (ok, falha, lixo):
            blob = json.dumps(r)
            self.assertNotIn("SEGREDO", blob)
            self.assertNotIn("abc123", blob)
            self.assertNotIn(str(self.dir), blob)


class IsolamentoTest(FakeAgmBase):
    def test_duas_contas_independentes(self):
        self.behave(**{
            "a@x.com": {"json": _doc(_acct("a@x.com", [_model("m", 10)]))},
            "b@x.com": {"json": _doc(_acct("b@x.com", ok=False, error="auth_expired"))},
        })
        a = agm.collect(self.cfg("a@x.com", id="antigravity_2"), None)
        b = agm.collect(self.cfg("b@x.com", id="antigravity_3"), None)
        self.assertTrue(a["ok"])
        self.assertEqual(b["error"]["code"], "auth_expired")
        self.assertEqual(self.calls(), [["json", "--account", "a@x.com"], ["json", "--account", "b@x.com"]])

    def test_origin_signature_distinta(self):
        base = {"plugin": "antigravity_agm", "id": "antigravity_2", "agm_account": "a@x.com"}
        sigs = {
            origin_signature(base),
            origin_signature({**base, "agm_account": "b@x.com"}),
            origin_signature({**base, "id": "antigravity_3"}),
            origin_signature({**base, "agm_path": r"C:\outro\agm.exe"}),
        }
        self.assertEqual(len(sigs), 4)
        for s in sigs:
            self.assertRegex(s, r"^[0-9a-f]{16}$")  # só hash: não vaza conta nem caminho

    def test_runner_integra_duas_contas(self):
        from collector.runner import run_provider
        from collector.contract import now_utc
        self.behave(**{
            "a@x.com": {"json": _doc(_acct("a@x.com", [_model("m", 10)]))},
            "b@x.com": {"exit": 2},
        })
        a = run_provider(self.cfg("a@x.com", id="antigravity_2"), None, now_utc())
        b = run_provider(self.cfg("b@x.com", id="antigravity_3"), None, now_utc())
        self.assertEqual(a["last_attempt_result"], "success")
        self.assertEqual(a["data"]["quotas"][0]["scope"]["type"], "model")
        self.assertEqual(b["error"]["code"], "provider_unavailable")
        self.assertNotEqual(a["origin_signature"], b["origin_signature"])
        self.assertNotIn("SEGREDO", json.dumps([a, b]))

    def test_registrado(self):
        self.assertIs(get_provider("antigravity_agm"), agm.collect)


if __name__ == "__main__":
    unittest.main()
