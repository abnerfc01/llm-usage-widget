# Ajuste de Layout — Largura 290 px, Margens Laterais, Nomes Completos e Quebra na Gaveta

## 1. Diagnóstico e Medição Real das Fontes

A medição direta via Windows GDI (`Trebuchet MS`, Bold 8pt a 96 DPI — mesma fonte definida em [Variables.inc](file:///D:/code/llm-usage-widget/skin/@Resources/Variables.inc) e [Styles.inc](file:///D:/code/llm-usage-widget/skin/@Resources/Styles.inc)) mostrou por que os nomes eram truncados na largura anterior (`RowNName` `W=53` px):

| Texto | Largura Real (px) | Largura Anterior (`53` px) | Nova Largura (`100` px) |
| --- | --- | --- | --- |
| `Claude` | `37` px | cabe | cabe (`+63` px) |
| `Codex` | `35` px | cabe | cabe (`+65` px) |
| `Cursor` | `36` px | cabe | cabe (`+64` px) |
| `Antigravity` | **`59` px** | **cortado** | **completo (`+41` px)** |
| `OpenCode Go` | **`74` px** | **cortado** | **completo (`+26` px)** |
| `Anthropic API` | **`75` px** | **cortado** | **completo (`+25` px)** |
| `GitHub Copilot` | **`77` px** | **cortado** | **completo (`+23` px)** |
| `OpenCode Zen` | **`81` px** | **cortado** | **completo (`+19` px)** |
| `100%•` (cota + marcador) | `32` px | coluna `36` px | coluna `40` px (`+8` px) |

Além disso, `[DrawerWin1Reset]`, `[DrawerWin2Reset]` e `[DrawerWin3Reset]` não possuíam `W` nem `ClipString=2`, causando estouro à direita e sobreposição vertical quando exibiam escopos `model_group` longos.

## 2. Largura Escolhida e Distribuição Horizontal (`SkinWidth = 290` px)

- **Margem esquerda**: `0..20` px (`20` px — `+10` px extras; `RowNMarker` em `X=13`, `RowNIcon` em `X=20`, `W=12`).
- **Coluna do nome (`RowNName`)**: `X=35`, `W=100` (`35..135` px) — exibe todos os nomes atuais sem depender de truncamento ou tooltip. Para novas contas com nomes muito longos (`>100` px), mantém `ClipString=1` (reticências), atribui `ToolTipText=acc.displayName` diretamente em `RowNName` e exibe o título completo na gaveta (`DrawerTitle`, `W=190`).
- **3 colunas de consumo (`5H`, `SEMANA`, `MÊS`)**: `W=40` px cada com intervalo de `5` px:
  - `Col1` (`5H`): `X=140..180` (`Track/Bar` `X=140, W=40`; `Text` `X=180`)
  - `Col2` (`SEMANA`): `X=185..225` (`Track/Bar` `X=185, W=40`; `Text` `X=225`)
  - `Col3` (`MÊS`): `X=230..270` (`Track/Bar` `X=230, W=40`; `Text` `X=270`)
- **Margem direita**: `270..290` px (`20` px — `+10` px extras).
- **Centro**: `X=145` (`MeterTitle`, `MeterDemoBanner`, `MeterEmptyNotice`, `DrawerTip`).
- **Largura útil da gaveta e rodapé**: `X=20..270` (`W=250` px; barras `DrawerSlot1..4Track` em `X=80, W=140`).

## 3. Quebra de Linha e Reflow na Gaveta

- **[LLMUsage.ini](file:///D:/code/llm-usage-widget/skin/LLMUsage.ini)** e **[main.lua](file:///D:/code/llm-usage-widget/skin/@Resources/Scripts/main.lua)** (UTF-16 LE com BOM):
  - `DrawerWin1Reset`, `DrawerWin2Reset` e `DrawerWin3Reset` com `X=20`, `W=250`, `ClipString=2`.
  - `EstimateResetMetrics(rText)` calcula o número de linhas (`math.ceil(len / 50)` para `W=250`) e acumula `yOffset` (incluindo `win3Gap = 4` quando `DrawerWin3Reset` quebra para >1 linha), deslocando dinamicamente `DrawerWin2*`, `DrawerWin3*`, `DrawerScrollHeader`, `DrawerSlot1..4` e `DrawerTip` sem sobreposição e mantendo todos os meters visíveis contidos em `availableHeight` (`SkinHeight <= availableHeight`).

## 4. Hashes SHA-256 dos Arquivos

| Arquivo | SHA-256 |
| --- | --- |
| `skin/@Resources/Variables.inc` | `9ff69db48d620866c43cdc6baa4a40d3a70b717f2157d06bd42676737a1a358f` |
| `skin/LLMUsage.ini` | `d4aec90a4b111346435c1222ffc3356d4ace4a9404744f279871c3e8e0116f5e` |
| `skin/@Resources/Scripts/main.lua` | `804718fa42370fc462a2172864182fec551fc015e25bc984ee71a1769299553d` |
| `skin/tests/test_layout_margens.py` | `187f11e05d05426ec1afeec598f371f2b8874f4db719bd434adb1da2c3b7c861` |

## 5. Resultados dos Testes

- `python D:\code\llm-usage-widget\skin\tests\test_layout_margens.py`: **5/5 OK**
- `python D:\code\llm-usage-widget\skin\tests\runtime_qa.py`: **36/36 OK**
- `python D:\code\llm-usage-widget\skin\tests\test_live_geometry.py`: **8/8 OK**
- `python D:\code\llm-usage-widget\skin\tests\test_model_only.py`: **7/7 OK**
- `python D:\code\llm-usage-widget\skin\tests\test_skin_logic.py`: **4/4 OK**
- `python -m unittest discover -s D:\code\llm-usage-widget\tests -t D:\code\llm-usage-widget`: **63/63 OK**
