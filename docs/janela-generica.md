# Janela genérica "Cota" na linha compacta

Contexto: `collector/providers/antigravity_agm.py` (`map_models`) publica as cotas do
Antigravity obtidas pelo agm **sem duração de janela**: `window = {"id": "quota",
"label": "Cota", "reset_at"?}` e escopo `model` ou `model_group` (rótulo `"X +N"`).

## Reprodução (antes)

Harness (`skin/tests/runtime_qa.py`, Lua 5.1 via Lupa), conta `antigravity_2` com
85% grupo "Gemini 3 Pro +1" (reset em 5 h), 40% modelo "Claude Sonnet" e 10% modelo
"GPT", sem reset:

| Meter | Antes |
| --- | --- |
| `Row1Win` / `Row1Value` / `Row1Track` / `Row1Bar` | ocultos, texto vazio |
| `Row1Dot1/2` | ocultos |
| Dica da linha (`Row1Hitbox`) | vazia |
| Gaveta | 3 itens corretos (nome = escopo, tag "Cota", reset ou "reset não informado") |

Causa: `ClassifyWindow` classifica a janela como `other`; cotas `other` de modelo só
entravam em `acc.models` (gaveta) e `PickCriticalWindow` só conhecia 5H/SEMANA/MÊS.
A linha ficava só com ícone e nome.

## Decisão (implementada)

- **Cota genérica** = `window.id == "quota"` (sem diferenciar maiúsculas), sem
  `duration_seconds` positivo e com `used_percent` não nulo. Janelas `other` com outro id
  (ex.: `custom_15h` / "15h") **não** entram: continuam só na gaveta, como antes
  (`test_15h_does_not_enter_5h_column`).
- `ProcessProvider` guarda essas cotas em `acc.genericQuotas` (a gaveta e o sufixo `+N`
  do nome não mudam).
- `PickCriticalWindow` passa a considerar as genéricas como chaves numéricas, com a mesma
  regra: ativa antes de expirada → maior uso → empate pela janela mais longa. A genérica
  tem o menor peso (MÊS > SEMANA > 5H > COTA): em empate com janela real, a real vence;
  entre genéricas empatadas, vence a primeira do snapshot.
- Linha: rótulo `COTA` (7 pt bold, mais estreito que "SEMANA"), valor `85%•` (o "•" segue
  a regra atual de escopo modelo/grupo), barra na cor do nível; expirada → `…•` esmaecido.
  Dica do valor: `Cota (grupo de modelos: Gemini 3 Pro +1) · 85%`.
- Pontos: janelas reais em ordem canônica (inalterado), depois genéricas por uso
  decrescente; no máximo 2.
- Dica da linha: as janelas reais como antes, seguidas de todas as genéricas por uso
  decrescente com escopo e reset:
  `antigravity_2 — COTA 85% (grupo de modelos: Gemini 3 Pro +1, reinicia em 5h) · COTA 40% (modelo: Claude Sonnet, reset não informado) · COTA 10% (modelo: GPT, reset não informado)`.
  Expirada: `COTA atualizando (modelo: X)`.
- Sem alteração de geometria, `LLMUsage.ini`, hitbox, paginação, 6 linhas, erro/defasado,
  monetário ou contas desativadas.

Gaveta conferida: nome = rótulo do escopo (o "+N" indica grupo), tag "Cota", valor e
"reinicia em …" / "reset não informado" / "…" + "atualizando…"; nenhum texto com "nil".
Nome longo é cortado pelo `ClipString=1` do slot (W=250).

## Testes

`skin/tests/test_janela_generica.py` (19 testes): só genéricas (linha, pontos, dica,
ordem do snapshot, limite de 2 pontos, gaveta sem "nil", ponta a ponta com
`_parse_models` + `map_models` reais); mistura com 5H/SEMANA/MÊS reais (criticidade por
uso nos dois sentidos, ordem dos pontos, janela `other` não-"quota" e "quota" com duração
fora da regra); empate (real × genérica, genérica × genérica); sem `reset_at`; reset no
passado; defasada; `used_percent` nulo; nome longo de grupo (dicas, gaveta e medição GDI
sem sobreposição na linha). Contra o `main.lua` anterior, 15 dos 19 falham; os 4 que
passam são guardas de não-regressão.

## Não validado

Somente harness offline (Lua 5.1 real via Lupa + medição de glifos GDI). **Não foi
executado no Rainmeter real** e a skin de produção não foi tocada. Falta validar
nativamente: rótulo `COTA` e `85%•` renderizados no Rainmeter, cor/posição dos pontos,
dicas longas (o Rainmeter quebra/corta tooltips longos?), barra animando até 89 px, e a
conta real do Antigravity via agm com o coletor publicando o snapshot.
