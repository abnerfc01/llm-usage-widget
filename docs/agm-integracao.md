# Guia do `agm` — várias contas Antigravity no widget

> Este guia é para quem **não é técnico**. Cada passo diz o que digitar e o que você deve ver.
> Decisão já tomada por você, ciente dos riscos: usar a ferramenta de terceiros
> [`shyim/agm`](https://github.com/shyim/agm) **no commit fixo auditado**
> `064861a1e26088fe8ac914188fe883e0fc11b982` (auditoria em [auditoria-agm.md](auditoria-agm.md)).

## Índice

1. [O que é o agm e por que usamos](#1-o-que-é-o-agm-e-por-que-usamos)
2. [Pré-requisitos](#2-pré-requisitos)
3. [Instalação passo a passo](#3-instalação-passo-a-passo)
4. [Antivírus e SmartScreen](#4-antivírus-e-smartscreen)
5. [Login das contas](#5-login-das-contas)
6. [Adicionar ao widget pelo menu](#6-adicionar-ao-widget-pelo-menu)
7. [Verificar se está funcionando](#7-verificar-se-está-funcionando)
8. [Manutenção](#8-manutenção)
9. [Comandos a EVITAR](#9-comandos-a-evitar)
10. [Solução de problemas](#10-solução-de-problemas)
11. [Segurança e privacidade](#11-segurança-e-privacidade)
12. [Contrato técnico de `agm json`](#12-contrato-técnico-de-agm-json)
13. [Perguntas frequentes](#13-perguntas-frequentes)

---

## 1. O que é o agm e por que usamos

**O problema.** O aplicativo Antigravity guarda **uma única conta logada por vez**. Se você usa duas ou três contas, o widget só conseguiria ver a que está logada naquele momento.

**A solução.** O `agm` é um programa de linha de comando que guarda **várias** contas Antigravity (cada uma com o próprio login) e consegue consultar a cota de todas. O widget chama só o comando de leitura `agm json` e mostra uma linha para cada conta.

**O que o agm NÃO é**

- **Não é oficial.** É um projeto de terceiros (uma pessoa só), sem licença declarada.
- Não fala "em nome do Antigravity" de forma autorizada: usa o identificador OAuth (`client_id`/`client_secret`) **embutido do próprio Antigravity** para entrar na sua conta Google. Isso pode contrariar os termos de uso do serviço e, em tese, levar a limitação ou bloqueio da conta. **Use contas secundárias/descartáveis quando possível.**
- Guarda o token de cada conta em `%USERPROFILE%\.antigravity-agent\`, cifrado com uma chave (`.mk`) guardada **em texto simples na mesma pasta**: quem consegue ler a pasta, consegue as contas.
- O refresh token dá acesso amplo à conta Google até você revogá-lo (ver [§8](#8-manutenção)).

Por isso: **o repositório não contém código do agm**. Versionamos só um arquivo nosso (`tools/agm/json_cmd.go`, o comando `json`) que o script `scripts/build_agm.ps1` injeta no clone local antes de compilar. Resumo completo dos riscos: [auditoria-agm.md](auditoria-agm.md).

| Arquivo | Função |
|---|---|
| `tools/agm/json_cmd.go` | Nosso subcomando `json` (cobra), somente leitura. |
| `scripts/build_agm.ps1` | Clona/reaproveita o agm, fixa o commit, copia `json_cmd.go`, compila e imprime o SHA-256. |
| `scripts/configurar_provedores.py` | Menu de configuração (opção 4 guiada). |
| `collector/providers/antigravity_agm.py` | Coletor: só roda `agm json --account <x>`. |

## 2. Pré-requisitos

- **Windows** 10/11.
- **Go 1.22 ou mais novo** já instalado (nesta máquina: 1.23.2). Confira com `go version`.
- **Git** no PATH (o script clona o agm).
- **Internet** (clonar, baixar o toolchain Go se preciso, e falar com o Google).
- Um **navegador** (o login abre uma página do Google).
- Python (o mesmo que você já usa para o widget).

## 3. Instalação passo a passo

1. Abra o **PowerShell** na pasta do repositório.
2. Rode:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_agm.ps1
   ```
   (ou, se tiver PowerShell 7: `pwsh -File scripts\build_agm.ps1`). O menu do configurador também oferece rodar isso por você (§6).
3. **Nota sobre o Go:** o `go.mod` do agm pede Go 1.26.5. Com `GOTOOLCHAIN=auto` (padrão do Go 1.21+), o seu Go **baixa sozinho** esse toolchain na primeira compilação. Isso é normal e exige internet; pode demorar alguns minutos.
4. O script: confere que o clone está exatamente no commit fixo (senão aborta), usa `GOFLAGS=-mod=readonly`, `go mod verify` e `go build -mod=readonly -trimpath` (falha se o `go.sum` divergir) e imprime o **SHA-256** do `agm.exe` e o hash do commit.
5. O programa fica em:
   ```
   %LOCALAPPDATA%\LLMUsageWidget\agm\bin\agm.exe
   ```
   (o código-fonte clonado fica em `%LOCALAPPDATA%\LLMUsageWidget\agm\src`).
6. **Conferir o SHA-256** do arquivo:
   ```powershell
   Get-FileHash "$env:LOCALAPPDATA\LLMUsageWidget\agm\bin\agm.exe" -Algorithm SHA256
   ```
   Compare com o impresso pelo build. Na nossa compilação de referência o hash foi
   `32e15895730f31cfc39f12221afbab8faf3776766c840ffd810af47bc5cd95cc` (reprodutível: duas compilações deram o mesmo hash). Se o seu for **diferente**, pode ser só outra versão do toolchain Go; compare duas compilações suas entre si. O menu mostra o hash, mas **não bloqueia** se diferir: é só informação.

O script é idempotente: pode rodar de novo quando quiser.

## 4. Antivírus e SmartScreen

### Por que pode bloquear
- O `agm.exe` **não tem assinatura digital** (compilado por você, ninguém o "assina").
- É um executável **Go**, e programas Go sem assinatura são comumente marcados por heurística.
- Ele **lida com credenciais** (tokens, chave mestra) e abre um servidor local para o login — comportamento parecido com o de malware, mesmo sendo legítimo aqui.

### Como saber o que o antivírus achou
Abra o histórico de proteção (no Windows Security: *Proteção contra vírus e ameaças → Histórico de proteção*) e leia o **nome da detecção**:

- Nomes como `Trojan:Win32/Wacatac.B!ml`, `…!ml`, `HEUR:…`, `Generic`, `Suspicious` indicam **heurística/aprendizado de máquina** — costuma ser falso positivo em binário Go não assinado.
- Nome de **família específica** de malware (ex.: um stealer ou RAT com nome próprio, repetido por vários antivírus) é motivo de preocupação real.

### Se o arquivo foi removido ou está em quarentena
1. Antes de restaurar, **confira o hash**: recompile (§3) e compare o SHA-256 com o de referência/da sua primeira compilação.
2. Restaure pela quarentena (*Histórico de proteção → o item → Ações → Restaurar*).
3. Se bloquear de novo, crie uma exclusão **somente do arquivo** `agm.exe` (caminho completo do `.exe`), **nunca da pasta** `LLMUsageWidget` nem de `%LOCALAPPDATA%`. (Windows Security → Gerenciar configurações → Exclusões → Adicionar → *Arquivo*.) **O widget e este assistente nunca alteram configurações do antivírus**: isso é decisão sua.

### SmartScreen
Se o Windows mostrar "O Windows protegeu o computador", escolha *Mais informações → Executar assim mesmo* **apenas** se o arquivo veio da sua própria compilação e o hash confere.

### Quando NÃO prosseguir
- O hash **não bate** com compilações suas anteriores e você não mudou nada.
- A detecção é de **família de malware nomeada** (não heurística), ou vários antivírus concordam.
- O `agm.exe` apareceu **sem você compilar** ou fora da pasta esperada.
- O build não confirma o commit fixo, ou o `go.sum` diverge.

Nesses casos, apague o arquivo, não rode e investigue (ou desista do agm).

### Reportar falso positivo
Envie o arquivo à Microsoft em <https://www.microsoft.com/wdsi/filesubmission> (“Software developer” / “Incorrectly detected”) ou ao fabricante do seu antivírus. Isso ajuda, mas pode demorar.

## 5. Login das contas

Cada conta precisa de **um login**, feito **por você** (é interativo: abre o navegador).

**Pelo menu (recomendado):** opção **5 → 1. Fazer login de uma NOVA conta agora** (§6).

**Pela linha de comando:**
```powershell
& "$env:LOCALAPPDATA\LLMUsageWidget\agm\bin\agm.exe" login
```
ou, dentro da pasta do `agm.exe`:
```powershell
.\agm.exe login
```
> O PowerShell **não executa programas da pasta atual** sem o prefixo `.\`. Se escrever só `agm login`, aparece "agm não é reconhecido". Não adicionamos o agm ao PATH de propósito.

O que acontece:
1. O agm abre o navegador em `http://localhost:8888` (se a porta estiver ocupada, tenta até **8892**).
2. **Escolha a conta Google** do Antigravity e autorize.
3. A página avisa que terminou; volte ao terminal.
4. **Para a segunda conta, repita** (dica: use janela anônima ou troque de conta no navegador, senão o Google escolhe a mesma automaticamente).

Opcional, para dar apelidos: `.\agm.exe alias trabalho pessoa@exemplo.com`.

## 6. Adicionar ao widget pelo menu

```powershell
python scripts\configurar_provedores.py
```
Escolha **4. Adicionar conta Antigravity via agm**. O assistente:

1. **Procura o `agm.exe`.** Se não achar, explica as 3 causas prováveis (não compilado, antivírus, outro caminho) e pergunta `[s/N]` se pode rodar o build por você (`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_agm.ps1`). Nada é executado sem o seu `s`.
2. **Mostra o SHA-256** do arquivo (só informativo).
3. Abre o menu:
   ```
   1. Fazer login de uma NOVA conta agora (abre o navegador)
   2. Usar conta que já está logada no agm
   3. Digitar e-mail/alias manualmente
   0. Cancelar
   ```
4. Opção **1** roda o `agm login` no próprio terminal (você vê a URL e as mensagens). Aviso: *"o navegador vai abrir em localhost:8888; escolha a conta Google do Antigravity; ao terminar volte aqui."* Ao terminar, o assistente segue para a lista. Códigos de erro ou Ctrl+C voltam ao menu com mensagem clara, sem alterar nada.
5. A lista vem do `agm json` (somente leitura, até 60 s). **Nenhum token é mostrado.**

Exemplo de tela:

```
Escolha: 5
Ferramenta de terceiros (agm), risco aceito; guia: docs/agm-integracao.md. ...
agm.exe: C:\Users\voce\AppData\Local\LLMUsageWidget\agm\bin\agm.exe
SHA-256: 32e15895...95cc
(compare com o do guia/build; é só informativo)

1. Fazer login de uma NOVA conta agora (abre o navegador)
2. Usar conta que já está logada no agm
3. Digitar e-mail/alias manualmente
0. Cancelar
Escolha: 2

Contas no agm:
1. trab@exemplo.com | alias: trabalho | ok  [JÁ CONFIGURADA]
2. pessoal@exemplo.com | alias: (nenhum) | ok
3. velha@exemplo.com | alias: (nenhum) | erro: auth_expired
Número da conta a adicionar (Enter cancela): 2
Nome exibido [pessoal@exemplo.com]: Antigravity — Pessoal
Conta criada: antigravity_3 (Antigravity — Pessoal). A próxima coleta já a usa.
```

- As contas **já configuradas** aparecem marcadas e não podem ser duplicadas.
- Nome exibido: Enter aceita o padrão (alias ou e-mail); vazio não é aceito.
- O provedor guarda como `agm_account` o **alias**, se houver; senão o **e-mail**. Ids são sequenciais (`antigravity_2`, `antigravity_3`…).
- Se a lista vier vazia, escolha a opção 1.
- A opção **3** é um atalho: você digita nome e e-mail/alias sem consultar o agm.
- Para trocar conta/caminho depois: **2. Configurar conta → 10. Conta/caminho do agm**.

Resultado no `config.json`:
```json
{"id": "antigravity_2", "plugin": "antigravity_agm", "display_name": "Antigravity — Trabalho",
 "kind": "quota", "agm_account": "trabalho", "timeout_seconds": 30}
```
`agm_path` é opcional (padrão `%LOCALAPPDATA%\LLMUsageWidget\agm\bin\agm.exe`).

## 7. Verificar se está funcionando

No PowerShell, na pasta do agm (ou use o caminho completo):
```powershell
.\agm.exe list    # tabela legível com as contas e as cotas
.\agm.exe json    # o JSON que o widget lê (contrato no §12)
```
Como ler a saída do `json`: cada item de `accounts` tem `email`, `alias`, `ok` e `models`. `ok: true` = cotas lidas; `ok: false` + `error` = problema (§10). `used_percent` é quanto já foi usado (58 = 58%).

**Na skin:** as contas aparecem na linha compacta como **COTA**, e os modelos na gaveta. Não há "5h" e "semana" porque o agm **não informa a duração da janela**, só o percentual usado e o horário de reinício. O widget não inventa a duração. Modelos com mesmo percentual e mesmo reinício são agrupados ("<modelo> +N").

Depois de adicionar, aguarde a próxima coleta (intervalo padrão 600 s) ou rode `scripts\collect_once.ps1`.

## 8. Manutenção

- **Renovação do token:** o `agm json` renova sozinho o token de acesso expirado (e grava o novo no banco do agm). É comportamento aceito e é a única escrita além da criação inicial dos arquivos.
- **`auth_expired`:** o login da conta deixou de valer (senha trocada, acesso revogado, token muito antigo). Solução: `agm login` de novo para aquela conta (menu 4 → 1 ou linha de comando).
- **Atualizar o agm = recompilar com commit fixo.** O script sempre compila o commit auditado. **Trocar de commit exige nova auditoria** (editar `$PinnedCommit` é decisão sua, fora do automático).
- **Remover uma conta do widget:** menu **2 → escolha a conta → 8. Remover conta**. Isso não apaga o login no agm.
- **Remover uma conta do agm:** use o comando de remoção do próprio agm (`agm --help` lista; prefira só remover contas, não rodar comandos da §9).
- **Remover tudo:**
  1. Apague `%LOCALAPPDATA%\LLMUsageWidget\agm` (clone e binário).
  2. Apague `%USERPROFILE%\.antigravity-agent` (banco, chave `.mk`, aliases).
  3. **Revogue o acesso** de cada conta em <https://myaccount.google.com/permissions> (apps de terceiros → Antigravity / Google Cloud Code). Apagar arquivos **não** revoga o token.
  4. Remova as contas `antigravity_N` do widget (menu 2 → 8).

## 9. Comandos a EVITAR

O widget só usa `json`. Não rode estes (mexem em credenciais/processos fora do escopo):

| Comando | O que faz (e por que evitar) |
|---|---|
| `switch`, `auto-switch` | Gravam a conta escolhida no Credential Manager (`gemini:antigravity`) e no `state.vscdb` do IDE e **encerram à força** o Antigravity. Sobrescrevem a conta logada do app. |
| `import-ide` | Lê o `state.vscdb` do IDE e importa a conta logada (leitura de credenciais do app). |
| `import-cli` | Lê o Credential Manager e importa o token dali. |
| `export`, `import-backup` | Despejam/gravam **tokens em texto**. Risco de vazamento. |
| `watch`, `doctor`, `sync` | Observam/leem o IDE e o Credential Manager e podem gravar. |

**Seguros:** `login`, `list`, `info`, `refresh`, `refresh-all`, `json`, `alias`.

## 10. Solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| "`agm` não é reconhecido…" | O PowerShell não roda da pasta atual sem `.\`; o agm não está no PATH (de propósito). | Use `.\agm.exe` na pasta do binário, o caminho completo ou o menu 5. |
| Arquivo `agm.exe` sumiu / "acesso negado" | Antivírus bloqueou ou removeu. | §4: ver quarentena, conferir hash, restaurar, exclusão só do arquivo. |
| Build falha (Go/checksum, `go.sum`) | Go antigo, sem internet, proxy, ou dependência alterada. | Confira `go version` ≥ 1.22 e internet; **não** use `-mod=mod`. Se o checksum diverge, não prossiga e investigue. |
| "HEAD difere do commit fixo" | Clone alterado. | Apague `...\agm\src` e rode o build de novo. |
| Login: porta ocupada | Outro programa usa 8888. | O agm tenta até 8892; feche o que usa as portas ou espere. |
| Navegador não abre | Navegador padrão ausente/bloqueado. | O agm imprime a URL: copie e cole no navegador. |
| `auth_expired` | Login inválido/expirado. | `agm login` de novo (menu 4 → 1). |
| `not_found` | `agm_account` não existe no agm (e-mail/alias errado). | Confira com `agm list`; corrija no menu 2 → 9. |
| `timeout` | Rede lenta ou Google demorando. | Tente depois; o limite é 30 s por conta. |
| Conta aparece sem dados | Primeira coleta ainda não rodou, ou erro acima. | Aguarde o intervalo ou rode `scripts\collect_once.ps1`; veja o erro na gaveta. |
| `agm json` lento | Contas consultadas em sequência (até 30 s cada). | Normal com muitas contas; o menu espera até 60 s. |
| "Não foi possível abrir a configuração" / `config.json` inválido | Arquivo editado com erro. | Corrija o JSON ou apague o arquivo para voltar ao padrão (faça backup). |
| Menu: "formato inesperado" | `agm.exe` diferente do nosso (sem o comando `json`). | Recompile com `build_agm.ps1`. |
| Conta mostra `unsupported` (`unknown_plugin`) logo depois de atualizar o projeto | O coletor em segundo plano carregou o código antigo na memória e não conhece o plugin novo `antigravity_agm`. | Reinicie **só** o coletor do LLM Usage: encerre o processo `pythonw.exe -m collector collect-loop --config ...\LLMUsageWidget\config.json` e rode `Start-ScheduledTask -TaskName 'LLMUsageWidget-Collector'` no PowerShell. Não crie uma segunda instância. |
| `not_found` mesmo com o `agm` logado | Erro de digitação no `agm_account` (ex.: `trabaho` em vez de `trabalho`). | Compare com a coluna de e-mail de `.\agm.exe list` e corrija no menu 2 → 9. |

### Janela de terminal piscando a cada ciclo

- **Causa:** o `agm.exe` é um programa de console. Cada `agm json --account ...` feito pelo coletor em segundo plano (`pythonw.exe -m collector collect-loop`) criava um `conhost.exe` e, com ele, uma janela de terminal visível por alguns segundos (2 contas = 2 janelas), roubando o foco e atrapalhando a digitação.
- **Correção:** todo subprocesso do coletor (`agm json`, `orca account list`) passa a usar `CREATE_NO_WINDOW` e `STARTUPINFO` com `SW_HIDE` (`collector/proc_util.py::hidden_run_kwargs()`; vazio fora do Windows). As chamadas interativas do menu (`agm login`, build) continuam visíveis de propósito. Os processos-filho do runner (`multiprocessing` com `spawn`) já herdam o `pythonw.exe` e não abrem janela — não precisam de mudança.
- **Como verificar:** reinicie o coletor (veja a linha `unknown_plugin` acima), deixe passar um ciclo e observe a tela: nenhuma janela deve aparecer. Para conferir por script, liste janelas visíveis de classe `ConsoleWindowClass`/`PseudoConsoleWindow` durante um ciclo; deve haver zero. (`CREATE_NO_WINDOW` ainda cria um `conhost.exe` oculto, então contar processos `conhost.exe` não serve como teste.)

### `auth_expired` persistente

Faça `agm login` de novo (menu 4 → 1) e **reinicie o coletor**. Se voltar a expirar em ~7 dias, registre o caso: pode ser limite do token do Google para o app.

**Retentativa por tipo de erro.** Erros que só o usuário resolve (`auth_expired`, `missing_credential`, `unsupported`) são retentados após **30 min** na 1ª falha, dobrando a cada falha consecutiva (30 min → 1 h → 2 h → 4 h) até o teto de **6 h**; assim o coletor não martela o Google com token inválido. Erros transitórios (`network`, `timeout`, `provider_unavailable`, `invalid_response`) mantêm a retentativa curta (`min(intervalo, max(120 s, intervalo/3))`, ~200 s no padrão). Sucesso zera o contador (`consecutive_failures`, campo opcional por provedor no snapshot, ignorado pela skin). O backoff longo **não prende** correções: ao reiniciar o coletor (1º ciclo do `collect-loop`, ou `collect-once` manual) a primeira tentativa de cada provedor com erro de ação-do-usuário é imediata, e mudar a configuração do provedor (`origin_signature`: conta, caminho do agm, credencial) também descarta o backoff.

## 11. Segurança e privacidade

- **Onde ficam os dados:** `%USERPROFILE%\.antigravity-agent\` — `cloud_accounts.db` (contas e tokens, cifrados), **`.mk` (chave em texto simples)** e os aliases.
- **O que o coletor lê:** só a saída de `agm json --account <x>` (e-mail, alias, modelos, percentuais, horário de reinício). Roda com `shell=False`, ambiente mínimo, diretório neutro e tempo limite.
- **O que o coletor e o menu NÃO leem:** `~/.antigravity-agent`, `.mk`, `cloud_accounts.db`, Credential Manager, `state.vscdb`. O menu **não imprime** a saída bruta do `agm json` nem do `agm login`.
- **Nunca compartilhe** `.mk` nem `cloud_accounts.db`, não os coloque em nuvem/backup público/Git.
- Rode o `agm` **fora de pastas de projetos** (ele também procura `cloud_accounts.db` no diretório atual e em `.\.config`); o widget já o executa em diretório temporário.
- Contas com e-mail/alias começando por `-` ou com caracteres estranhos são recusadas (evita injeção de argumento).

### Garantias de somente leitura de `agm json` (revisão do commit 064861a)

Fluxo chamado por `agm json` (`tools/agm/json_cmd.go`): `PersistentPreRunE` do root (`cmd/root.go:20-29`) →
`db.EnsureStore` → `db.ListAccounts` → `aliases.Load` → (token expirado) `api.ValidateAccount` →
`api.FetchLiveQuota`. Imports do nosso arquivo: apenas `internal/aliases`, `internal/api`, `internal/db` (+ stdlib e cobra).
**Não importa** `internal/credstore`, `internal/process` nem `internal/target`.

| Garantia | Evidência (arquivo:linha no commit fixo) |
|---|---|
| Não grava no Credential Manager | Só o pacote `credstore` o toca (`internal/credstore/credstore.go`); chamado apenas em `cmd/accounts.go:265` (switch), `cmd/accounts.go:424` (sync), `cmd/extras.go:281` (doctor) e `cmd/setup.go:80` (import-cli). `json_cmd.go` não o importa. |
| Não toca no `state.vscdb` | Acesso só via `db.InjectTokenIntoStateDB` (`internal/db/db.go:469`), `db.GetIDEActiveEmail` (`db.go:602`), `db.ReadIDEOAuthToken` (`db.go:627`) e `paths.FindStateDB` (`internal/paths/paths.go:175`), usados por switch (`cmd/accounts.go:270`), sync (`cmd/accounts.go:370,410`), doctor (`cmd/extras.go:269`) e import-ide (`api.ImportFromIDE`). |
| Não chama `taskkill` | Único `taskkill` em `internal/process/process.go:135` (`SwitchFlow`). O único `exec.Command` do pacote `api` é `openBrowser` (`internal/api/api.go:496-506`), usado só por `LoginInteractive`. |
| Não imprime tokens | `json_cmd.go` só imprime a struct `jsonOutput` e `agm json: <email>: <código>` em stderr; mensagens de erro de terceiros (que incluem corpo truncado, `api.go:352,386`) são descartadas após classificar. |
| Sem login/OAuth interativo | `api.LoginInteractive`/`api.LoginAndSave` não são chamados por `json`. |
| O que **pode** ser escrito | (a) `db.EnsureStore` (`db.go:63`): cria `%USERPROFILE%\.antigravity-agent\`, o `.mk` se não existir (`internal/crypto/crypto.go:26-41`) e `CREATE TABLE IF NOT EXISTS` (`db.go:73`) — vale para **qualquer** comando, inclusive `list`; (b) **renovação do token**: `api.ValidateAccount` (`api.go:471-493`) chama `db.UpdateTokenJSON` (`db.go:280`) e atualiza o access token no banco do agm — **comportamento aceito**. |

Rede: `json` só fala com `oauth2.googleapis.com/token`, `cloudcode-pa.googleapis.com` (`loadCodeAssist`) e
`daily-cloudcode-pa.sandbox.googleapis.com` (cotas) — `api.go:24-28`, com o `client_id/secret` embutido do agm (`api.go:17-18`).
`paths.FindDBPath`/`FindMasterKeyPath` (`paths.go:109,127`) também procuram em `%APPDATA%\Antigravity Manager`, no diretório atual e em `.\.config`.

**Testes realizados (sem credenciais reais).** Binário `agm.exe` SHA-256 `32e15895730f31cfc39f12221afbab8faf3776766c840ffd810af47bc5cd95cc`. Com `AGM_DATA_DIR` em diretório temporário vazio: `agm json` → `{"schema":1,…,"accounts":[]}` (código 0); `--account x@y.z` → `not_found`; banco falso com tokens fictícios → `auth_expired` (rede) / `network` (proxy inválido); nenhum token fictício apareceu em stdout/stderr. **Não validado:** o caminho de sucesso com cotas reais e a renovação real do token (exigem credenciais reais): valide com `agm json` depois do login.

### Resumo dos riscos (de [auditoria-agm.md](auditoria-agm.md))
Sem licença, mantido por uma pessoa; usa o client secret OAuth do Antigravity (possível conflito com termos do serviço); tokens em banco local com chave em texto simples; refresh token amplo (escopo `cloud-platform`). Use contas descartáveis quando possível.

## 12. Contrato técnico de `agm json`

```
agm json [--account <email|alias>]     (sem --account: todas as contas cadastradas)
```
Saída: UM objeto JSON em stdout (UTF-8), nada mais em stdout; diagnósticos curtos e SEM segredos em stderr.
Código de saída: 0 se produziu o JSON (mesmo com contas em erro); != 0 só para falha geral (ex.: banco ausente/ilegível).

```json
{
  "schema": 1,
  "generated_at": "2026-12-01T22:30:00Z",
  "accounts": [
    {
      "email": "pessoa@exemplo.com",
      "alias": "trabalho",
      "ok": true,
      "error": null,
      "models": [
        {"id": "gemini-3-pro", "label": "Gemini 3 Pro", "remaining_fraction": 0.42, "used_percent": 58, "reset_at": "2026-12-02T03:00:00Z"}
      ]
    }
  ]
}
```
- `alias`: string ou `null`. `error` (quando `ok=false`): `auth_expired` | `network` | `timeout` | `provider_unavailable` | `invalid_response` | `not_found`. `reset_at` pode ser `null`.
- NUNCA incluir access_token, refresh_token, client_secret, chave mestra, nem corpo bruto de resposta, nem stderr de terceiros.
- `used_percent = round((1 - remaining_fraction) * 100)`, limitado a [0,100].
- Se `--account` não casar com nenhuma conta: `accounts` com um item `{"email": <valor pedido>, "alias": null, "ok": false, "error": "not_found", "models": []}`.
- O comando NÃO pode: executar login, switch, import, export, tocar no Credential Manager (`gemini:antigravity`), no `state.vscdb` do IDE, nem matar processos.

Detalhes de implementação (nossa):
- `--account` casa por **e-mail exato** (sem diferenciar maiúsculas) ou por **alias** (o `agm info` casa por substring; aqui não, para não devolver a conta errada).
- `remaining_fraction` = `percentual/100`. O agm guarda a cota como inteiro (`int(remainingFraction*100)`, `internal/api/api.go:407`): **precisão de 1%** (trunca para baixo).
- Conta sem refresh token / token não decifrável → `auth_expired`. Resposta de cotas sem nenhum modelo → `invalid_response`.
- Classificação de erro: falha de rede/timeout do Go → `network`/`timeout`; HTTP 401/403 (ou 400 na renovação = `invalid_grant`) → `auth_expired`; 429/5xx → `provider_unavailable`; demais/JSON inválido → `invalid_response`. O texto dos erros de terceiros **nunca** é impresso (só o código).
- Modelos ordenados por `id`; `label` é o `id` com hífens trocados por espaço e palavras capitalizadas; o prefixo `cloudaicompanion.googleapis.com/` é removido do `id`.
- Contas consultadas em sequência (timeout de 30 s por requisição HTTP do agm).

Como o widget usa o contrato: o coletor (`collector/providers/antigravity_agm.py`) pede `json --account <x>`, exige `schema == 1`, mapeia `error` para códigos seguros (`not_found` → `missing_credential`; `auth_expired`, `network`, `timeout`, `provider_unavailable` repassados; o resto → `invalid_response`) e agrupa modelos com o mesmo `used_percent` e `reset_at`. O menu usa `agm json` (sem `--account`) só para listar e-mail/alias/estado.

## 13. Perguntas frequentes

**Preciso do agm para usar o widget com uma única conta?** Não. Com uma só conta o plugin `antigravity` direto continua funcionando (veja [multi-conta-antigravity.md](multi-conta-antigravity.md)).

**O widget faz login por mim?** Não. O login é sempre você (menu 4 → 1 ou `agm login`); o coletor só lê.

**Isso muda a conta logada no meu Antigravity?** Não, desde que você evite `switch`/`auto-switch` (§9).

**Por que não aparece "5h" e "semana"?** O agm não informa a duração das janelas; aparece "COTA".

**É seguro?** Tem riscos aceitos e documentados (§1, §11). Use contas secundárias, não compartilhe a pasta `.antigravity-agent` e revogue o acesso ao terminar (§8).

**Posso atualizar o agm?** Só recompilando o commit fixo; outro commit exige nova auditoria.

**Quanto demora a primeira compilação?** Alguns minutos (baixa o toolchain Go e dependências).

**O antivírus apagou o agm.exe, e agora?** §4.

**Como desfazer tudo?** §8, "Remover tudo".
