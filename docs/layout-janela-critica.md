# Layout compacto — Proposta D (janela crítica + pontos)

Implementação da decisão do usuário: Proposta D, Cenário 2 de
`docs/propostas-layout/proposta-D.html` (6 contas por página, 182 px de altura).

## Geometria (px, escala 100%)

| Elemento | Antes (3 colunas) | Agora |
| --- | --- | --- |
| Cabeçalho de colunas `5H / SEMANA / MÊS` | Y=38 | **removido** (o rótulo vai na linha) |
| Y do texto da linha N | 54 + 22·(N−1) | `ROWS_TOP_Y + ROW_PITCH·(N−1)` = 40 + 20·(N−1) |
| Hitbox | Y=T−3, H=22 | Y=T−3, H=`ROW_PITCH`=20 (contígua, sem sobreposição) |
| Nome | X=35 W=100 | X=35 **W=125** (até 160; "Antigravity — Trabalho" = 121 px medidos) |
| Rótulo da janela (`RowNWin`) | — | X=165, 7 pt bold, W=40 ("SEMANA" = 38 px) |
| Pontos (`RowNDot1/2`) | — | X=206 + 7·i, Y=T+6, 4×4 |
| Valor (`RowNValue`) | 3 × W=40 | à direita em X=270, W=50 ("100%•" = 32 px) |
| Trilha/barra (`RowNTrack/Bar`) | 3 × W=40 | X=165, **W=105**, Y=T+14, H=2 |
| Marcador de ritmo (`RowNPace`) | — | 1×6 em X=165+round(105·fração), Y=T+12 |
| Gasto do orçamento (`RowNSub`) | coluna SEMANA | 7 pt, à direita em X=240, W=52 |
| Erro (`RowNErrorText`) | X=270 W=135 | X=270 **W=105** (não invade o nome) |
| Altura compacta | 186 (5 linhas) | `CompactHeightFor(n)` = 40 + 20·n + 22 → **182** com 6 linhas |
| Separador / texto do rodapé | altura − 21 / − 17 | idem (161 / 165 com 6 linhas) |

Constantes em `main.lua`: `ROW_SLOTS`, `ROWS_TOP_Y`, `ROW_PITCH`, `FOOTER_BLOCK_H`,
`HEADER_ONLY_H`, `DRAWER_DESIGN_TOP`, `ROW_CELL_X`, `ROW_CELL_W`, `ROW_DOT_X0`,
`ROW_DOT_STEP`. `rowMeterDefs` guarda o deslocamento vertical (`dy`) de cada meter
em relação ao Y do texto da linha. O `LLMUsage.ini` foi gerado com os mesmos valores
(Row1..Row6) e `RestoreRowMetrics` os reaplica a cada render.

Linhas por altura disponível: `n = floor((disponível − 62) / 20)`, limitado a 6;
`n < 1` recolhe para o cabeçalho (34 px). Com menos de 6 linhas não há espaço para a
gaveta (ela exige `disponível ≥ altura compacta + 76`), então a gaveta sempre parte de 182.

## Regras de conteúdo

- **Janela crítica** (`PickCriticalWindow`): maior `used_percent` entre as janelas com
  dado (null não conta). Empate → janela mais longa (MÊS > SEMANA > 5H). Uma janela
  já expirada ("…", aguardando novo snapshot) só é escolhida se nenhuma outra estiver
  ativa.
- **Cota genérica** (`window.id = "quota"` sem `duration_seconds`, ex.: Antigravity via
  agm): disputa a janela crítica por uso com as demais, rótulo `COTA`. Empate com janela
  real → a real vence; entre genéricas → a primeira do snapshot. Ver
  `docs/janela-generica.md`.
- **Pontos**: as demais janelas com dado, em ordem canônica 5H → SEMANA → MÊS e depois
  as cotas genéricas por uso decrescente (no máximo 2 pontos), na cor
  do nível de cada uma (esmaecidos se a conta está defasada/com erro ou a janela expirou).
- **"•" de modelo** segue no valor da janela crítica; a dica do valor mostra o escopo.
- **Dica da linha (hitbox)**: `Nome — 5H 85% (grupo de modelos: X) · SEMANA 100% · MÊS …`.
- **Orçamento casado**: rótulo `MÊS`, percentual do orçamento com barra; gasto
  (`US$ 12,40`) em 7 pt discreto entre o rótulo e o valor; dica com período (ex.: Novembro).
- **Metered sem orçamento**: saldo ocupa a célula inteira (W=105, `ClipString=1`).
- **Erro sem cache**: `! Login expirado` à direita, célula da janela oculta.
- **Defasado / erro com cache**: valor, barra e pontos esmaecidos; sem marcador de ritmo.
- **Marcador de ritmo**: só com `starts_at` e `reset_at` conhecidos, `starts_at < reset_at`,
  janela ativa e conta fresca (regra do contrato do coletor).
- **Gaveta**: inalterada no conteúdo (5H, SEMANA e MÊS/orçamento completos). As
  coordenadas fixas de projeto continuam ancoradas em 186; `drawerDy = altura compacta − 186`
  desloca Y e SkinHeight para a gaveta começar exatamente abaixo do corpo (182).

## Decisões fora do texto da proposta

1. Pontos em X=206 (não 203): "SEMANA" mede 38 px em 7 pt bold e terminaria em 203.
2. Gasto do orçamento continua visível (a reprodução da proposta o omitia) para não
   perder informação de provedores monetários; cabe entre "MÊS" (até 183) e o valor (≥244).
3. Conta defasada mantém o tratamento atual (cor esmaecida); a barra tracejada e o
   sufixo "· 3 h" do mock não foram implementados (Rainmeter não tem traço nativo em
   meter Image; a idade continua na gaveta).
4. `RestoreRowMetrics` não zera mais a largura das barras: usa o estado da animação.
   Antes, cada re-render reaplicava `W=0` e uma barra estável podia sumir até o próximo
   alvo diferente.

## Não validado

Validação feita somente no harness offline (Lua 5.1 real via Lupa + medição de glifos
GDI). **Não foi executado no Rainmeter real**; ver riscos no relatório da tarefa.
