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


class AntigravityMultiContaTest(unittest.TestCase):
    def test_adicionar_antigravity_gera_ids_sequenciais(self):
        from scripts.configurar_provedores import adicionar_antigravity
        with tempfile.TemporaryDirectory() as d:
            c=carregar(Path(d)/'ausente')
            a=adicionar_antigravity(c,'Antigravity — Trabalho',wincred_target='gemini:antigravity-trabalho')
            b=adicionar_antigravity(c,'Antigravity — Pessoal',credentials_path=str(Path(d)/'cred.json'))
            self.assertEqual((a['id'],b['id']),('antigravity_2','antigravity_3'))
            self.assertEqual(a['plugin'],'antigravity'); self.assertEqual(a['kind'],'quota')
            self.assertTrue(a['enabled'] and a['visible'])
            self.assertEqual(a['wincred_target'],'gemini:antigravity-trabalho'); self.assertNotIn('credentials_path',a)
            self.assertIn('credentials_path',b); self.assertNotIn('wincred_target',b)
            self.assertEqual(b['order'],a['order']+10)
            p=Path(d)/'config.json'; salvar(p,c); self.assertEqual(len(carregar(p)['providers']),len(c['providers']))
    def test_adicionar_antigravity_pula_id_usado_e_valida(self):
        from scripts.configurar_provedores import adicionar_antigravity
        c=carregar(Path('/nao/existe'))
        c['providers'].append({'id':'antigravity_2','plugin':'antigravity','order':5})
        self.assertEqual(adicionar_antigravity(c,'X',wincred_target='alvo')['id'],'antigravity_3')
        for kw in ({'wincred_target':'a/b'},{'wincred_target':'x'*129},{},{'wincred_target':'a','credentials_path':'b'}):
            with self.assertRaises(ValueError): adicionar_antigravity(c,'Y',**kw)
        with self.assertRaises(ValueError): adicionar_antigravity(c,'  ',wincred_target='a')
    def test_definir_fonte_antigravity(self):
        from scripts.configurar_provedores import adicionar_antigravity, definir_fonte_antigravity
        c=carregar(Path('/nao/existe')); a=adicionar_antigravity(c,'X',wincred_target='alvo')
        definir_fonte_antigravity(a,credentials_path='C:/x.json'); self.assertNotIn('wincred_target',a); self.assertEqual(a['credentials_path'],'C:/x.json')
        definir_fonte_antigravity(a); self.assertNotIn('credentials_path',a)
        with self.assertRaises(ValueError): definir_fonte_antigravity(next(p for p in c['providers'] if p['id']=='codex'),wincred_target='a')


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

    def test_adicionar_antigravity_pelo_menu(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.json'; cred = Path(d) / 'cred.json'
            rc, saida = self._rodar(['4', 'Antigravity Trabalho', '2', str(cred), '0'], cfg)
            self.assertEqual(rc, 0)
            self.assertIn('4. Adicionar conta Antigravity', saida)
            self.assertIn('antigravity_2', saida); self.assertIn('expira', saida)
            conta = next(x for x in carregar(cfg)['providers'] if x['id'] == 'antigravity_2')
            self.assertEqual(conta['credentials_path'], str(cred))

    def test_submenu_lista_opcao_9(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.json'
            _, saida = self._rodar(['2', '1', '0', '0'], cfg)
            self.assertIn('9. Fonte de credencial Antigravity', saida)

    def test_toda_opcao_tratada_no_main_aparece_no_menu(self):
        import re, inspect
        from scripts import configurar_provedores as m
        src = inspect.getsource(m.main)
        principal = set(re.findall(r"escolha=='(\d)'", src))
        conta = set(re.findall(r"\ba=='(\d)'", src)) | set(re.findall(r"\ba in \('(\d)','(\d)'\)", src) and
                [x for t in re.findall(r"\ba in \('(\d)','(\d)'\)", src) for x in t])
        for o in principal: self.assertRegex(m.MENU_PRINCIPAL, rf'(?m)^{o}\. ')
        for o in conta: self.assertRegex(m.MENU_CONTA, rf'(?m)^{o}\. ')
