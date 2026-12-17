"""Testes locais de invariantes; séries artificiais somente como fixtures, nunca mercado."""
import unittest, math, io, sys, types, importlib, ast
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import numpy as np
from data_sources import sessoes,bloco_contiguo,diagnosticar,liquidez
from radar_core import limpar_ohlc,retornos_log
from rolling_garch import avaliar,serie_historica,HORIZONTES
from etf_scoring import opportunity_score,opportunity_partial,quality_score,decision_score,QUALITY_WEIGHTS
from etf_fundamentals import REGISTRO,carregar_evidencias,evidencias_oficiais,evidencias_nav,analisar,numero_br
from portfolio import GRUPOS,cotas,risco_carteira,contribuicao,proposta_por_classe,overlap_holdings
from comparador_renda_fixa import saldo,equivalente_cdi,ir_regressivo
from backtest import executar,simular
HOJE=pd.Timestamp('2026-12-17')
def hist(n=340):
    idx=sessoes('2023-01-01',HOJE-pd.Timedelta(days=1))[-n:]
    p=100*np.exp(np.cumsum(.0005+.001*np.sin(np.arange(len(idx))*.7)))
    d=pd.DataFrame({'Open':p,'High':p*1.002,'Low':p*.998,'Close':p,'Adj Close':p,'Volume':np.full(len(idx),1000.),'Volume financeiro':p*1000},index=idx)
    d.attrs['fonte']='fixture de teste; não é mercado';return d

def falha(*a,**kw):raise RuntimeError('ARCH fixture fallback')

class TestV3(unittest.TestCase):
    def test_volume_preservado(self):self.assertIn('Volume financeiro',limpar_ohlc(hist(40),HOJE))
    def test_duplicata_valida_prevalece(self):
        d=hist(40);x=d.tail(1).copy();x.High=0.;out=limpar_ohlc(pd.concat([d,x]),HOJE);self.assertEqual(len(out),40);self.assertGreater(out.High.iloc[-1],0)
    def test_lacuna(self):
        d=hist(100);x=d.drop(d.index[-10]);self.assertEqual(len(bloco_contiguo(x)),9);self.assertEqual(len(retornos_log(x)),8);self.assertEqual(diagnosticar(x,HOJE)['lacunas'],1)
    def test_giro(self):
        d=hist(80);q=liquidez(d,HOJE);self.assertAlmostEqual(q['volume'],d['Volume financeiro'].tail(60).median());self.assertIn('efetivo',q['metodo'])
    def test_giro_proxy(self):self.assertIn('proxy',liquidez(hist(80).drop(columns='Volume financeiro'),HOJE)['metodo'])
    def test_rolling_horizontes(self):
        d=hist(340)
        for t,h in HORIZONTES.items():
            b=avaliar(d,d.index[-1],t,arch_factory=falha);self.assertEqual(b['data_base'],d.index[-h-1]);self.assertEqual(b['horizonte'],h);self.assertAlmostEqual(math.log(b['preco']/b['preco_base'])/b['sigma'],b['z'])
            self.assertLess(b['menos_2'],b['menos_15']);self.assertLess(b['menos_15'],b['preco_base']);self.assertLess(b['preco_base'],b['mais_15'])
    def test_causalidade(self):
        d=hist(340);alvo=d.index[-5];b=avaliar(d,alvo,'MENSAL',arch_factory=falha);x=d.copy();x.loc[alvo:,['Open','High','Low','Close','Adj Close']]*=1.2;c=avaliar(x,alvo,'MENSAL',arch_factory=falha)
        self.assertAlmostEqual(b['preco_base'],c['preco_base']);self.assertAlmostEqual(b['sigma'],c['sigma']);self.assertGreater(c['z'],b['z'])
    def test_rolling_evento(self):
        d=hist(340);b=avaliar(d,d.index[-1],'MENSAL',arch_factory=falha);x=d.copy();x.loc[x.index[-10]:,['Open','High','Low','Close']]*=.5;c=avaliar(x,x.index[-1],'MENSAL',arch_factory=falha)
        self.assertAlmostEqual(c['preco_base'],b['preco_base']*.5);self.assertAlmostEqual(c['z'],b['z'])
    def test_rolling_sem_horizonte(self):
        d=hist(70)
        with self.assertRaises(ValueError):avaliar(d,d.index[-1],'ANUAL',arch_factory=falha)
        self.assertTrue(np.isfinite(avaliar(d,d.index[-1],'MENSAL',arch_factory=falha)['z']))
    def test_rolling_sem_lacuna(self):
        d=hist(340);d=d.drop(d.index[-7]);
        with self.assertRaises(ValueError):avaliar(d,d.index[-1],'MENSAL',arch_factory=falha)
    def test_serie_historica(self):
        d=hist(340);s,e=serie_historica(d,d.index[-4],d.index[-1],arch_factory=falha);self.assertEqual(len(s),12);self.assertEqual(len(e),0)
    def test_score_direcao(self):self.assertGreater(opportunity_score([-3]*3),opportunity_score([3]*3));self.assertEqual(opportunity_score([0]*3),50)
    def test_score_ausente(self):self.assertTrue(np.isnan(opportunity_score([-2,np.nan,-2])));self.assertAlmostEqual(opportunity_partial([-2,np.nan,-2])[1],.65)
    def test_qualidade(self):
        a=quality_score({'pl':90});self.assertTrue(np.isnan(a['score']));self.assertEqual(a['cobertura'],.1);self.assertEqual(a['parcial'],90)
        self.assertEqual(quality_score(dict.fromkeys(QUALITY_WEIGHTS,80))['score'],80)
    def test_decision_gate(self):self.assertTrue(np.isnan(decision_score(90,100,90,90,False)));self.assertAlmostEqual(decision_score(80,60,100,40),70.)
    def test_cadastro(self):self.assertEqual(set(REGISTRO),set(GRUPOS));self.assertEqual(len(REGISTRO),18)
    def test_evidencias_validas(self):
        d,e=evidencias_oficiais(HOJE);self.assertIn('IVVB11',d);self.assertEqual(d['IVVB11']['pl_brl']['valor'],8677778237);self.assertEqual(len(e),0)
    def test_evidencia_invalida(self):
        txt='ticker,campo,valor,fonte,data_referencia,justificativa\nIVVB11,pl_brl,100,http://example.com,2026-12-20,fixture\n'
        d,e=carregar_evidencias(txt,HOJE);self.assertFalse(d);self.assertEqual(len(e),1)
    def test_fundamentos_sem_historico(self):
        a=analisar('IVVB11',pd.DataFrame(),HOJE);self.assertTrue(np.isnan(a['Quality Score']));self.assertIsNone(a['Giro mediano R$'])
    def test_numero_br(self):self.assertEqual(numero_br('R$ 32.882.740,00'),32882740);self.assertIsNone(numero_br('Não disponível'))
    def test_nav_tracking(self):
        d=hist(70);csv=pd.DataFrame(dict(ticker='IVVB11',data=d.index.strftime('%Y-%m-%d'),nav_total_return=d.Close.values,benchmark_total_return=d.Close.values,pl_brl=100,fonte='https://example.com/fixture',justificativa='fixture de teste')).to_csv(index=False)
        o,e=evidencias_nav(csv,HOJE);self.assertFalse(e);self.assertAlmostEqual(o['IVVB11']['tracking_error_pct']['valor'],0.)
    def test_cotas(self):
        x=cotas(1000,{'A':50,'B':50},{'A':30,'B':80});self.assertEqual(x.Cotas.tolist(),[16,6]);self.assertAlmostEqual(x.Valor.sum()+x.Residual.sum(),1000)
    def test_risco(self):
        d=hist(100);r=risco_carteira({'A':d,'B':d},{'A':60,'B':40},HOJE);self.assertEqual(r['n'],99);self.assertAlmostEqual(r['correlacao'].iloc[0,1],1.)
    def test_contribuicao(self):self.assertEqual(contribuicao('GPUS11',{'IVVB11':20},{'S&P 500':40}),50)
    def test_proposta(self):
        d=pd.DataFrame({'Ativo':['IVVB11','GPUS11'],'Classe':['S&P 500']*2,'Decision':[np.nan,90]});p,f=proposta_por_classe(d,{'S&P 500':60,'Ouro':40});self.assertEqual(p,{'GPUS11':60});self.assertEqual(f,['Ouro'])
    def test_overlap(self):
        txt='ticker,identificador,peso_pct,data,fonte,setor,pais\nIVVB11,X,60,2026-12-01,https://example.com/fixture,T,EUA\nIVVB11,Y,40,2026-12-01,https://example.com/fixture,T,EUA\nGPUS11,X,100,2026-12-01,https://example.com/fixture,T,EUA\n'
        r=overlap_holdings(txt,{'IVVB11':50,'GPUS11':50},HOJE);self.assertEqual(r['overlap'].loc['IVVB11','GPUS11'],60);self.assertEqual(r['empresas']['X'],80)
    def test_ir_fronteiras(self):self.assertEqual([ir_regressivo(x) for x in [180,181,360,361,720,721]],[.225,.20,.20,.175,.175,.15])
    def test_cdb_etf(self):
        self.assertAlmostEqual(saldo(1000,.1,365,252),1082.5);self.assertAlmostEqual(saldo(1000,.1,365,252,.15),1085)
        self.assertAlmostEqual(equivalente_cdi(1082.5,1000,.1,365,252),100,places=6)
    def test_rolagem(self):self.assertLess(saldo(1000,.1,730,504,vencimento=365),saldo(1000,.1,730,504))
    def test_backtest_execucao_posterior(self):
        d=hist(30);s=pd.DataFrame({'z':[-2]+[0]*29,'diagnostico':['']*30},index=d.index);r=executar(d,s)
        self.assertFalse(r.compra_sinal.iloc[0]);self.assertTrue(r.compra_sinal.iloc[1]);self.assertTrue(r.sinal_para_proximo_pregao.iloc[0]);self.assertAlmostEqual(r.patrimonio_dca.iloc[0],100)
    def test_backtest_rolling(self):
        d=hist(100);r=simular('IVVB11',d,d.index[-8],'Rolling GARCH',hoje=HOJE);self.assertEqual(len(r),8);self.assertEqual(r.z.notna().sum(),8)
    def test_original_funcoes(self):
        # Verificação estática adicional executada no empacotamento; aqui contratos públicos essenciais.
        a=ast.parse(Path(__file__).with_name('app.py').read_text());n={x.name for x in a.body if isinstance(x,ast.FunctionDef)}
        self.assertTrue({'main','renderizar_tabela','renderizar_grafico','calcular_bandas_periodo','calcular_hybrid_rank','rolling_atual_cache','renderizar_z_historico'}.issubset(n))

class State(dict):
    __getattr__=dict.__getitem__
    __setattr__=dict.__setitem__
class Dummy:
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def __getattr__(self,k):return lambda *a,**kw:None

def cache_data(*a,**kw):
    def wrap(fn):fn.clear=lambda:None;return fn
    return wrap

class TestIntegracaoMock(unittest.TestCase):
    def test_app_radar_graph_and_fundamentos(self):
        st=types.ModuleType('streamlit');st.cache_data=cache_data;st.set_page_config=lambda **kw:None;st.markdown=lambda *a,**kw:None;st.session_state=State(versao_motor='2.0',radar='old');st.progress=lambda *a,**kw:Dummy();st.empty=lambda:Dummy();st.columns=lambda n:[Dummy() for _ in range(n if isinstance(n,int) else len(n))]
        yf=types.ModuleType('yfinance');arch=types.ModuleType('arch');arch.arch_model=falha
        mods={'streamlit':st,'yfinance':yf,'arch':arch}
        saved={k:sys.modules.pop(k,None) for k in ['app','decision_ui']}
        try:
            with patch.dict(sys.modules,mods):
                a=importlib.import_module('app');a.agora_local=lambda:HOJE+pd.Timedelta(hours=10);a.selic_cache=lambda *x:(pd.Series(dtype=float),'fixture sem Selic')
                d=hist(340);a.baixar_historico_diario=lambda t: pd.DataFrame() if t=='DOLL39' else d.tail(70) if t=='GPUS11' else d
                a.baixar_preco_mais_recente=lambda t,h:(float(h.Close.iloc[-1]),'fixture',h.index[-1]) if not h.empty else (np.nan,'fixture',pd.NaT)
                a.inicializar_estado();self.assertEqual(st.session_state.versao_motor,'3.1');self.assertIsNone(st.session_state.radar)
                a.atualizar_dados();self.assertEqual(len(st.session_state.radar),18);self.assertEqual(st.session_state.radar.Ativo.nunique(),18)
                st.session_state.modo_bandas='Rolling GARCH';a.recalcular_visao();r=st.session_state.radar.set_index('Ativo');self.assertTrue(np.isfinite(r.loc['IVVB11','Opportunity observado']));self.assertTrue(np.isnan(r.loc['IVVB11','Opportunity Score']));self.assertTrue(np.isnan(r.loc['GPUS11','Opportunity Score']));self.assertTrue(np.isfinite(r.loc['GPUS11','Mensal Z']));self.assertTrue(np.isnan(r.loc['DOLL39','Preço atual']))
                a.renderizar_resumo_bandas('IVVB11');st.session_state.meses_rolling=3;st.session_state.tipo_grafico='Linha (fechamento)';fig,e=a.montar_grafico_dois_anos('IVVB11');self.assertGreater(len(fig.data),5)
                ui=importlib.import_module('decision_ui');ui.auto_fund_cache=lambda *a:({},[]);st.spinner=lambda *a:Dummy();f,_,err=ui.fundamentos(HOJE);self.assertEqual(len(f),18);self.assertEqual(len(err),0)
                self.assertEqual(len(a.preparar_tabela_exibicao(st.session_state.radar)),18)
        finally:
            for k,v in saved.items():
                sys.modules.pop(k,None)
                if v is not None:sys.modules[k]=v

if __name__=='__main__':unittest.main()
