# Várias contas Antigravity

O widget pode mostrar mais de uma conta Antigravity ao mesmo tempo. Cada conta é um provedor independente (`antigravity`, `antigravity_2`, `antigravity_3`…), com nome, cache e estado de erro próprios. Se uma falhar, as outras continuam normalmente.

## Passo a passo

1. Execute `python scripts/configurar_provedores.py`.
2. Escolha **4. Adicionar conta Antigravity**.
3. Informe o nome exibido (ex.: `Antigravity — Trabalho`).
4. Escolha a fonte da credencial:
   - **1 = outro alvo do Windows Credential Manager** (ex.: `gemini:antigravity-trabalho`). Aceita até 128 caracteres entre letras, números, `: _ . -` e espaço.
   - **2 = arquivo JSON** com o token (caminho do arquivo).
5. A conta é criada como `antigravity_N` (próximo número livre), ativa e visível, com ordem = última + 10. A próxima coleta já a usa. O assistente imprime um aviso sobre os limites abaixo (uma conta logada por vez; token copiado expira em ~1 h).

Para trocar a fonte depois: **2. Configurar conta → 9. Fonte de credencial Antigravity** (Enter = volta ao alvo padrão `gemini:antigravity`).

Também é possível editar `config.json` à mão:

```json
{"id": "antigravity_2", "plugin": "antigravity", "display_name": "Antigravity — Trabalho",
 "kind": "quota", "enabled": true, "visible": true, "order": 60,
 "collection_interval_seconds": 600, "wincred_target": "gemini:antigravity-trabalho"}
```

Prioridade da fonte: `credentials_path` > `wincred_target` > alvo padrão. Um `wincred_target` inválido gera erro seguro (`missing_credential`) sem ler nada.

## Limites (leia com atenção)

- **O widget só lê o token; nunca o renova.** O token de acesso do Antigravity dura cerca de 1 hora e só o aplicativo o renova. Se o app não estiver mantendo aquela credencial atualizada, a conta mostra `auth_expired`.
- **O Antigravity guarda UMA conta logada por vez** no alvo padrão `gemini:antigravity` (o blob contém as chaves `token` com `access_token`, `refresh_token`, `token_type`, `expiry`, `expires_in`, além de `auth_method` e `id_token_email`). Ao entrar com outra conta, o alvo é sobrescrito.
- Não encontramos, nesta máquina, nenhum recurso do app para manter duas contas simultâneas gravando em alvos diferentes. O app é um derivado do VS Code, então uma segunda instância com `--user-data-dir` próprio pode isolar o perfil, mas **não verificamos** que ela grave em outro alvo do Credential Manager (o nome `gemini:antigravity` parece fixo) — provavelmente sobrescreveria o mesmo alvo.
- Caminhos realistas para uma 2ª conta: (a) outro usuário do Windows com o próprio Credential Manager (o widget teria de rodar nesse usuário); (b) você mesmo copiar, para um arquivo ou outro alvo, a credencial de uma conta logada — mas, sem renovação, ela expira em ~1 hora, servindo só como retrato pontual; (c) um script seu, fora deste projeto, que mantenha esse arquivo/alvo atualizado.
- Se você só tem uma conta logada por vez, o recurso funciona tecnicamente, mas na prática mostrará uma conta com dados e as demais com erro de credencial/expirada.

## Segurança

- O configurador pede e imprime apenas **alvos e caminhos**, nunca tokens.
- Não copie tokens para pastas sincronizadas (nuvem, Git). Arquivos de credencial devem ficar fora do repositório; o `config.json` guarda só o caminho.
- A assinatura de origem do cache é um hash que inclui o id da conta e a fonte (sem expor caminho nem segredo), então duas contas nunca reaproveitam dados uma da outra. Na primeira coleta após esta atualização o cache das contas existentes é refeito uma vez.
- O widget não usa client secrets nem faz refresh OAuth.

## Skin

A skin identifica as contas pelo `id`; nomes distintos e gavetas independentes funcionam sem alteração. Contas extras usam o ícone `default.png`, pois só existe `Icons\antigravity.png` (sugestão de design: reutilizar o ícone do Antigravity para ids `antigravity_N`).

## Caminho via `agm` (decisão do usuário, risco aceito)

Após a auditoria somente leitura da ferramenta de terceiros `shyim/agm` (commit `064861a`, [auditoria-agm.md](auditoria-agm.md)), **o usuário decidiu, ciente dos riscos, usar o `agm` como fonte de cotas de várias contas Antigravity**. Riscos conhecidos (resumo): refresh tokens com escopo `cloud-platform` cifrados com chave `.mk` em texto puro ao lado; uso do client secret do próprio Antigravity e `User-Agent` falsificado (possível conflito com os termos do Google); ferramenta sem licença. Instalação, `agm login` e o comando `agm json` (compilado no projeto, somente leitura): veja [agm-integracao.md](agm-integracao.md).

O coletor usa **apenas** `agm json --account <e-mail|alias>`; nunca `login`, `switch`, `import` ou `export`, nunca toca no Credential Manager `gemini:antigravity` nem no IDE. O `login` é feito por você, mas agora pode ser chamado **de dentro do menu** (opção 5 → 1), que também lista as contas do agm e cria o provedor sem digitar e-mail.

**Fluxo recomendado:** `python scripts\configurar_provedores.py` → **5. Adicionar conta Antigravity via agm** → (1) login de uma nova conta ou (2) usar conta já logada → escolher na lista → nome exibido. Se o `agm.exe` não existir (ou o antivírus o removeu), o menu explica e oferece compilar. Guia completo, antivírus e solução de problemas: [agm-integracao.md](agm-integracao.md).

Resultado no `config.json` (o submenu **2 → 10** altera conta/caminho depois):

```json
{"id": "antigravity_2", "plugin": "antigravity_agm", "display_name": "Antigravity — Trabalho",
 "kind": "quota", "agm_account": "trabalho@exemplo.com", "agm_path": "%LOCALAPPDATA%\\LLMUsageWidget\\agm\\bin\\agm.exe",
 "timeout_seconds": 30}
```

- `agm_path` é opcional (padrão `%LOCALAPPDATA%\LLMUsageWidget\agm\bin\agm.exe`); deve ser absoluto, existir e se chamar `agm`/`agm.exe`.
- `agm_account` só aceita `[A-Za-z0-9@._+-]{1,254}` e nunca começa com `-` (sem injeção de flag; execução com `shell=False`, ambiente mínimo, diretório neutro, tempo limite de 25 s — por isso o menu grava `timeout_seconds: 30`, pois o limite padrão do coletor é ≤ 20 s).
- Cada conta é um provedor (`antigravity_2`, `antigravity_3`…), com chamada própria; falha de uma não afeta as outras. A assinatura de origem (hash) inclui id, `agm_account` e `agm_path`.
- Erros viram códigos seguros: executável/conta ausentes ou `not_found` → `missing_credential`; `auth_expired`, `network`, `timeout`, `provider_unavailable` repassados; saída inválida ou schema ≠ 1 → `invalid_response`. stdout/stderr brutos nunca são registrados.

**Mapeamento de cotas.** O `agm json` informa por modelo apenas `used_percent` e `reset_at` (sem duração de janela). Modelos com o **mesmo `used_percent` e o mesmo `reset_at`** viram um escopo `model_group` (rótulo "<primeiro modelo> +N"), como as cotas por grupo do Antigravity direto; os demais viram escopo `model`. A janela é a genérica `quota`/"Cota" (sem `duration_seconds`), o mesmo tratamento de buckets sem janela explícita no coletor direto: o widget **não infere** 5h/semana a partir do `reset_at`, então esses modelos aparecem na gaveta, não no resumo compacto de 5h/semana. Ids: `<menor-id-do-grupo>_quota`, estáveis enquanto o agrupamento não mudar.

## Alternativas avaliadas anteriormente (dezembro/2026)

A auditoria ([auditoria-agm.md](auditoria-agm.md)) havia recomendado **não** integrar o `agm`; essa recomendação foi superada pela decisão do usuário acima (risco aceito, uso restrito a `login`/`list`/`json`). O `switch`, que encerra o IDE à força e sobrescreve `gemini:antigravity`, continua proibido para o widget.

Para ver várias contas Antigravity lado a lado **dentro da IDE**, a extensão Antigravity Cockpit é uma alternativa de uso comum, mas não alimenta o widget. O coletor continua somente leitura e sem renovar tokens.
