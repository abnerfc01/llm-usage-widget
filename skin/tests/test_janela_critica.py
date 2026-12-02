"""Proposta D (janela crítica + pontos) em Lua 5.1 real via Lupa.

Cobre a escolha da janela crítica (empate, janela sem dado, só mensal, uma
janela, janela expirada), os pontos das demais janelas, o marcador de ritmo,
6 contas por página com paginação, hitbox por linha no pitch de 20 px,
erro/defasado, contas monetárias, conta desativada fora do layout, ausência de
sobreposição/estouro horizontal medida com GDI e coerência do SkinHeight.
"""

from __future__ import annotations

import sys
import unittest

from skin.tests.runtime_qa import INI, METERS, Harness, provider, quota, read_source, snapshot

VARIABLES = INI.parent / "@Resources" / "Variables.inc"

ROWS_TOP_Y = 40
ROW_PITCH = 20
ROW_SLOTS = 6
COMPACT_H = ROWS_TOP_Y + ROW_SLOTS * ROW_PITCH + 22  # 182
CELL_X, CELL_W = 165, 105
MUTED = "255,255,255,150"
LVL1, LVL2, LVL3, LVL4, LVL5 = "92,200,140", "190,210,70", "235,170,0", "255,135,50", "255,118,110"


def q5h(pct, **kw):
    return quota(kw.pop("qid", "q5h"), pct=pct, wid="rolling_5h", label="5 horas", duration=18000, **kw)


def qweek(pct, **kw):
    return quota(kw.pop("qid", "qweek"), pct=pct, wid="week", label="Semana", duration=604800, **kw)


def qmonth(pct, **kw):
    return quota(kw.pop("qid", "qmonth"), pct=pct, wid="month", label="Mês", duration=2592000, **kw)


def render(providers, **kw):
    h = Harness(snapshot(providers), **kw)
    h.call("Initialize")
    return h


class CriticalWindowChoiceTests(unittest.TestCase):
    def test_tie_prefers_longer_window(self):
        h = render([provider("a", quotas=[q5h(60), qweek(60)]),
                    provider("b", quotas=[q5h(60), qweek(60), qmonth(60)])])
        self.assertEqual(h.option("Row1Win"), "SEMANA")
        self.assertEqual(h.option("Row1Value"), "60%")
        self.assertTrue(h.visible("Row1Dot1"))
        self.assertFalse(h.visible("Row1Dot2"))
        self.assertEqual(h.option("Row2Win"), "MÊS")
        self.assertTrue(h.visible("Row2Dot1"))
        self.assertTrue(h.visible("Row2Dot2"))

    def test_highest_usage_wins_over_longer_window(self):
        h = render([provider("a", quotas=[q5h(100), qweek(72), qmonth(88)])])
        self.assertEqual(h.option("Row1Win"), "5H")
        self.assertEqual(h.option("Row1Value"), "100%")
        self.assertEqual(h.option("Row1Value", "FontColor"), LVL5)
        # Pontos em ordem canônica das demais (SEMANA, MÊS) com a cor de cada nível
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), LVL3)
        self.assertEqual(h.option("Row1Dot2", "SolidColor"), LVL4)
        self.assertEqual(h.option("Row1Dot1", "X"), "206")
        self.assertEqual(h.option("Row1Dot2", "X"), "213")

    def test_window_without_data_is_ignored(self):
        h = render([provider("a", quotas=[q5h(None), qweek(30)]),
                    provider("b", quotas=[q5h(80), qmonth(20)])])
        self.assertEqual(h.option("Row1Win"), "SEMANA")
        self.assertEqual(h.option("Row1Value"), "30%")
        self.assertFalse(h.visible("Row1Dot1"), "janela null não vira ponto")
        self.assertEqual(h.option("Row2Win"), "5H")
        self.assertTrue(h.visible("Row2Dot1"))
        self.assertEqual(h.option("Row2Dot1", "SolidColor"), LVL1)
        self.assertFalse(h.visible("Row2Dot2"))

    def test_only_monthly(self):
        h = render([provider("copilot", quotas=[qmonth(46)])])
        self.assertEqual(h.option("Row1Win"), "MÊS")
        self.assertEqual(h.option("Row1Value"), "46%")
        self.assertEqual(h.option("Row1Value", "FontColor"), LVL2)
        self.assertFalse(h.visible("Row1Dot1"))
        self.assertFalse(h.visible("Row1Dot2"))

    def test_single_window_bar_uses_full_cell_width(self):
        h = render([provider("claude", quotas=[q5h(35)])])
        self.assertEqual(h.option("Row1Win"), "5H")
        self.assertEqual(h.option("Row1Value"), "35%")
        self.assertEqual(h.option("Row1Track", "W"), str(CELL_W))
        self.assertEqual(h.option("Row1Bar", "W"), str(CELL_W * 35 // 100))
        self.assertEqual(h.option("Row1Bar", "SolidColor"), LVL2)
        self.assertFalse(h.visible("Row1Dot1"))

    def test_bar_width_survives_rerender(self):
        # Regressão: RestoreRowMetrics zerava W da barra a cada re-render (hover/clique).
        h = render([provider("claude", quotas=[q5h(40)])])
        expected = str(CELL_W * 40 // 100)
        self.assertEqual(h.option("Row1Bar", "W"), expected)
        h.call("OnRowClick", 1)
        h.update(30)
        self.assertEqual(h.option("Row1Bar", "W"), expected)

    def test_expired_window_only_wins_when_nothing_active(self):
        past = "2026-11-12T08:00:00Z"
        h = render([provider("a", quotas=[q5h(95, reset=past), qweek(40)]),
                    provider("b", quotas=[q5h(95, reset=past)])])
        self.assertEqual(h.option("Row1Win"), "SEMANA")
        self.assertEqual(h.option("Row1Value"), "40%")
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), MUTED, "janela expirada vira ponto esmaecido")
        self.assertEqual(h.option("Row2Win"), "5H")
        self.assertEqual(h.option("Row2Value"), "…")
        self.assertEqual(h.option("Row2Value", "FontColor"), MUTED)

    def test_drawer_still_lists_every_window(self):
        h = render([provider("opencode", quotas=[q5h(100), qweek(72), qmonth(88)])])
        h.call("OnRowClick", 1)
        self.assertEqual(h.option("DrawerWin1Val"), "100%")
        self.assertEqual(h.option("DrawerWin2Val"), "72%")
        self.assertEqual(h.option("DrawerWin3Val"), "88%")
        for meter in ("DrawerWin1Val", "DrawerWin2Val", "DrawerWin3Val"):
            self.assertTrue(h.visible(meter), meter)
        tip = h.option("Row1Hitbox", "ToolTipText") or ""
        self.assertIn("5H 100% · SEMANA 72% · MÊS 88%", tip)


class PaceMarkerTests(unittest.TestCase):
    def test_pace_marker_at_elapsed_fraction(self):
        q = q5h(60, reset="2026-11-12T10:00:00Z")
        q["window"]["starts_at"] = "2026-11-12T05:00:00Z"  # agora 09:00 -> 80% do tempo
        h = render([provider("codex", quotas=[q])])
        self.assertTrue(h.visible("Row1Pace"))
        self.assertEqual(h.option("Row1Pace", "X"), str(CELL_X + round(CELL_W * 0.8)))
        self.assertEqual(int(h.option("Row1Pace", "Y")), ROWS_TOP_Y + 12)

    def test_pace_marker_hidden_without_start_or_when_stale(self):
        h = render([provider("codex", quotas=[q5h(60)])])
        self.assertFalse(h.visible("Row1Pace"), "sem starts_at não há ritmo")
        q = q5h(60, reset="2026-11-12T10:00:00Z")
        q["window"]["starts_at"] = "2026-11-12T05:00:00Z"
        h = render([provider("codex", quotas=[q], freshness="stale")])
        self.assertFalse(h.visible("Row1Pace"), "conta defasada não mostra ritmo")


class PaginationAndHitboxTests(unittest.TestCase):
    def setUp(self):
        self.providers_7 = [provider(f"prov_{i}", quotas=[q5h(10 * i)]) for i in range(1, 8)]

    def test_six_accounts_on_page_one_and_pagination(self):
        h = render(self.providers_7)
        self.assertEqual(h.option("MeterPageText"), "1 / 2")
        for i in range(1, 7):
            self.assertTrue(h.visible(f"Row{i}Name"), i)
            self.assertEqual(h.option(f"Row{i}Name"), f"prov_{i}")
        self.assertEqual(h.height(), COMPACT_H)
        h.call("NextPage")
        self.assertEqual(h.option("MeterPageText"), "2 / 2")
        self.assertEqual(h.option("Row1Name"), "prov_7")
        for i in range(2, 7):
            self.assertFalse(h.visible(f"Row{i}Name"), i)
        self.assertEqual(h.height(), COMPACT_H, "altura não muda entre páginas")

    def test_six_accounts_fit_one_page(self):
        h = render(self.providers_7[:6])
        self.assertEqual(h.option("MeterPageText"), "1 / 1")
        self.assertTrue(h.visible("Row6Name"))

    def test_hitbox_follows_row_pitch(self):
        h = render(self.providers_7)
        prev_bottom = None
        for i in range(1, 7):
            top = ROWS_TOP_Y + (i - 1) * ROW_PITCH
            y, hh = int(h.option(f"Row{i}Hitbox", "Y")), int(h.option(f"Row{i}Hitbox", "H"))
            self.assertEqual((y, hh), (top - 3, ROW_PITCH), i)
            if prev_bottom is not None:
                self.assertEqual(y, prev_bottom, f"hitbox {i} deve encostar na anterior sem sobrepor")
            prev_bottom = y + hh
            # Hitbox cobre nome, valor e barra da própria linha
            for meter in ("Name", "Value", "Bar", "Icon"):
                my = int(h.option(f"Row{i}{meter}", "Y"))
                mh = int(h.option(f"Row{i}{meter}", "H"))
                self.assertGreaterEqual(my, y, (i, meter))
                self.assertLessEqual(my + mh, y + hh, (i, meter))
        self.assertLessEqual(prev_bottom, int(h.option("FooterSeparator", "Y")))

    def test_hover_and_click_map_slot_to_account_on_each_page(self):
        h = render(self.providers_7)
        h.call("OnRowMouseEnter", 6)
        h.update(8)
        self.assertEqual(h.option("DrawerTitle"), "PROV_6")
        h.call("OnSkinMouseLeave")
        h.update(9)
        h.call("NextPage")
        h.call("OnRowClick", 1)
        self.assertEqual(h.option("DrawerTitle"), "PROV_7")
        self.assertTrue(h.visible("Row1Marker"))


class StatesTests(unittest.TestCase):
    def test_login_expired_without_cache(self):
        p = provider("cursor", quotas=[], error={"code": "auth_expired"})
        p["data"] = None
        h = render([p])
        self.assertTrue(h.visible("Row1ErrorText"))
        self.assertEqual(h.option("Row1ErrorText"), "! Login expirado")
        for meter in ("Row1Value", "Row1Win", "Row1Track", "Row1Bar", "Row1Dot1", "Row1Dot2", "Row1Pace"):
            self.assertFalse(h.visible(meter), meter)
        self.assertIn("Login expirado", h.option("Row1Hitbox", "ToolTipText") or "")
        self.assertEqual(h.option("MeterFooterAlert"), "1 alerta")

    def test_stale_account_is_muted_everywhere(self):
        h = render([provider("codex", quotas=[q5h(35), qweek(80)], freshness="stale")])
        self.assertEqual(h.option("Row1Win"), "SEMANA")
        self.assertEqual(h.option("Row1Value", "FontColor"), MUTED)
        self.assertEqual(h.option("Row1Bar", "SolidColor"), MUTED)
        self.assertEqual(h.option("Row1Dot1", "SolidColor"), MUTED)

    def test_extra_quota_suffix_stays_in_name(self):
        h = render([provider("claude", quotas=[q5h(35), quota("x", wid="custom_15h", label="15h", duration=None)])])
        self.assertEqual(h.option("Row1Name"), "claude +1")
        self.assertEqual(h.option("Row1Name", "W"), "125")

    def test_budget_row_shows_month_percent_and_spend(self):
        money = {
            "currency": "USD",
            "spend": [{"amount": "12.40", "period": {"id": "2026-11"}}],
            "budget": {"amount": "20.00", "currency": "USD", "period": {"id": "2026-11"}, "source": "local_config"},
        }
        h = render([provider("anthropic_api", money=money)])
        self.assertEqual(h.option("Row1Win"), "MÊS")
        self.assertEqual(h.option("Row1Value"), "62%")
        self.assertEqual(h.option("Row1Value", "FontColor"), LVL3)
        self.assertTrue(h.visible("Row1Sub"))
        self.assertEqual(h.option("Row1Sub"), "US$ 12,40")
        self.assertEqual(h.option("Row1Bar", "W"), str(CELL_W * 62 // 100))
        self.assertFalse(h.visible("Row1Dot1"))

    def test_metered_balance_uses_whole_cell(self):
        h = render([provider("openrouter", money={"currency": "USD", "balance": "4.20", "spend": []})])
        self.assertEqual(h.option("Row1Value"), "US$ 4.20")
        self.assertEqual(h.option("Row1Value", "W"), str(CELL_W))
        self.assertEqual(h.option("Row1Value", "ClipString"), "1")
        for meter in ("Row1Win", "Row1Bar", "Row1Track", "Row1Sub", "Row1Dot1"):
            self.assertFalse(h.visible(meter), meter)

    def test_disabled_account_is_not_in_layout(self):
        providers = [provider(f"prov_{i}", quotas=[q5h(10)]) for i in range(1, 8)]
        providers[2]["enabled"] = False
        h = render(providers)
        self.assertEqual(h.option("MeterPageText"), "1 / 1")
        names = [h.option(f"Row{i}Name") for i in range(1, 7) if h.visible(f"Row{i}Name")]
        self.assertEqual(len(names), 6)
        self.assertNotIn("prov_3", names)


class SkinHeightTests(unittest.TestCase):
    def test_compact_height_constants_are_coherent(self):
        vars_text = read_source(VARIABLES)
        self.assertIn(f"SkinHeight={COMPACT_H}", vars_text)
        self.assertIn(f"SkinHeightCompact={COMPACT_H}", vars_text)
        self.assertEqual(int(METERS["FooterSeparator"]["Y"]), COMPACT_H - 21)
        self.assertEqual(int(METERS["MeterFooterSnapshot"]["Y"]), COMPACT_H - 17)
        last = METERS[f"Row{ROW_SLOTS}Hitbox"]
        self.assertLessEqual(int(last["Y"]) + int(last["H"]), COMPACT_H - 21)
        h = render([provider("a", quotas=[q5h(10)])])
        self.assertEqual(h.height(), COMPACT_H)
        self.assertEqual(int(h.option("FooterSeparator", "Y")), COMPACT_H - 21)
        self.assertEqual(int(h.option("MeterFooterAlert", "Y")), COMPACT_H - 17)

    def test_drawer_starts_right_below_compact_body(self):
        h = render([provider("a", quotas=[q5h(10), qweek(20), qmonth(30)])], available=600)
        h.call("OnRowClick", 1)
        self.assertEqual(int(h.option("DrawerSeparator", "Y")), COMPACT_H)
        self.assertGreater(int(h.option("DrawerTitle", "Y")), COMPACT_H)
        self.assertGreater(h.height(), COMPACT_H)
        self.assertLessEqual(h.height(), 600)
        self.assertEqual(h.overflowing(h.height()), [])

    def test_rows_fit_by_available_height(self):
        # 40 + n*20 + 22: 82 -> 1 linha, 81 -> recolhido, 181 -> 5 linhas, 182 -> 6
        cases = {81: (34, 0), 82: (82, 1), 181: (162, 5), 182: (182, 6), 400: (182, 6)}
        providers = [provider(f"p{i}", quotas=[q5h(10)]) for i in range(1, 8)]
        for available, (height, rows) in cases.items():
            with self.subTest(available=available):
                h = render(providers, available=available)
                self.assertEqual(h.height(), height)
                self.assertEqual(sum(h.visible(f"Row{i}Name") for i in range(1, 7)), rows)
                self.assertEqual(h.overflowing(available), [])


@unittest.skipUnless(sys.platform == "win32", "medição de glifos usa GDI do Windows")
class HorizontalOverlapTests(unittest.TestCase):
    """Mede o texto real (Trebuchet MS via GDI) de cada meter visível na linha."""

    def scenario(self):
        tight = dict(scope_type="model_group", scope_id="g", scope_label="Grupo")
        money_budget = {
            "currency": "USD",
            "spend": [{"amount": "1234.56", "period": {"id": "2026-11"}}],
            "budget": {"amount": "2000.00", "currency": "USD", "period": {"id": "2026-11"}, "source": "local_config"},
        }
        ag1 = provider("antigravity", quotas=[q5h(42), qweek(63)])
        ag1["display_name"] = "Antigravity — Pessoal"
        ag2 = provider("antigravity_2", quotas=[q5h(85, **tight), qweek(100, qid="w2", **tight)])
        ag2["display_name"] = "Antigravity — Trabalho"
        oc = provider("opencode", quotas=[q5h(100), qweek(72), qmonth(88)])
        oc["display_name"] = "OpenCode Go"
        api = provider("anthropic_api", money=money_budget)
        api["display_name"] = "Anthropic API"
        bal = provider("openrouter", money={"currency": "USD", "balance": "4.20", "spend": []})
        bal["display_name"] = "OpenRouter"
        cur = provider("cursor", quotas=[], error={"code": "auth_expired"})
        cur["data"] = None
        cur["display_name"] = "Cursor"
        return [ag1, ag2, oc, api, bal, cur]

    def test_row_texts_do_not_overlap_or_leave_margins(self):
        from skin.tests.test_layout_margens import measure_trebuchet

        h = render(self.scenario())
        fonts = {"Name": (8, True), "Value": (8, True), "Win": (7, True), "Sub": (7, False), "ErrorText": (7, False)}
        for r in range(1, 7):
            boxes = []
            for suffix, (pt, bold) in fonts.items():
                name = f"Row{r}{suffix}"
                if not h.visible(name) or not (h.option(name) or ""):
                    continue
                opts = h.meters[name]["opts"]
                text = opts["Text"]
                width = measure_trebuchet(text, pt, bold)
                box_w = int(opts.get("W") or width)
                if opts.get("ClipString") == "1" or suffix == "Name":
                    width = min(width, box_w)
                else:
                    self.assertLessEqual(width, box_w, f"{name} '{text}' ({width}px) estoura W={box_w}")
                x = int(opts["X"])
                left, right = (x - width, x) if opts.get("StringAlign", "Left") == "Right" or suffix in ("Value",) else (x, x + width)
                boxes.append((name, left, right))
            for dot in ("Dot1", "Dot2"):
                name = f"Row{r}{dot}"
                if h.visible(name):
                    x = int(h.option(name, "X"))
                    boxes.append((name, x, x + int(h.option(name, "W"))))
            for name, left, right in boxes:
                self.assertGreaterEqual(left, 20, (name, left))
                self.assertLessEqual(right, 270, (name, right))
            boxes.sort(key=lambda b: b[1])
            for (n1, _, r1), (n2, l2, _) in zip(boxes, boxes[1:]):
                self.assertLessEqual(r1, l2, f"linha {r}: {n1} (até {r1}) sobrepõe {n2} (desde {l2})")
        # Nomes completos visíveis sem reticências no cenário de 6 contas
        self.assertEqual(h.option("Row2Name"), "Antigravity — Trabalho")
        self.assertEqual(h.option("Row2Value"), "100%•")


if __name__ == "__main__":
    unittest.main(verbosity=2)
