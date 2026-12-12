"""Auxiliares para subprocessos do coletor em segundo plano."""
from __future__ import annotations

import subprocess
import sys
from typing import Any, Dict


def hidden_run_kwargs() -> Dict[str, Any]:
    """kwargs para subprocess.run/Popen que impedem janela de console visível.

    No Windows: CREATE_NO_WINDOW + STARTUPINFO com SW_HIDE. Fora do Windows: {}.
    Use SOMENTE em chamadas de segundo plano (nunca em fluxos interativos do menu).
    """
    if sys.platform != "win32":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    return {"creationflags": subprocess.CREATE_NO_WINDOW, "startupinfo": si}
