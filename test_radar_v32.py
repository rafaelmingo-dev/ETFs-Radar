"""Fixtures sintéticas somente para invariantes do software; NÃO dados de mercado."""
import importlib, math, sys, types, unittest
from unittest.mock import patch
import pandas as pd
import numpy as np
from alocacao_final import (montar_carteira,metas_cliente,distribuir_centavos,intervalo_decisao,candidatos_etf,renda_compativel,preco_recente,validar_perfil)
from test_radar_v3 import hist,HOJE,falha,State,cache_data
from rolling_garch import avaliar
from portfolio import GRUPOS

P=dict(capital=200000.,anos=10.,perfil='Moderado',objetivo='Crescimento patrimonial',liquidez='Flexível',reserva=0.,perda=15,acum=True)
METAS={'Selic':25.,'IPCA+':25.,'Global':40.,'Ouro':10.}

def dados(tickers=('LFTS11','B5P211','WRLD11','GLDX11')):
    f=[];d=[];precos={}
    for t in tickers:
        g=GRUPOS[t];r='Sem renda natural do ouro' if g=='Ouro' else 'Acumulação'
        d.append({'Ativo':t,'Classe':g,'Quality':np.nan,'Quality parcial':80.,'Cobertura':.5,'Opportunity':np.nan,'Piso oportunidade':45.,'Cobertura sinal':.6,'Prazo/risco':90.,'Contribuição':100.,'Decision':np.nan,'Apto pela regra':True,'Rendimentos':r,'Adequação qualitativa':'fixture','Triagem':np.nan})
        f.append({'Ativo':t,'Histórico apto':True,'n retornos':120,'Base retorno':'ajustado Yahoo','Drawdown %':-10.,'Giro mediano R$':1e6,'Cobertura giro':1.,'Fonte':'https://example.org/fixture','Situação CVM':'ATIVO','Spread %':.1})
        precos[t]={'preco':113.45,'momento':HOJE-pd.Timedelta(days=1)}
    return pd.DataFrame(d),pd.DataFrame(f),precos

def ref(prod='CDB',nome='EMISSOR FICTÍCIO DE TESTE',saldo=55000.,idx='CDI',classe=None,liq='DIARIA'):
    return {'Produto':prod,'Ativo / instituição':nome,'Saldo cenário R$':saldo,'Indexador':idx,'Classe':classe,'Liquidez':liq,'Fonte':'https://example.org/fixture','Data':str(HOJE.date()),'Elegibilidade':'Não é oferta','Taxa referência %':100.}

class TestAlocacao32(unittest.TestCase):
    def test_centavos(self):self.assertAlmostEqual(sum(distribuir_centavos(100.01,{'a':33.33,'b':33.33,'c':33.34}).values()),100.01,places=8)
    def test_meta_invalida(self):
        with self.assertRaises(ValueError):distribuir_centavos(100,{'a':99})
    def test_perfil(self):
        with self.assertRaises(ValueError):validar_perfil({**P,'reserva':300000})
    def test_diaria(self):self.assertEqual(metas_cliente({**P,'liquidez':'Diária para todo o capital'},lambda *a:METAS),{'Selic':100.})
    def test_renda_periodica(self):self.assertEqual(metas_cliente({**P,'objetivo':'Renda periódica','liquidez':'Diária para todo o capital'},lambda *a:METAS),{})
    def test_piso_teto(self):
        r=dados()[0].iloc[2];lo,hi=intervalo_decisao(r);self.assertAlmostEqual(lo,53.);self.assertAlmostEqual(hi,89.)
    def test_peso_garch(self):
        r=dados()[0].iloc[2].copy();r['Opportunity']=20.;a=intervalo_decisao(r)[0];r['Opportunity']=90.;self.assertAlmostEqual(intervalo_decisao(r)[0]-a,28.)
    def test_peso_selic(self):
        r=dados()[0].iloc[0].copy();r['Opportunity']=20.;a=intervalo_decisao(r)[0];r['Opportunity']=90.;self.assertAlmostEqual(intervalo_decisao(r)[0]-a,14.)
    def test_parcial_nao_automatico(self):
        d,f,p=dados();r=candidatos_etf(d,f,p,HOJE,{**P,'metas':METAS});self.assertEqual(len(r),4);self.assertFalse(any(x['Completo'] for x in r))
    def test_reinvestimento(self):
        d,f,p=dados();d.loc[d.Ativo.eq('WRLD11'),'Rendimentos']='Distribuição';r=candidatos_etf(d,f,p,HOJE,{**P,'metas':METAS});self.assertNotIn('WRLD11',[x['Ativo'] for x in r]);self.assertIn('GLDX11',[x['Ativo'] for x in r])
    def test_reinvestimento_desconhecido(self):
        d,f,p=dados();d.loc[d.Ativo.eq('WRLD11'),'Rendimentos']='Não confirmado';r=candidatos_etf(d,f,p,HOJE,{**P,'metas':METAS});x=next(x for x in r if x['Ativo']=='WRLD11');self.assertFalse(x['Completo']);self.assertIn('reinvestimento não confirmado',x['Pendências'])
    def test_hist_inapto(self):
        d,f,p=dados();f.loc[f.Ativo.eq('WRLD11'),'Histórico apto']=False;self.assertNotIn('WRLD11',[x['Ativo'] for x in candidatos_etf(d,f,p,HOJE,{**P,'metas':METAS})])
    def test_preco(self):self.assertIsNone(preco_recente('X',{'X':{'preco':100,'momento':'2025-01-01'}},HOJE));self.assertIsNone(preco_recente('X',{'X':{'preco':100,'momento':HOJE+pd.Timedelta(days=1)}},HOJE))
    def test_proposta_200k(self):
        d,f,p=dados();r,det=montar_carteira(P,METAS,d,f,p,HOJE);self.assertEqual(r['Valor alvo R$'].tolist(),[50000,50000,80000,20000]);self.assertAlmostEqual(r['Peso %'].sum(),100);self.assertEqual(set(r['Situação']),{'Verificar ETF'});self.assertEqual(r['Confirmado R$'].sum(),0);self.assertEqual(len(det),4)
    def test_reserva(self):
        d,f,p=dados();r,_=montar_carteira({**P,'reserva':10000},METAS,d,f,p,HOJE);self.assertEqual(r['Valor alvo R$'].sum(),200000);self.assertEqual(r.iloc[0]['Valor alvo R$'],10000)
    def test_banco_condicional(self):
        d,f,p=dados();c=pd.DataFrame([ref(),ref('ETF','LFTS11',53000,classe='Selic')]);r,_=montar_carteira(P,METAS,d,f,p,HOJE,{'Selic':(c,365)});self.assertEqual(r.iloc[0]['Situação'],'Confirmar oferta');self.assertEqual(r.iloc[0]['Valor alvo R$'],50000);self.assertEqual(r.iloc[0]['Confirmado R$'],0)
    def test_etf_vence(self):
        d,f,p=dados();c=pd.DataFrame([ref(),ref('ETF','LFTS11',56000,classe='Selic')]);r,_=montar_carteira(P,METAS,d,f,p,HOJE,{'Selic':(c,365)});self.assertEqual(r.iloc[0]['Produto / ativo'],'LFTS11');self.assertEqual(r.iloc[0]['Saldo cenário R$'],56000)
    def test_comparavel(self):
        c=pd.DataFrame([ref(),ref('CDB',idx='PRE_FIXADO',saldo=1e6),ref('ETF','B5P211',1e6,classe='IPCA+')]);self.assertEqual(len(renda_compativel('Selic',c,P)),1);self.assertEqual(len(renda_compativel('IPCA+',c,P)),1)
    def test_liquidez_bancaria(self):
        c=pd.DataFrame([ref(liq='DATA_VENCIMENTO'),ref('ETF','LFTS11',53000,classe='Selic'),ref('LCI',liq='DIARIA')]);x=renda_compativel('Selic',c,{**P,'liquidez':'Diária para todo o capital'});self.assertEqual(x.Produto.tolist(),['LCI'])
    def test_sem_dados(self):
        d,f,p=dados();f['Histórico apto']=False;r,_=montar_carteira(P,METAS,d,f,p,HOJE);self.assertEqual(r['Valor alvo R$'].sum(),200000);self.assertTrue(r.Situação.eq('Pendente').all());self.assertTrue(r.Cotas.isna().all())
    def test_cotas(self):
        d,f,p=dados();r,_=montar_carteira(P,METAS,d,f,p,HOJE);self.assertTrue((r['Valor cotas R$']<=r['Valor alvo R$']).all());self.assertTrue((r.Cotas==r.Cotas.astype(int)).all())
    def test_rolling_media(self):
        d=hist(340);d.attrs['ticker']='GLDX11';a=avaliar(d,d.index[-1],'ANUAL',arch_factory=falha);b=avaliar(d,d.index[-1],'ANUAL',arch_factory=falha,politica_media='historica');self.assertAlmostEqual(a['preco_base'],a['preco_ancora']);self.assertGreater(b['preco_base'],a['preco_base']);self.assertAlmostEqual(a['sigma'],b['sigma'])
    def test_rolling_media_selic(self):
        d=hist(340);d.attrs['ticker']='LFTS11';a=avaliar(d,d.index[-1],'MENSAL',arch_factory=falha);self.assertGreater(a['preco_base'],a['preco_ancora'])
    def test_completo_nao_e_execucao(self):
        d,f,p=dados();d['Quality']=80.;d['Opportunity']=80.;d['Decision']=80.;r,_=montar_carteira(P,METAS,d,f,p,HOJE);self.assertTrue(r.Situação.eq('Candidato com dados completos').all());self.assertEqual(r['Confirmado R$'].sum(),0.)
    def test_compara_todos_etfs_sem_trocar_score(self):
        d,f,p=dados(('LFTS11','LLFT11'));d.loc[d.Ativo.eq('LFTS11'),'Quality parcial']=95.;c=pd.DataFrame([ref('ETF','LFTS11',53000,classe='Selic'),ref('ETF','LLFT11',60000,classe='Selic')]);r,det=montar_carteira(P,{'Selic':100.},d,f,p,HOJE,{'Selic':(c,365)});self.assertEqual(r.iloc[0]['Produto / ativo'],'LFTS11');self.assertEqual(len(det[0]['comparacao']),2)
    def test_sem_sinal_nao_inventa_nota(self):
        d,f,p=dados();d['Cobertura sinal']=0.;d['Piso oportunidade']=np.nan;r,_=montar_carteira(P,METAS,d,f,p,HOJE);self.assertTrue(r.Situação.eq('Verificar ETF').all());self.assertTrue(r['Por quê / próximo passo'].str.contains('sinal móvel').all())
    def test_pipeline_sem_rede(self):
        d,f,p=dados();st=types.ModuleType('streamlit');st.session_state=State(historicos={t:hist(340) for t in p},precos=p,ultimo_update=HOJE)
        ui=types.ModuleType('decision_ui');ui.fundamentos=lambda h:(f,{},[]);ui.montar_decision=lambda *a:d;ui.alocacao_estrategica=lambda *a:METAS
        ui.macro_cache=lambda k:({},[]);ui.bancos_cache=lambda k:(pd.DataFrame(),{});ui.tesouro_cache=lambda k:(pd.DataFrame(),None);ui.cdi_cache=lambda *a:None
        ui.auto_fund_cache=ui.perfil_global=ui.mostrar_decisao=lambda *a:None
        saved=sys.modules.pop('allocation_ui',None)
        try:
            with patch.dict(sys.modules,{'streamlit':st,'decision_ui':ui}):
                a=importlib.import_module('allocation_ui')
                with patch.object(a,'comparar_etfs',return_value=(pd.DataFrame(),[])),patch.object(a,'comparar_bancos',return_value=pd.DataFrame([ref()])),patch.object(a,'comparar_tesouro',return_value=pd.DataFrame()):r=a.gerar_proposta(P,HOJE)
                self.assertEqual(r['rows']['Valor alvo R$'].sum(),200000);self.assertEqual(r['rows'].iloc[0]['Situação'],'Confirmar oferta');self.assertEqual(r['det'][0]['dias'],365);self.assertEqual(r['det'][1]['dias'],3652)
        finally:
            sys.modules.pop('allocation_ui',None)
            if saved is not None:sys.modules['allocation_ui']=saved

if __name__=='__main__':unittest.main()
