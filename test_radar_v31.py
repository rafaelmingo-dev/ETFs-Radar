"""Testes offline da 3.1. Dados de teste NÃO são cotações nem ofertas."""
import io, unittest, zipfile
from unittest.mock import patch
import pandas as pd
import numpy as np
from test_radar_v3 import hist, HOJE, falha
from data_sources import qualidade_historico, diagnosticar, verificar_eventos
from etf_scoring import oportunidade_confiavel, decisao_categoria, qualidade_verificada, pesos_categoria
from fontes_automaticas import descobrir_endpoints, normalizar_banco, ler_cadastro_cvm, ler_diario_cvm, ler_gestora, nome_b3, brnum, tesouro_atual
from renda_fixa_auto import comparar_bancos, referencia_cdi, taxa_indexada, comparar_etfs
from comparador_renda_fixa import ir_lci_lca, saldo
from rolling_garch import avaliar
from portfolio import proposta_por_classe, risco_carteira
from backtest import comparar_pesos_rolling

def zipcsv(nome,texto):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:z.writestr(nome,texto)
    return b.getvalue()

def item(tipo='CDB'):
    return {'targetAudience':'PESSOA_NATURAL','investmentType':tipo,'issuerInstitutionName':'EMISSOR DE TESTE','issuerInstitutionCnpjNumber':'00000000000000','participant':{'brand':'DISTRIBUIDOR DE TESTE'},'index':{'indexer':'CDI','issueRemunerationRate':{'minimum':'0.90','maximum':'1.20','prices':[{'value':'1.00','operationRate':'0.50'},{'value':'1.10','operationRate':'0.50'}]}},'investmentConditions':{'minimumAmount':'100.00','redemptionTerm':'DIARIA','expirationPeriod':'361_1080','gracePeriod':'1_360'}}

class TestFontes(unittest.TestCase):
    def test_directory(self):
        d=[{'Status':'Active','OrganisationName':'Teste','AuthorisationServers':[{'ApiResources':[{'ApiDiscoveryEndpoints':[{'ApiEndpoint':'https://example.org/open-banking/opendata-investments/v1'},{'ApiEndpoint':'http://example.org/opendata-investments/v1'},{'ApiEndpoint':'https://example.org/consents/v1'}]}]}]}]
        self.assertEqual(list(descobrir_endpoints(d)),['https://example.org/open-banking/opendata-investments/v1/bank-fixed-incomes'])
    def test_banco_proporcao(self):
        r=normalizar_banco(item(),'https://example.org',HOJE);self.assertAlmostEqual(r['Taxa referência'],1.05);self.assertIn('não é oferta',r['Natureza'])
    def test_banco_escala_rejeitada(self):
        x=item();x['index']['issueRemunerationRate']['maximum']='120';self.assertIsNone(normalizar_banco(x,'https://example.org',HOJE))
    def test_banco_incompleto(self):
        x=item();x['index']['issueRemunerationRate']['prices']=[];self.assertIsNone(normalizar_banco(x,'https://example.org',HOJE)['Taxa referência'])
    def test_identidade_cvm(self):
        x=zipcsv('registro_classe.csv','CNPJ_Classe;Denominacao_Social;Situacao\n12345678000199;FUNDO DE INDICE TESTE;ATIVO\n22345678000199;FUNDO DIFERENTE;ATIVO\n')
        d=ler_cadastro_cvm(x,['TEST11','OUTR11'],{}, {'TEST11':'Fundo de Índice Teste','OUTR11':'FUNDO'});self.assertEqual(list(d),['TEST11'])
    def test_identidade_b3(self):
        self.assertEqual(nome_b3('TEST11','<h1>TEST11 Fundo de Índice Teste</h1>'),'Fundo de Índice Teste');self.assertIsNone(nome_b3('TEST11','<nav>TEST11</nav><h1>Outro</h1>'))
    def test_cvm_sem_soma(self):
        x=zipcsv('diario.csv','CNPJ_FUNDO_CLASSE;DT_COMPTC;VL_PATRIM_LIQ\n12345678000199;2026-12-16;100\n12345678000199;2026-12-16;200\n12345678000199;2026-12-15;90\n');r=ler_diario_cvm(x,{'TEST11':'12345678000199'},HOJE);self.assertEqual(r['TEST11'][1],90)
    def test_gestora_taxas_distintas(self):
        r=ler_gestora('TEST11','<h1>TEST11</h1><p>Taxa de Administração: 0,20% a.a.</p>','https://example.org',HOJE);self.assertEqual(r['taxa_adm_pct']['valor'],.20);self.assertNotIn('taxa_global_pct',r)
    def test_gestora_identidade(self):self.assertEqual(ler_gestora('TEST11','<nav>TEST11</nav><h1>OUTRO</h1>Taxa Global: 0,2% a.a.','https://example.org',HOJE),{})
    def test_num_ambiguo(self):self.assertIsNone(brnum('1.234'));self.assertEqual(brnum('1.234,56'),1234.56)
    def test_tesouro_data(self):
        from types import SimpleNamespace
        csv='Tipo Titulo;Data Vencimento;Data Base;Taxa Compra Manha;PU Compra Manha\nTesouro Selic;01/03/2029;16/12/2026;0,10;10000,00\n'
        with patch('fontes_automaticas.http',return_value=SimpleNamespace(content=csv.encode())):r=tesouro_atual(HOJE)
        self.assertEqual(len(r),1);self.assertAlmostEqual(r.iloc[0]['taxa compra manha'],.1)

class TestDecisao(unittest.TestCase):
    def bandas(self,n=300,mod='GARCH(2,2)',z=-3):return {t:dict(n=n,modelo=mod,z=z,desvio_pct=-2,base='ajustado Yahoo',parcial=False) for t in ('MENSAL','SEMESTRAL','ANUAL')}
    def test_pesos(self):self.assertEqual(pesos_categoria('Global'),(.4,.4,.1,.1));self.assertEqual(pesos_categoria('Selic'),(.4,.2,.3,.1));self.assertAlmostEqual(decisao_categoria(80,100,50,50,'Global'),82)
    def test_curto_nao_pontua(self):self.assertTrue(np.isnan(oportunidade_confiavel(self.bandas(21),{'apto':True},'LFTS11')['score']))
    def test_ewma_penalizado(self):self.assertLess(oportunidade_confiavel(self.bandas(mod='EWMA(0,94)'),{'apto':True},'IVVB11')['score'],oportunidade_confiavel(self.bandas(),{'apto':True},'IVVB11')['score'])
    def test_spread(self):self.assertAlmostEqual(oportunidade_confiavel(self.bandas(),{'apto':True},'IVVB11',spread_pct=3)['score'],50)
    def test_faltantes_sem_reponderar(self):
        b=self.bandas();b.pop('ANUAL');r=oportunidade_confiavel(b,{'apto':True},'IVVB11');self.assertTrue(np.isnan(r['score']));self.assertAlmostEqual(r['cobertura'],.60)
    def test_quality_piso(self):
        r=qualidade_verificada({'Administração % a.a. (documental)':.1});self.assertLessEqual(r['piso'],15);self.assertFalse(r['core']);self.assertLess(r['cobertura'],.2)
    def test_anomalia(self):
        d=hist(400);d.loc[d.index[-3]:,['Close','Adj Close']]*=.5;q=qualidade_historico(d,HOJE,'B5P211');self.assertFalse(q['apto']);self.assertEqual(len(q['eventos_bloco']),1)
        d.attrs['ticker']='B5P211'
        with self.assertRaises(ValueError):avaliar(d,d.index[-1],'MENSAL',arch_factory=falha)
    def test_intraday_nao_oculta_atraso(self):
        d=hist(100);x=d.iloc[-1:].copy();x.index=[HOJE];d=pd.concat([d.iloc[:-3],x]);self.assertEqual(diagnosticar(d,HOJE)['atraso'],3)
    def test_ausente_classe(self):
        d=pd.DataFrame({'Ativo':['LFTS11'],'Classe':['Selic'],'Decision':[np.nan]});self.assertEqual(proposta_por_classe(d,{'Selic':100}),({},['Selic']))
    def test_risco_anomalia(self):
        d=hist(100);d.loc[d.index[-3]:,['Close','Adj Close']]*=.5
        with self.assertRaises(ValueError):risco_carteira({'B5P211':d},{'B5P211':100},HOJE)
    def test_backtest_sem_anual_confiavel(self):
        with self.assertRaises(ValueError):comparar_pesos_rolling('IVVB11',hist(340),HOJE-pd.Timedelta(days=8),hoje=HOJE)

class TestRF(unittest.TestCase):
    def test_lei_transicao(self):self.assertEqual(ir_lci_lca('2026-12-31'),0);self.assertEqual(ir_lci_lca('2027-01-01'),.05)
    def test_banco_condicional_e_tributo(self):
        d=pd.DataFrame([normalizar_banco(item('LCI'),'https://example.org',HOJE)]);m={'CDI':{'aa':.12}};a=comparar_bancos(d,m,1000,365,252,'Todas',HOJE);b=comparar_bancos(d,m,1000,365,252,'Todas','2027-01-01');self.assertGreater(a.iloc[0]['Saldo cenário R$'],b.iloc[0]['Saldo cenário R$']);self.assertIn('não é oferta',a.iloc[0].Elegibilidade)
    def test_nao_inventa_referencia(self):self.assertTrue(referencia_cdi({},1000,365,252).empty);self.assertTrue(comparar_bancos(pd.DataFrame(),{},1000,365,252,'Todas').empty)
    def test_cdi_benchmark(self):
        r=referencia_cdi({'CDI':{'aa':.12,'data':'2026-12-16','fonte':'fixture'}},1000,365,252);self.assertAlmostEqual(r.iloc[0]['Saldo cenário R$'],1099);self.assertIn('Não é oferta',r.iloc[0].Elegibilidade)
    def test_banco_sem_liquidez(self):
        x=item();x['investmentConditions']['redemptionTerm']='DATA_VENCIMENTO';d=pd.DataFrame([normalizar_banco(x,'https://example.org',HOJE)]);self.assertTrue(comparar_bancos(d,{'CDI':{'aa':.12}},1000,365,252,'Diária',HOJE).empty)
    def test_etf_sem_ir(self):
        d=pd.DataFrame({'Ativo':['LFTS11'],'IR % (reconfirmar)':[None]});r,e=comparar_etfs({'LFTS11':hist(350)},d,{},1000,365,252,HOJE);self.assertTrue(r.empty);self.assertTrue(any('LFTS11' in x and 'IR' in x for x in e))

if __name__=='__main__':unittest.main()
