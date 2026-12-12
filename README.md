<div align="center">

<img src="docs/assets/banner.svg" alt="LLM Usage Widget — Monitor de cotas de IA para Rainmeter" width="100%">

<br>

[![Release](https://img.shields.io/github/v/release/abnerfc01/llm-usage-widget?include_prereleases&style=for-the-badge&color=1a7f37&logo=github)](https://github.com/abnerfc01/llm-usage-widget/releases)
[![Último commit](https://img.shields.io/github/last-commit/abnerfc01/llm-usage-widget?style=for-the-badge&color=1a7f37&logo=git&logoColor=white)](https://github.com/abnerfc01/llm-usage-widget/commits/main)
[![Status](https://img.shields.io/badge/status-em%20desenvolvimento-orange?style=for-the-badge)](KANBAN.md)

![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Lua](https://img.shields.io/badge/skin-Lua%205.1-2C2D72?style=flat-square&logo=lua&logoColor=white)
![Rainmeter](https://img.shields.io/badge/Rainmeter-4.x-0078D6?style=flat-square&logo=windows11&logoColor=white)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%2010%2F11-0078D6?style=flat-square&logo=windows&logoColor=white)
![Dependências](https://img.shields.io/badge/depend%C3%AAncias%20externas-0-success?style=flat-square)
![Somente leitura](https://img.shields.io/badge/coleta-somente%20leitura-blue?style=flat-square&logo=shield&logoColor=white)
![Testes](https://img.shields.io/badge/testes-240%20passando-success?style=flat-square&logo=checkmarx&logoColor=white)
[![Issues](https://img.shields.io/github/issues/abnerfc01/llm-usage-widget?style=flat-square)](https://github.com/abnerfc01/llm-usage-widget/issues)
[![Stars](https://img.shields.io/github/stars/abnerfc01/llm-usage-widget?style=flat-square&logo=github)](https://github.com/abnerfc01/llm-usage-widget/stargazers)
[![Tamanho do código](https://img.shields.io/github/languages/code-size/abnerfc01/llm-usage-widget?style=flat-square)](https://github.com/abnerfc01/llm-usage-widget)

**Veja, direto na área de trabalho, quanto resta das cotas das suas contas de IA — sem abrir um painel por serviço.**

[Recursos](#-recursos) · [Provedores](#-provedores-suportados) · [Instalação](#-instalação-rápida) · [Gerenciar contas](#-gerenciar-contas) · [Arquitetura](#-arquitetura) · [Segurança](#-segurança-e-privacidade)

</div>

<img src="docs/assets/divider.svg" alt="" width="100%">

## 🖼️ Veja em ação

<div align="center">
<img src="docs/assets/widget-compacto.png" alt="Visão compacta: uma linha por conta mostrando a janela mais crítica, com pontos para as demais" width="430">
&nbsp;&nbsp;
<img src="docs/assets/widget-gaveta.png" alt="Gaveta de detalhes aberta com todas as janelas e modelos de uma conta" width="300">
<br><sub>Capturas reais do widget no Rainmeter, com dados sintéticos. Esquerda: visão compacta. Direita: gaveta de detalhes.</sub>
</div>

Cada linha mostra a **janela mais crítica** da conta (5H, SEMANA ou MÊS), com o rótulo, a barra, o ritmo de consumo e **pontos coloridos** para as outras janelas. Clique numa conta para abrir a gaveta com todas as janelas e modelos.

<img src="docs/assets/divider.svg" alt="" width="100%">

## ✨ Recursos

| | |
|---|---|
| 📊 **Cotas em tempo real** | Janela mais crítica de cada conta na linha (5 h, semana ou mês), com ritmo de consumo; todas as janelas e horários de reset na gaveta. |
| 🧩 **Vários provedores num só widget** | Claude, Codex, Antigravity, OpenCode Go e Cursor lado a lado, na ordem que você escolher. |
| 👥 **Múltiplas contas Antigravity** | Acompanhe mais de uma conta Antigravity ao mesmo tempo, cada uma com nome próprio, pela ferramenta `agm` (única via suportada para contas adicionais; risco aceito pelo usuário). |
| 🎛️ **Configuração por menu** | Ative, desative, oculte, reordene, renomeie, adicione e **remova** contas sem editar JSON. |
| 🔒 **Somente leitura** | Nunca renova tokens, nunca gera uso pago e nunca grava segredos no disco ou no repositório. |
| 🛡️ **Isolamento por provedor** | Cada coleta roda em processo separado com timeout; a falha de um serviço não derruba os outros. |
| 🪟 **Sem janelas piscando** | O coletor roda em segundo plano (`pythonw`) e os subprocessos usam console oculto; erros que dependem de você são retentados em intervalos crescentes (30 min a 6 h). |
| ⏱️ **Frescor confiável** | A skin recalcula o envelhecimento dos dados pelo relógio local e avisa quando estão defasados. |
| 💸 **APIs monetárias** | Gasto com moeda, período e orçamento de referência local para serviços cobrados por uso. |

<img src="docs/assets/divider.svg" alt="" width="100%">

## 🔌 Provedores suportados

| Provedor | Fonte dos dados | Credencial |
|---|---|---|
| **Claude** | Endpoint de uso (OAuth), leitura direta | `~/.claude/.credentials.json` ou caminho configurado |
| **Codex** | Endpoint de uso | `~/.codex/auth.json` |
| **Antigravity** | Resumo de cotas da conta, independente do Orca | Gerenciador de Credenciais do Windows ou arquivo configurado |
| **OpenCode Go** | Uso lido das credenciais locais | Credenciais locais do OpenCode |
| **Cursor** | Detecção de instalação (consulta de uso ainda não verificada) | — |

> Quer outro serviço? O assistente cria um modelo de plugin em `collector/providers/`; basta implementar a consulta documentada e somente leitura.

<img src="docs/assets/divider.svg" alt="" width="100%">

## 🚀 Instalação rápida

**Requisitos:** Windows, [Rainmeter](https://www.rainmeter.net/) e Python 3.12+ (sem dependências externas).

```powershell
# 1. Criar a configuração padrão (não instala serviços nem altera o Rainmeter)
py -3 -m collector init-config

# 2. Fazer uma coleta de teste
py -3 -m collector collect-once

# 3. Manter a coleta em execução (intervalo em segundos)
py -3 -m collector collect-loop --interval 300
```

Depois copie a pasta `skin/` para a pasta de skins do Rainmeter e carregue **LLMUsage**. O guia completo está no **[Manual de uso](MANUAL.md)**.

<img src="docs/assets/divider.svg" alt="" width="100%">

## 👥 Gerenciar contas

Dê dois cliques em **`Configurar-provedores.cmd`** (ou rode `py -3 scripts/configurar_provedores.py`).

| Menu | O que faz |
|---|---|
| `1` Listar | Mostra contas, estado (ativa/desativada), visibilidade, ordem e intervalo. |
| `2` Configurar conta | Ativar/desativar, mostrar/ocultar, intervalo, ordem, nome, credencial, orçamento e **remover**. |
| `3` Adicionar conta | Cria uma conta nova (desativada até o plugin ser implementado). |
| `4` Adicionar conta Antigravity via `agm` | Fluxo guiado: confere o `agm.exe`, faz o login da conta (abre o navegador), lista as contas já logadas e cria o provedor. Lê as cotas pelo comando somente leitura `agm json`. Veja o aviso de risco abaixo. |

- **Desativar** uma conta a esconde da tela e interrompe a coleta; **remover** apaga a entrada da configuração.
- Passo a passo e limites do uso de várias contas Antigravity: **[docs/multi-conta-antigravity.md](docs/multi-conta-antigravity.md)**.
- Integração opcional com a ferramenta de terceiros `agm`: **[docs/agm-integracao.md](docs/agm-integracao.md)**. Ela foi auditada ([relatório](docs/auditoria-agm.md)) e tem ressalvas de segurança: o uso é opcional e por conta e risco do usuário.

<img src="docs/assets/divider.svg" alt="" width="100%">

## 🏗️ Arquitetura

<div align="center">
<img src="docs/assets/arquitetura.svg" alt="Provedores → Coletor Python → snapshot.json → Skin Rainmeter" width="100%">
</div>

1. O **coletor** consulta cada provedor em um processo isolado, com timeout, e normaliza tudo no contrato v1.
2. O resultado é publicado de forma atômica em `%LOCALAPPDATA%\LLMUsageWidget\snapshot.json`.
3. A **skin** lê o snapshot, recalcula o frescor e desenha as barras, a gaveta de detalhes e os alertas.

| Pasta | Conteúdo |
|---|---|
| `collector/` | Coletor Python e plugins de provedores (`collector/providers/`) |
| `skin/` | Skin Rainmeter (Lua + INI) e testes da skin |
| `scripts/` | Assistente de configuração e utilitários de coleta |
| `examples/` | Exemplos de configuração |
| `tests/` | Testes automatizados do coletor |
| `docs/` | Contrato, decisões, validações e guias técnicos |
| `design/` | Especificação e mockup de design |

<img src="docs/assets/divider.svg" alt="" width="100%">

## 🔐 Segurança e privacidade

- Credenciais **nunca** são copiadas, registradas ou gravadas na configuração, no snapshot ou no repositório.
- Os tokens não são renovados pelo coletor: se expirarem, o widget mostra um aviso em vez de tentar reautenticar.
- Erros são publicados como códigos seguros (`auth_expired`, `missing_credential`, `network`…), sem resposta bruta.
- Caminhos e alvos de credencial configurados são validados antes do uso.

## 🧪 Testes

```powershell
pip install lupa                                   # necessário só para os testes da skin
python -m unittest discover -s tests -t .          # coletor
python -m unittest skin.tests.test_skin_logic skin.tests.test_live_geometry skin.tests.test_model_only `
    skin.tests.test_layout_margens skin.tests.test_disabled_accounts skin.tests.test_icon_fallback `
    skin.tests.test_janela_critica skin.tests.test_janela_generica skin.tests.runtime_qa   # skin
```

## 🗺️ Documentação

[Manual de uso](MANUAL.md) · [Contrato do coletor](docs/contrato-coletor-proposta.md) · [Múltiplas contas Antigravity](docs/multi-conta-antigravity.md) · [Integração Antigravity](docs/antigravity-integracao.md) · [Integração `agm`](docs/agm-integracao.md) · [Auditoria do `agm`](docs/auditoria-agm.md) · [Design](design/design-spec.md) · [Kanban](KANBAN.md)

## 📌 Status

Projeto em desenvolvimento ativo. Acompanhe o andamento em [KANBAN.md](KANBAN.md) e abra uma [issue](https://github.com/abnerfc01/llm-usage-widget/issues) para sugerir melhorias.

<div align="center">
<sub>Feito para quem vive no limite das cotas. ⚡</sub>
</div>
