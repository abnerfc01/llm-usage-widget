# Auditoria de segurança — `shyim/agm`

- **Repositório:** https://github.com/shyim/agm ("Multi-account CLI for Antigravity", Go)
- **Commit auditado (HEAD de `main`):** `064861a1e26088fe8ac914188fe883e0fc11b982` (merge do PR #1, 2026-11-21)
- **Tipo de auditoria:** somente leitura do código-fonte (clone em pasta temporária fora do projeto). Nada foi compilado, executado ou instalado. Nenhuma credencial real do usuário foi lida.
- **Escopo do código:** 23 arquivos versionados, ~3.800 linhas de Go (~116 KB). Li **todos** os arquivos `.go` relevantes (api, crypto, credstore, db, paths, process, cmd, proto parcial). Referências abaixo são `arquivo:linha` neste commit.

---

## 1. Resumo executivo

### Veredito: **USAR COM RESSALVAS** (para instalar) — e **NÃO integrar como fonte do coletor no estado atual**

**Por que não é malicioso (o que encontrei):**
- Todo o tráfego de rede vai para domínios do Google (5 URLs, listadas na seção 2). Não há telemetria, analytics, auto-update, GitHub, nem domínio do autor.
- Não há código ofuscado, binários embutidos, `go:embed`, `go:generate`, `plugin`, download de código em runtime. Os três `init()` só registram comandos do cobra.
- Nenhum comando roda sozinho: não há daemon nem auto-update. O único laço contínuo é `watch`, e só relê o banco local (sem rede).
- Tokens não são impressos em logs/saída. Dependências são conhecidas e fixadas por `go.sum`.

**Por que "com ressalvas" e não "seguro":**
1. Ele **guarda refresh tokens de longa duração com escopo `cloud-platform`**, cifrados com uma chave que fica **em texto puro na mesma pasta** (`.mk`). A cifra AES-GCM não protege contra quem lê a pasta (A2).
2. Usa o **client_id/client_secret do próprio Antigravity** e se apresenta com `User-Agent: antigravity/1.11.3 Darwin/arm64` (falsificado). Pode contrariar os termos do Google; há risco (não medido) de sinalização/bloqueio das contas. **Não consegui verificar a política do Google.**
3. `switch` (padrão `--target all`) **mata o IDE à força** (`taskkill /F`), **sobrescreve a credencial do Credential Manager `gemini:antigravity`** e **altera o `state.vscdb`** do IDE (A3). É destrutivo se rodado sem querer.
4. No Windows, os **tokens vão na linha de comando do PowerShell** ao gravar a credencial (A4).
5. Projeto **jovem, sem licença, 1 autor, 13 estrelas, 2 arquivos de teste** (seção 7).

**Por que não integrar agora:** o `agm` **não tem saída JSON** (nem `--json`), o `list` mostra só um mínimo por grupo sem horário de reinício, e o formato de cota dele (por modelo, sem janela) **não corresponde** ao que o coletor já espera (janelas `5h`/semana via `retrieveUserQuotaSummary`). Ver seção 8.

**Recomendação prática:**
- Se o usuário quiser instalar: **compilar do fonte no commit fixo** acima, usar **apenas** `login`, `list`, `info`, `refresh-all`. **Evitar `switch`, `auto-switch`, `import-ide`, `import-cli`, `export`** até necessidade real. Ler os achados A1–A5.
- Para o coletor: preferir (a) um pequeno patch/fork do `agm` adicionando um comando somente-leitura `--json`, ou (b) manter a coleta própria e usar o `agm` só como gerenciador de login. Detalhes na seção 8.

---

## 2. Rede — todos os hosts contatados (item 1)

Todas as URLs estão como constantes em `internal/api/api.go:20-29`:

| Host / endpoint | Uso | Linha(s) | Dados enviados |
|---|---|---|---|
| `https://accounts.google.com/o/oauth2/v2/auth` | consentimento OAuth no navegador | `api.go:25,70` | client_id, scopes, redirect_uri (sem dados do usuário) |
| `https://oauth2.googleapis.com/token` | troca de código e **refresh** | `api.go:24,82,339` | client_id, **client_secret**, code ou **refresh_token** |
| `https://www.googleapis.com/oauth2/v2/userinfo` | e-mail/nome/foto | `api.go:26,109,428` | access token (Bearer) |
| `https://cloudcode-pa.googleapis.com/v1internal:loadCodeAssist` | descobrir `project` | `api.go:28,416` | access token, `{"metadata":{"ideType":"ANTIGRAVITY"}}` |
| `https://daily-cloudcode-pa.sandbox.googleapis.com/v1internal:fetchAvailableModels` | cota por modelo | `api.go:27,371` | access token, `{"project": …}` |

- `httpClient` único, timeout 30 s (`api.go:40`). Não há proxy, nem outro `http.Client`.
- **Nenhum envio de token, e-mail ou dados a algo que não seja Google.** Busquei `https?://`, `http.` e `net.` em todos os `.go`: só aparecem esses hosts e o `localhost` do callback.
- Observação: o host de cota é o **sandbox/daily** do Google (endpoint interno de desenvolvimento, pode mudar ou sumir). O commit `016316c` (PR #1 de um colaborador externo, aceito pelo autor) trocou o host de produção por esse sandbox; a mudança é de uma linha, só troca de domínio Google (`git show 016316c`). O coletor atual usa outro host/endpoint (`daily-cloudcode-pa.googleapis.com … retrieveUserQuotaSummary`).

## 3. OAuth (item 2)

- **client_id / client_secret embutidos** em constantes: `api.go:21-22`. client_id `1071006060591-tmhs…apps.googleusercontent.com`; client_secret `GOCSPX-K58F…********` (mascarado). Segundo o README (`Security`) é "o client público do Antigravity (mesmo dos apps oficiais)". Não tenho como confirmar contra o binário oficial; trate como credencial de terceiros reaproveitada.
- **Escopos** (`api.go:31-38`): `cloud-platform` (amplo: acesso a APIs Google Cloud), `userinfo.email`, `userinfo.profile`, `cclog`, `experimentsandconfigs`, `aicode`. Também `access_type=offline`, `prompt=consent`, `include_granted_scopes=true` (`api.go:63-69`) → emite **refresh token**.
- **Servidor de callback** (`api.go:131-205`): portas 8888–8892 tentadas em ordem; **escuta só em `127.0.0.1`** (`api.go:137`, bom); redireciona para `http://localhost:%d/oauth-callback` (`api.go:147`); expira em 5 min (`api.go:202`).
- **Não valida `state` nem usa PKCE.** `AuthURL` não define `state`/`code_challenge` (`api.go:61-71`) e o handler aceita qualquer `?code=` (`api.go:159-172`). Ver A5.

## 4. Armazenamento (item 3)

- **Local:** `~/.antigravity-agent/` (`paths.go:16-25`, sobrescrevível por `AGM_DATA_DIR`, `ANTIGRAVITY_AGENT_DIR`, `AGM_DB_PATH`). Arquivos: `cloud_accounts.db` (SQLite), `.mk`, `aliases.json`.
- **Algoritmo:** AES-256-GCM, IV de 16 bytes aleatórios, formato `agm_enc_v1:iv:tag:ct` em hex (`crypto.go:19,143-172`). Campos cifrados: `token_json` e `quota_json` (`db.go:200-218`). Implementação em si é razoável (usa `crypto/rand`, GCM padrão).
- **Chave mestra:** 32 bytes aleatórios gravados **em hex puro** em `.mk`, mesma pasta do banco (`crypto.go:26-45`, README confirma). Ou seja, quem lê a pasta lê chave **e** dados → a cifra só protege contra vazamento isolado do `.db`.
- **Permissões:** `0o600` arquivo / `0o700` pasta (`crypto.go:41`, `paths.go:30`). **No Windows o Go ignora esses bits** (só afeta o atributo somente-leitura), então a proteção depende das ACLs herdadas de `%USERPROFILE%`. Não verifiquei as ACLs reais.
- **Chave alheia:** se `.mk` próprio não existir, ele procura `.mk` em pastas do "Antigravity Manager" (outro app) **e no diretório atual e `./.config`** (`paths.go:49-90,126-145`), inclusive decifrando via DPAPI/`Local State` do outro app (`crypto.go:174-235`). Ver A6.
- **Tokens em logs/saída:** não encontrei impressão de tokens. Mensagens de erro truncam o corpo HTTP (`api.go:95,121,352,386`), que podem ecoar texto do Google, mas não o token enviado. `export` grava o JSON com campos ainda cifrados (`db.go:344-386`).
- **Cópias em claro:** `switch` para IDE faz `state.vscdb.backup` **sem cifrar**, com o conteúdo original do IDE (`db.go:493,660-666`), e grava access/refresh em claro no `state.vscdb` (necessário para o IDE; `db.go:502-538`).

## 5. Superfície de execução (item 4)

- **`os/exec`** (todos os usos): abrir navegador (`api.go:496-507`: `rundll32 url.dll,FileProtocolHandler` / `open` / `xdg-open`); `security` (macOS, `credstore.go:154-188`); `secret-tool` (Linux, `credstore.go:212-227`); **`powershell -NoProfile -NonInteractive -Command`** com C# compilado em runtime via `Add-Type` para `CredWrite`/`CredRead` (`credstore.go:243-335`); `taskkill /F /IM` / `pkill -f` / `ps` (`process.go:135-159`); iniciar executáveis do IDE/agy (`process.go:77`).
- **Escreve no Credential Manager** (`gemini:antigravity`): `switch` (agy/all) e só ele (`accounts.go:260-277`, `credstore.go:239-293`). **Lê** o mesmo alvo em `import-cli`, `sync`, `doctor` (`setup.go:80`, `accounts.go:424`, `extras.go:281`).
- **Escreve no `state.vscdb` do IDE:** `switch --target ide|all` (`db.go:488-545`): faz backup, grava `antigravityUnifiedStateSync.oauthToken`, `antigravityAuthStatus`, `antigravityOnboarding` e **apaga** a chave `google.antigravity`. **Lê** em `import-ide`/`sync` (`db.go:601-643`).
- **Reinicia/mata processos:** `switch` com alvo IDE faz `taskkill /F /IM "Antigravity IDE.exe"` (e `pkill -f "Antigravity IDE"` em Linux/macOS, que casa **qualquer** processo cuja linha de comando contenha o texto) e depois relança (`process.go:41-55,127-149`). `--target agy` não mata nada.
- **Automático sem comando explícito:** **nada**. Sem daemon, sem agendador, sem auto-update. `watch` é laço manual (`extras.go:316-330`) que só chama `runList()` (sem rede). Porém **todo comando** (exceto `help`) executa `db.EnsureStore()` antes (`root.go:20-30`): cria `~/.antigravity-agent`, `.mk` e o `.db` se não existirem (efeito colateral inclusive de `list`, `info`, `status`).
- `auto-switch` e `remove` pedem confirmação `[y/N]` (`extras.go:188`, `accounts.go:467`); `switch` **não** pede confirmação.

## 6. Dependências e código suspeito (item 5)

`go.mod` (módulo `github.com/shyim/agm`, `go 1.26.5`):

| Dependência | Versão | Observação |
|---|---|---|
| `golang.org/x/sys` | v0.47.0 | oficial Go (usada para DPAPI no Windows) |
| `modernc.org/sqlite` | v1.53.0 | SQLite em Go puro, conhecido |
| `github.com/spf13/cobra` + `pflag` | v1.10.2 / v1.9.0… | CLI padrão. Marcada `// indirect` embora seja importada direto (desleixo, sem risco) |
| `modernc.org/libc`, `mathutil`, `memory`, `ncruces/go-strftime`, `remyoudompheng/bigfft`, `dustin/go-humanize`, `google/uuid`, `mattn/go-isatty`, `inconshreveable/mousetrap` | versões fixas | dependências transitivas conhecidas do modernc/cobra |

- `go.sum` presente (61 linhas), com todas as versões fixadas por hash; nenhuma dependência desconhecida ou com versão flutuante. `go.sum` também lista módulos de ferramentas (`x/tools`, `x/mod`, `pprof`, `golang-lru`, `modernc.org/cc|ccgo|gc`), normais do grafo do modernc. **Não executei `go mod verify` nem conferi os hashes contra o sumdb.**
- Inconsistência: README diz "Go 1.22+", `go.mod` exige `go 1.26.5` (compilar com toolchain antiga falhará ou baixará toolchain; use a versão exigida).
- `unsafe` só em `dpapi_windows.go` (chamada `CryptUnprotectData`). Sem `go:linkname`, `plugin`, `embed`, `generate`, sem blobs/base64 longos, sem binários versionados (`git ls-files` = só `.go`, `go.mod/sum`, README, `.gitignore`).
- `init()` (3): `cmd/accounts.go:20`, `cmd/extras.go:25`, `cmd/setup.go:14` — apenas `RootCmd.AddCommand`/flags.
- **Não há arquivo `LICENSE`**, embora o README o cite ("See LICENSE").

## 7. Maturidade (item 7)

- **Autor:** `shyim` (nome público "Soner", empresa Shopware, conta GitHub de 2013, 353 repositórios, 525 seguidores). A identidade não foi verificada além do perfil público.
- **Histórico:** 4 commits (2026-07-13 → 2026-11-21): commit inicial, migração para cobra, PR #1 de `dev-ansung` e o merge. Histórico curto; o único commit externo (PR #1) é uma troca de URL (revisado).
- **Repositório:** criado 2026-07-13, 13 estrelas, 4 forks, 0 releases, 1 issue (a do PR, fechada), 0 abertas.
- **Licença:** `licenseInfo = null` e sem `LICENSE` → **sem licença** (todos os direitos reservados por padrão; sem permissão explícita de uso/redistribuição/modificação, o que afeta um fork/patch nosso).
- **Testes:** só `cmd/completion_test.go` e `internal/proto/proto_test.go` (≈ 100 linhas). Nada para crypto, api, db ou credstore.
- **Qualidade:** código com sinais de portagem rápida de outro app TypeScript ("Matches src/shared/serialization/protobuf.ts", comentários `Persist = 1; // SESSION? ... Persist = 2`, `credstore.go:275-277`).

---

## 8. Achados por severidade

### MÉDIA

**A1 — Reuso do OAuth client do Antigravity + User-Agent falsificado.** `api.go:21-23,376,421`. O token de refresh e a cota são pedidos como se fosse o app oficial (`antigravity/1.11.3 Darwin/arm64` num PC Windows). Risco de violação de termos/sinalização das contas pelo Google; impacto real não verificado. Mitigação: usar contas descartáveis/secundárias ao testar; não usar a conta principal sem aceitar o risco.

**A2 — Chave mestra em claro ao lado dos dados; refresh tokens com escopo amplo.** `crypto.go:26-45`, `paths.go:44-47`, escopo `cloud-platform` em `api.go:32`. Qualquer processo do mesmo usuário (ou backup/sincronização da pasta de perfil) obtém tokens que permitem acessar APIs Google Cloud dessas contas, não só cota. Mitigação: manter a pasta fora de sincronização/backup em nuvem; revogar acessos em https://myaccount.google.com/permissions ao desinstalar; considerar `AGM_DATA_DIR` em local com ACL restrita.

**A3 — `switch` é destrutivo e sem confirmação.** `accounts.go:206-258`, `process.go:41,135`, `db.go:493-545`, `credstore.go:239-293`. Padrão `--target all`: encerra o Antigravity IDE com `/F` (perda de trabalho não salvo), sobrescreve `gemini:antigravity`, reescreve o `state.vscdb` e apaga a chave `google.antigravity`. Em Linux/macOS `pkill -f` pode atingir processos não relacionados cujo comando contenha "Antigravity IDE". Mitigação: nunca rodar `switch` sem `--target agy` e sem backup; ou remover o comando em um fork.

**A4 — Tokens expostos na linha de comando do PowerShell (Windows).** `credstore.go:284-288`: o payload com access e refresh tokens é interpolado no script passado via `-Command`. Fica visível na lista de processos para o mesmo usuário e pode ser registrado por *script block logging* (evento 4104) se habilitado. Afeta só `switch`/escrita (a leitura não passa token). Também compila C# em runtime (`Add-Type`), o que antivírus podem sinalizar.

### BAIXA

**A5 — OAuth sem `state` nem PKCE; HTML refletido.** `api.go:61-71,152-172`. Qualquer página/processo local pode chamar `http://localhost:888x/oauth-callback?code=…` durante a janela de login (até 5 min) e injetar o código de uma conta do atacante (login CSRF → conta alheia salva no seu store), ou `?error=…` para abortar. O parâmetro `error` é escrito sem escapar no HTML (`api.go:155`, XSS refletido em localhost). Janela curta e exige ação local, mas é prática OAuth ruim.

**A6 — Procura de `.mk`/DB em diretórios inesperados.** `paths.go:83-90,126-145`: considera `cwd` e `cwd/.config`, além das pastas do "Antigravity Manager" (inclusive `Local State`/DPAPI de outro app, `crypto.go:206-235`). Só vale se o `.mk` próprio ainda não existir (o `EnsureStore` cria o próprio primeiro), então o risco prático é pequeno, mas rodar `agm` numa pasta com `.mk` plantado faria usar essa chave.

**A7 — Efeitos colaterais em comandos "de leitura".** `root.go:20-30`: qualquer comando cria `~/.antigravity-agent`, `.mk` e DB; `doctor` chama `EnsureMasterKey()` (`extras.go:263`). Relevante para o coletor: o primeiro `list` cria um store vazio.

**A8 — Tratamento de erros/estado frágil.** `refresh-all` retorna código 0 mesmo com falhas (`extras.go`, `accounts.go:298-329`); o refresh token devolvido por Google é descartado (`api.go:451-458`, não atualiza `RefreshToken`) — se Google rotacionar, a conta fica inválida; `quota_json` não guarda horário de coleta; porcentagem é truncada (`int(frac*100)`, `api.go:407`).

### INFORMATIVA

- Sem telemetria, sem auto-update, sem daemons, sem binários/ofuscação (confirmado por grep e `git ls-files`).
- Dependências conhecidas e fixadas; sem `replace` no `go.mod`.
- Sem licença (impede redistribuir/forkar legalmente sem permissão do autor).
- Servidor local só em loopback; timeouts em HTTP e no callback.

### O que **não** consegui verificar
- Se o binário compilado equivale ao código (não compilei; recomendo compilar você mesmo).
- Hashes de `go.sum` vs sumdb; ACLs reais no Windows; se o client secret é de fato o oficial do Antigravity; política/ToS do Google para esse uso; comportamento real das APIs (não chamei nenhuma); o formato exato de resposta de `fetchAvailableModels` além do que o código lê; o código do ramo `windows` de `keychain_other.go`/`dpapi_other.go` (stubs de 9 linhas, não relevantes).
- O histórico (4 commits) foi lido por inteiro apenas na parte do PR #1; os demais são a base do código lido integralmente.

---

## 9. Integração com o coletor (item 6)

### 9.1 Comandos sem efeito colateral relevante
| Comando | Rede | Escreve | Observação |
|---|---|---|---|
| `agm list` / `ls` | **não** | só cria store vazio se não existir (A7) | usa a cota **guardada** (pode estar velha, sem timestamp) |
| `agm info <email>` | **não** | idem | cota por modelo + reset |
| `agm status` | não | idem | só conta ativa |
| `agm refresh-all` | **sim** | reescreve `token_json` e `quota_json` no `.db` do próprio agm | **não** toca Credential Manager nem IDE; **troca access token** usando refresh token + client secret; **3 requisições por conta** (token → `loadCodeAssist` → `fetchAvailableModels`; `api.go:442-468,362-412`) |
| `agm validate` | sim (só se expirado) | reescreve token | 1 requisição por conta expirada |

`list`/`info` **não** rotacionam tokens nem chamam a rede. `refresh-all` renova o access token (e não persiste um possível refresh token novo, A8) mas não afeta as credenciais do app oficial. Evitar: `switch`, `auto-switch`, `import-*`, `login`, `doctor` (cria chave).

### 9.2 Saída — **não existe JSON**
Nenhum comando aceita `--json` (grep por `json` em `cmd/` só encontra o texto de ajuda do `export`). Formato de texto exato:

`agm list` (`accounts.go:50-70`):
```
EMAIL                                STATUS          GEM-PRO  GEM-FLASH     CLAUDE
------------------------------------------------------------------------------------
fulano@gmail.com                     cli,ide,token-exp  85%  100%  40%
```
`printf("%-36s %-14s %10s %10s %10s")`; STATUS pode ser vazio ou `cli`,`ide`,`active`,`token-exp` (separados por vírgula) → dividir por espaços é **ambíguo** (4 ou 5 campos). Valores: `NN%` ou `-`. Cada coluna é o **mínimo** das porcentagens dos modelos cujo nome contém `gemini`+`pro`, `gemini`+`flash`, ou `claude` (`accounts.go:84-115`). **Sem horário de reinício.**

`agm info <email>` (`accounts.go:127-172`):
```
Account: fulano@gmail.com
Token expiry: 2026-12-01T10:00:00-03:00 (expired)

PROVIDER     MODEL                                            SCORE  RESET
------------------------------------------------------------------------------------------
GOOGLE       gemini-3-pro-high                                 85%  2026-12-01T15:00:00Z
ANTHROPIC    claude-sonnet-4-5                                 40%  2026-12-01T12:00:00Z
```
(`%-12s %-48s %5d%%  %s`; modelos ordenados por % decrescente; SCORE = **restante** `int(remainingFraction*100)`; RESET = string ISO do Google tal como veio.)

Dado subjacente (`db.Quota`, `db.go:35-43`, JSON cifrado): `{"models": {"<nome-do-modelo>": {"percentage": <int 0-100, restante>, "resetTime": "<ISO>"}}}`.

### 9.3 Mapeamento para o contrato do coletor
Contrato (`collector/contract.py`, `ALLOWED_QUOTA_KEYS`): cada cota = `{"id", "scope":{"type","id","label"}, "window":{"id","label","duration_seconds","reset_at"}, "used_percent"}`; resposta `{"ok":true,"data":{"quotas":[…]}}` ou `{"ok":false,"error":safe_error(code, key)}`.

| agm | contrato | regra |
|---|---|---|
| e-mail da conta | `scope.type="account"` (ou id da conta `antigravity_N`) | **não** gravar o e-mail na saída pública do widget se não for desejado |
| nome do modelo | `scope = {"type":"model","id":_slug(nome),"label":nome sem prefixo "cloudaicompanion.googleapis.com/"}` | |
| `percentage` (restante) | `used_percent = round(100 - percentage, 2)` | mesmo cálculo do `_map_bucket` atual (`antigravity.py:277`); precisão de 1 pt (truncado, A8) |
| `resetTime` | `window.reset_at = _iso_or_none(resetTime)` | só vem em `info`, não em `list` |
| (não existe) | `window.id`: **desconhecido** → usar um id fixo (ex.: `"unknown"`), sem `duration_seconds` | o agm **não informa a janela** (5h/semana); `fetchAvailableModels` é outro endpoint que o `retrieveUserQuotaSummary` usado hoje, com semântica diferente — **não verificado** que os números coincidem |
| status `token-exp` | só informativo; erro `auth_expired` se a cota estiver velha | `quota_json` não tem timestamp → o coletor deve marcar `stale` pelo próprio horário da coleta |

Erros: binário ausente → `missing_credential`/`unsupported`; saída não reconhecida → `invalid_response`; timeout do subprocesso → `timeout`; falha de `refresh-all` → `provider_unavailable`.

### 9.4 Comando recomendado
Como não há JSON, a opção **mais segura e estável** é: **um pequeno patch no `agm`** (fork próprio, ver licença!) que adicione um comando **somente leitura** do tipo `agm json` que imprima `{"accounts":[{"email","token_expired","quota":{"models":{…}}}]}` a partir de `db.ListAccounts()` (sem rede, sem tokens na saída), e rodar:

```
AGM_DATA_DIR=<pasta-dedicada> <AGM_BIN> json
```
(`json` é o comando **novo, a criar no patch**; não existe no agm original. Pré-requisito: `AGM_DATA_DIR` apontando para um diretório **dedicado**, não o do usuário comum, para não misturar com outros fluxos.) A atualização das cotas ficaria a cargo de um agendamento separado `agm refresh-all` (ex.: a cada 10 min), fora do ciclo de coleta, para o coletor continuar só lendo.

**Sem patch** (não recomendado, mas viável): `agm info <email>` por conta, parsing da tabela por regex (`^(GOOGLE|ANTHROPIC|OTHER)\s+(\S+)\s+(\d+)%\s+(\S+)$`). Frágil a qualquer mudança de layout; `list` não deve ser usado para dados (sem reset e colunas ambíguas).

**Alternativa a considerar:** não depender do agm — implementar no coletor a renovação OAuth. Isso exigiria embutir o client secret do Antigravity, o que hoje a documentação do projeto (`docs/multi-conta-antigravity.md`) evita explicitamente ("o widget não usa client secrets nem faz refresh OAuth"). Esta é uma **decisão de produto/risco** do usuário.

### 9.5 Mitigações (obrigatórias se integrar)
1. **Commit fixo:** `064861a1e26088fe8ac914188fe883e0fc11b982`; clonar, conferir o hash, **ler o diff** de qualquer atualização antes de subir.
2. **Compilar do fonte** localmente (`go build`, toolchain `go 1.26.5` conforme `go.mod`), em máquina do usuário; **não** usar `go install …@latest` nem binários de terceiros. Rodar `go mod verify` e `go vet` antes.
3. **Caminho do binário configurável** no `config.json` (ex.: `agm_path`), validado como arquivo absoluto existente; chamar por **lista de argumentos** (nunca `shell=True`), com `timeout` curto (ex.: 20 s para leitura; 120 s para refresh), env mínimo e `AGM_DATA_DIR` fixo.
4. **Lista de comandos permitidos** no coletor: `list`/`info`/(novo) `json`, e `refresh-all` só pelo agendador. Nunca `switch`, `auto-switch`, `import-*`, `login`, `export`, `doctor`.
5. **Não registrar stdout/stderr bruto** nos logs (e-mails). Tratar saída como dados não confiáveis (limites de tamanho, parsing estrito).
6. **Dados no disco:** `AGM_DATA_DIR` fora de pastas sincronizadas; ACL restrita ao usuário; avisar que `.mk` + `.db` equivalem a refresh tokens em claro.
7. **Contas:** testar primeiro com conta secundária (risco A1); documentar como revogar em https://myaccount.google.com/permissions.
8. **Licença:** pedir licença ao autor (issue/PR) antes de distribuir qualquer fork/patch.

---

## 10. Perguntas em aberto para decisão
1. Aceitar o risco de usar o client do Antigravity/UA falsificado (A1), mesmo só via agm?
2. Fork com `agm json` (exige licença do autor) **ou** coleta própria **ou** só instalar o agm como ferramenta manual, sem integração?
3. Janelas (5h/semana) são necessárias no widget? O agm não as fornece.
