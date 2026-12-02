"""Fallback de ícone: contas extras (id_<n>) herdam o ícone do id base."""
from __future__ import annotations

import unittest

from skin.tests.runtime_qa import FAKE_RESOURCES, Harness, provider, quota, snapshot

ICONS_DIR = FAKE_RESOURCES + "Icons\\"


class IconHarness(Harness):
    """Harness em que apenas os ícones listados existem no disco simulado."""

    def __init__(self, text, existing_icons):
        self.existing_icons = {ICONS_DIR + name for name in existing_icons}
        super().__init__(text)

    def open_file(self, path, mode="r"):
        path = str(path)
        if path in self.existing_icons:
            self.opened.append(path)
            file_table = self.lua.table()
            file_table.read = lambda *_args: ""
            file_table.close = lambda *_args: None
            return file_table
        return super().open_file(path, mode)


ICONS = ["antigravity.png", "claude.png", "codex.png", "default.png"]


class IconFallbackTests(unittest.TestCase):
    def _icons_for(self, ids):
        h = IconHarness(snapshot([provider(pid, quotas=[quota(pct=10)]) for pid in ids]), ICONS)
        h.call("Initialize")
        return [h.option(f"Row{i}Icon", "ImageName") for i in range(1, len(ids) + 1)]

    def test_conta_extra_usa_icone_do_id_base(self):
        icons = self._icons_for(["antigravity", "antigravity_2", "antigravity_13"])
        self.assertEqual(icons, [ICONS_DIR + "antigravity.png"] * 3)

    def test_id_desconhecido_usa_default(self):
        icons = self._icons_for(["desconhecido", "desconhecido_2"])
        self.assertEqual(icons, [ICONS_DIR + "default.png"] * 2)

    def test_arquivo_proprio_tem_prioridade_e_sufixo_nao_numerico_nao_herda(self):
        h = IconHarness(snapshot([provider("codex_2", quotas=[quota()]),
                                  provider("claude_x", quotas=[quota()])]),
                        ICONS + ["codex_2.png"])
        h.call("Initialize")
        self.assertEqual(h.option("Row1Icon", "ImageName"), ICONS_DIR + "codex_2.png")
        self.assertEqual(h.option("Row2Icon", "ImageName"), ICONS_DIR + "default.png")


if __name__ == "__main__":
    unittest.main()
