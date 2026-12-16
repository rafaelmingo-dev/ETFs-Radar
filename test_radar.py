"""Testes unitários com fixtures matemáticas, nunca usadas como preços no radar."""
import unittest, io, zipfile, math, ast
from pathlib import Path
import pandas as pd
import numpy as np
from radar_core import limpar_ohlc, retornos_log, ajustar_modelo, prever_variancias, niveis_bandas, z_score, parse_cotahist, serie_previsao_21

class TestRadar(unittest.TestCase):
    def test_bandas_fixas(self):
        b=niveis_bandas(100,np.ones(20),.1,'Fixo',5)
        self.assertAlmostEqual(b['mais_2'],100*math.exp(2*math.sqrt(20)/100))
        self.assertEqual(b['preco_base'],100)
    def test_bandas_dinamicas(self):
        b=niveis_bandas(100,np.ones(20),.1,'Dinâmico',5)
        self.assertAlmostEqual(b['preco_base'],100*math.exp(.005))
        self.assertAlmostEqual(b['sigma'],math.sqrt(5)/100)
        self.assertAlmostEqual(z_score(b['menos_2'],b),-2)
    def test_ancora(self):
        b=niveis_bandas(100,np.ones(20),.1,'Dinâmico',0)
        self.assertEqual(b['mais_2'],100)
        self.assertTrue(np.isnan(z_score(100,b)))
    def test_ewma(self):
        r=pd.Series(np.sin(np.arange(40))*.1)
        b=ajustar_modelo(r)
        self.assertEqual(b['modelo'],'EWMA(0,94)')
        self.assertTrue((prever_variancias(b,21)>0).all())
        self.assertTrue(len(serie_previsao_21(b))>0)
    def test_curto(self):
        with self.assertRaises(ValueError): ajustar_modelo(pd.Series(np.arange(20)))
    def test_constante(self):
        with self.assertRaises(ValueError): ajustar_modelo(pd.Series(np.ones(40)))
    def test_fallback_convergencia(self):
        def falha(*a,**kw): raise ValueError('falha de teste')
        b=ajustar_modelo(pd.Series(np.sin(np.arange(300))),falha)
        self.assertEqual(len(b['avisos']),2)
        self.assertEqual(b['modelo'],'EWMA(0,94)')
    def test_ohlc(self):
        df=pd.DataFrame({'Open':[1,1,3],'High':[2,.5,4],'Low':[.5,.1,2],'Close':[1.5,.8,3]},index=pd.date_range('2020-01-01',periods=3))
        out=limpar_ohlc(df,'2020-01-02'); self.assertEqual(len(out),1)
    def test_retorno(self):
        df=pd.DataFrame({'Close':[100,110],'Adj Close':[100,105]})
        self.assertAlmostEqual(retornos_log(df).iloc[0],100*math.log(1.1))
        self.assertAlmostEqual(retornos_log(df,True).iloc[0],100*math.log(1.05))
    def test_cotahist(self):
        l=bytearray(b' '*245)
        for a,b,v in [(0,2,'01'),(2,10,'20260102'),(12,24,'LFTS11      '),(24,27,'010'),(52,56,'R$  '),(56,69,'0000000010000'),(69,82,'0000000011000'),(82,95,'0000000009000'),(108,121,'0000000010500'),(170,188,'000000000001000000'),(210,217,'0000001')]: l[a:b]=v.encode()
        x=io.BytesIO()
        with zipfile.ZipFile(x,'w') as z:z.writestr('COTAHIST.TXT',l+b'\n')
        df=parse_cotahist(x.getvalue(),['LFTS11']); self.assertEqual(df.Close.iloc[0],105);self.assertEqual(df['Volume financeiro'].iloc[0],10000)
    def test_universo(self):
        a=ast.parse(Path(__file__).with_name('app.py').read_text()); v=next(n.value for n in a.body if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id=='ATIVOS'); self.assertEqual(len(ast.literal_eval(v)),18)

if __name__=='__main__': unittest.main()
