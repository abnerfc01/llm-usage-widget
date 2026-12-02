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

## Alternativas avaliadas para a segunda conta (dezembro/2026)

Foi feita uma auditoria somente leitura da ferramenta de terceiros `shyim/agm` (commit `064861a`), descrita em [auditoria-agm.md](auditoria-agm.md). Decisão do projeto: **não integrar o `agm` ao coletor e não recomendar sua instalação**, porque:

- guarda refresh tokens com escopo `cloud-platform` cifrados com uma chave `.mk` em texto puro ao lado deles;
- usa o client secret do próprio Antigravity e falsifica o `User-Agent`, o que pode contrariar os termos do Google;
- o comando `switch` encerra o IDE à força e sobrescreve a credencial `gemini:antigravity`;
- não tem licença, não tem saída JSON e seu formato de cota não corresponde ao contrato do coletor.

Para ver várias contas Antigravity lado a lado **dentro da IDE**, a extensão Antigravity Cockpit é uma alternativa de uso comum, mas não alimenta o widget. O coletor continua somente leitura e sem renovar tokens.
