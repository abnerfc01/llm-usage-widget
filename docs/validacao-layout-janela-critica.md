# Validação nativa — layout "janela crítica + pontos" (Proposta D)

**Data:** 2026-12-01 · **Rainmeter:** 4.5.28 real, já em execução (PID 26432) · **Código validado:** `main` @ `b3dc3fd` ("Merge feat/layout-janela-critica")
**Escopo:** validação nativa somente leitura do código. Nenhum arquivo da skin foi editado, nada foi commitado ou enviado.
**Veredito:** layout **aprovado visualmente** (sem corte nem sobreposição em nenhum cenário testado). Foi encontrado **1 defeito de severidade média, pré-existente** (barras da gaveta somem após o primeiro re-render) e 1 defeito baixo. Detalhes e correção sugerida na seção 5.

## 1. Procedimento e isolamento

1. **Backup** (antes de qualquer alteração): `C:\Users\Abner\AppData\Local\Temp\llm-validation-backup-d-20261201-214511\` com a cópia `LLMUsage-Validation` inteira e o `Rainmeter.ini`.
2. **Sincronização** de `D:\code\llm-usage-widget\skin\` para `…\Rainmeter\Skins\LLMUsage-Validation` (robocopy `/MIR`). Conferência SHA-256 staging == cópia: **0 diferenças** em todos os arquivos. Hashes-chave do staging (= cópia no momento da sincronização):

| Arquivo | SHA-256 |
| --- | --- |
| `LLMUsage.ini` | `E049BA45FD1F4294F41E58A29CCF9B625954FF74D782E72A68ED53A2A6CF1EFD` |
| `@Resources\Scripts\main.lua` | `6A8B846DC97F51ACABCEDC73C222F5723B9BA4810B88DEA750C28A65FA216ED7` |
| `@Resources\Styles.inc` | `3B787A29FF25265710C13AA5F0E35FA8C4468A29786768FE26C56AF558B361B2` |
| `@Resources\Variables.inc` (staging) | `8CA9A620B78D08E695C33D23142C0A1D7C8B735A110240FF17CCF825E8A6F28F` |
| `@Resources\Fixtures\snapshot-synthetic.json` (staging) | `BADF20ED462EC033BB409DDB8CC92D548058EFAD5F693BF5D3346C8EEE6A87EC` |

   A cópia isolada estava defasada (ainda `SkinWidth=210`, layout de 3 colunas) antes da sincronização.
3. **Ativação** somente de `LLMUsage-Validation` (`!ActivateConfig`) com `UseSyntheticFixture=1` (banner `DADOS SINTÉTICOS` visível). Ajustes temporários **apenas na cópia**: `ColorBackground` opaco (`18,18,22,255`, para a captura não ser contaminada pelas janelas atrás), `!ZPos 2` e `!KeepOnScreen 0` (só nos testes de viewport baixo), e o fixture da cópia substituído por fixtures gerados (seção 2). Nenhuma bang foi enviada a `LLMUsage` (produção) ou às skins illustro/InfraMonitor/WeatherDesk. O loop de coleta não foi tocado; **nenhuma coleta nem credencial foi usada**.
4. **Automação:** sem GUI de agente; Rainmeter por `Rainmeter.exe !Bang`, medição de janela por `EnumWindows`/`GetWindowRect` (DPI 100%), captura por `CopyFromScreen`, mouse por `SetCursorPos`/`mouse_event`. Cada captura `_x3` é o mesmo recorte ampliado 3× (nearest-neighbor) só para leitura.
5. **Ambiente:** `DISPLAY1` (secundário) `bounds=(1080,0,2560×1080)`, área útil `Y=40..1080`; `DISPLAY2` (primário) `1080×1920`. A skin foi testada em `DISPLAY1`, posição `1400,120`.

## 2. Fixtures usados

- **Original do repo** (`snapshot-synthetic.json`): contém datas de **12/11/2026**. Hoje é 01/12/2026, então todas as janelas aparecem expiradas ("…") e há "6 alertas" (captura `01a`). Não é defeito da skin, mas o fixture envelhece (ver D3).
- **`padrao`** (cenário a): o fixture original com **todos os timestamps deslocados** para o presente (mesmos valores e provedores: Claude, Codex, Antigravity, OpenCode, Cursor com erro, DeepSeek com orçamento).
- **`muitas`** (cenário b, f, c, e): 11 contas, geradas só na cópia: Claude (conta 35 %/15 %, modelo Fable 100 % → `100%•`), Codex, **Antigravity** (85 % / grupo de modelos 100 % → `100%•`), **Antigravity — Trabalho** (5H 100 %), **Antigravity — Pessoal (defasada)** (stale, valores esmaecidos), OpenCode Go (5H/SEMANA/MÊS 100 %, empate → MÊS), **Plano Mensal** (só MÊS 45 %), `WWWWWWWWWWWWWWWWWWWW Provedor Longo`, Cursor (erro `auth_expired`), DeepSeek (orçamento 62 %), `Saldo Sem Orçamento` (saldo `US$ 37.50`).
- **`gaveta`** (cenário d): Antigravity com 7 grupos de modelos (nomes longos, `WWWWW…`) para testar rolagem 1-4 → 4-7.

## 3. Resultados por cenário

### (a) Cenário padrão — APROVADO
Janela **291 × 183 px** (`SkinWidth` 290 + 1; 182 de altura de projeto + 1), `(1400,120,1691,303)`. Seis linhas Y=40+20·(N−1), **sem cabeçalho de colunas e sem coluna MÊS vazia**; cada linha mostra rótulo (`5H`/`SEMANA`/`MÊS`), barra, pontos das demais janelas e valor. Cursor mostra `! Login expirado` à direita sem invadir o nome; DeepSeek mostra `MÊS US$ 12,40 62%` sem sobreposição; rodapé `Instantâneo: 21:47 · 1 alerta`.
- `01b_padrao_fixture_deslocado(_x3).png` (aprovado) · `01a_fixture_original_datas_expiradas(_x3).png` (referência: fixture envelhecido)

### (b) 6+ contas e paginação — APROVADO
11 contas → `1 / 2` (6 linhas) e `2 / 2` (5 linhas), 2 Antigravity + conta mensal + saldo sem orçamento exibidos corretamente. Seta `›` : 1/2 → 2/2 → **volta a 1/2** (dá a volta); seta `‹` na página 1 não faz nada. Linha 6 vazia da página 2: hover e clique **não** abrem gaveta (H permaneceu 183). Fixture de exatamente 6 contas (captura `01b`) mostra `1 / 1`.
- `02a_muitas_contas_pagina1`, `02b_muitas_contas_pagina2` (`_x3`), `09_seta_*`, `09_setas_montagem.png`

### (c) Hover e clique em cada hitbox — APROVADO
Hitbox de 20 px, contíguas, sem sobreposição: cada uma das linhas 1–6 da página 1 abriu a gaveta da conta correta por **hover** (≤ 1,3 s; limiar de 400 ms **não** foi cronometrado) e por **clique** (fixa); novo clique desafixa; sair do mouse fecha. Alturas medidas da janela: linha 1 Claude **495**, linha 2 Codex **283**, linha 3 Antigravity **506**, linha 4 Antigravity — Trabalho **283**, linha 5 Antigravity — Pessoal **283**, linha 6 OpenCode Go **495**; compacta **183**; após desafixar/sair, **183** de novo em todas.
Tooltips conferidos: hitbox `Claude — 5H 35% · SEMANA 100% (modelo: Fable)`; valor `Semana (modelo: Fable) · 100%`; nome da linha 5 mostra o nome completo `Antigravity — Pessoal (defasada)`; DeepSeek `Gasto US$ 12,40 de orçamento …`. Onde há outro meter com tooltip próprio (nome, valor, gasto) ele prevalece sobre o da hitbox — comportamento esperado do Rainmeter.
- `03_hover_linha1..6.png`, `04_clique_linha1..6.png`, `08_tooltip_*.png`, `08_tooltips_montagem.png`

### (d) Gaveta aberta (ancoragem com `drawerDy`) e rolagem — PARCIAL (defeito D1)
Ancoragem **correta**: a gaveta começa logo abaixo do rodapé (182) sem lacuna nem sobreposição; `DETALHES E MODELOS (1-4 de 7)`, nomes longos (`WWWWW Gemini Ultra Long Name WWWWW` cabe em 1 linha) e `reinicia em … (escopo grupo de modelos: Gemini Models)` quebram sem sobrepor o título nem o rodapé `fixado · role ou clique p/ soltar`. Rolagem: `1-4` → `2-5` → `4-7 de 7` (limite correto, mostra `Slot 7 Last`). **Defeito D1:** depois do primeiro re-render da gaveta (rolagem **ou** poll de 10 s) as barras de 5 horas/Semana e dos slots **somem** (só o texto fica). Ver seção 5.
Observação de método: seis eventos de roda disparados em rajada resultaram em `2-5` (não `1-4`); atribuo a perda de eventos de roda sintéticos em rajada, não a defeito da skin (não confirmado).
- `05_gaveta_antigravity_fixada_topo`, `05_gaveta_rolagem_1/3/fim/volta_topo` (`_x3`), `06_bug_barras_gaveta_t0.png` (barras ok) vs `06_bug_barras_gaveta_t12s.png` (barras ausentes após 12 s, sem nenhuma interação)

### (e) Viewport baixo — APROVADO (com defeito cosmético D2)
Com `KeepOnScreen=0` (só no teste), `DISPLAY1` bottom = 1080:

| Y | Disponível | Retângulo real | H | Resultado |
| --- | --- | --- | --- | --- |
| 870 | 210 px | `(1400,870,1691,1053)` | 183 | 6 linhas, cabe |
| 930 | **150 px** | `(1400,930,1691,1073)` | **143** | 4 linhas, rodapé; paginação `1 / 3`; **cabe** (≤150) |
| 980 | 100 px | `(1400,980,1691,1063)` | 83 | 1 linha; `1 / 11`; cabe |
| 1030 | **50 px** | `(1400,1030,1691,1065)` | **35** | `USO DE IA (recolhido)`; cabe (≤50) |

A inconsistência da rodada anterior (janela com 156 px mesmo recolhida, `docs/revalidacao-rainmeter-nativa.md` N2/N5) **não ocorre mais**: a janela nativa sempre cabe no espaço restante. Com 150 px, hover e clique **não** abrem a gaveta (H permanece 143, correto: gaveta exige espaço). Reflow ao subir a skin (`Y=1030` → `Y=120`): volta a 183. Defeito D2 (pager no estado recolhido) na seção 5.
- `07_viewport_baixo_Y870/Y930/Y980/Y1030(_x3).png`, `07_colapsado_pos_roda.png`

### (f) Nomes longos e `100%•` — APROVADO
`Antigravity — Trabalho` (≈147 px de largura útil) cabe inteiro na coluna do nome (125 px de projeto, 121 px medidos) sem tocar o rótulo `5H` (X=165). `Antigravity — Pessoal (defasada)` e `WWWWWWWWWWWWWWWWWWWW Provedor Longo` truncam com `…` sem invadir rótulo/barra. `100%•` (Claude e Antigravity) e `100%` legíveis, alinhados à direita, o `•` não encosta nos pontos. Empate 100/100/100 em OpenCode Go escolhe `MÊS` com dois pontos vermelhos. Conta defasada: valor/barra/ponto esmaecidos (cinza) e **sem marcador de ritmo**.
- `02a_muitas_contas_pagina1(_x3)`, `02b_muitas_contas_pagina2(_x3)`

### (g) Texto cortado/sobreposto — APROVADO
Inspeção visual das 6 linhas × 2 páginas, drawer, rodapé, banner e tooltips: nenhum texto de nome, rótulo, pontos ou valor cortado ou sobreposto. A única supressão é a elisão intencional (`…`) de nomes maiores que a coluna.

## 4. Capturas (caminhos absolutos)
Pasta: `D:\code\llm-usage-widget\artifacts\native-qa-d\` (não versionada). Principais:
- `…\01a_fixture_original_datas_expiradas.png`, `…\01b_padrao_fixture_deslocado.png`
- `…\02a_muitas_contas_pagina1.png`, `…\02b_muitas_contas_pagina2.png`
- `…\03_hover_linha1.png` … `…\03_hover_linha6.png`; `…\04_clique_linha1.png` … `…\04_clique_linha6.png`
- `…\05_gaveta_antigravity_fixada_topo.png`, `…\05_gaveta_rolagem_1.png`, `…\05_gaveta_rolagem_3.png`, `…\05_gaveta_rolagem_fim.png`, `…\05_gaveta_rolagem_volta_topo.png`
- `…\06_bug_barras_gaveta_t0.png`, `…\06_bug_barras_gaveta_t12s.png`
- `…\07_viewport_baixo_Y870.png`, `…\07_viewport_baixo_Y930.png`, `…\07_viewport_baixo_Y980.png`, `…\07_viewport_baixo_Y1030.png`, `…\07_colapsado_pos_roda.png`
- `…\08_tooltip_*.png`, `…\08_tooltips_montagem.png`, `…\09_seta_*.png`, `…\09_setas_montagem.png`
- cada captura tem variante `_x3.png` onde indicado. Também: `hash-*-antes.txt`, `Rainmeter.ini.antes.txt`, `backup-path.txt`.

## 5. Defeitos encontrados

### D1 — Barras da gaveta desaparecem após qualquer re-render sem mudança de alvo · **Média** (pré-existente)
- **Evidência:** `06_bug_barras_gaveta_t0.png` (barras presentes ao fixar) × `06_bug_barras_gaveta_t12s.png` (12 s depois, sem interação, as barras de 5 horas/Semana e de todos os slots sumiram); também após rolar (`05_gaveta_rolagem_*`). O poll de 10 s (`main.lua` `Update`, `tickCount % 200`) e o ciclo de 1 s chamam `RenderDrawer(false)` com a gaveta aberta, então um painel fixado perde as barras em segundos.
- **Causa:** `SafeShowMeter` reaplica `W` = `def.w` (0 para `DrawerWin1/2/3Bar` e `DrawerSlotNBar`, tabela `drawerMeterDefaultMetrics`) a cada render; em seguida `SetBarTarget(…, isInit=false)` só emite `!SetOption W` quando a barra **não existe** ou `immediate`, e o laço de animação em `Update` ignora barras com `current == target`. Resultado: `W` fica 0 enquanto o estado interno acha que a barra está cheia. As linhas compactas já tratam isso em `RestoreRowMetrics` (usa `barsState[mName].current`); a gaveta não.
- **Pré-existente:** a mesma tabela e o mesmo `SafeShowMeter` existem em `c078ffd` (validado em 13/11 sem esperar o poll), portanto não é regressão do layout D.
- **Correção sugerida:** em `SetBarTarget`, sempre reaplicar a largura atual: após atualizar o estado, `SKIN:Bang("!SetOption", barName, "W", tostring(barsState[barName].current))`; ou, em `SafeShowMeter`, para metros `...Bar` usar `barsState[meterName] and barsState[meterName].current` em vez de `def.w`. Adicionar teste em `skin/tests/` que chame `RenderDrawer(false)` duas vezes e verifique `W` da barra.

### D2 — Pager no estado recolhido mostra texto obsoleto e setas inertes · **Baixa**
- **Evidência:** `07_viewport_baixo_Y1030.png` mostra `1 / 11` e `07_colapsado_pos_roda.png` mostra `1 / 3` (valor depende do estado anterior); no ramo recolhido `totalPages=1`, `NextPage`/roda não mudam nada.
- **Correção sugerida:** no ramo `isSpaceCollapsed` de `RenderCompactPage`, definir `MeterPageText` como `1 / 1` (ou ocultar o pager) em vez de herdar o texto anterior.

### D3 — Fixture sintético do repo envelhece · **Info**
- O fixture traz datas fixas de 12/11/2026; hoje tudo vira "…" e "6 alertas" (`01a`). Sugestão: script que desloque os timestamps para o presente (usado aqui) ou parâmetro `FixtureNow`.

### Observações sem severidade
- `NextPage` dá a volta (2/2 → 1/2) e `PrevPage` não (1/2 → 1/2): assimetria, provavelmente intencional.
- Página com 5 contas mantém altura de 6 linhas (espaço vazio na sexta linha): consistente com altura fixa por página.

## 6. Restauração e estado da produção

- Antes de restaurar: `!ZPos 0`, `!KeepOnScreen 1`, `!Move 1400 120`, `!DeactivateConfig LLMUsage-Validation`.
- `LLMUsage-Validation` restaurada do backup (`robocopy /MIR`): **0 diferenças** de SHA-256 contra o estado anterior (inclui `Variables.inc` com `UseSyntheticFixture=0`/fundo original e o fixture original).
- `Rainmeter.ini`: seção `[LLMUsage-Validation]` de volta a `Active=0`, `WindowX=1400`, `WindowY=120`, `KeepOnScreen=1`, `AlwaysOnTop=0`. Comparação linha a linha com o backup: **sem diferenças de conteúdo**. O hash do arquivo difere do backup (45BCD8DA… vs 4FE2C2E7…, 3828 vs 3818 bytes) apenas por terminadores de linha reescritos pelo Rainmeter ao salvar; igual ao normalizar CRLF/LF.
- **Produção `LLMUsage` e demais skins (illustro, InfraMonitor, WeatherDesk):** hashes SHA-256 de todos os arquivos **idênticos** antes/depois (0 diferenças), seções do `Rainmeter.ini` inalteradas (`LLMUsage` `Active=1`, `766,1591`, `AlwaysOnTop=1`), janela de produção medida **depois** em `(766,1591,1057,1778)`, mesmo local do `.ini`. Rainmeter continuou com o mesmo PID 26432 (não foi reiniciado). Nenhuma bang foi enviada a elas.

## 7. O que não foi validado
- Limiar de hover de 400 ms (hover observado ≤ 1,3 s, não cronometrado).
- DPI ≠ 100 % e `DISPLAY2` (monitor primário vertical): só `DISPLAY1`, 100 %.
- Skin de produção real com dados reais: fora do escopo (somente fixture sintético).
- `Rainmeter.log` está desabilitado (`Logging=0`); ausência de erros Lua/INI foi inferida do funcionamento e da inspeção visual.
- A perda de eventos de roda em rajada (item d) não foi investigada.

---

## 8. Correção de D1 e D2 (branch `fix/barras-gaveta-d1-d2`, 2026-12-01)

### Mudanças (sem commit)
- `skin/@Resources/Scripts/main.lua` (UTF-16 LE com BOM preservado), duas alterações mínimas:
  - **D1:** `SetBarTarget` agora **sempre** reaplica `!SetOption <barra> W <largura atual do estado de animação>` (antes só o fazia se a barra fosse nova ou `immediate`). É o mesmo padrão que `RestoreRowMetrics` já usa nas linhas compactas (`barsState[...].current`), aplicado às barras da gaveta (`DrawerWin1/2/3Bar`, `DrawerSlotNBar`), que `SafeShowMeter` zera a cada render. Barras em animação continuam interpolando pelo laço de `Update`.
  - **D2 (correção simples e segura):** no ramo recolhido de `RenderCompactPage`, `MeterPrevPage`/`MeterPageText`/`MeterNextPage` passam a ser **escondidos** em vez de exibidos com texto obsoleto e setas inertes; o ramo normal já os reexibe.
- `skin/tests/runtime_qa.py`: dois testes novos em `RuntimeSkinQA`:
  - `test_drawer_bars_keep_width_after_polls_without_value_change`: gaveta fixada, animação concluída, **dois polls consecutivos** (`update(200)`) com o mesmo snapshot e rolagem para baixo/cima; exige `W > 0` e idêntico em `DrawerWin1Bar`, `DrawerSlot1Bar`, `DrawerSlot2Bar`.
  - `test_collapsed_viewport_hides_inert_pager`: skin em monitor secundário movida a `Y=1030` (recolhida) não exibe o pager.

### Testes: antes × depois da correção
Antes (`main.lua` do HEAD, testes novos presentes):
```
FAIL: test_collapsed_viewport_hides_inert_pager      AssertionError: True is not false : MeterPrevPage
FAIL: test_drawer_bars_keep_width_after_polls_without_value_change  AssertionError: 0 != 100 : ('DrawerWin1Bar', '0')
Ran 2 tests ... FAILED (failures=2)
```
Depois (`main.lua` corrigido):
```
Ran 2 tests in 0.050s — OK
```
Suítes completas, com a correção:
```
python -B -m unittest discover -s tests -t .
Ran 76 tests in 4.882s — OK

python -B -m unittest skin.tests.test_disabled_accounts skin.tests.test_icon_fallback \
  skin.tests.test_janela_critica skin.tests.test_layout_margens skin.tests.test_live_geometry \
  skin.tests.test_model_only skin.tests.test_skin_logic skin.tests.runtime_qa
Ran 93 tests in 1.007s — OK     (baseline 91 + 2 novos)
```

### Reverificação no Rainmeter real (mesmo procedimento seguro)
Backup em `C:\Users\Abner\AppData\Local\Temp\llm-validation-backup-d2-*` (caminho em `…\native-qa-d\backup-path-d2.txt`); skin de `LLMUsage-Validation` sincronizada a partir do **worktree corrigido** (SHA-256 staging == cópia, 0 diferenças; `main.lua` `29E2B0414B5CD7648B1EB67BA0A394D542CC4DEFB5CF66A28139BBD3449C3B94`), `UseSyntheticFixture=1`, somente essa skin ativada.
- **D1 corrigido:** Antigravity fixada (fixture `gaveta`): barras de `5 horas`, `Semana` e dos slots **presentes** em t=0, **t=13 s**, **t=24 s** (pelo menos dois polls de 10 s, sem interação) e também depois de rolagem + 12 s. Janela estável em 506 px.
  - `D:\code\llm-usage-widget\artifacts\native-qa-d\10_corrigido_gaveta_t0.png`, `…\10_corrigido_gaveta_t13s.png`, `…\10_corrigido_gaveta_t24s.png`, `…\10_corrigido_gaveta_rolagem.png`, `…\10_corrigido_gaveta_rolagem_t12s.png` (todas com variante `_x3.png`). Comparar com `06_bug_barras_gaveta_t12s.png` (antes: barras ausentes).
- **D2 corrigido:** com `Y=1030` (50 px livres) a janela mede 35 px e mostra só `USO DE IA (recolhido)`, **sem** pager (`…\10_corrigido_recolhido_sem_pager_Y1030.png`); em `Y=930` (150 px) a janela mede 143 px e o pager volta (`…\10_corrigido_Y930_pager_volta.png`).
- Nota de método: uma primeira tentativa de mover para `Y=1030` foi limitada a `Y=897` porque a `!KeepOnScreen 0` ainda não tinha efeito; refeita com atraso de 1 s, validando as medidas acima.

### Restauração (feita duas vezes, uma por rodada)
`!ZPos 0`, `!KeepOnScreen 1`, `!Move 1400 120`, `!DeactivateConfig LLMUsage-Validation`; cópia restaurada do backup com **0 diferenças** de SHA-256; `Rainmeter.ini` com conteúdo idêntico ao backup (normalizando terminadores de linha). **Produção `LLMUsage` e demais skins (illustro, InfraMonitor, WeatherDesk): 0 diferenças de hash**, janela de produção em `(766,1591,1057,1778)` (igual ao `.ini`), Rainmeter sem reinício (PID 26432). Hashes de referência: `…\native-qa-d\hash-*-antes-d2.txt`.

### Estado final de D1/D2
D1 e D2 **corrigidos e verificados** (testes offline e nativos). Os demais itens da seção 5/7 (D3 fixture envelhecido, simetria de `NextPage`/`PrevPage`, hover 400 ms não cronometrado, DPI ≠ 100 %) permanecem como estavam.
