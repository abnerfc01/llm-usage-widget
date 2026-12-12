"""Antigravity via a ferramenta de terceiros `agm` (somente leitura: `agm json --account <x>`).

Decisão do usuário, com risco aceito (docs/auditoria-agm.md, docs/agm-integracao.md).
O coletor só executa `agm json`; nunca login/switch/import/export. Não lê tokens,
não registra stdout/stderr bruto e só emite códigos de erro seguros.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..config import default_data_dir
from ..contract import parse_iso_strict, safe_error, to_iso
from ..proc_util import hidden_run_kwargs

AGM_TIMEOUT_SECONDS = 25
MAX_STDOUT_BYTES = 1024 * 1024
_ACCOUNT_RE = re.compile(r"[A-Za-z0-9@._+\-]{1,254}")
_ALLOWED_EXE_NAMES = {"agm", "agm.exe"}
# Variáveis herdadas pelo subprocesso: o mínimo para o Windows resolver o perfil do usuário.
_ENV_KEEP = (
    "SYSTEMROOT", "SystemDrive", "WINDIR", "COMSPEC", "PATHEXT", "PATH",
    "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "LOCALAPPDATA", "APPDATA", "TEMP", "TMP",
)
_AGM_ERRORS = {
    "auth_expired": "auth_expired",
    "network": "network",
    "timeout": "timeout",
    "provider_unavailable": "provider_unavailable",
    "invalid_response": "invalid_response",
    "not_found": "missing_credential",
}


def _test_mode_enabled() -> bool:
    return os.environ.get("LLM_USAGE_WIDGET_TEST_MODE", "").lower() in {"1", "true", "yes"}


def default_agm_path() -> str:
    return str(default_data_dir() / "agm" / "bin" / "agm.exe")


def valid_agm_account(value: Any) -> bool:
    return isinstance(value, str) and _ACCOUNT_RE.fullmatch(value) is not None and not value.startswith("-")


def resolve_agm_path(value: Any = None) -> Path:
    """Expande variáveis e valida: caminho absoluto, executável `agm`/`agm.exe`.

    Só em modo de teste (LLM_USAGE_WIDGET_TEST_MODE) o nome do arquivo é livre
    (permite um agm falso .cmd). ValueError se inválido; não verifica existência.
    """
    raw = value if value not in (None, "") else default_agm_path()
    if not isinstance(raw, str):
        raise ValueError("agm_path inválido")
    p = Path(os.path.expandvars(os.path.expanduser(raw.strip())))
    if not p.is_absolute():
        raise ValueError("agm_path deve ser absoluto")
    if p.name.lower() not in _ALLOWED_EXE_NAMES and not _test_mode_enabled():
        raise ValueError("o executável deve se chamar agm ou agm.exe")
    return p


def _minimal_env() -> Dict[str, str]:
    env: Dict[str, str] = {}
    for k, v in os.environ.items():
        if k.upper() in {x.upper() for x in _ENV_KEEP}:
            env[k] = v
    return env


def _fail(code: str) -> Dict[str, Any]:
    return {"ok": False, "error": safe_error(code, code), "data": None}


def _run_agm(exe: Path, account: str, timeout: float) -> Tuple[Optional[bytes], Optional[str]]:
    try:
        proc = subprocess.run(
            [str(exe), "json", "--account", account],
            shell=False,
            capture_output=True,
            timeout=timeout,
            env=_minimal_env(),
            cwd=tempfile.gettempdir(),
            stdin=subprocess.DEVNULL,
            **hidden_run_kwargs(),
        )
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except (FileNotFoundError, PermissionError):
        return None, "missing_credential"
    except Exception:
        return None, "provider_unavailable"
    if proc.returncode != 0:
        return None, "provider_unavailable"  # stderr descartado de propósito
    if len(proc.stdout) > MAX_STDOUT_BYTES:
        return None, "invalid_response"
    return proc.stdout, None


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40]


def _num01(v: Any) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return float(min(100.0, max(0.0, v)))


def _parse_models(models: Any) -> Optional[List[Dict[str, Any]]]:
    if not isinstance(models, list):
        return None
    out: List[Dict[str, Any]] = []
    for m in models:
        if not isinstance(m, dict):
            return None
        mid, label = m.get("id"), m.get("label")
        if not isinstance(mid, str) or not mid.strip():
            return None
        used = _num01(m.get("used_percent"))
        if used is None:
            return None
        reset = m.get("reset_at")
        reset_iso: Optional[str] = None
        if reset is not None:
            dt = parse_iso_strict(reset) if isinstance(reset, str) else None
            if dt is None:
                return None
            reset_iso = to_iso(dt)
        out.append({
            "id": mid.strip(),
            "label": label.strip() if isinstance(label, str) and label.strip() else mid.strip(),
            "used": used,
            "reset": reset_iso,
        })
    return out


def map_models(models: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Modelos -> cotas do contrato do coletor.

    Modelos com o mesmo used_percent E o mesmo reset_at formam um escopo `model_group`
    (como as cotas por grupo do Antigravity direto); modelo isolado vira escopo `model`.
    O agm não informa duração da janela: usa-se a janela genérica `quota`/"Cota" (sem
    duration_seconds), igual a buckets sem janela explícita no coletor direto. Id do
    grupo = slug do menor id de modelo do grupo (estável enquanto o agrupamento não muda).
    """
    buckets: Dict[Tuple[float, Optional[str]], List[Dict[str, Any]]] = {}
    for m in models:
        buckets.setdefault((round(m["used"], 2), m["reset"]), []).append(m)
    groups = sorted(buckets.items(), key=lambda kv: min(x["id"] for x in kv[1]))
    quotas: List[Dict[str, Any]] = []
    seen: set = set()
    for (used, reset), members in groups:
        members = sorted(members, key=lambda x: x["id"])
        base = _slug(members[0]["id"]) or "model"
        gid, n = base, 2
        while gid in seen:
            gid, n = f"{base}_{n}", n + 1
        seen.add(gid)
        if len(members) == 1:
            scope = {"type": "model", "id": gid, "label": members[0]["label"]}
        else:
            label = f"{members[0]['label']} +{len(members) - 1}"
            scope = {"type": "model_group", "id": gid, "label": label}
        window: Dict[str, Any] = {"id": "quota", "label": "Cota"}
        if reset:
            window["reset_at"] = reset
        quotas.append({"id": f"{gid}_quota", "scope": scope, "window": window, "used_percent": used})
    return {"quotas": quotas}


def _pick_account(accounts: Any, wanted: str) -> Optional[Dict[str, Any]]:
    if not isinstance(accounts, list) or not all(isinstance(a, dict) for a in accounts):
        return None
    w = wanted.lower()
    for a in accounts:
        if str(a.get("email") or "").lower() == w or str(a.get("alias") or "").lower() == w:
            return a
    return accounts[0] if len(accounts) == 1 else None


def _collect(cfg: Dict[str, Any], timeout: float) -> Dict[str, Any]:
    account = cfg.get("agm_account")
    if not valid_agm_account(account):
        return _fail("missing_credential")
    try:
        exe = resolve_agm_path(cfg.get("agm_path"))
    except ValueError:
        return _fail("missing_credential")
    if not exe.is_file():
        return _fail("missing_credential")

    raw, err = _run_agm(exe, account, timeout)
    if err or raw is None:
        return _fail(err or "provider_unavailable")
    try:
        obj = json.loads(raw.decode("utf-8-sig"))
    except Exception:
        return _fail("invalid_response")
    if not isinstance(obj, dict) or obj.get("schema") != 1:
        return _fail("invalid_response")
    acc = _pick_account(obj.get("accounts"), account)
    if acc is None or not isinstance(acc.get("ok"), bool):
        return _fail("invalid_response")
    if not acc["ok"]:
        return _fail(_AGM_ERRORS.get(acc.get("error"), "invalid_response"))
    models = _parse_models(acc.get("models"))
    if not models:
        return {"ok": False, "error": safe_error("invalid_response", "unrecognized_usage_response"), "data": None}
    return {"ok": True, "kind": "quota", "data": map_models(models)}


def collect(cfg: Dict[str, Any], previous: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    try:
        return _collect(cfg, AGM_TIMEOUT_SECONDS)
    except Exception:
        return _fail("provider_unavailable")
