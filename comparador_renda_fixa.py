"""Cenários líquidos com inputs explícitos, sem inventar ofertas ou projeções de CDI."""
from __future__ import annotations
import math
import numpy as np
import pandas as pd
import requests

def ir_regressivo(dias):
    return .225 if dias<=180 else .20 if dias<=360 else .175 if dias<=720 else .15

def ir_lci_lca(data_aplicacao):
    """PF: Lei 15.588/2026, arts. 36, 38, 40 IV. Nova emissão/integralização.
    Títulos de 2026 mantêm regra anterior; aquisição secundária exige verificar emissão.
    """
    return .05 if pd.Timestamp(data_aplicacao)>=pd.Timestamp('2027-01-01') else 0.

def cdi_real(inicio,fim):
    """BCB SGS 12 CDI diário % a.d.; intervalos <=4 anos."""
    inicio=pd.Timestamp(inicio);fim=pd.Timestamp(fim); partes=[]
    while inicio<=fim:
        ate=min(fim,inicio+pd.DateOffset(years=4)-pd.Timedelta(days=1))
        r=requests.get('https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados',params={'formato':'json','dataInicial':inicio.strftime('%d/%m/%Y'),'dataFinal':ate.strftime('%d/%m/%Y')},timeout=(5,20));r.raise_for_status()
        d=pd.DataFrame(r.json())
        if not d.empty:partes.append(pd.Series(pd.to_numeric(d.valor,errors='coerce').values/100,index=pd.to_datetime(d.data,dayfirst=True)))
        inicio=ate+pd.Timedelta(days=1)
    if not partes:raise ValueError('CDI indisponível')
    s=pd.concat(partes).sort_index();return s.loc[~s.index.duplicated(keep='last')].dropna()

def saldo(capital,taxa_aa,dias,pregoes,ir=None,taxa_fundo=0.,vencimento=None,custo_entrada=0.,custo_saida=0.,iof_pct=None):
    """Taxas em decimal; taxa_aa é cenário bruto antes de despesas. Sem extrapolar taxa contratada."""
    if not all(math.isfinite(float(v)) for v in (capital,taxa_aa,dias,pregoes,taxa_fundo,custo_entrada,custo_saida)) or capital<=0 or dias<1 or pregoes<1 or taxa_aa<=-1 or not 0<=taxa_fundo<1 or not 0<=custo_entrada<1 or not 0<=custo_saida<1:raise ValueError('Parâmetros inválidos')
    if ir is not None and not 0<=ir<=1:raise ValueError('IR inválido')
    if vencimento is not None and (vencimento<30 or dias%vencimento!=0):raise ValueError('Para rolagens use horizonte múltiplo do vencimento (>=30 dias), evitando aproximação de lote residual')
    if iof_pct is not None and not 0<=iof_pct<=1:raise ValueError('IOF inválido')
    if dias<30 and iof_pct is None:raise ValueError('Informe IOF aplicável para prazo abaixo de 30 dias')
    n=dias//vencimento if vencimento else 1; prazo=dias//n; p=capital
    for i in range(n):
        investido=p*(1-custo_entrada) if i==0 else p
        bruto=investido*((1+taxa_aa)*(1-taxa_fundo))**(pregoes/n/252)
        if i==n-1:bruto*=1-custo_saida
        ganho=max(0.,bruto-p)
        iof=ganho*(iof_pct or 0.) if prazo<30 else 0.
        p=bruto-iof-(ganho-iof)*(ir_regressivo(prazo) if ir is None else ir)
    return p

def equivalente_cdi(alvo,capital,cdi_aa,dias,pregoes):
    if cdi_aa<=0:return np.nan
    from scipy.optimize import brentq
    def f(mult):return saldo(capital,(1+((1+cdi_aa)**(1/252)-1)*mult)**252-1,dias,pregoes,iof_pct=0.)-alvo
    try:return 100*brentq(f,0,10)
    except ValueError:return np.nan
