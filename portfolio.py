"""Planejamento de carteira, sem ordens e sem previsões de rentabilidade inventadas."""
from __future__ import annotations
import math
import numpy as np
import pandas as pd
from data_sources import bloco_contiguo,base_ajustada,sessoes,verificar_eventos
GRUPOS={'LFTS11':'Selic','LLFT11':'Selic','LFTB11':'RF mista','LIQB11':'RF mista','B5P211':'IPCA+','PACC11':'IPCA+','IRFM11':'Prefixado','DOLL39':'RF exterior curta','USDB11':'RF exterior','DOLA11':'Dólar','GOLD11':'Ouro','GLDX11':'Ouro','IVVB11':'S&P 500','GPUS11':'S&P 500','NASD11':'Nasdaq','WRLD11':'Global','VWRA11':'Global','MUND11':'Global'}

def adequacao(ticker,anos,perda):
    """Regra qualitativa de adequação proposta; não é suitability nem garantia de perda máxima."""
    g=GRUPOS[ticker]
    if g=='Selic':return 100,'Baixa volatilidade relativa; bolsa e sem FGC'
    if g in {'RF mista','IPCA+','Prefixado'}:
        return (60 if anos<=1 else 85 if anos<=5 else 95),'Risco de juros/marcação a mercado'
    if g=='RF exterior curta':return (35 if anos<=1 else 70 if anos<=5 else 85),'Risco cambial em reais'
    if g=='Dólar':return 50,'Proteção cambial tática; não núcleo de crescimento'
    if perda<15:return 0,'Tolerância baixa para classe volátil'
    if g=='RF exterior':return (25 if anos<=1 else 65 if anos<=5 else 85),'Juros e câmbio'
    if g=='Ouro':return (20 if anos<=1 else 60 if anos<=5 else 80),'Diversificador; sem renda natural'
    return (10 if anos<=1 else 55 if anos<=5 else 95),'Renda variável; perdas podem superar tolerância'

def cotas(capital,pesos,precos):
    if not math.isfinite(capital) or capital<=0 or not pesos or any(not math.isfinite(v) or v<0 for v in pesos.values()) or abs(sum(pesos.values())-100)>1e-6:raise ValueError('Capital positivo e pesos somando 100% exigidos')
    rows=[]
    for t,w in pesos.items():
        if w==0:continue
        p=precos.get(t)
        if p is None or not math.isfinite(p) or p<=0:raise ValueError(f'Preço indisponível: {t}')
        v=capital*w/100;n=math.floor(v/p);rows.append(dict(Ativo=t,Peso=w,Preço=p,Cotas=n,Valor=n*p,Residual=v-n*p))
    return pd.DataFrame(rows)

def risco_carteira(hist,pesos,hoje):
    series={}; bases={}
    for t,w in pesos.items():
        if w<=0:continue
        d=hist[t].loc[hist[t].index<pd.Timestamp(hoje)]
        if d.empty:raise ValueError(f'Sem histórico: {t}')
        d=bloco_contiguo(d)
        if verificar_eventos(d,t):raise ValueError(f"Salto econômico a verificar: {t}")
        s,base=base_ajustada(d);series[t]=s; bases[t]=base
    if not series:raise ValueError('Sem ativos')
    s=pd.concat(series,axis=1,join='inner').dropna().tail(253)
    if len(s)<61:raise ValueError('Menos de 60 retornos em sessões comuns consecutivas')
    if not sessoes(s.index[0],s.index[-1]).equals(s.index):raise ValueError('Lacunas na amostra comum')
    r=s.pct_change().dropna(); w=np.asarray([pesos[t]/100 for t in r.columns]); port=r@w
    curva=(1+port).cumprod(); curva=pd.concat([pd.Series([1.],index=[s.index[0]]),curva]); dd=curva/curva.cummax()-1
    return dict(vol=float(port.std()*np.sqrt(252)*100),drawdown=float(dd.min()*100),retorno=float((curva.iloc[-1]-1)*100),n=len(r),correlacao=r.corr(),curva=curva,bases=bases,retornos=port)

def contribuicao(ticker,atuais,alvos):
    """Déficit de classe relativo ao alvo; sem inventar correlação/holdings."""
    g=GRUPOS[ticker]; alvo=alvos.get(g,0)
    if alvo<=0:return 0.
    atual=sum(w for t,w in atuais.items() if GRUPOS.get(t)==g)
    return float(np.clip(100*(alvo-atual)/alvo,0,100))


def proposta_por_classe(decision,alvos):
    if abs(sum(alvos.values())-100)>1e-6 or any(not np.isfinite(v) or v<0 for v in alvos.values()):raise ValueError('Alvos por classe devem somar 100%')
    out={};faltam=[]
    for g,w in alvos.items():
        if w<=0:continue
        d=decision.loc[decision.Classe.eq(g)&decision.Decision.notna()].sort_values(['Decision','Ativo'],ascending=[False,True])
        if d.empty:faltam.append(g)
        else:out[str(d.Ativo.iloc[0])]=float(w)
    return out,faltam


def overlap_holdings(texto,pesos,hoje):
    """Sobreposição min(pesos) dos ativos finais, mesma competência e cobertura integral.
    CSV em peso percentual, identificador consistente (ex. ISIN), sem derivar por ticker parecido.
    """
    import io
    d=pd.read_csv(io.StringIO(texto),dtype=str,keep_default_na=False)
    obrig={'ticker','identificador','peso_pct','data','fonte','setor','pais'}
    if not obrig.issubset(d):raise ValueError('CSV holdings precisa de '+', '.join(sorted(obrig)))
    ativos=[t for t,w in pesos.items() if w>0];d=d.loc[d.ticker.isin(ativos)].copy()
    if set(d.ticker)!=set(ativos):raise ValueError('Faltam holdings de ativos da proposta')
    d['data']=pd.to_datetime(d.data,format='%Y-%m-%d');d['peso_pct']=pd.to_numeric(d.peso_pct,errors='raise')
    if d.data.nunique()!=1 or d.data.max()>pd.Timestamp(hoje).normalize() or (pd.Timestamp(hoje).normalize()-d.data.max()).days>120:raise ValueError('Competência comum e recente exigida')
    if not d.fonte.str.startswith('https://').all() or not d.identificador.str.strip().ne('').all() or d.duplicated(['ticker','identificador']).any() or not np.isfinite(d.peso_pct).all() or (d.peso_pct<0).any():raise ValueError('Identificadores/duplicatas/fontes/pesos inválidos')
    if not np.allclose(d.groupby('ticker').peso_pct.sum(),100,atol=.05,rtol=0):raise ValueError('Cada carteira deve somar 100% (incluindo caixa e demais posições)')
    d['peso_pct']=d.peso_pct/d.groupby('ticker').peso_pct.transform('sum')*100
    m=d.pivot(index='identificador',columns='ticker',values='peso_pct').fillna(0)
    o=pd.DataFrame({t:{u:float(np.minimum(m[t],m[u]).sum()) for u in ativos} for t in ativos})
    d['peso_carteira']=d.peso_pct*d.ticker.map(pesos)/100
    return dict(overlap=o,empresas=d.groupby('identificador').peso_carteira.sum().sort_values(ascending=False),setores=d.groupby('setor').peso_carteira.sum(),paises=d.groupby('pais').peso_carteira.sum(),data=d.data.iloc[0])
