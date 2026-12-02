"""Fluxo guiado da opção 4 (agm): sem tocar no config real nem no agm real."""
import contextlib, hashlib, io, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

from scripts import configurar_provedores as m
from scripts.configurar_provedores import carregar

WIN = sys.platform == 'win32'


def doc(*contas):
    return json.dumps({'schema': 1, 'generated_at': '2026-12-01T00:00:00Z', 'accounts': list(contas)})


def conta(email, alias=None, ok=True, error=None):
    return {'email': email, 'alias': alias, 'ok': ok, 'error': error, 'models': []}


def fake_agm(d, login_rc=0, json_text='', json_rc=0):
    """agm falso (.cmd) com saídas fixas; nunca toca em credenciais."""
    d = Path(d)
    (d / 'json.txt').write_text(json_text, encoding='utf-8')
    p = d / 'agm.cmd'
    p.write_text('@echo off\r\n'
                 'if "%%1"=="login" (echo FAKE-LOGIN-OUT& exit /b %d)\r\n'
                 'if "%%1"=="json" (type "%%~dp0json.txt"& exit /b %d)\r\n'
                 'exit /b 9\r\n' % (login_rc, json_rc), encoding='utf-8')
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.cfg = self.d / 'config.json'
        env = mock.patch.dict(os.environ, {'LLM_USAGE_WIDGET_TEST_MODE': '1'}); env.start(); self.addCleanup(env.stop)

    def rodar(self, entradas, agm, extra=()):
        buf = io.StringIO()
        patches = [mock.patch.object(m, 'default_config_path', return_value=self.cfg),
                   mock.patch.object(m, 'localizar_agm', return_value=agm),
                   mock.patch('builtins.input', side_effect=list(entradas) + ['0']),
                   *extra]
        with contextlib.ExitStack() as st:
            for p in patches: st.enter_context(p)
            st.enter_context(contextlib.redirect_stdout(buf))
            rc = m.main()
        return rc, buf.getvalue()

    def agm_contas(self):
        return [p for p in carregar(self.cfg)['providers'] if p.get('plugin') == 'antigravity_agm']


class AgmAusenteTest(Base):
    def test_ausente_explica_e_nao_executa_sem_confirmacao(self):
        with mock.patch.object(m.subprocess, 'run') as run:
            rc, s = self.rodar(['4', ''], self.d / 'nao_existe' / 'agm.exe')
        run.assert_not_called()
        self.assertIn('Não encontrei o agm.exe', s); self.assertIn('antivírus', s); self.assertIn('Antivírus e SmartScreen', s)
        self.assertEqual(self.agm_contas(), [])

    def test_ausente_confirma_build_roda_powershell_sem_shell(self):
        agm = self.d / 'bin' / 'agm.exe'
        def build(cmd, **kw):
            agm.parent.mkdir(); agm.write_bytes(b'x'); return subprocess.CompletedProcess(cmd, 0)
        with mock.patch.object(m.subprocess, 'run', side_effect=build) as run:
            rc, s = self.rodar(['4', 's', '0'], agm)
        args, kw = run.call_args
        self.assertEqual(args[0][:5], ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File'])
        self.assertTrue(args[0][5].endswith('build_agm.ps1')); self.assertFalse(kw.get('shell'))
        self.assertIn('SHA-256: ' + hashlib.sha256(b'x').hexdigest(), s)

    def test_build_com_erro(self):
        with mock.patch.object(m.subprocess, 'run', return_value=subprocess.CompletedProcess([], 3)):
            _, s = self.rodar(['4', 's'], self.d / 'agm.exe')
        self.assertIn('código 3', s)


@unittest.skipUnless(WIN, 'agm falso é um .cmd (Windows)')
class FluxoComAgmFalsoTest(Base):
    def test_login_sucesso_lista_e_cria_com_alias(self):
        agm = fake_agm(self.d, json_text=doc(conta('a@x.com', 'trab'), conta('b@x.com')))
        rc, s = self.rodar(['4', '1', '1', '', '0'], agm)
        self.assertEqual(rc, 0)
        self.assertIn('localhost:8888', s); self.assertIn('SHA-256:', s)
        self.assertIn('1. a@x.com | alias: trab | ok', s)
        (c,) = self.agm_contas()
        self.assertEqual((c['id'], c['agm_account'], c['display_name']), ('antigravity_2', 'trab', 'trab'))
        self.assertNotIn('agm_path', c)

    def test_usa_email_sem_alias_e_nome_digitado(self):
        agm = fake_agm(self.d, json_text=doc(conta('b@x.com')))
        self.rodar(['4', '2', '1', 'Minha Conta'], agm)
        (c,) = self.agm_contas(); self.assertEqual((c['agm_account'], c['display_name']), ('b@x.com', 'Minha Conta'))

    def test_marca_ja_configuradas_e_recusa(self):
        agm = fake_agm(self.d, json_text=doc(conta('a@x.com', 'trab'), conta('b@x.com')))
        self.rodar(['4', '2', '1', ''], agm)
        _, s = self.rodar(['4', '2', '1'], agm)
        self.assertIn('[JÁ CONFIGURADA]', s.split('1. a@x.com')[1].splitlines()[0])
        self.assertNotIn('[JÁ CONFIGURADA]', s.split('2. b@x.com')[1].splitlines()[0])
        self.assertIn('já está configurada', s); self.assertEqual(len(self.agm_contas()), 1)

    def test_login_com_codigo_de_erro_nao_lista(self):
        agm = fake_agm(self.d, login_rc=2, json_text=doc(conta('a@x.com')))
        _, s = self.rodar(['4', '1'], agm)
        self.assertIn('código 2', s); self.assertEqual(self.agm_contas(), []); self.assertNotIn('Contas no agm', s)

    def test_escolha_invalida(self):
        agm = fake_agm(self.d, json_text=doc(conta('a@x.com')))
        for n in ('9', 'abc', '0'):
            _, s = self.rodar(['4', '2', n], agm)
            self.assertIn('Número inválido', s)
        self.assertEqual(self.agm_contas(), [])
        _, s = self.rodar(['4', '7'], agm); self.assertIn('Opção inválida', s)

    def test_lista_vazia_orienta_login(self):
        _, s = self.rodar(['4', '2'], fake_agm(self.d, json_text=doc()))
        self.assertIn('escolha a opção 1'.lower(), s.lower())

    def test_json_invalido_e_schema_inesperado(self):
        for txt in ('nao e json', json.dumps({'schema': 2, 'accounts': []}), json.dumps([1]), json.dumps({'schema': 1, 'accounts': [{'email': 5, 'ok': True}]})):
            _, s = self.rodar(['4', '2'], fake_agm(self.d, json_text=txt))
            self.assertIn('Não foi possível concluir', s); self.assertEqual(self.agm_contas(), [])

    def test_json_codigo_de_saida_nao_zero_e_sem_vazar_saida(self):
        _, s = self.rodar(['4', '2'], fake_agm(self.d, json_text='SEGREDO-TOKEN', json_rc=1))
        self.assertIn('código 1', s); self.assertNotIn('SEGREDO-TOKEN', s)

    def test_saida_bruta_do_login_nao_e_capturada(self):
        # o login herda o terminal: o menu não captura nem reimprime a saída
        cap = {}
        real = subprocess.run
        def espia(cmd, **kw):
            if cmd[1:] == ['login']: cap.update(kw)
            return real(cmd, **kw)
        agm = fake_agm(self.d, json_text=doc())
        with mock.patch.object(m.subprocess, 'run', side_effect=espia):
            self.rodar(['4', '1'], agm)
        self.assertFalse(cap['shell']); self.assertNotIn('capture_output', cap); self.assertNotIn('stdout', cap)
        self.assertGreaterEqual(cap['timeout'], 600)

    def test_email_malicioso_na_lista_e_manual(self):
        agm = fake_agm(self.d, json_text=doc(conta('--x')))
        _, s = self.rodar(['4', '2', '1', ''], agm)
        self.assertEqual(self.agm_contas(), []); self.assertIn('Não foi possível concluir', s)
        _, s = self.rodar(['4', '3', 'Nome', '--x'], agm)
        self.assertEqual(self.agm_contas(), [])

    def test_alias_invalido_cai_no_email(self):
        agm = fake_agm(self.d, json_text=doc(conta('a@x.com', '-bad alias')))
        self.rodar(['4', '2', '1', 'N'], agm)
        (c,) = self.agm_contas(); self.assertEqual(c['agm_account'], 'a@x.com')

    def test_fallback_manual(self):
        agm = fake_agm(self.d, json_text=doc())
        _, s = self.rodar(['4', '3', 'Manual', 'pessoa@x.com'], agm)
        (c,) = self.agm_contas(); self.assertEqual((c['agm_account'], c['display_name']), ('pessoa@x.com', 'Manual'))
        _, s = self.rodar(['4', '3', '', 'pessoa@x.com'], agm); self.assertIn('Nome não pode', s)

    def test_nome_vazio_rejeitado_quando_sem_padrao(self):
        agm = fake_agm(self.d, json_text=doc(conta('')))
        _, s = self.rodar(['4', '2', '1', ''], agm); self.assertEqual(self.agm_contas(), [])


class LoginMockadoTest(Base):
    def test_keyboard_interrupt(self):
        agm = self.d / 'agm.exe'; agm.write_bytes(b'x')
        with mock.patch.object(m.subprocess, 'run', side_effect=KeyboardInterrupt):
            rc, s = self.rodar(['4', '1'], agm)
        self.assertEqual(rc, 0); self.assertIn('interrompido', s)

    def test_timeout_do_login(self):
        agm = self.d / 'agm.exe'; agm.write_bytes(b'x')
        with mock.patch.object(m.subprocess, 'run', side_effect=subprocess.TimeoutExpired('agm', 600)):
            _, s = self.rodar(['4', '1'], agm)
        self.assertIn('10 minutos', s)

    def test_json_timeout(self):
        agm = self.d / 'agm.exe'; agm.write_bytes(b'x')
        with mock.patch.object(m.subprocess, 'run', side_effect=subprocess.TimeoutExpired('agm', 60)):
            _, s = self.rodar(['4', '2'], agm)
        self.assertIn('60 s', s)


class FuncoesPurasTest(unittest.TestCase):
    def test_interpretar_e_conta_usada(self):
        (c,) = m.interpretar_agm_json(doc(conta('A@x.com', 'al', ok=False, error='auth_expired')).encode())
        self.assertEqual(c, {'email': 'A@x.com', 'alias': 'al', 'ok': False, 'error': 'auth_expired'})
        self.assertEqual(m.conta_agm_usada(c), 'al')
        self.assertTrue(m.conta_ja_configurada({'providers': [{'plugin': 'antigravity_agm', 'agm_account': 'a@X.COM'}]}, c))

    def test_menu_agm_e_textos(self):
        for o in ('1', '2', '3', '0'): self.assertRegex(m.MENU_AGM, rf'(?m)^{o}\. ')
        self.assertIn('NOVA conta', m.MENU_AGM); self.assertIn('manualmente', m.MENU_AGM)


if __name__ == '__main__':
    unittest.main()
