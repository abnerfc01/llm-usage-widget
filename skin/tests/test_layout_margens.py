import ctypes
import sys
import unittest
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from skin.tests.runtime_qa import (
    INI,
    MAIN,
    METERS,
    Harness,
    provider,
    quota,
    read_source,
    snapshot,
)

VARIABLES = INI.parent / "@Resources" / "Variables.inc"


def measure_trebuchet(text: str, size_pt: int = 8, bold: bool = True) -> int:
    gdi32 = ctypes.windll.gdi32
    user32 = ctypes.windll.user32

    class SIZE(ctypes.Structure):
        _fields_ = [("cx", wintypes.LONG), ("cy", wintypes.LONG)]

    hdc = user32.GetDC(0)
    logpixelsy = gdi32.GetDeviceCaps(hdc, 90)
    height = -int(round(size_pt * logpixelsy / 72.0))
    hfont = gdi32.CreateFontW(height, 0, 0, 0, 700 if bold else 400, 0, 0, 0, 0, 0, 0, 0, 0, "Trebuchet MS")
    old = gdi32.SelectObject(hdc, hfont)
    sz = SIZE()
    gdi32.GetTextExtentPoint32W(hdc, text, len(text), ctypes.byref(sz))
    gdi32.SelectObject(hdc, old)
    gdi32.DeleteObject(hfont)
    user32.ReleaseDC(0, hdc)
    return int(sz.cx)


def measure_trebuchet_bold_8pt(text: str) -> int:
    return measure_trebuchet(text, 8, True)


class LayoutMargensTests(unittest.TestCase):
    def test_utf16_le_bom_preserved_on_skin_files(self):
        for path in (VARIABLES, INI, MAIN):
            with open(path, "rb") as f:
                bom = f.read(2)
            self.assertEqual(bom, b"\xff\xfe", f"{path} deve manter UTF-16 LE com BOM")

    def test_skin_width_290_and_lateral_margins_with_gdi_measurements(self):
        vars_text = read_source(VARIABLES)
        self.assertIn("SkinWidth=290", vars_text)

        # Proposta D: nome ganha +25 px (W=125); uma única célula de janela crítica
        # (rótulo/trilha em X=165, W=105; valor à direita em X=270) substitui as 3 colunas.
        self.assertEqual(METERS["Row1Icon"]["X"], "20")
        self.assertEqual(METERS["Row1Name"]["X"], "35")
        self.assertEqual(METERS["Row1Name"]["W"], "125")
        self.assertEqual(METERS["Row1Win"]["X"], "165")
        self.assertEqual(METERS["Row1Track"]["X"], "165")
        self.assertEqual(METERS["Row1Track"]["W"], "105")
        self.assertEqual(METERS["Row1Value"]["X"], "270")
        self.assertEqual(METERS["Row1ErrorText"]["X"], "270")
        self.assertEqual(METERS["Row1ErrorText"]["W"], "105")
        for legacy in ("MeterCol5H", "MeterColWeek", "MeterColMonth", "Row1Col1Text", "Row1Col3Bar"):
            self.assertNotIn(legacy, METERS, f"{legacy} (layout de 3 colunas) deveria ter sido removido")
        self.assertEqual(METERS["FooterSeparator"]["X"], "20")
        self.assertEqual(METERS["FooterSeparator"]["W"], "250")
        self.assertEqual(METERS["MeterFooterSnapshot"]["X"], "20")
        self.assertEqual(METERS["MeterFooterAlert"]["X"], "270")
        self.assertEqual(METERS["MeterDemoBanner"]["X"], "145")
        self.assertEqual(METERS["DrawerTip"]["X"], "145")

        for w in (1, 2, 3):
            reset = METERS[f"DrawerWin{w}Reset"]
            self.assertEqual(reset["X"], "20")
            self.assertEqual(reset["W"], "250")
            self.assertEqual(reset["ClipString"], "2")

        name_box_w = int(METERS["Row1Name"]["W"])
        name_right = int(METERS["Row1Name"]["X"]) + name_box_w
        self.assertLess(name_right, int(METERS["Row1Win"]["X"]), "nome não pode encostar no rótulo da janela")
        for account_name in ("Claude", "Codex", "Antigravity", "OpenCode Go", "OpenCode Zen", "Cursor", "Anthropic API", "GitHub Copilot",
                             "Antigravity — Pessoal", "Antigravity — Trabalho"):
            px = measure_trebuchet_bold_8pt(account_name)
            self.assertLessEqual(px, name_box_w, f"{account_name} ({px}px) excede Row1Name W={name_box_w}px")

        # Valor "100%•" cabe na caixa do valor e não alcança o último ponto
        value_w = int(METERS["Row1Value"]["W"])
        value_left = int(METERS["Row1Value"]["X"]) - value_w
        pct_px = measure_trebuchet_bold_8pt("100%•")
        self.assertLessEqual(pct_px, value_w, f"'100%•' ({pct_px}px) excede Row1Value W={value_w}px")
        last_dot_right = int(METERS["Row1Dot2"]["X"]) + int(METERS["Row1Dot2"]["W"])
        self.assertLessEqual(last_dot_right, value_left, "pontos invadem a caixa do valor")
        # Rótulo mais largo (SEMANA, 7 pt bold) termina antes do primeiro ponto
        win_px = max(measure_trebuchet(lbl, 7, True) for lbl in ("5H", "SEMANA", "MÊS"))
        self.assertLessEqual(win_px, int(METERS["Row1Win"]["W"]))
        self.assertLess(int(METERS["Row1Win"]["X"]) + win_px, int(METERS["Row1Dot1"]["X"]),
                        "rótulo da janela encosta no primeiro ponto")

        h = Harness(snapshot([provider("codex")]))
        h.call("Initialize")
        self.assertEqual(h.option("Row1Hitbox", "W"), "290")
        self.assertEqual(h.option("Row1Value", "X"), "270")
        self.assertEqual(h.option("Row1Value", "W"), "50")

    def test_long_new_account_name_has_explicit_tooltip_and_no_overlap(self):
        long_name = "Empresa Corporativa Antigravity Ultra Pro"
        p = provider("antigravity", quotas=[
            quota("ag_5h", pct=90, scope_type="model_group", scope_id="g1", scope_label="Claude 4.5", wid="rolling_5h", label="5 horas", duration=18000)
        ])
        p["display_name"] = long_name
        h = Harness(snapshot([p]))
        h.call("Initialize")
        self.assertEqual(h.option("Row1Name", "W"), "125")
        self.assertEqual(h.option("Row1Name", "ToolTipText"), long_name)

        h.call("OnRowClick", 1)
        self.assertEqual(h.option("DrawerTitle", "Text"), long_name.upper())
        self.assertEqual(h.option("DrawerTitle", "W"), "190")
        title_right = int(h.option("DrawerTitle", "X") or METERS["DrawerTitle"]["X"]) + int(h.option("DrawerTitle", "W"))
        age_x = int(METERS["DrawerAge"]["X"])
        self.assertLess(title_right, age_x, "DrawerTitle nao deve invadir DrawerAge")

    def test_synthetic_fixture_and_long_model_group_reset_reflow_without_overlap(self):
        q_5h = quota(
            "ag_5h",
            pct=64,
            scope_type="model_group",
            scope_id="claude_premium_group",
            scope_label="Claude 4.5 Sonnet / Opus / Thinking Extended Pool",
            wid="rolling_5h",
            label="5 horas",
            duration=18000,
        )
        q_week = quota(
            "ag_week",
            pct=42,
            scope_type="model_group",
            scope_id="gemini_pro_group",
            scope_label="Gemini 2.5 Pro / Ultra Experimental Extended Pool",
            wid="week",
            label="Semana",
            duration=604800,
        )
        q_month = quota(
            "ag_month",
            pct=18,
            scope_type="model_group",
            scope_id="antigravity_pool",
            scope_label="Grupo de Modelos Antigravity Estendido Multi-Região",
            wid="month",
            label="Mês",
            duration=2592000,
        )
        extra_models = [
            quota(
                f"m{i}",
                pct=10 + i * 5,
                scope_type="model_group",
                scope_id=f"g{i}",
                scope_label=f"Modelo Grupo {i}",
                wid=f"m_{i}",
                label=f"Modelo {i}",
                duration=18000,
            )
            for i in range(1, 7)
        ]

        p = provider("antigravity", quotas=[q_5h, q_week, q_month] + extra_models)
        h = Harness(snapshot([p]))
        h.call("Initialize")
        h.call("OnRowClick", 1)

        self.assertEqual(h.option("DrawerWin1Reset", "W"), "250")
        self.assertEqual(h.option("DrawerWin2Reset", "W"), "250")
        self.assertEqual(h.option("DrawerWin3Reset", "W"), "250")
        self.assertIn("escopo grupo de modelos", h.option("DrawerWin1Reset", "Text"))

        h1 = int(h.option("DrawerWin1Reset", "H"))
        y1 = int(h.option("DrawerWin1Reset", "Y"))
        y2_lbl = int(h.option("DrawerWin2Label", "Y"))
        self.assertGreater(h1, 12, "Texto longo de reset/escopo deve expandir altura")
        self.assertGreaterEqual(y2_lbl, y1 + h1, "Win2Label nao pode sobrepor Win1Reset")

        h2 = int(h.option("DrawerWin2Reset", "H"))
        y2 = int(h.option("DrawerWin2Reset", "Y"))
        y3_lbl = int(h.option("DrawerWin3Label", "Y"))
        self.assertGreaterEqual(y3_lbl, y2 + h2, "Win3Label nao pode sobrepor Win2Reset")

        h3 = int(h.option("DrawerWin3Reset", "H"))
        y3 = int(h.option("DrawerWin3Reset", "Y"))
        y_scroll = int(h.option("DrawerScrollHeader", "Y"))
        self.assertGreaterEqual(y_scroll, y3 + h3, "ScrollHeader nao pode sobrepor Win3Reset")

        h.call("OnScrollDown")
        self.assertIn("2-5 de", h.option("DrawerScrollHeader", "Text"))

    def test_small_viewport_and_synthetic_fixture_containment(self):
        q_5h = quota(
            "ag_5h",
            pct=80,
            scope_type="model_group",
            scope_id="long_group",
            scope_label="Claude 4.5 Sonnet / Opus / Thinking Extended Pool",
            wid="rolling_5h",
            label="5 horas",
            duration=18000,
        )
        q_week = quota(
            "ag_week",
            pct=55,
            scope_type="model_group",
            scope_id="long_group_wk",
            scope_label="Gemini 2.5 Pro / Ultra Extended Pool Long Name",
            wid="week",
            label="Semana",
            duration=604800,
        )
        extra_models = [
            quota(f"m{i}", pct=20, scope_type="model", scope_id=f"m{i}", scope_label=f"M{i}", wid=f"m_{i}", label=f"M{i}", duration=18000)
            for i in range(1, 5)
        ]
        avail = 360
        p = provider("antigravity", quotas=[q_5h, q_week] + extra_models)
        h = Harness(snapshot([p]), available=avail)
        h.call("Initialize")
        h.call("OnRowClick", 1)
        self.assertTrue(h.visible("DrawerWin1Reset"))
        skin_h = int(h.variables["SkinHeight"])
        self.assertLessEqual(skin_h, avail)
        for name, m in h.meters.items():
            if name.startswith("Drawer") and m["visible"]:
                my = int(m["opts"].get("Y") or 0)
                raw_h = m["opts"].get("H")
                mh = int(raw_h) if raw_h not in (None, "") else 12
                self.assertLessEqual(my + mh, avail, f"{name} ultrapassou viewport ({my}+{mh}>{avail})")

        # Fixture sintético em monitor secundário negativo
        h_syn = Harness(
            None,
            use_fixture=True,
            monitors={1: (0, 0, 1920, 1080), 2: (-1920, 0, 1920, 1040)},
            config_x=-1400,
            config_y=600,
        )
        h_syn.call("Initialize")
        h_syn.call("OnRowClick", 1)
        self.assertLessEqual(int(h_syn.variables["SkinHeight"]), 1040 - 600)


if __name__ == "__main__":
    unittest.main(verbosity=2)
