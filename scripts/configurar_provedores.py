"""Assistente interativo de configuração do LLM Usage Widget."""
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collector.config import builtin_default_config, default_config_path, load_config
from collector.providers.antigravity_agm import _minimal_env, resolve_agm_path, valid_agm_account


def carregar(path):
    return load_config(path) if path.exists() else builtin_default_config()


def salvar(path, config):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, nome = tempfile.mkstemp(dir=path.parent, prefix='config-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(config, f, ensure_ascii=False, indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        load_config(Path(nome))
        os.replace(nome, path)
    finally:
        if os.path.exists(nome): os.unlink(nome)


def alterar(config, identificador, **opcoes):
    conta = next((p for p in config['providers'] if p['id'] == identificador), None)
    if conta is None: raise ValueError('Conta não encontrada')
    permitidos = {'display_name', 'enabled', 'visible', 'order', 'collection_interval_seconds', 'credentials_path', 'wincred_target', 'budget'}
    if not set(opcoes) <= permitidos: raise ValueError('Opção desconhecida')
    conta.update(opcoes)


def adicionar(config, identificador, nome, tipo):
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,39}', identificador): raise ValueError('Use letras minúsculas sem acento, números e _; comece com letra.')
    if any(p['id'] == identificador for p in config['providers']): raise ValueError('Já existe uma conta com esse identificador.')
    if not nome.strip() or tipo not in ('quota','metered'): raise ValueError('Nome ou tipo inválido.')
    ordem = max((int(p.get('order', 0)) for p in config['providers']), default=0) + 10
    config['providers'].append({'id':identificador,'display_name':nome.strip(),'kind':tipo,'plugin':'metered_generic' if tipo=='metered' else 'collector.providers.'+identificador+':collect','enabled':False,'visible':True,'order':ordem,'collection_interval_seconds':600,'credential_ref':identificador+'_default'})


def remover(config, identificador):
    """Remove a conta de config['providers']. ValueError se não existir.

    Obs.: builtin_default_config só vale quando config.json NÃO existe; depois de
    salvo, o arquivo é a fonte da verdade e a conta removida não volta. O coletor
    só emite provedores presentes na configuração, então o snapshot seguinte a
    omite (o estado antigo dela não é reaproveitado).
    """
    antes = len(config['providers'])
    config['providers'] = [p for p in config['providers'] if p['id'] != identificador]
    if len(config['providers']) == antes: raise ValueError('Conta não encontrada')


_ALVO_WINCRED_RE = re.compile(r'[A-Za-z0-9:_.\- ]{1,128}')


def adicionar_antigravity(config, nome, wincred_target=None, credentials_path=None):
    """Adiciona outra conta Antigravity (id automático antigravity_N). Só caminhos/alvos, nunca tokens."""
    nome = (nome or '').strip()
    if not nome: raise ValueError('Nome não pode ficar vazio.')
    alvo = (wincred_target or '').strip() or None
    caminho = (credentials_path or '').strip() or None
    if bool(alvo) == bool(caminho): raise ValueError('Informe exatamente uma fonte: alvo do Credential Manager ou caminho de arquivo.')
    if alvo and not _ALVO_WINCRED_RE.fullmatch(alvo): raise ValueError('Alvo inválido: use até 128 caracteres entre letras, números, : _ . - e espaço.')
    usados = {p['id'] for p in config['providers']}
    n = 2
    while f'antigravity_{n}' in usados: n += 1
    ordem = max((int(p.get('order', 0)) for p in config['providers']), default=0) + 10
    conta = {'id': f'antigravity_{n}', 'plugin': 'antigravity', 'display_name': nome, 'kind': 'quota', 'enabled': True, 'visible': True, 'order': ordem, 'collection_interval_seconds': 600, 'credential_ref': f'antigravity_{n}_default'}
    if alvo: conta['wincred_target'] = alvo
    else: conta['credentials_path'] = caminho
    config['providers'].append(conta)
    return conta


def definir_fonte_antigravity(conta, wincred_target=None, credentials_path=None):
    """Troca a fonte de credencial de uma conta Antigravity (ambos vazios = alvo padrão)."""
    if conta.get('plugin') != 'antigravity': raise ValueError('Esta opção é para contas Antigravity.')
    alvo = (wincred_target or '').strip() or None
    caminho = (credentials_path or '').strip() or None
    if alvo and caminho: raise ValueError('Informe apenas uma fonte.')
    if alvo and not _ALVO_WINCRED_RE.fullmatch(alvo): raise ValueError('Alvo inválido: use até 128 caracteres entre letras, números, : _ . - e espaço.')
    conta.pop('wincred_target', None); conta.pop('credentials_path', None)
    if alvo: conta['wincred_target'] = alvo
    if caminho: conta['credentials_path'] = caminho


def adicionar_antigravity_agm(config, nome, conta, agm_path=None):
    """Adiciona conta Antigravity lida via `agm json` (id antigravity_N). Guarda só e-mail/alias e caminho, nunca token."""
    nome = (nome or '').strip()
    conta = (conta or '').strip()
    if not nome: raise ValueError('Nome não pode ficar vazio.')
    if not valid_agm_account(conta): raise ValueError('Conta inválida: use e-mail/alias com letras, números, @ . _ + - (até 254), sem começar com "-".')
    caminho = _validar_agm_path(agm_path)
    usados = {p['id'] for p in config['providers']}
    n = 2
    while f'antigravity_{n}' in usados: n += 1
    ordem = max((int(p.get('order', 0)) for p in config['providers']), default=0) + 10
    c = {'id': f'antigravity_{n}', 'plugin': 'antigravity_agm', 'display_name': nome, 'kind': 'quota', 'enabled': True, 'visible': True, 'order': ordem, 'collection_interval_seconds': 600, 'timeout_seconds': 30, 'agm_account': conta}
    if caminho: c['agm_path'] = caminho
    config['providers'].append(c)
    return c


def _validar_agm_path(agm_path):
    caminho = (agm_path or '').strip() or None
    if caminho:
        try: resolve_agm_path(caminho)
        except ValueError as e: raise ValueError(f'Caminho do agm inválido: {e}.')
    return caminho


def definir_agm(conta, agm_account=None, agm_path=None):
    """Altera conta/caminho de uma conta agm. Vazio = mantém (conta) / volta ao padrão (caminho: use agm_path='' )."""
    if conta.get('plugin') != 'antigravity_agm': raise ValueError('Esta opção é para contas Antigravity via agm.')
    if agm_account is not None and agm_account.strip():
        if not valid_agm_account(agm_account.strip()): raise ValueError('Conta inválida: use e-mail/alias com letras, números, @ . _ + - (até 254), sem começar com "-".')
        conta['agm_account'] = agm_account.strip()
    if agm_path is not None:
        caminho = _validar_agm_path(agm_path)
        if caminho: conta['agm_path'] = caminho
        else: conta.pop('agm_path', None)


def listar(config):
    print('\nContas configuradas:')
    for i, p in enumerate(sorted(config['providers'], key=lambda x: x.get('order',0)), 1):
        print(f"{i}. {p.get('display_name',p['id'])} [{p['id']}] — {'ativa' if p.get('enabled',True) else 'desativada'}, {'visível' if p.get('visible',True) else 'oculta'}; intervalo {p.get('collection_interval_seconds',600)}s; ordem {p.get('order',0)}")


def selecionar(config):
    contas=sorted(config['providers'], key=lambda x:x.get('order',0)); listar(config)
    n=input('Número da conta (Enter cancela): ').strip()
    if not n: return None
    if not n.isdigit() or not 1 <= int(n) <= len(contas): raise ValueError('Número inválido.')
    return contas[int(n)-1]


def modelo_plugin(identificador):
    path=Path(__file__).resolve().parents[1]/'collector'/'providers'/f'{identificador}.py'
    conteudo='''"""Modelo de provedor: implemente a consulta antes de ativar."""\nfrom collector.contract import safe_error\n\ndef collect(cfg, previous):\n    # Implemente uma consulta de uso documentada e somente leitura.\n    # Nunca retorne nem registre credenciais ou resposta bruta.\n    return {"ok": False, "error": safe_error("unsupported", "not_implemented")}\n'''
    with path.open('x',encoding='utf-8',newline='\n') as f: f.write(conteudo)
    return path


MENU_PRINCIPAL = '\n1. Listar contas\n2. Configurar conta\n3. Adicionar conta\n4. Adicionar conta Antigravity\n5. Adicionar conta Antigravity via agm\n0. Sair'
MENU_CONTA = '\n1. Ativar/desativar\n2. Mostrar/ocultar\n3. Intervalo de coleta\n4. Ordem\n5. Nome exibido\n6. Caminho de credencial Claude\n7. Orçamento local (API)\n8. Remover conta\n9. Fonte de credencial Antigravity (alvo ou arquivo)\n10. Conta/caminho do agm (Antigravity via agm)\n0. Cancelar'
AVISO_AGM = 'Ferramenta de terceiros (agm), risco aceito; guia: docs/agm-integracao.md. Requer `agm login` da conta (pode ser feito aqui).'
AVISO_ANTIGRAVITY = ('Atenção: o app Antigravity guarda uma conta logada por vez. Um token copiado para outro alvo/arquivo '
    'expira em ~1 h e o coletor não o renova; depois disso a conta mostra auth_expired até você atualizar a fonte. '
    'Veja docs/multi-conta-antigravity.md.')


MENU_AGM = '\n1. Fazer login de uma NOVA conta agora (abre o navegador)\n2. Usar conta que já está logada no agm\n3. Digitar e-mail/alias manualmente\n0. Cancelar'
AGM_LOGIN_TIMEOUT = 600
AGM_JSON_TIMEOUT = 60
BUILD_SCRIPT = Path(__file__).resolve().parent / 'build_agm.ps1'
TXT_AGM_AUSENTE = (
    'Não encontrei o agm.exe em: {caminho}\n'
    'O agm é a ferramenta que guarda várias contas Antigravity. Causas prováveis:\n'
    '  1. Ele ainda não foi compilado (rode scripts\\build_agm.ps1).\n'
    '  2. O antivírus bloqueou ou removeu o arquivo (veja a quarentena dele).\n'
    '  3. Ele está em outro caminho (corrija o caminho em "Conta/caminho do agm" depois).\n'
    'Guia completo: docs/agm-integracao.md (seção "Antivírus e SmartScreen"). Este assistente nunca mexe no antivírus.')
TXT_AGM_LOGIN_AVISO = ('O navegador vai abrir em localhost:8888; escolha a conta Google do Antigravity; '
                       'ao terminar volte aqui.')
TXT_AGM_LISTA_VAZIA = 'O agm não tem nenhuma conta cadastrada. Escolha a opção 1 (fazer login de uma NOVA conta).'


def localizar_agm():
    """Caminho padrão do agm.exe (não verifica existência)."""
    return resolve_agm_path(None)


def agm_sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, 'rb') as f:
        for bloco in iter(lambda: f.read(65536), b''):
            h.update(bloco)
    return h.hexdigest()


def oferecer_build(caminho):
    """Explica a ausência do agm e, com confirmação explícita (s/N), roda build_agm.ps1. True se agora existe."""
    print(TXT_AGM_AUSENTE.format(caminho=caminho))
    if input('Compilar agora com scripts/build_agm.ps1? [s/N]: ').strip().lower() not in ('s', 'sim'):
        print('Ok, nada foi executado.'); return False
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(BUILD_SCRIPT)], shell=False, timeout=1800)
    except KeyboardInterrupt:
        print('\nCompilação interrompida.'); return False
    except (OSError, subprocess.SubprocessError) as e:
        print(f'Não foi possível executar o build: {type(e).__name__}.'); return False
    if r.returncode != 0:
        print(f'O build terminou com erro (código {r.returncode}). Veja docs/agm-integracao.md, seção Solução de problemas.'); return False
    if not Path(caminho).is_file():
        print('O build terminou, mas o agm.exe não está lá: o antivírus pode tê-lo removido. Veja docs/agm-integracao.md, seção Antivírus.'); return False
    return True


def executar_login(agm_path):
    """`agm login` interativo (herda terminal; sem captura). True se terminou com código 0."""
    try:
        r = subprocess.run([str(agm_path), 'login'], shell=False, timeout=AGM_LOGIN_TIMEOUT, env=_minimal_env(), cwd=tempfile.gettempdir())
    except KeyboardInterrupt:
        print('\nLogin interrompido por você. Nenhuma conta foi adicionada ao widget.'); return False
    except subprocess.TimeoutExpired:
        print('O login passou de 10 minutos e foi encerrado. Tente de novo.'); return False
    except (OSError, subprocess.SubprocessError) as e:
        print(f'Não foi possível executar o agm: {type(e).__name__}.'); return False
    if r.returncode != 0:
        print(f'O agm login terminou com erro (código {r.returncode}). Confira a mensagem acima, se as portas 8888-8892 estão livres, e tente de novo.'); return False
    return True


def interpretar_agm_json(bruto):
    """Valida o contrato `agm json` (schema 1) e devolve só email/alias/ok/error. ValueError se inválido."""
    try: obj = json.loads(bruto.decode('utf-8-sig') if isinstance(bruto, bytes) else bruto)
    except (ValueError, UnicodeDecodeError): raise ValueError('a saída do agm não é JSON válido')
    if not isinstance(obj, dict) or obj.get('schema') != 1 or not isinstance(obj.get('accounts'), list):
        raise ValueError('a saída do agm tem formato inesperado (esperado schema 1)')
    contas = []
    for a in obj['accounts']:
        if not isinstance(a, dict) or not isinstance(a.get('email'), str) or not isinstance(a.get('ok'), bool):
            raise ValueError('a saída do agm tem formato inesperado (conta inválida)')
        alias = a['alias'] if isinstance(a.get('alias'), str) and a['alias'] else None
        erro = a['error'] if isinstance(a.get('error'), str) else None
        contas.append({'email': a['email'], 'alias': alias, 'ok': a['ok'], 'error': erro})
    return contas


def listar_contas_agm(agm_path):
    """Roda `agm json` (somente leitura) e devolve as contas validadas. ValueError com mensagem segura."""
    try:
        r = subprocess.run([str(agm_path), 'json'], shell=False, capture_output=True, timeout=AGM_JSON_TIMEOUT, env=_minimal_env(), cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: raise ValueError('o agm json demorou mais de 60 s')
    except (OSError, subprocess.SubprocessError) as e: raise ValueError(f'não foi possível executar o agm ({type(e).__name__})')
    if r.returncode != 0: raise ValueError(f'o agm json terminou com erro (código {r.returncode})')
    if len(r.stdout) > 1024 * 1024: raise ValueError('a saída do agm é grande demais')
    return interpretar_agm_json(r.stdout)


def _seguro_para_tela(texto):
    return ''.join(ch for ch in str(texto) if ch.isprintable())[:80]


def conta_agm_usada(conta):
    """Valor para agm_account: o alias se for válido, senão o e-mail."""
    return conta['alias'] if conta['alias'] and valid_agm_account(conta['alias']) else conta['email']


def conta_ja_configurada(config, conta):
    cfg = {str(p.get('agm_account', '')).lower() for p in config['providers'] if p.get('plugin') == 'antigravity_agm'}
    return bool({conta['email'].lower(), (conta['alias'] or '').lower()} & cfg)


def escolher_conta_agm(config, contas):
    """Mostra a lista e devolve a conta escolhida (None se vazia/cancelada)."""
    if not contas:
        print(TXT_AGM_LISTA_VAZIA); return None
    print('\nContas no agm:')
    for i, c in enumerate(contas, 1):
        estado = 'ok' if c['ok'] else 'erro: ' + _seguro_para_tela(c['error'] or 'desconhecido')
        marca = '  [JÁ CONFIGURADA]' if conta_ja_configurada(config, c) else ''
        print(f"{i}. {_seguro_para_tela(c['email'])} | alias: {_seguro_para_tela(c['alias']) if c['alias'] else '(nenhum)'} | {estado}{marca}")
    n = input('Número da conta a adicionar (Enter cancela): ').strip()
    if not n: return None
    if not n.isdigit() or not 1 <= int(n) <= len(contas): raise ValueError('Número inválido.')
    c = contas[int(n) - 1]
    if conta_ja_configurada(config, c): raise ValueError('Essa conta já está configurada como provedor.')
    return c


def fluxo_agm(config, path):
    """Opção 5 do menu: fluxo guiado para adicionar conta Antigravity via agm."""
    print(AVISO_AGM)
    agm = localizar_agm()
    if not agm.is_file():
        if not oferecer_build(agm) or not agm.is_file(): return
    try: print(f'agm.exe: {agm}\nSHA-256: {agm_sha256(agm)}\n(compare com o do guia/build; é só informativo)')
    except OSError as e: print(f'Não consegui calcular o SHA-256 ({type(e).__name__}).')
    print(MENU_AGM)
    op = input('Escolha: ').strip()
    if op in ('0', ''): return
    if op == '3':
        nome = input('Nome exibido (ex.: Antigravity — Trabalho): ').strip()
        conta = input('E-mail ou alias da conta no agm: ').strip()
        c = adicionar_antigravity_agm(config, nome, conta)
        salvar(path, config); print(f"Conta criada: {c['id']}."); return
    if op not in ('1', '2'): raise ValueError('Opção inválida.')
    if op == '1':
        print(TXT_AGM_LOGIN_AVISO)
        if not executar_login(agm): return
    escolhida = escolher_conta_agm(config, listar_contas_agm(agm))
    if escolhida is None: return
    padrao = _seguro_para_tela(escolhida['alias'] or escolhida['email'])
    nome = input(f'Nome exibido [{padrao}]: ').strip() or padrao
    if not nome: raise ValueError('Nome não pode ficar vazio.')
    c = adicionar_antigravity_agm(config, nome, conta_agm_usada(escolhida))
    salvar(path, config)
    print(f"Conta criada: {c['id']} ({nome}). A próxima coleta já a usa.")


def main():
    path=default_config_path()
    try: config=carregar(path)
    except (OSError,ValueError,json.JSONDecodeError) as e:
        print(f'Não foi possível abrir a configuração: {e}'); return 1
    print('Configuração de provedores — LLM Usage Widget')
    print(f'Arquivo: {path}')
    while True:
        print(MENU_PRINCIPAL)
        escolha=input('Escolha: ').strip()
        try:
            if escolha=='0': return 0
            if escolha=='1': listar(config); continue
            if escolha=='2':
                p=selecionar(config)
                if not p: continue
                print(MENU_CONTA)
                a=input('Escolha: ').strip(); v=None
                if a=='1':
                    ativar=not p.get('enabled',True); alterar(config,p['id'],enabled=ativar)
                    if not ativar: print('Conta desativada: deixa de coletar e de aparecer na tela.')
                elif a=='2': alterar(config,p['id'],visible=not p.get('visible',True))
                elif a in ('3','4'):
                    v=int(input('Segundos (mínimo 60): ' if a=='3' else 'Ordem (número inteiro): '))
                    if (a=='3' and v<60) or (a=='4' and v<0): raise ValueError('Valor fora do intervalo permitido.')
                    alterar(config,p['id'],**{('collection_interval_seconds' if a=='3' else 'order'):v})
                elif a=='5':
                    v=input('Nome exibido: ').strip()
                    if not v: raise ValueError('Nome não pode ficar vazio.')
                    alterar(config,p['id'],display_name=v)
                elif a=='6':
                    if p.get('plugin')!='claude': raise ValueError('Esta opção é para o Claude; cada plugin tem suas próprias opções.')
                    v=input('Caminho do arquivo de credenciais (Enter remove): ').strip()
                    if v: alterar(config,p['id'],credentials_path=v)
                    else: p.pop('credentials_path',None)
                    print('Informe apenas o caminho, nunca o conteúdo ou token.')
                elif a=='7':
                    if p.get('kind') not in ('metered','mixed'): raise ValueError('Orçamento disponível para contas de API monetárias.')
                    from decimal import Decimal, InvalidOperation
                    valor=input('Orçamento (ex.: 20,00; Enter remove): ').strip().replace(',', '.')
                    if not valor: p.pop('budget',None)
                    else:
                        try: numero=Decimal(valor)
                        except InvalidOperation: raise ValueError('Valor inválido.')
                        if not numero.is_finite() or numero <= 0: raise ValueError('O orçamento deve ser positivo.')
                        moeda=input('Moeda ISO (ex.: USD): ').strip().upper()
                        if not re.fullmatch(r'[A-Z]{3}',moeda): raise ValueError('Informe três letras para a moeda.')
                        periodo=input('Identificador do período igual ao do provedor (ex.: 2026-11): ').strip()
                        if not periodo: raise ValueError('O período é obrigatório.')
                        label=input('Nome do período (ex.: Novembro): ').strip() or periodo
                        alterar(config,p['id'],budget={'amount':format(numero,'f'),'currency':moeda,'period':{'id':periodo,'label':label},'source':'local_config'})
                        print('Referência local: o percentual aparece somente se gasto, moeda, período e escopo forem compatíveis.')
                elif a=='8':
                    conf=input(f"Para REMOVER a conta definitivamente, digite o identificador ({p['id']}) ou 's' (Enter cancela): ").strip()
                    if conf not in (p['id'],'s','S'): print('Remoção cancelada.'); continue
                    remover(config,p['id']); salvar(path,config)
                    print('Conta removida. Ela deixa de coletar e de aparecer na tela na próxima coleta.'); continue
                elif a=='9':
                    if p.get('plugin')!='antigravity': raise ValueError('Esta opção é para contas Antigravity.')
                    print('1 = alvo do Windows Credential Manager; 2 = arquivo JSON; Enter = padrão (gemini:antigravity)')
                    f=input('Fonte: ').strip()
                    if f=='1': definir_fonte_antigravity(p,wincred_target=input('Alvo (ex.: gemini:antigravity-trabalho): '))
                    elif f=='2': definir_fonte_antigravity(p,credentials_path=input('Caminho do arquivo JSON: '))
                    elif f=='': definir_fonte_antigravity(p)
                    else: raise ValueError('Opção inválida.')
                    print('Informe apenas alvo ou caminho, nunca o token.')
                elif a=='10':
                    if p.get('plugin')!='antigravity_agm': raise ValueError('Esta opção é para contas Antigravity via agm.')
                    c=input(f"E-mail/alias da conta no agm [{p.get('agm_account','')}] (Enter mantém): ")
                    cam=input('Caminho do agm.exe (Enter mantém; "-" volta ao padrão): ').strip()
                    definir_agm(p,agm_account=c,agm_path=None if not cam else ('' if cam=='-' else cam))
                    print('Informe apenas e-mail/alias e caminho, nunca token.')
                elif a=='0': continue
                else: raise ValueError('Opção inválida.')
                salvar(path,config); print('Configuração salva. A próxima coleta usará as alterações.')
            elif escolha=='3':
                nome=input('Nome que aparecerá na tela: ').strip(); ident=input('Identificador (ex.: deepseek_api): ').strip(); tipo=input('Tipo: 1 = cota em %, 2 = saldo/gasto de API: ').strip()
                if tipo not in ('1','2'): raise ValueError('Escolha 1 ou 2.')
                adicionar(config,ident,nome,'quota' if tipo=='1' else 'metered')
                if tipo=='1':
                    try: print('Modelo de plugin criado em:',modelo_plugin(ident))
                    except FileExistsError: print('Já existe um arquivo de plugin; ele foi preservado.')
                salvar(path,config)
                print('Conta criada DESATIVADA. Ela ainda não coleta dados: é necessário implementar e validar o plugin do serviço.')
                if tipo=='2': print('O plugin monetário genérico é um modelo, ainda sem consulta ao provedor.')
            elif escolha=='4':
                nome=input('Nome exibido (ex.: Antigravity — Trabalho): ').strip(); f=input('Fonte da credencial: 1 = outro alvo do Windows Credential Manager, 2 = arquivo JSON com token: ').strip()
                if f=='1': c=adicionar_antigravity(config,nome,wincred_target=input('Alvo do Credential Manager: '))
                elif f=='2': c=adicionar_antigravity(config,nome,credentials_path=input('Caminho do arquivo JSON: '))
                else: raise ValueError('Escolha 1 ou 2.')
                salvar(path,config); print(f"Conta criada: {c['id']}. Informe apenas alvo/caminho, nunca o token."); print(AVISO_ANTIGRAVITY)
            elif escolha=='5': fluxo_agm(config,path)
            else: print('Opção inválida.')
        except (ValueError,OSError) as e: print('Não foi possível concluir:', e)

if __name__=='__main__':
    try: raise SystemExit(main())
    except (KeyboardInterrupt,EOFError): print('\nEncerrado.'); raise SystemExit(0)
