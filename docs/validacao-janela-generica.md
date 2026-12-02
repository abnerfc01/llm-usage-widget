# Validação nativa — janela genérica "COTA" na linha compacta

**Data:** 2026-12-01 · **Rainmeter:** 4.5.28 real, já em execução (PID 26432, nunca reiniciado) · **Código validado:** `main` @ `6e1c40a` ("Show generic quota windows (COTA) in compact skin rows")
**Escopo:** validação nativa somente leitura. Nenhum arquivo da skin foi editado; nada foi commitado nem enviado. Branch: `qa/nativo-janela-generica`.
**Veredito:** **APROVADO.** Nenhum defeito encontrado na exibição COTA. Somente observações informativas (seção 5).

## 1. Procedimento e isolamento
1. **Backup** (antes de alterar qualquer coisa): `C:\Users\Abner\AppData\Local\LLMUsageWidget\backups\validation-20261201-224750\` com a cópia `LLMUsage-Validation` inteira e `Rainmeter.ini.antes`. Hashes de produção/outras skins/ini: `…\native-qa-g\hash-*-antes.txt`.
2. **Sincronização** de `D:\code\llm-usage-widget\skin\` → `…\OneDrive\Documentos\Rainmeter\Skins\LLMUsage-Validation` (`robocopy /MIR`). SHA-256 staging == cópia: **30 arquivos, 0 diferenças** (`…\native-qa-g\sync-hash.txt`). `main.lua` = `217C0C44…664130`, `LLMUsage.ini` = `E049BA45…CF1EFD`.
3. **Ativação** somente de `LLMUsage-Validation` (`!ActivateConfig`) em `1400,120` (DISPLAY1, 100 % DPI), `UseSyntheticFixture=1` (banner `DADOS SINTÉTICOS`). Ajustes **só na cópia**: `ColorBackground=18,18,22,255` (captura limpa), fixture substituído pelos snapshots sintéticos gerados (`snapshot-padrao.json`, `snapshot-muitas.json`, gerados com timestamps relativos a "agora"), `!ZPos 2` (para o widget não ficar atrás da janela do Orca). Nada enviado a `LLMUsage` (produção), illustro, InfraMonitor ou WeatherDesk; loop de coleta e `config.json`/`snapshot.json` do coletor não foram tocados; nenhuma coleta, nenhuma credencial.
4. **Automação:** sem GUI de agente; Rainmeter por `Rainmeter.exe !Bang`, medição da janela por `EnumWindows`/`GetWindowRect`, captura por `CopyFromScreen`, mouse por `SetCursorPos`/`mouse_event`. Capturas `_x3` = mesmo recorte ampliado 3× (nearest-neighbor).

## 2. Fixtures
- **padrao (6 contas):** Claude (5H 35 / SEMANA 15), Codex (5H 20 / SEMANA 48), `Antigravity — Trabalho` (`antigravity_2`: grupo "Gemini 3 Pro +1" 85 % com reset em 5 h, modelo "Claude Sonnet" 40 % e "GPT" 10 % sem reset), `Antigravity — Pessoal` (`antigravity_3`: modelo único "Gemini 3 Flash" **100 %**, reset em 2 d 3 h), OpenCode Go (só MÊS 45), `agm sem reset` (modelo único 57 %, sem `reset_at`).
- **muitas (13 contas → 3 páginas):** as 6 acima mais `Antigravity — Trabalho Equipe Financeira Longo` (grupo de nome longo +2 e modelo), `Misto real maior` (5H 90 × cota 40), `Misto cota maior` (5H 20/SEMANA 10 × cota 70), `Empate real x cota` (5H 60 × cota 60), `Antigravity defasada` (stale), `Antigravity sem uso` (0 %), `Antigravity baixa` (12 %, reset em 20 min).

## 3. Resultados

| # | Item | Resultado |
| --- | --- | --- |
| 1 | Rótulo **COTA** legível (7 pt bold), sem tocar barra/pontos | **OK** — alinhado ao rótulo `5H`/`SEMANA`/`MÊS`, mais estreito que `SEMANA`. |
| 2 | Valor com `•` (escopo modelo/grupo), cor por nível | **OK** — `85%•` laranja, `100%•` vermelho, `57%•` amarelo, `0%•` verde, `12%•`; `•` não encosta nos pontos. Janelas reais (`35%`, `48%`, `45%`) sem `•`. |
| 3 | Barra | **OK** — largura proporcional (inclui 100 % = trilho completo) e cor do nível; defasada em cinza. |
| 4 | Até 2 pontos | **OK** — `Antigravity — Trabalho` (3 cotas) mostra exatamente 2 pontos (40 % lima e 10 % verde); conta de 1 cota mostra 0 pontos; `Misto cota maior` mostra os 2 pontos reais (20/10). |
| 5 | Criticidade na mistura real × cota | **OK** — `Misto real maior` mostra `5H 90%` (ponto lima = cota 40); `Misto cota maior` mostra `COTA 70%` com pontos reais; empate 60/60 mostra a real (`5H`), como na regra. Codex mostra SEMANA (48) com ponto 5H. |
| 6 | Tooltip da linha (escopo + reset) | **OK** — ver abaixo. Sem `nil` em nenhum texto. |
| 7 | Hover/clique → gaveta | **OK** — hover abre (H 183 → 495), clique fixa (rodapé `fixado · role ou clique p/ soltar`), segundo clique solta. Gaveta mostra tag `Cota`, escopo, `reinicia em 4h 59min` ou `reset não informado`, sem `nil`. |
| 8 | Nome longo | **OK** — `Antigravity — Trabalho` cabe inteiro; `Antigravity — Trabalho Equipe Financeira Longo` trunca com `…` sem invadir `COTA`; título da gaveta e nome do slot (`Gemini 3 Pro High Thinking Experimental Previe…`) truncam com `…`. |
| 9 | Corte/sobreposição | **OK** — nenhum corte nem sobreposição nas 3 páginas, no rodapé ou na gaveta. |
| 10 | Paginação 7+ contas | **OK** — 13 contas → `1 / 3`, `2 / 3`, `3 / 3` (3ª com 1 linha); seta `›` navega e a partir da 3/3 volta à 1/3. |
| 11 | Barras após poll de 10 s | **OK** — compacta: capturas em t=2 s e t=28 s (≥ 2 polls) **bit-idênticas** (mesmo SHA-256 do PNG); gaveta fixada: barras de todos os 3 slots presentes em t=0 e t=25 s. |

**Tooltips conferidos (texto exato lido nas capturas):**
- `Antigravity — Trabalho — COTA 85% (grupo de modelos: Gemini 3 Pro +1, reinicia em 4h 59min) · COTA 40% (modelo: Claude Sonnet, reset não informado) · …` — o Rainmeter **quebra** a dica em 2 linhas (não corta).
- `Antigravity — Pessoal — COTA 100% (modelo: Gemini 3 Flash, reinicia em 2d 2h)`
- `agm sem reset — COTA 57% (modelo: Gemini 3 Flash, reset não informado)`
- Nome longo (dica mais longa, ~2 linhas): `Antigravity — Trabalho Equipe Financeira Longo — COTA 72% (grupo de modelos: Gemini 3 Pro High Thinking Experimental Preview +2, reinicia em 9d 3h) · COTA 30% (modelo: Claude Opus, reset não informado)` — **completa, sem corte**.

## 4. Capturas (caminhos absolutos; pasta não versionada `D:\code\llm-usage-widget\artifacts\native-qa-g\`)
- `…\01_padrao_compacta.png` (+`_x3`) — 6 contas mistas (COTA/5H/SEMANA/MÊS).
- `…\02_hover_linha3_valor_x2.png` — hover: dica + gaveta do `Antigravity — Trabalho`.
- `…\03_tooltip_linha3_valor_trabalho_x2.png`, `…\03_tooltip_linha3_nome_trabalho_x2.png`, `…\03_tooltip_linha4_valor_pessoal_100_x2.png`, `…\03_tooltip_linha6_valor_sem_reset_x2.png`, `…\03_tooltip_linha1_claude_real_x2.png`
- `…\04_muitas_pagina1.png`, `…\04_muitas_pagina2.png`, `…\04_muitas_pagina3.png` (+`_x3`)
- `…\05_p2_tooltip_nome_longo_valor_x2.png`, `…\05_p2_tooltip_nome_longo_nome_x2.png`, `…\05_p2_tooltip_misto_cota_maior_x2.png`, `…\05_p2_tooltip_misto_real_maior_x2.png`
- `…\06_persist_compacta_t2s.png`, `…\06_persist_compacta_t14s.png`, `…\06_persist_compacta_t28s.png` (+`_x3`; t2s e t28s idênticos)
- `…\07_gaveta_fixada_t0.png`, `…\07_gaveta_fixada_t25s.png` (+`_x3`)
- Hashes/backup: `…\hash-*-antes.txt`, `…\Rainmeter.ini.antes.txt`, `…\backup-path.txt`, `…\sync-hash.txt`, `…\snapshot-padrao.json`, `…\snapshot-muitas.json`.

## 5. Defeitos
**Nenhum (crítico/alto/médio/baixo).** Observações informativas, não relacionadas à mudança:
- **I1 (info)** Gaveta de conta com 1–3 cotas deixa um vazio grande entre o título e `DETALHES E MODELOS` (slots das janelas 5H/SEMANA/MÊS reservados e ocultos). Comportamento de layout pré-existente; só fica mais visível para contas só-COTA. Sugestão opcional: compactar a área de janelas reais quando não há nenhuma.
- **I2 (info)** O rodapé mostra `Instantâneo: 01:50` para um `generated_at` em UTC (`…Z`); a hora é exibida como veio na string, sem conversão para o fuso local (BRT = 22:50). Com o coletor real (offset `-03:00`) não deve aparecer; não verificado com dado real.
- **I3 (info, processo)** Durante o teste o widget de validação ficou por um momento atrás da janela do Orca e um clique sintético atingiu a janela de baixo (sem efeito observado); resolvido com `!ZPos 2` na cópia. Antes disso o widget havia sido deslocado ~(−11,−42) px por interação externa, e foi recolocado com `!Move`.

## 6. Restauração e produção
- Antes de restaurar: `!ZPos 0`, `!Move 1400 120`, `!DeactivateConfig LLMUsage-Validation`.
- `LLMUsage-Validation` restaurada do backup (`robocopy /MIR`): **0 diferenças** SHA-256 contra o backup (volta `UseSyntheticFixture=0`, fundo `0,0,0,200` e fixture original).
- `Rainmeter.ini`: **hash idêntico ao anterior** (`45BCD8DA0C3721099F9FA7885E670D67BE0DF5D369C19A7B520FB21CB5523487`); `[LLMUsage-Validation]` de volta a `Active=0`, `1400,120`.
- **Produção `LLMUsage`**: 16 arquivos, **0 diferenças** de SHA-256 antes/depois; ainda ativa em `766,1591` (janela 291×183 medida depois). **illustro, InfraMonitor, WeatherDesk, @Vault**: 87 arquivos, **0 diferenças**. Rainmeter segue com o mesmo PID 26432. Nenhuma bang foi enviada a essas skins.

## 7. O que não foi validado
- Dados reais do agm / conta Antigravity real via coletor (somente snapshots sintéticos com a forma `window.id quota`, sem `duration_seconds`).
- Limiar de hover de 400 ms (não cronometrado; hover observado em ≤ ~2 s com espera fixa).
- DPI ≠ 100 % e `DISPLAY2` (monitor primário vertical); viewport baixo / `KeepOnScreen` (não mudou nesta tarefa).
- Dica de tooltip além de ~2 linhas (a mais longa testada quebrou em 2 linhas sem cortar); `Rainmeter.log` desabilitado, ausência de erros Lua/INI inferida do funcionamento.
- Cenário `used_percent` nulo e reset no passado (expirada `…•`) só cobertos pelos testes offline (`skin/tests/test_janela_generica.py`), não nativamente.
