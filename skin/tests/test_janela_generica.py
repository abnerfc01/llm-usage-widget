"""Janelas genéricas ("Cota", sem duração) na linha compacta — Lua 5.1 real via Lupa.

O plugin antigravity_agm publica cotas com window = {"id": "quota", "label": "Cota"}
(sem duration_seconds) e escopo model/model_group. Antes desta mudança uma conta só com
essas cotas ficava com a célula da janela crítica vazia. Regra travada aqui:

- a cota genérica disputa a janela crítica por uso com 5H/SEMANA/MÊS;
- rótulo curto "COTA", valor com "•" quando o escopo é modelo/grupo, barra na cor do nível;
- empate de uso: janela real (MÊS > SEMANA > 5H) vence a genérica; entre genéricas, a
  primeira do snapshot;
- pontos: janelas reais em ordem canônica e depois genéricas por uso decrescente (máx. 2);
- dica da linha lista todas as cotas genéricas com escopo e reset;
- janela "other" que não é id "quota" (ex.: "15h") continua só na gaveta.
"""

from __future__ import annotations

import sys
import unittest

from collector.providers.antigravity_agm import _parse_models, map_models
from skin.tests.runtime_qa import Harness, provider, quota, snapshot
from skin.tests.test_janela_critica import (
    CELL_W, LVL1, LVL2, LVL3, LVL4, LVL5, MUTED, q5h, qmonth, qweek,
)

RESET_5H = "2026-11-12T14:00:00Z"  # agora = 09:00 UTC -> "reinicia em 5h"
PAST = "2026-11-12T08:00:00Z"


def gq(qid, pct, scope_type="model", label="Modelo", reset=None):
    return quota(qid, pct=pct, scope_type=scope_type, scope_id=qid, scope_label=label,
                 wid="quota", label="Cota", duration=None, reset=reset)


def three_generic():
    return [gq("gemini_3_pro", 85, "model_group", "Gemini 3 Pro +1", RESET_5H),
            gq("claude_sonnet", 40, "model", "Claude Sonnet"),
            gq("gpt", 10, "model", "GPT")]


def render(providers):
    h = Harness(snapshot(providers))
    h.call("Initialize")
    return h


def all_texts(h):
    out = []
    for name, meter in h.meters.items():
        opts = meter["opts"]
        for key in ("Text", "ToolTipText"):
            val = opts.get(key)
            if isinstance(val, str):
                out.append((name, key, val))
    return out


class GenericOnlyTests(unittest.TestCase):
    def test_generic_only_account_shows_critical_cota(self):
        h = render([provider("antigravity_2", quotas=three_generic())])
        self.assertTrue(h.visible("Row1Win"))
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertTrue(h.visible("Row1Value"))
        self.assertEqual(h.option("Row1Value"), "85%•")
        self.assertEqual(h.option("Row1Value", "FontColor"), LVL4)
        self.assertTrue(h.visible("Row1Track"))
        self.assertTrue(h.visible("Row1Bar"))
        self.assertEqual(h.option("Row1Bar", "W"), str(CELL_W * 85 // 100))
        self.assertEqual(h.option("Row1Bar", "SolidColor"), LVL4)
        self.assertIn("grupo de modelos: Gemini 3 Pro +1", h.option("Row1Value", "ToolTipText"))
        self.assertTrue(h.option("Row1Value", "ToolTipText").startswith("Cota "))
        # Demais cotas viram pontos por uso decrescente (40% depois 10%)
        self.assertTrue(h.visible("Row1Dot1"))
        self.assertTrue(h.visible("Row1Dot2"))
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL2)
        self.assertEqual(h.option("Row1Dot2", "SolidColor"), LVL1)
        self.assertEqual(h.option("Row1Dot1", "X"), "206")
        self.assertEqual(h.option("Row1Dot2", "X"), "213")
        self.assertFalse(h.visible("Row1Pace"), "sem starts_at não há marcador de ritmo")
        self.assertFalse(h.visible("Row1ErrorText"))
        # Nome sem sufixo "+N": cotas de modelo não são extras de conta
        self.assertEqual(h.option("Row1Name"), "antigravity_2")

    def test_row_tooltip_lists_every_quota_with_scope_and_reset(self):
        h = render([provider("antigravity_2", quotas=three_generic())])
        self.assertEqual(
            h.option("Row1Hitbox", "ToolTipText"),
            "antigravity_2 — COTA 85% (grupo de modelos: Gemini 3 Pro +1, reinicia em 5h)"
            " · COTA 40% (modelo: Claude Sonnet, reset não informado)"
            " · COTA 10% (modelo: GPT, reset não informado)")

    def test_order_in_snapshot_does_not_matter(self):
        qs = list(reversed(three_generic()))
        h = render([provider("antigravity_2", quotas=qs)])
        self.assertEqual(h.option("Row1Value"), "85%•")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL2)
        self.assertEqual(h.option("Row1Dot2", "SolidColor"), LVL1)
        self.assertIn("COTA 85% (grupo de modelos: Gemini 3 Pro +1, reinicia em 5h) · COTA 40%",
                      h.option("Row1Hitbox", "ToolTipText"))

    def test_more_than_three_generic_caps_dots_at_two(self):
        qs = three_generic() + [gq("o3", 60, "model", "o3")]
        h = render([provider("antigravity_2", quotas=qs)])
        self.assertEqual(h.option("Row1Value"), "85%•")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL3)  # 60%
        self.assertEqual(h.option("Row1Dot2", "SolidColor"), LVL2)  # 40%
        self.assertEqual(h.option("Row1Hitbox", "ToolTipText").count("COTA "), 4)

    def test_drawer_lists_generic_quotas_without_nil(self):
        h = render([provider("antigravity_2", quotas=three_generic())])
        h.call("OnRowClick", 1)
        self.assertEqual(h.option("DrawerScrollHeader"), "DETALHES E MODELOS (3)")
        expected = [("Gemini 3 Pro +1", "85%", "reinicia em 5h"),
                    ("Claude Sonnet", "40%", "reset não informado"),
                    ("GPT", "10%", "reset não informado")]
        for s, (name, val, sub) in enumerate(expected, start=1):
            self.assertEqual(h.option(f"DrawerSlot{s}Name"), name)
            self.assertEqual(h.option(f"DrawerSlot{s}Tag"), "Cota")
            self.assertEqual(h.option(f"DrawerSlot{s}Val"), val)
            self.assertEqual(h.option(f"DrawerSlot{s}Sub"), sub)
        # Janelas fixas 5H/SEMANA/MÊS da gaveta ficam vazias ("—"), não "nil"
        for name, key, val in all_texts(h):
            self.assertNotIn("nil", val, (name, key))
        self.assertEqual(h.unknown, [])

    def test_real_agm_mapping_end_to_end(self):
        models = _parse_models([
            {"id": "gemini-3-pro-high", "label": "Gemini 3 Pro", "used_percent": 85, "reset_at": RESET_5H},
            {"id": "gemini-3-pro-low", "label": "Gemini 3 Pro Low", "used_percent": 85, "reset_at": RESET_5H},
            {"id": "claude-sonnet", "label": "Claude Sonnet", "used_percent": 40},
            {"id": "gpt-oss", "label": "GPT", "used_percent": 10},
        ])
        data = map_models(models)
        p = provider("antigravity_2", quotas=data["quotas"])
        p["display_name"] = "Antigravity — Trabalho"
        h = render([p])
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertEqual(h.option("Row1Value"), "85%•")
        tip = h.option("Row1Hitbox", "ToolTipText")
        self.assertIn("COTA 85% (grupo de modelos: Gemini 3 Pro +1, reinicia em 5h)", tip)
        self.assertIn("COTA 40% (modelo: Claude Sonnet, reset não informado)", tip)
        self.assertIn("COTA 10% (modelo: GPT, reset não informado)", tip)


class GenericMixedWithRealWindowTests(unittest.TestCase):
    def test_generic_beats_lower_5h(self):
        h = render([provider("ag", quotas=[q5h(60), gq("g", 85, "model_group", "Gemini 3 Pro +1", RESET_5H)])])
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertEqual(h.option("Row1Value"), "85%•")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL3, "5H vira ponto")
        self.assertFalse(h.visible("Row1Dot2"))
        self.assertEqual(h.option("Row1Hitbox", "ToolTipText"),
                         "ag — 5H 60% · COTA 85% (grupo de modelos: Gemini 3 Pro +1, reinicia em 5h)")

    def test_higher_5h_beats_generic(self):
        h = render([provider("ag", quotas=[q5h(92), gq("g", 85, "model", "Claude Sonnet")])])
        self.assertEqual(h.option("Row1Win"), "5H")
        self.assertEqual(h.option("Row1Value"), "92%")
        self.assertEqual(h.option("Row1Value", "FontColor"), LVL5)
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL4, "cota genérica vira ponto")
        self.assertFalse(h.visible("Row1Dot2"))

    def test_real_windows_keep_canonical_dot_order_before_generic(self):
        h = render([provider("ag", quotas=[q5h(20), qweek(55), qmonth(95), gq("g", 80, "model", "GPT")])])
        self.assertEqual(h.option("Row1Win"), "MÊS")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL1)  # 5H
        self.assertEqual(h.option("Row1Dot2", "SolidColor"), LVL3)  # SEMANA
        tip = h.option("Row1Hitbox", "ToolTipText")
        self.assertTrue(tip.endswith("· COTA 80% (modelo: GPT, reset não informado)"), tip)

    def test_unknown_non_quota_window_stays_in_drawer_only(self):
        other = quota("q15", pct=99, wid="custom_15h", label="15h", duration=None)
        h = render([provider("ag", quotas=[other, q5h(30)])])
        self.assertEqual(h.option("Row1Win"), "5H")
        self.assertEqual(h.option("Row1Value"), "30%")
        self.assertNotIn("COTA", h.option("Row1Hitbox", "ToolTipText"))

    def test_quota_id_with_duration_is_not_generic(self):
        q = quota("qd", pct=99, scope_type="model", scope_label="X", wid="quota", label="Cota", duration=3600)
        h = render([provider("ag", quotas=[q, q5h(30)])])
        self.assertEqual(h.option("Row1Win"), "5H")
        self.assertNotIn("COTA", h.option("Row1Hitbox", "ToolTipText"))


class GenericTieTests(unittest.TestCase):
    def test_tie_with_real_window_prefers_real_window(self):
        h = render([provider("ag", quotas=[gq("g", 50, "model", "GPT"), q5h(50)])])
        self.assertEqual(h.option("Row1Win"), "5H")
        self.assertEqual(h.option("Row1Value"), "50%")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL3)

    def test_tie_between_generics_keeps_snapshot_order(self):
        h = render([provider("ag", quotas=[gq("a", 70, "model", "Alfa"), gq("b", 70, "model", "Beta"),
                                           gq("c", 70, "model", "Gama")])])
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertIn("modelo: Alfa", h.option("Row1Value", "ToolTipText"))
        tip = h.option("Row1Hitbox", "ToolTipText")
        self.assertLess(tip.index("Alfa"), tip.index("Beta"))
        self.assertLess(tip.index("Beta"), tip.index("Gama"))
        self.assertTrue(h.visible("Row1Dot2"))


class GenericResetTests(unittest.TestCase):
    def test_without_reset_at(self):
        h = render([provider("ag", quotas=[gq("g", 33, "model", "GPT")])])
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertEqual(h.option("Row1Value"), "33%•")
        self.assertFalse(h.visible("Row1Dot1"))
        self.assertFalse(h.visible("Row1Pace"))
        self.assertEqual(h.option("Row1Hitbox", "ToolTipText"),
                         "ag — COTA 33% (modelo: GPT, reset não informado)")
        h.call("OnRowClick", 1)
        self.assertEqual(h.option("DrawerSlot1Sub"), "reset não informado")

    def test_reset_in_past_only_wins_when_nothing_active(self):
        h = render([provider("a", quotas=[gq("x", 95, "model", "Expirado", PAST), gq("y", 30, "model", "Ativo")]),
                    provider("b", quotas=[gq("x", 95, "model", "Expirado", PAST)])])
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertEqual(h.option("Row1Value"), "30%•")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), MUTED, "cota expirada vira ponto esmaecido")
        self.assertIn("COTA atualizando (modelo: Expirado)", h.option("Row1Hitbox", "ToolTipText"))
        self.assertEqual(h.option("Row2Win"), "COTA")
        self.assertEqual(h.option("Row2Value"), "…•")
        self.assertEqual(h.option("Row2Value", "FontColor"), MUTED)
        self.assertEqual(h.option("Row2Bar", "W"), "0")
        h.call("OnRowClick", 2)
        self.assertEqual(h.option("DrawerSlot1Val"), "…")
        self.assertEqual(h.option("DrawerSlot1Sub"), "atualizando…")

    def test_stale_generic_is_muted(self):
        h = render([provider("ag", quotas=three_generic(), freshness="stale")])
        self.assertEqual(h.option("Row1Value"), "85%•")
        self.assertEqual(h.option("Row1Value", "FontColor"), MUTED)
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), MUTED)
        self.assertEqual(h.option("Row1Dot2", "SolidColor"), MUTED)

    def test_null_generic_is_ignored(self):
        h = render([provider("ag", quotas=[gq("n", None, "model", "Nulo"), gq("g", 12, "model", "GPT")])])
        self.assertEqual(h.option("Row1Value"), "12%•")
        self.assertFalse(h.visible("Row1Dot1"))
        self.assertNotIn("Nulo", h.option("Row1Hitbox", "ToolTipText"))


class GenericLongNameTests(unittest.TestCase):
    LONG = "Gemini 3 Pro High Thinking Preview Experimental +4"

    def test_long_group_name_stays_in_tooltips(self):
        h = render([provider("antigravity_2", quotas=[gq("g", 100, "model_group", self.LONG, RESET_5H)])])
        self.assertEqual(h.option("Row1Win"), "COTA")
        self.assertEqual(h.option("Row1Value"), "100%•")
        self.assertIn(self.LONG, h.option("Row1Value", "ToolTipText"))
        self.assertIn(self.LONG, h.option("Row1Hitbox", "ToolTipText"))
        h.call("OnRowClick", 1)
        self.assertEqual(h.option("DrawerSlot1Name"), self.LONG)
        self.assertEqual(h.option("DrawerSlot1Name", "ClipString"), "1")

    @unittest.skipUnless(sys.platform == "win32", "medição de glifos usa GDI do Windows")
    def test_cota_row_fits_without_overlap(self):
        from skin.tests.test_layout_margens import measure_trebuchet

        p = provider("antigravity_2", quotas=[gq("g", 100, "model_group", self.LONG, RESET_5H),
                                              gq("c", 40, "model", "Claude Sonnet"), gq("t", 10, "model", "GPT")])
        p["display_name"] = "Antigravity — Trabalho"
        h = render([p])
        self.assertLessEqual(measure_trebuchet("COTA", 7, True), measure_trebuchet("SEMANA", 7, True))
        boxes = []
        for suffix, (pt, bold) in {"Name": (8, True), "Win": (7, True), "Value": (8, True)}.items():
            name = f"Row1{suffix}"
            opts = h.meters[name]["opts"]
            width = measure_trebuchet(opts["Text"], pt, bold)
            box_w = int(opts["W"])
            if suffix == "Name":
                width = min(width, box_w)
            else:
                self.assertLessEqual(width, box_w, f"{name} '{opts['Text']}' estoura W={box_w}")
            x = int(opts["X"])
            boxes.append((name, x - width, x) if suffix == "Value" else (name, x, x + width))
        for dot in ("Dot1", "Dot2"):
            x = int(h.option(f"Row1{dot}", "X"))
            boxes.append((dot, x, x + int(h.option(f"Row1{dot}", "W"))))
        boxes.sort(key=lambda b: b[1])
        for (n1, _, r1), (n2, l2, _) in zip(boxes, boxes[1:]):
            self.assertLessEqual(r1, l2, f"{n1} (até {r1}) sobrepõe {n2} (desde {l2})")
        self.assertLessEqual(boxes[-1][2], 270)


if __name__ == "__main__":
    unittest.main(verbosity=2)
