"""Fixtures sintéticas exclusivamente para testes; não representam cotações/ofertas."""
import unittest, math, importlib, sys, types
from unittest.mock import patch
import numpy as np
import pandas as pd
from test_radar_v32 import P,METAS,dados,ref
from test_radar_v3 import HOJE,hist,State
from alocacao_final import montar_carteira,renda_compativel
from alocacao_multipla import (politica_multipla,cent,selecionar_classe,chaves_emissor,correlacoes_observadas,conflito,ratear_sobra)
from renda_fixa_auto import taxa_indexada,comparar_bancos,comparar_tesouro,macro_atual

MULTI={**P,'valor_alvo':10000.}
GLOBAL={'Global':100.}

def banco(nome,produto='CDB',fator=1.1,capital=50000.,cnpj=None,idx='CDI',minimo=100.,ir=15.,liq='DIARIA'):
    return {**ref(produto,nome,capital*fator,idx=idx,liq=liq),'CNPJ emissor':cnpj,'Aplicação mínima R$':minimo,'IR %':ir,'Vencimento':'1081+','Carência':'1_360','Taxa referência %':100.}

def etf_ref(t,capital=50000.,fator=1.08,g='Selic'):
    return ref('ETF',t,capital*fator,classe=g)

def run(p=MULTI,metas=METAS,tickers=('LFTS11','B5P211','WRLD11','GLDX11'),comp=None,hs=None):
    d,f,prices=dados(tickers);return montar_carteira(p,metas,d,f,prices,HOJE,comp,historicos=hs)

class TestMultipla33(unittest.TestCase):
    def test_regras_padrao(self):self.assertEqual(politica_multipla(P)['valor_alvo'],10000)
    def test_regras_invalidas(self):
        for k,v in [('valor_alvo',0),('limite_ativo_pct',101),('limite_emissor_pct',np.nan),('correlacao_max',.5)]:
            with self.assertRaises(ValueError):politica_multipla({**P,k:v})
    def test_exemplo_200mil(self):
        r,det=run(tickers=('LFTS11','B5P211','WRLD11','VWRA11','MUND11','GOLD11','GLDX11'))
        self.assertEqual(cent(r['Valor alvo R$'].sum()),20000000);g=r[r.Grupo.eq('Global')]
        self.assertEqual(len(g),2);self.assertEqual(g['Valor alvo R$'].sum(),80000);self.assertEqual(set(g['Valor alvo R$']),{40000});self.assertFalse({'WRLD11','MUND11'}.issubset(set(g['Produto / ativo'])))
        self.assertEqual(next(x for x in det if x['classe']=='Global')['vagas desejadas'],8)
    def test_unico_global_redistribui(self):
        d,f,pr=dados();f.loc[f.Ativo.eq('WRLD11'),'Giro mediano R$']=2000000;r,_=montar_carteira(MULTI,METAS,d,f,pr,HOJE);self.assertEqual(r.loc[r.Grupo.eq('Global'),'Valor alvo R$'].tolist(),[80000.]);self.assertEqual(r['Confirmado R$'].sum(),0)
    def test_cap_nao_forca(self):
        r,_=run(p={**MULTI,'limite_ativo_pct':20});g=r[r.Grupo.eq('Global')];self.assertEqual(g['Valor alvo R$'].tolist(),[40000,40000]);self.assertEqual(g.Situação.tolist(),['Verificar ETF','Pendente'])
    def test_oito_candidatos_fixture(self):
        p=MULTI;pol=politica_multipla(p);pool=[]
        for i in range(8):pool.append(dict(id=f'fixture:{i}',tipo='Tesouro',nome=f'fixture {i}',etf=None,ref={},emissor=(),indice='',minimo=100,limite=8000000,fator=1.1-i/1000,score=None))
        e,s,_=selecionar_classe(pool,80000,p,pol,[],pd.DataFrame(),{},{});self.assertEqual(len(e),8);self.assertEqual([x['valor'] for x in e],[1000000]*8);self.assertEqual(s,0)
    def test_sobra_centavos(self):
        r,_=run(p={**MULTI,'capital':200000.03,'reserva':123.45},tickers=('WRLD11','VWRA11','B5P211','GLDX11','LFTS11'))
        self.assertEqual(sum(map(cent,r['Valor alvo R$'])),20000003);self.assertAlmostEqual(r['Peso %'].sum(),100)
    def test_reserva_total(self):
        r,_=run(p={**MULTI,'reserva':200000});self.assertEqual(r.Situação.tolist(),['Reserva']);self.assertEqual(r['Valor alvo R$'].sum(),200000)
    def test_sem_aprovados(self):
        d,f,pr=dados();f['Histórico apto']=False;r,_=montar_carteira(MULTI,METAS,d,f,pr,HOJE);self.assertTrue(r.Situação.eq('Pendente').all());self.assertEqual(r['Valor alvo R$'].sum(),200000)
    def test_bank_distintos(self):
        c=pd.DataFrame([banco(f'BANCO FIXTURE {i}',fator=1.2-i*.01,cnpj=f'{12345678+i:08d}000100') for i in range(5)]+[etf_ref('LFTS11',fator=1.07)])
        r,_=run(comp={'Selic':(c,365)});g=r[r.Grupo.eq('Selic')];self.assertEqual(len(g),5);self.assertEqual(g['Valor alvo R$'].tolist(),[10000]*5);self.assertTrue(g.Situação.eq('Confirmar oferta').all());self.assertEqual(g['Confirmado R$'].sum(),0);self.assertAlmostEqual(g.iloc[0]['Saldo cenário R$'],12000.)
    def test_mesma_raiz(self):
        c=pd.DataFrame([banco('FIXTURE A',cnpj='12345678000100',fator=1.3),banco('FIXTURE B','LCI',cnpj='12345678000200',fator=1.2),banco('FIXTURE C',cnpj='22345678000100')]);r,_=run(comp={'Selic':(c,365)});g=r[r.Grupo.eq('Selic')];self.assertEqual(len(g),3);self.assertFalse(g['Produto / ativo'].str.contains('FIXTURE B').any());self.assertIn('LFTS11',g['Produto / ativo'].tolist());self.assertEqual(g['Valor alvo R$'].sum(),50000)
    def test_mesmo_emissor_nome(self):
        a=chaves_emissor({'Ativo / instituição':'Banco Á S.A.','CNPJ emissor':'12345678000100'});b=chaves_emissor({'Ativo / instituição':'Banco A SA'});self.assertTrue(set(a)&set(b))
    def test_minimo_desconhecido(self):
        c=pd.DataFrame([banco('FIXTURE',minimo=np.nan,fator=1.9)]);r,_=run(comp={'Selic':(c,365)});self.assertEqual(r.iloc[0]['Produto / ativo'],'LFTS11')
    def test_minimo_maior_que_alvo(self):
        p={**MULTI,'liquidez':'Diária para todo o capital'};c=pd.DataFrame([banco('FIXTURE',minimo=25000,capital=200000.)]);r,_=run(p=p,metas={'Selic':100},comp={'Selic':(c,365)});self.assertEqual(r.iloc[0]['Valor alvo R$'],40000);self.assertEqual(r.iloc[1]['Valor alvo R$'],160000);self.assertEqual(r.iloc[1].Situação,'Pendente')
    def test_minimo_maior_com_outro_candidato(self):
        p={**MULTI,'liquidez':'Diária para todo o capital','limite_emissor_pct':100};c=pd.DataFrame([banco('FIXTURE A',minimo=100,capital=200000,fator=1.15),banco('FIXTURE B',minimo=25000,capital=200000,fator=1.1)]);r,_=run(p=p,metas={'Selic':100},comp={'Selic':(c,365)});self.assertEqual(len(r),2);self.assertGreaterEqual(r.iloc[1]['Valor alvo R$'],25000);self.assertEqual(r['Valor alvo R$'].sum(),200000)
    def test_emissor_agregado_entre_classes(self):
        c=pd.DataFrame([banco('FIXTURE A',cnpj='12345678000100',capital=100000,fator=1.2)]);ip=pd.DataFrame([banco('FIXTURE B',cnpj='12345678000200',idx='IPCA',capital=100000,fator=1.3)])
        r,_=run(metas={'Selic':50,'IPCA+':50},tickers=('WRLD11',),comp={'Selic':(c,365),'IPCA+':(ip,3652)})
        self.assertEqual(r.loc[r.Situação.eq('Confirmar oferta'),'Valor alvo R$'].sum(),40000);self.assertEqual(r['Valor alvo R$'].sum(),200000)
    def test_teto_bruto(self):
        p={**MULTI,'capital':1000000,'limite_emissor_pct':100,'liquidez':'Diária para todo o capital'};c=pd.DataFrame([banco('FIXTURE',capital=1000000,fator=1.85,ir=15.)]);r,_=run(p=p,metas={'Selic':100},comp={'Selic':(c,365)});self.assertAlmostEqual(r.iloc[0]['Valor alvo R$'],125000.,places=2);self.assertEqual(r['Valor alvo R$'].sum(),1e6)
    def test_diaria_exclui_bolsa_e_carencia(self):
        c=pd.DataFrame([banco('FIXTURE A',capital=200000,liq='DATA_VENCIMENTO'),banco('FIXTURE B',capital=200000)]);r,_=run(p={**MULTI,'liquidez':'Diária para todo o capital'},metas={'Selic':100},comp={'Selic':(c,365)});self.assertNotIn('LFTS11',r['Produto / ativo'].tolist());self.assertFalse(r['Produto / ativo'].str.contains('FIXTURE A').any())
    def test_cotas_e_residual(self):
        r,_=run();x=r[r.Cotas.notna()];self.assertTrue((x['Valor cotas R$']<=x['Valor alvo R$']).all());self.assertTrue((x['Saldo residual cotas R$']>=0).all());self.assertTrue((x.Cotas>0).all());self.assertTrue(np.allclose(x['Valor cotas R$']+x['Saldo residual cotas R$'],x['Valor alvo R$']))
    def test_giro_limita(self):
        d,f,pr=dados(('WRLD11',));f['Giro mediano R$']=20000;r,_=montar_carteira(MULTI,{'Global':100.},d,f,pr,HOJE);self.assertEqual(r.iloc[0]['Valor alvo R$'],1000);self.assertEqual(r.iloc[1]['Valor alvo R$'],199000)
    def test_etf_ordem_garch(self):
        d,f,pr=dados(('WRLD11','MUND11','VWRA11'));d['Quality']=80.;d['Opportunity']=60.;d['Decision']=80.;d.loc[d.Ativo.eq('WRLD11'),'Opportunity']=95.;r,_=montar_carteira(MULTI,{'Global':40,'Selic':60},d,f,pr,HOJE);self.assertEqual(r.iloc[0]['Produto / ativo'],'WRLD11');self.assertNotIn('MUND11',r['Produto / ativo'].tolist());self.assertGreater(r.iloc[0]['Valor alvo R$'],r.iloc[1]['Valor alvo R$'])
    def test_correlacao_real_calculada_fixture(self):
        h=hist(340);c=correlacoes_observadas({'WRLD11':h,'VWRA11':h.copy()},HOJE,['WRLD11','VWRA11']);self.assertAlmostEqual(c.loc['WRLD11','VWRA11'],1.)
        r,det=run(tickers=('WRLD11','VWRA11'),metas={'Global':100},hs={'WRLD11':h,'VWRA11':h.copy()});self.assertEqual(r.Situação.tolist(),['Verificar ETF','Pendente']);self.assertTrue(any('correlação' in v for _,v in det[0]['exclusoes']))
    def test_correlacao_sem_dados(self):self.assertTrue(correlacoes_observadas({},HOJE,['WRLD11']).empty)
    def test_rf_comparacao_etf_preserva_score(self):
        d,f,pr=dados(('LFTS11','LLFT11'));d.loc[d.Ativo.eq('LFTS11'),'Quality parcial']=95.;c=pd.DataFrame([etf_ref('LFTS11',200000,1.08),etf_ref('LLFT11',200000,1.5)]);r,_=montar_carteira(MULTI,{'Selic':100},d,f,pr,HOJE,{'Selic':(c,365)});self.assertEqual(r.iloc[0]['Produto / ativo'],'LFTS11');self.assertNotIn('LLFT11',r['Produto / ativo'].tolist())
    def test_ref_banco_sem_ir_nao_imputa(self):
        c=pd.DataFrame([banco('FIXTURE',fator=2.,ir=np.nan)]);r,_=run(comp={'Selic':(c,365)});self.assertEqual(r.iloc[0]['Produto / ativo'],'LFTS11')
    def test_ipca_filtro(self):
        c=pd.DataFrame([banco('FIXTURE A',idx='IPCA'),banco('FIXTURE B',idx='CDI'),etf_ref('B5P211',g='IPCA+')]);self.assertEqual(renda_compativel('IPCA+',c,P)['Ativo / instituição'].tolist(),['FIXTURE A','B5P211'])
    def test_ipca_sem_inflacao(self):self.assertIsNone(taxa_indexada('IPCA',.06,{}))
    def test_ipca_cupom(self):self.assertAlmostEqual(taxa_indexada('IPCA',.06,{'IPCA':{'aa':.04}}),.1024)
    def test_ipca_banco(self):
        b=pd.DataFrame([{'Produto':'CDB','Emissor':'FIXTURE','Distribuidor':'FIXTURE','Indexador':'IPCA','Taxa referência':.06,'Taxa mínima':.05,'Taxa máxima':.07,'Aplicação mínima':100.,'Resgate':'DATA_VENCIMENTO','Vencimento faixa':'1081+','Carência faixa':'1_360','Fonte':'https://example.org','Consulta':str(HOJE.date())}]);m={'IPCA':{'aa':.04,'fonte':'https://example.org','data':'2026-11'}};x=comparar_bancos(b,m,10000,1460,1008,'Todas',HOJE);self.assertEqual(len(x),1);self.assertEqual(x.iloc[0]['Taxa referência %'],6.);self.assertGreater(x.iloc[0]['Saldo cenário R$'],10000);self.assertEqual(x.iloc[0]['Data indexador'],'2026-11');self.assertTrue(comparar_bancos(b,{},10000,1460,1008,'Todas',HOJE).empty)
    def test_ipca_tesouro(self):
        t=pd.DataFrame([{'tipo titulo':'Tesouro IPCA+','data vencimento':HOJE+pd.Timedelta(days=4000),'taxa compra manha':6.,'pu compra manha':2000.,'data base':HOJE-pd.Timedelta(days=1),'Fonte':'https://example.org'},{'tipo titulo':'Tesouro IPCA+ com Juros Semestrais','data vencimento':HOJE+pd.Timedelta(days=4000),'taxa compra manha':6.,'pu compra manha':2000.,'data base':HOJE,'Fonte':'https://example.org'}]);m={'IPCA':{'aa':.04,'fonte':'https://example.org','data':'2026-11'}};x=comparar_tesouro(t,m,10000,3650,2520,HOJE,conservador=True);self.assertEqual(len(x),1);self.assertEqual(x.iloc[0]['Indexador'],'IPCA');self.assertTrue(comparar_tesouro(t,{},10000,3650,2520,HOJE,conservador=True).empty);self.assertTrue(comparar_tesouro(t,m,10000,5000,3000,HOJE,conservador=True).empty)
    def test_tesouro_custo_linear_multi(self):
        t=pd.DataFrame([{'tipo titulo':'Tesouro Selic','data vencimento':HOJE+pd.Timedelta(days=1000),'taxa compra manha':.1,'pu compra manha':12000.,'data base':HOJE,'Fonte':'https://example.org'}]);m={'Selic':{'aa':.12}};a=comparar_tesouro(t,m,10000,365,252,HOJE,conservador=True).iloc[0]['Saldo cenário R$'];b=comparar_tesouro(t,m,50000,365,252,HOJE,conservador=True).iloc[0]['Saldo cenário R$'];self.assertAlmostEqual(b,a*5)
    def test_macro_ipca_12_meses(self):
        class R:
            def __init__(self,j):self.j=j
            def json(self):return self.j
        def http_mock(url,**kw):
            if '.433/' in url:return R([{'data':d.strftime('%d/%m/%Y'),'valor':'0.4'} for d in pd.date_range(HOJE-pd.DateOffset(months=14),periods=14,freq='MS')])
            return R([{'data':(HOJE-pd.Timedelta(days=1)).strftime('%d/%m/%Y'),'valor':'0.05'}])
        with patch('renda_fixa_auto.http',side_effect=http_mock):m,e=macro_atual(HOJE)
        self.assertIn('IPCA',m);self.assertAlmostEqual(m['IPCA']['aa'],1.004**12-1)
    def test_pipeline_multi(self):
        d,f,prices=dados(('LFTS11','B5P211','WRLD11','VWRA11','GLDX11'));st=types.ModuleType('streamlit');st.session_state=State(historicos={},precos=prices,ultimo_update=HOJE)
        ui=types.ModuleType('decision_ui');ui.fundamentos=lambda h:(f,{},[]);ui.montar_decision=lambda *a:d;ui.alocacao_estrategica=lambda *a:METAS;ui.macro_cache=lambda k:({},[]);ui.bancos_cache=lambda k:(pd.DataFrame(),{});ui.tesouro_cache=lambda k:(pd.DataFrame(),None);ui.cdi_cache=lambda *a:None;ui.auto_fund_cache=ui.perfil_global=ui.mostrar_decisao=lambda *a:None
        saved=sys.modules.pop('allocation_ui',None)
        try:
            with patch.dict(sys.modules,{'streamlit':st,'decision_ui':ui}):
                a=importlib.import_module('allocation_ui');rr=pd.DataFrame([banco('FIXTURE A'),banco('FIXTURE B',fator=1.2)])
                with patch.object(a,'comparar_etfs',return_value=(pd.DataFrame(),[])),patch.object(a,'comparar_bancos',return_value=rr),patch.object(a,'comparar_tesouro',return_value=pd.DataFrame()):r=a.gerar_proposta(MULTI,HOJE)
                self.assertEqual(r['rows']['Valor alvo R$'].sum(),200000);self.assertEqual(len(r['rows'].loc[r['rows'].Grupo.eq('Global')]),2);self.assertIn('valor_alvo',r['p']);self.assertEqual(r['det'][0]['dias'],365)
        finally:
            sys.modules.pop('allocation_ui',None)
            if saved is not None:sys.modules['allocation_ui']=saved

if __name__=='__main__':unittest.main()
