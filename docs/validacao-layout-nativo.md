# Validação Nativa e Offline do Ajuste de Layout (`SkinWidth=290`)

**Data:** 2026-11-13  
**Escopo:** Validação independente (offline + nativa no Rainmeter) do ajuste de layout do `llm-usage-widget` (`SkinWidth=290`, coluna de nome `100px`, drawer `250px`, +10px de margem lateral, `ClipString=2` + `EstimateResetMetrics`).  
**Veredito:** **APROVADO** (`succeeded`).

---

## 1. Hashes SHA-256 Verificados (Staging == `LLMUsage-Validation`)

Todos os arquivos de staging em `D:\code\llm-usage-widget\skin\` foram sincronizados para a cópia isolada `LLMUsage-Validation` (após backup prévio) com correspondência exata de hash:

| Arquivo | SHA-256 |
| --- | --- |
| `LLMUsage.ini` | `D4AEC90A4B111346435C1222FFC3356D4ACE4A9404744F279871C3E8E0116F5E` |
| `@Resources\Scripts\main.lua` | `804718FA42370FC462A2172864182FEC551FC015E25BC984EE71A1769299553D` |
| `@Resources\Scripts\json.lua` | `3287FA1513EB3363AE309E07D4E0107F32F6F67411D27E57EC2020283FE8E1D1` |
| `@Resources\Variables.inc` | `9FF69DB48D620866C43CDC6BAA4A40D3A70B717F2157D06BD42676737A1A358F` |
| `@Resources\Styles.inc` | `3B787A29FF25265710C13AA5F0E35FA8C4468A29786768FE26C56AF558B361B2` |
| `@Resources\Fixtures\snapshot-synthetic.json` | `BADF20ED462EC033BB409DDB8CC92D548058EFAD5F693BF5D3346C8EEE6A87EC` |

---

## 2. Testes Offline (Runtime Lua + Contratos de Layout/Viewport)

Executados com `PYTHONPATH="$env:TEMP\llm-usage-widget-luaqa;D:\code\llm-usage-widget"`:

- `python -B skin/tests/test_layout_margens.py`: **5/5 OK** (`0.050s`)
- `python -B skin/tests/runtime_qa.py`: **36/36 OK** (`0.409s`)
- `python -B -m unittest skin.tests.test_live_geometry skin.tests.test_model_only`: **15/15 OK** (`0.150s`)
- `python -B skin/tests/test_skin_logic.py`: **4/4 OK** (`0.001s`)
- `python -B -m unittest discover -s tests -q`: **63/63 OK** (`4.504s`)

---

## 3. Validação Nativa no Rainmeter (Dados Sintéticos DEMO)

**Ambiente observado:**
- **Rainmeter PID:** `51680` (SessionId `2`)
- **DPI do Sistema:** `96x96`
- **Monitores:**
  - `\\.\DISPLAY1` (secundário): `rect=(1080, 0, 3640, 1080)`, `work=(1080, 40, 3640, 1080)`
  - `\\.\DISPLAY2` (primário): `rect=(0, 0, 1080, 1920)`, `work=(62, 0, 1080, 1920)`
- **Configuração testada:** exclusivamente `LLMUsage-Validation` com `UseSyntheticFixture=1` (banner `DADOS SINTÉTICOS`), snapshot sintético contendo `Antigravity`, `OpenCode Go`, `Claude`, `Codex`, `Cursor`, cotas `100%` com marcador (`•`), `model_group` com resets e nomes longos com caracteres largos `WWWWW`.

### 3.1 Medições Reais de Janela & Capturas Recortadas (`artifacts/layout-qa/`)

| Cenário | Rect Real (`L, T, R, B`) | Dimensões (`W × H`) | Captura | Resultado Visual |
| --- | --- | --- | --- | --- |
| Compacto (`DISPLAY1`) | `(1400, 120, 1691, 307)` | `291 × 187` | `01_compact.png` | Margens laterais +10px equilibradas; `Antigravity` e `OpenCode Go` completos sem tooltip; `85%•` e `100%•` nítidos sem corte. |
| Hover `Antigravity` | `(1400, 120, 1691, 641)` | `291 × 521` | `02_hover_antigravity.png` | Drawer abre normalmente em hover. |
| Fixado `Antigravity` (topo) | `(1400, 120, 1691, 641)` | `291 × 521` | `03_pinned_antigravity_top.png` | `DrawerWin1Reset` / `DrawerWin2Reset` com `WWWWW` quebram em 2 linhas e truncam com `...` sem sobrepor `Semana` nem `DETALHES E MODELOS`. Slot `WWWWW Gemini Ultra Long Name WWWWW` cabe completo em 1 linha (`250px`). |
| Fixado `Antigravity` (scroll) | `(1400, 120, 1691, 641)` | `291 × 521` | `04_pinned_antigravity_scrolled.png` | Scroll (`1-4 de 7` -> `4-7 de 7`) exibe todos os slots restantes (`Claude and GPT models Extended Group`, `Gemini 4 Argon Preview`, `Slot 5 Extra Scrollable Group`) sem sobreposição. |
| Fixado `OpenCode Go` | `(1400, 120, 1691, 619)` | `291 × 499` | `05_pinned_opencode_go.png` | `OPENCODE GO`, `5 horas` (`100%`), `Semana` (`72%`), `Mês` (`88%`) e resets legíveis e alinhados. |
| Viewport baixo `150px` (`Y=930`) | `(1400, 930, 1691, 1067)` | `291 × 137` | `06_low_viewport_150px.png` | Adaptação automática para 3 linhas (`1 / 2`) cabendo no espaço disponível sem vazar da tela. |
| Viewport baixo `50px` (`Y=1030`) | `(1400, 1030, 1691, 1065)` | `291 × 35` | `07_low_viewport_50px.png` | Recolhimento automático para `USO DE IA (recolhido) < 1 / 2 >` (`35px`). |
| Multi-monitor (`DISPLAY2`) | `(200, 200, 491, 721)` | `291 × 521` | `08_multimonitor_display2.png` | Renderização e fixação idênticas no monitor primário vertical `DISPLAY2`. |

---

## 4. Análise de Posicionamento em Produção (Sem Alterar Produção)

Estado atual intocado observado no desktop (`DISPLAY1`, largura `1080..3640`, área útil `Y=40..1080`):
- `LLMUsage\LLMUsage.ini` (produção): `(3380, 142, 3591, 329)` (`211 × 187`), `KeepOnScreen=1`, `AlphaValue=229`, `OnHover=2`.
- `illustro\System\System.ini`: `(3377, 549, 3587, 677)` (`210 × 128`).
- `illustro\Network\Network.ini`: `(3031, 705, 3241, 813)` (`210 × 108`).
- `illustro\Welcome\Welcome.ini`: `(3140, 798, 3640, 1080)` (`500 × 282`).

**Impacto da nova largura (`291px`) na coordenada atual (`X=3380, Y=142`):**
1. **Estouro à direita:** `3380 + 291 = 3671 > 3640` (estouro de **31px** na borda direita de `DISPLAY1`; com `KeepOnScreen=1`, o Rainmeter empurrará `WindowX` para `3349`).
2. **Colisão vertical com `illustro\System`:** ao expandir o drawer (`H=499..521`, atingindo `Y=641..663`), a janela sobrepõe `illustro\System` em `Y=549..677` (tanto em `X=3380` quanto em `X=3349`).

**Coordenadas recomendadas para produção (quando o usuário optar por atualizar):**
- **Opção A (à esquerda do `System`, mantendo `Y=142`):** `X=3080, Y=142` (ocupa `3080..3371`, livre à esquerda de `System` em `X=3377`; ao expandir até `Y=663`, fica acima de `Network` em `Y=705` e `Welcome` em `Y=798`).
- **Opção B (alinhado ao `Network`, topo livre):** `X=3031, Y=142` (ocupa `3031..3322`, com folga de 55px até `System` e 42px acima de `Network`).

---

## 5. Restauração e Limites do Teste

- **Restauração confirmada:** `LLMUsage-Validation` foi desativado (`Active=0`, `KeepOnScreen=1`, `AlwaysOnTop=0`, `1400,120`) e restaurado do backup; `LLMUsage` (produção) e todas as skins `illustro` permaneceram intactas nas suas posições originais.
- **Limites do teste:**
  1. O arquivo `Rainmeter.log` (`%APPDATA%\Rainmeter\Rainmeter.log`) não estava habilitado na configuração do usuário, portanto a ausência de erros Lua/INI/Shape foi verificada pelo comportamento funcional completo e inspeção visual das 8 capturas.
  2. Os testes nativos usaram exclusivamente dados sintéticos (`UseSyntheticFixture=1`) e flags temporárias de janela (`!ZPos 2` para captura sem oclusão por janelas abertas e `!KeepOnScreen 0` nos testes de viewport baixo `Y=930`/`1030`), ambas revertidas antes da conclusão.
