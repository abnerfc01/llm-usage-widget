# Integração `agm json` (cotas de várias contas Antigravity)

> Decisão do usuário, ciente dos riscos: usar a ferramenta de terceiros
> [`shyim/agm`](https://github.com/shyim/agm) **no commit fixo auditado**
> `064861a1e26088fe8ac914188fe883e0fc11b982` (ver `docs/auditoria-agm.md`).
> O agm **não tem licença** e **não tem saída JSON**. Por isso este repositório
> **não contém código do agm**: versionamos apenas um arquivo nosso
> (`tools/agm/json_cmd.go`) que o script `scripts/build_agm.ps1` injeta no clone
> local do agm antes de compilar.

## 1. O que existe neste repositório

| Arquivo | Função |
|---|---|
| `tools/agm/json_cmd.go` | Nosso subcomando `json` (cobra), somente leitura. Pacote `cmd` do agm; usa só funções já existentes dele. |
| `scripts/build_agm.ps1` | Clona/reaproveita o agm, fixa o commit, copia `json_cmd.go`, compila e imprime SHA-256. |
| `docs/agm-integracao.md` | Este documento. |

Clone de trabalho: `%LOCALAPPDATA%\LLMUsageWidget\agm\src` · binário: `%LOCALAPPDATA%\LLMUsageWidget\agm\bin\agm.exe`.

## 2. Passo a passo (para você executar)

1. **Go**: já instalado (1.23.2). O `go.mod` do agm pede Go 1.26.5; o Go 1.23 baixa
   esse toolchain sozinho (`GOTOOLCHAIN=auto`) na primeira compilação (precisa de internet).
2. **Compilar**: no PowerShell, na raiz do repositório:
   ```powershell
   pwsh -File scripts\build_agm.ps1
   ```
   O script aborta se o `HEAD` do clone não for o commit fixo, usa
   `GOFLAGS=-mod=readonly`, `go mod verify` e `go build -mod=readonly -trimpath`
   (falha se o `go.sum` divergir) e imprime o **SHA-256** do `agm.exe` e o hash do commit.
   Pode rodar de novo quando quiser (idempotente; o hash é o mesmo).
3. **Login de cada conta** — **interativo, execute você mesmo**, uma vez por conta:
   ```powershell
   & "$env:LOCALAPPDATA\LLMUsageWidget\agm\bin\agm.exe" login
   ```
   Abre o navegador em `localhost:8888` (OAuth do Google). Entre com a conta desejada
   e autorize. Repita para cada conta (use janela anônima / troque de conta no navegador).
4. **Conferir**: `agm.exe list` (tabela com cotas) e depois `agm.exe json` (JSON do contrato abaixo).
   Opcional: `agm.exe alias trabalho pessoa@exemplo.com` para dar apelidos.

> Não execute `switch`, `auto-switch`, `import-ide`, `import-cli` nem `export` (ver §5).

## 3. Contrato de saída de `agm json`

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
- `--account` casa por **e-mail exato** (sem diferenciar maiúsculas) ou por **alias**. (O `agm info` casa por substring; aqui não, para não devolver a conta errada.)
- `remaining_fraction` = `percentual/100`. O agm guarda a cota como inteiro (`int(remainingFraction*100)`, `internal/api/api.go:407`), então a **precisão é de 1%** (trunca para baixo).
- Conta sem refresh token / token não decifrável → `auth_expired`. Resposta de cotas sem nenhum modelo → `invalid_response`.
- Classificação de erro: falha de rede/timeout do Go → `network`/`timeout`; HTTP 401/403 (ou 400 na renovação = `invalid_grant`) → `auth_expired`; 429/5xx → `provider_unavailable`; demais/JSON inválido → `invalid_response`. O texto dos erros de terceiros **nunca** é impresso (só o código).
- Modelos ordenados por `id`; `label` é o `id` com hífens trocados por espaço e palavras capitalizadas; o prefixo `cloudaicompanion.googleapis.com/` é removido do `id`.
- As contas são consultadas em sequência (timeout de 30 s por requisição HTTP do agm); com muitas contas em rede lenta o comando pode demorar.

## 4. Garantias de somente leitura (revisão de código, commit 064861a)

Fluxo chamado por `agm json` (`tools/agm/json_cmd.go`): `PersistentPreRunE` do root (`cmd/root.go:20-29`) →
`db.EnsureStore` → `db.ListAccounts` → `aliases.Load` → (token expirado) `api.ValidateAccount` →
`api.FetchLiveQuota`. Imports do nosso arquivo: apenas `internal/aliases`, `internal/api`, `internal/db` (+ stdlib e cobra).
**Não importa** `internal/credstore`, `internal/process` nem `internal/target`.

| Garantia | Evidência (arquivo:linha no commit fixo) |
|---|---|
| Não grava no Credential Manager | Só o pacote `credstore` o toca (`internal/credstore/credstore.go`); é chamado apenas em `cmd/accounts.go:265` (switch), `cmd/accounts.go:424` (sync), `cmd/extras.go:281` (doctor) e `cmd/setup.go:80` (import-cli). `json_cmd.go` não o importa e nenhuma função do fluxo acima o chama. |
| Não toca no `state.vscdb` | Acesso só via `db.InjectTokenIntoStateDB` (`internal/db/db.go:469`), `db.GetIDEActiveEmail` (`db.go:602`), `db.ReadIDEOAuthToken` (`db.go:627`) e `paths.FindStateDB` (`internal/paths/paths.go:175`), chamados apenas por switch (`cmd/accounts.go:270`), sync (`cmd/accounts.go:370,410`), doctor (`cmd/extras.go:269`) e import-ide (`api.ImportFromIDE`) — fora do fluxo de `json`. |
| Não chama `taskkill` | Único `taskkill` em `internal/process/process.go:135` (`SwitchFlow`); `json_cmd.go` não importa `process`. O único `exec.Command` do pacote `api` é `openBrowser` (`internal/api/api.go:496-506`), usado só por `LoginInteractive`. |
| Não imprime tokens | `json_cmd.go` só imprime a struct `jsonOutput` (e-mail, alias, modelos) e `agm json: <email>: <código>` em stderr. As mensagens de erro do agm (que incluem corpo de resposta truncado, `api.go:352,386`) são descartadas após classificar. |
| Sem login/OAuth interativo | `api.LoginInteractive`/`api.LoginAndSave` não são chamados. |
| O que **pode** ser escrito | (a) `db.EnsureStore` (`db.go:63`): cria `%USERPROFILE%\.antigravity-agent\`, o arquivo de chave `.mk` se não existir (`internal/crypto/crypto.go:26-41`) e `CREATE TABLE IF NOT EXISTS` (`db.go:73`) — vale para **qualquer** comando do agm, inclusive `list`; (b) **renovação do token**: `api.ValidateAccount` (`api.go:471-493`) chama `db.UpdateTokenJSON` (`db.go:280`) e **atualiza o access token no banco do agm** quando está expirado — **comportamento aceito**; nada além disso (não chama `UpdateQuotaJSON`, não altera `is_active`/`last_used`). |

Rede: `json` só fala com `oauth2.googleapis.com/token` (renovação), `cloudcode-pa.googleapis.com` (`loadCodeAssist`) e
`daily-cloudcode-pa.sandbox.googleapis.com` (cotas) — `api.go:24-28`, com o `client_id/secret` embutido do agm (`api.go:17-18`).

Observação: `paths.FindDBPath`/`FindMasterKeyPath` (`paths.go:109,127`) também procuram `cloud_accounts.db`/`.mk` em
`%APPDATA%\Antigravity Manager`, no diretório atual e em `.\.config`. **Rode `agm` fora de pastas de projetos** (ou defina `AGM_DATA_DIR`).

### Testes realizados (sem credenciais reais)
Binário: `agm.exe` SHA-256 `32e15895730f31cfc39f12221afbab8faf3776766c840ffd810af47bc5cd95cc` (reprodutível: 2 compilações → mesmo hash).
Com `AGM_DATA_DIR` apontando para diretório temporário vazio:
- `agm json` → `{"schema":1,"generated_at":"…","accounts":[]}`, código 0.
- `agm json --account x@y.z` → item `not_found`, código 0.
- Banco falso (tokens fictícios em JSON puro, aceito pelo `DecryptValue`): com rede → `auth_expired` para as 3 contas (Google rejeita os tokens falsos); com proxy inválido → `network` (conta sem refresh token → `auth_expired`); alias resolvido; nenhum token fictício apareceu em stdout/stderr; código 0.
- **Não validado**: caminho de sucesso (cotas reais, `remaining_fraction`/`reset_at` vindos do Google) e a renovação real do token, pois exigem credenciais reais (proibido nesta etapa). Valide com `agm json` depois do `agm login`.

## 5. Avisos de risco (resumo de `docs/auditoria-agm.md`)

- Projeto de terceiro **sem licença**, mantido por uma pessoa; compilamos um commit fixo e não atualizamos sem nova auditoria.
- Usa o `client_id`/`client_secret` OAuth **do Antigravity** (embutidos no código) para autenticar suas contas Google — pode violar termos do serviço e levar a bloqueio/limitação da conta.
- Guarda refresh tokens em `%USERPROFILE%\.antigravity-agent\cloud_accounts.db`, criptografados com uma chave em texto simples no mesmo diretório (`.mk`): quem lê a pasta, lê as contas. Não sincronize essa pasta (nuvem/backup público).
- O refresh token dá acesso amplo à conta Google (escopo `cloud-platform`, etc.) até ser revogado.
- Use contas descartáveis/secundárias quando possível.

**Comandos a EVITAR** (mexem em credenciais/processos fora do escopo do widget):
`switch`, `auto-switch` (gravam no Credential Manager/`state.vscdb` e encerram processos do Antigravity),
`import-ide`, `import-cli` (leem `state.vscdb`/Credential Manager), `export`/`import-backup` (despejam/gravam tokens em texto), `watch`, `doctor`/`sync` (leem o IDE e o Credential Manager).
Seguros: `login`, `list`, `info`, `refresh`, `refresh-all`, `json`, `alias`.

## 6. Como remover tudo

1. Apague `%LOCALAPPDATA%\LLMUsageWidget\agm` (clone, binário).
2. Apague `%USERPROFILE%\.antigravity-agent` (banco, chave `.mk`, aliases).
3. **Revogue o acesso** de cada conta em <https://myaccount.google.com/permissions> (apps de terceiros → Antigravity/Google Cloud Code) — apagar os arquivos não revoga o refresh token.
