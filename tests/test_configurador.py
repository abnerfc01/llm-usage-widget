import tempfile, unittest
from pathlib import Path
from scripts.configurar_provedores import carregar, salvar, adicionar, alterar, remover

class ConfiguradorTest(unittest.TestCase):
    def test_preserva_config_e_altera_somente_conta(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'config.json'; c=carregar(p); c['extra']='mantido'; salvar(p,c)
            alterar(c,'codex',visible=False,collection_interval_seconds=900); salvar(p,c)
            r=carregar(p); self.assertEqual(r['extra'],'mantido'); self.assertFalse(next(x for x in r['providers'] if x['id']=='codex')['visible'])
    def test_adicionar_e_impedir_duplicatas(self):
        with tempfile.TemporaryDirectory() as d:
            c=carregar(Path(d)/'ausente'); adicionar(c,'deepseek','DeepSeek','metered')
            p=next(x for x in c['providers'] if x['id']=='deepseek'); self.assertEqual(p['plugin'],'metered_generic'); self.assertFalse(p['enabled'])
            with self.assertRaises(ValueError): adicionar(c,'deepseek','Outro','quota')
            with self.assertRaises(ValueError): adicionar(c,'../inseguro','Outro','quota')
    def test_desativar_e_ativar(self):
        c=carregar(Path(tempfile.gettempdir())/'ausente_cfg'); pid=c['providers'][0]['id']
        alterar(c,pid,enabled=False); self.assertFalse(c['providers'][0]['enabled'])
        alterar(c,pid,enabled=True); self.assertTrue(c['providers'][0]['enabled'])
    def test_remover_persiste_e_nao_volta(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'config.json'; c=carregar(p); salvar(p,c)
            n=len(c['providers']); remover(c,'codex'); salvar(p,c)
            r=carregar(p); self.assertEqual(len(r['providers']),n-1)
            self.assertNotIn('codex',[x['id'] for x in r['providers']])
    def test_remover_inexistente_levanta(self):
        c=carregar(Path(tempfile.gettempdir())/'ausente_cfg')
        with self.assertRaises(ValueError): remover(c,'nao_existe')


class MenuVisivelTest(unittest.TestCase):
    def _rodar(self, entradas, caminho):
        import io, contextlib
        from unittest import mock
        from scripts import configurar_provedores as m
        buf = io.StringIO()
        with mock.patch.object(m, 'default_config_path', return_value=caminho), \
             mock.patch('builtins.input', side_effect=entradas), contextlib.redirect_stdout(buf):
            rc = m.main()
        return rc, buf.getvalue()

    def test_menu_principal_sem_buracos_e_sem_fluxo_antigo(self):
        with tempfile.TemporaryDirectory() as d:
            _, saida = self._rodar(['0'], Path(d) / 'config.json')
            for n in range(5): self.assertRegex(saida, rf'(?m)^{n}\. ')
            self.assertNotRegex(saida, r'(?m)^5\. ')
            self.assertIn('4. Adicionar conta Antigravity via agm', saida)
            self.assertNotIn('Credential Manager', saida)

    def test_submenu_lista_opcao_9_agm_e_nao_10(self):
        with tempfile.TemporaryDirectory() as d:
            _, saida = self._rodar(['2', '1', '0', '0'], Path(d) / 'config.json')
            self.assertRegex(saida, r'(?m)^9\. Conta/caminho do agm')
            self.assertNotRegex(saida, r'(?m)^10\. ')
            self.assertNotIn('Fonte de credencial Antigravity', saida)

    def test_toda_opcao_tratada_no_main_aparece_no_menu(self):
        import re, inspect
        from scripts import configurar_provedores as m
        src = inspect.getsource(m.main)
        principal = set(re.findall(r"escolha=='(\d)'", src))
        conta = set(re.findall(r"\ba=='(\d+)'", src)) | set(re.findall(r"\ba in \('(\d)','(\d)'\)", src) and
                [x for t in re.findall(r"\ba in \('(\d)','(\d)'\)", src) for x in t])
        for o in principal: self.assertRegex(m.MENU_PRINCIPAL, rf'(?m)^{o}\. ')
        for o in conta: self.assertRegex(m.MENU_CONTA, rf'(?m)^{o}\. ')
        agm = set(re.findall(r"op == '(\d)'", inspect.getsource(m.fluxo_agm))) | set(re.findall(r"op not in \('(\d)', '(\d)'\)", inspect.getsource(m.fluxo_agm)) and ['1', '2'])
        self.assertTrue(agm)
        for o in agm | {'0'}: self.assertRegex(m.MENU_AGM, rf'(?m)^{o}\. ')


class AntigravityAgmTest(unittest.TestCase):
    def test_adicionar_agm_ids_sequenciais_e_campos(self):
        from scripts.configurar_provedores import adicionar_antigravity_agm
        c=carregar(Path('/nao/existe'))
        a=adicionar_antigravity_agm(c,'Antigravity — Trabalho','trab@exemplo.com')
        b=adicionar_antigravity_agm(c,'Antigravity — Pessoal','pessoal',r'C:\Ferramentas\agm.exe')
        self.assertEqual((a['id'],b['id']),('antigravity_2','antigravity_3'))
        self.assertEqual(a['plugin'],'antigravity_agm'); self.assertEqual(a['kind'],'quota')
        self.assertTrue(a['enabled'] and a['visible']); self.assertEqual(a['agm_account'],'trab@exemplo.com')
        self.assertNotIn('agm_path',a); self.assertEqual(b['agm_path'],r'C:\Ferramentas\agm.exe')
        self.assertEqual(b['order'],a['order']+10)
    def test_adicionar_agm_pula_id_usado_e_valida(self):
        from scripts.configurar_provedores import adicionar_antigravity_agm
        c=carregar(Path('/nao/existe')); c['providers'].append({'id':'antigravity_2','plugin':'antigravity','order':5})
        self.assertEqual(adicionar_antigravity_agm(c,'X','a@b.c')['id'],'antigravity_3')
        n=len(c['providers']); import os; from unittest import mock
        env=mock.patch.dict(os.environ,{'LLM_USAGE_WIDGET_TEST_MODE':'0'}); env.start(); self.addCleanup(env.stop)
        for nome,conta,cam in (('Y','--x',None),('Y','a b',None),('Y',';calc',None),('Y','',None),('  ','a@b.c',None),('Y','a@b.c','relativo/agm.exe'),('Y','a@b.c',r'C:\x\malware.exe')):
            with self.assertRaises(ValueError): adicionar_antigravity_agm(c,nome,conta,cam)
        self.assertEqual(len(c['providers']),n)
    def test_definir_agm(self):
        from scripts.configurar_provedores import adicionar_antigravity_agm, definir_agm
        c=carregar(Path('/nao/existe')); a=adicionar_antigravity_agm(c,'X','a@b.c')
        definir_agm(a,agm_account='novo@b.c',agm_path=r'C:\t\agm.exe'); self.assertEqual((a['agm_account'],a['agm_path']),('novo@b.c',r'C:\t\agm.exe'))
        definir_agm(a,agm_account='',agm_path=None); self.assertEqual(a['agm_account'],'novo@b.c')
        definir_agm(a,agm_path=''); self.assertNotIn('agm_path',a)
        with self.assertRaises(ValueError): definir_agm(a,agm_account='-rf')
        with self.assertRaises(ValueError): definir_agm(next(p for p in c['providers'] if p['id']=='codex'),agm_account='a')
    def test_menu_opcao_4_e_submenu_9(self):
        import io, contextlib
        from unittest import mock
        from scripts import configurar_provedores as m
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/'config.json'; buf=io.StringIO()
            from scripts.configurar_provedores import adicionar_antigravity_agm
            c0=carregar(cfg); adicionar_antigravity_agm(c0,'Antigravity Trabalho','trab@exemplo.com'); salvar(cfg,c0)
            entradas=['4','','2','6','9','novo@exemplo.com','','0','0']
            with mock.patch.object(m,'default_config_path',return_value=cfg), mock.patch.object(m,'localizar_agm',return_value=Path(d)/'sem'/'agm.exe'), mock.patch('builtins.input',side_effect=entradas), contextlib.redirect_stdout(buf):
                rc=m.main()
            s=buf.getvalue(); self.assertEqual(rc,0)
            self.assertIn('4. Adicionar conta Antigravity via agm',s); self.assertIn('9. Conta/caminho do agm',s)
            self.assertIn('docs/agm-integracao.md',s); self.assertIn('Antivírus e SmartScreen',s); self.assertIn('antigravity_2',s)
            conta=next(x for x in carregar(cfg)['providers'] if x['id']=='antigravity_2')
            self.assertEqual((conta['plugin'],conta['agm_account']),('antigravity_agm','novo@exemplo.com'))
