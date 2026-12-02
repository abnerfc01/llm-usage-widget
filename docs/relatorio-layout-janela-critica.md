# Relatório — Layout "Janela crítica + pontos" (Proposta D, Cenário 2)

Branch `feat/layout-janela-critica` · sem commit/push (fica com o coordenador).
Detalhes de geometria e regras: [layout-janela-critica.md](layout-janela-critica.md).

## Arquivos alterados

| Arquivo | Mudança |
| --- | --- |
| `skin/LLMUsage.ini` (UTF-16 LE + BOM, quebras preservadas) | Removidos `MeterCol5H/Week/Month` e os meters `RowNCol1..3*`. Pool de 6 linhas gerado a partir de constantes (Hitbox, Marker, Icon, Name, ErrorText, Win, Dot1, Dot2, Sub, Value, Track, Bar, Pace). Rodapé em 161/165. |
| `skin/@Resources/Scripts/main.lua` (UTF-16 LE + BOM, 2 linhas CRLF originais preservadas) | Constantes de geometria + `CompactHeightFor`; `PickCriticalWindow`; render da linha com janela crítica, pontos, ritmo, orçamento, saldo e erro; `UpdateLayoutBounds` por fórmula (até 6 linhas); gaveta deslocada por `drawerDy`; `RestoreRowMetrics` preserva a largura animada das barras. |
| `skin/@Resources/Variables.inc` (UTF-16 LE + BOM) | `SkinHeight`/`SkinHeightCompact` 186 → 182. |
| `skin/tests/test_janela_critica.py` | **Novo** (24 testes). |
| `skin/tests/runtime_qa.py`, `test_live_geometry.py`, `test_layout_margens.py`, `test_model_only.py`, `test_disabled_accounts.py`, `test_skin_logic.py` | Asserts atualizados (lista abaixo). |
| `docs/layout-janela-critica.md`, este relatório | Novos. |

## Decisões

1. **Empate** → janela mais longa (MÊS > SEMANA > 5H), como na proposta. **Janela expirada** só é crítica se não houver outra ativa (o valor dela é "…" e vai zerar).
2. **Pontos em X=206**, não 203: "SEMANA" mede 38 px (GDI, 7 pt bold) e encostaria no ponto.
3. **Gasto de orçamento continua visível** em 7 pt (`RowNSub`, X≤240) — a proposta o omitia; mantive para não perder informação monetária. Percentual + barra seguem a proposta (rótulo MÊS).
4. **Marcador de ritmo** é novo nas linhas (não existia no skin atual): só aparece com `starts_at` e `reset_at` válidos, janela ativa e conta fresca.
5. **Defasado** mantém a cor esmaecida atual; barra tracejada e sufixo "· 3 h" do mock não foram feitos (sem traço nativo em meter Image).
6. **Gaveta** não mudou de conteúdo; coordenadas de projeto continuam ancoradas em 186 e são deslocadas por `drawerDy = altura compacta − 186` (−4), evitando reescrever ~60 números.
7. **Linhas por altura**: `floor((disponível − 62)/20)`, máx. 6. Mudança de comportamento: 1 linha agora cabe com 82 px (antes 92); 150 px mostram 4 linhas (antes 3).
8. **Correção de bug pré-existente** (confirmada no HEAD via harness): qualquer re-render (hover/clique/página) zerava a largura das barras da linha (`W=0`) e elas não voltavam até mudar o valor. Agora `RestoreRowMetrics` usa o estado da animação. Teste `test_bar_width_survives_rerender`.

## Asserts alterados (conscientemente)

- **Nome de meter** `RowNCol1Text`/`Col3Text` → `RowNValue`; `Row1Col1Bar` → `Row1Bar` (runtime_qa, test_disabled_accounts, test_model_only, test_live_geometry). Semântica igual: valor exibido na linha.
- **Tooltip do gasto** `Row1Col1Text` → `Row1Sub` (+ checagem de que `Row1Value` também cita o período): `test_budget_matching_period_shows_specific_month_label`, `test_budget_specific_month_derived_from_period_id`, `test_budget_period_label_novembro`.
- `test_old_budget_percent_is_cleared…`: `assertFalse(visible Col3Text)` → valor ≠ 62% e `Row1Win`/`Row1Bar` ocultos (a célula passa a mostrar o saldo).
- `test_metered_without_budget…`: busca em 3 colunas → `Row1Value` contém `4.20` e W=105.
- `test_polling_refresh_and_hover_click_scroll`: a linha agora mostra a crítica (SEMANA 50%• dos modelos); o 5H 20% do polling é verificado na gaveta e na dica.
- `test_model_only`: 5H/SEMANA/MÊS em colunas → janela crítica + pontos + dica da linha (ex.: SEMANA 40%• com ponto 5H; MÊS 75%• com pontos de cor própria).
- **Altura** 186 → 182 (harness, `test_move_without_refresh…`, `test_negative_monitor…`, test_live_geometry); **150 px** 3 linhas/136 → 4 linhas/142; **paginação 8 contas** 5/página → 6/página (`prov_6` → `prov_7`, 150 px "2 / 3" → "2 / 2").
- `test_layout_margens`: `Row1Name W` 100 → 125; posições das 3 colunas → Win/Track/Value; novos asserts medidos (nome < rótulo, "SEMANA" < 1º ponto, "100%•" ≤ W do valor, pontos < valor, ausência dos meters legados).
- `test_skin_logic` (espelho Python da geometria): tabela de limiares → fórmula; 100 px 92 → 82; 150 px 3/140 → 4/142; tela cheia 5/186 → 6/182.

## Saída dos testes

```
python -m unittest skin.tests.test_skin_logic skin.tests.test_live_geometry skin.tests.test_model_only \
  skin.tests.test_layout_margens skin.tests.test_disabled_accounts skin.tests.test_icon_fallback skin.tests.test_janela_critica
Ran 55 tests — OK        (31 do baseline + 24 novos)

python -m unittest skin.tests.runtime_qa
Ran 36 tests — OK

python -m unittest discover -s tests -t .
Ran 73 tests — OK        (inalterado)
```

## Riscos

- Medidas de glifo vêm da GDI; o Rainmeter desenha com GDI+/`AccurateText=1` e pode diferir ±1–2 px. Folgas mínimas: valor↔ponto 3 px, rótulo↔ponto 3 px, nome↔rótulo 5 px.
- `RowNSub` com gastos ≥ US$ 1.000 é cortado com reticências (W=52); valor completo na dica e na gaveta.
- Perda de comparação 5H × SEMANA de relance (inerente à proposta D); depende de dica/gaveta.
- Ordem de `!ShowMeterGroup` seguido de `!HideMeter` na mesma passada: igual ao padrão existente, mas sem confirmação visual de flicker no Rainmeter.

## Não validado no Rainmeter real

**Nada desta mudança foi executado no Rainmeter.** A validação foi apenas offline: Lua 5.1 real via Lupa (harness `runtime_qa`) e medição de texto via GDI do Windows. O Rainmeter 4.5.28 está instalado e em execução nesta máquina, mas a validação nativa exige ativar/mover a cópia `LLMUsage-Validation` no desktop do usuário, fora do escopo de arquivos desta tarefa. Pendente: capturas do Cenário 2 (6 contas), hover/clique nas 6 hitboxes, gaveta abaixo de 182 px, viewport de 150/50 px, marcador de ritmo e pontos com cor real.
