"""Backtest exploratório. Dados reais via aplicativo; fixtures apenas nos testes.
Ordens teóricas após sinal, mesmo calendário/aportes. Não é recomendação.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from data_sources import base_ajustada,sessoes
from rolling_garch import avaliar
from radar_core import z_score

def _legacy():
    from app import calcular_bandas_periodo,bandas_na_data,inicio_periodo,agora_local
    return calcular_bandas_periodo,bandas_na_data,inicio_periodo,agora_local

def sinais(codigo,hist,inicio,modo,funcoes=None,selic=None,hoje=None):
    hist=hist.sort_index().copy();hist.attrs['ticker']=codigo; inicio=pd.Timestamp(inicio)
    if hoje is not None:hist=hist.loc[hist.index<pd.Timestamp(hoje)]
    ajustes={}; cache={}; rc={}; rows=[]
    mes_ant=None;b=None;erro=''
    if modo!='Rolling GARCH':calc,vista,ip,_=(funcoes or _legacy())
    for data in hist.index[hist.index>=inicio]:
        p=float(hist.loc[data,'Close']);z=np.nan
        if modo=='Rolling GARCH':
            try:z=avaliar(hist,data,'MENSAL',rc,selic)['z'];erro=''
            except Exception as e:erro=str(e)
        else:
            mes=ip('MENSAL',data)
            if mes!=mes_ant or b is None:
                mes_ant=mes
                try:b=calc(codigo,hist.loc[hist.index<data], 'MENSAL',mes,ajustes,cache);erro=''
                except Exception as e:b=None;erro=str(e)
            if b is not None:
                try:
                    # Suppress legacy signal across corporate actions when adjusted prices exist.
                    j=hist.loc[(hist.index>=b['data_base'])&(hist.index<=data)]
                    if 'Adj Close' in j:
                        f=j['Adj Close']/j.Close
                        if f.isna().any() or (f/f.iloc[0]-1).abs().max()>.0001:raise ValueError('Ajuste de evento na janela calendário')
                    x=vista(b,data,modo); z=z_score(p,x);erro=''
                except Exception as e:erro=str(e)
        rows.append(dict(data=data,z=z,diagnostico=erro))
    return pd.DataFrame(rows).set_index('data') if rows else pd.DataFrame(columns=['z','diagnostico'])

def executar(hist, sinais_df, aporte=100., custo_bps=0.,base='Ajustada se disponível', limiar=-1.5):
    if not np.isfinite(aporte) or aporte<=0 or not 0<=custo_bps<10000:raise ValueError('Aporte/custo inválido')
    hist=hist.sort_index(); d=hist.loc[hist.index.intersection(sinais_df.index)]
    if len(d)<2:raise ValueError('Histórico insuficiente')
    if not sessoes(d.index[0],d.index[-1]).equals(d.index):raise ValueError('Amostra com pregões ausentes; backtest suspenso para não simular execução inexistente')
    if base=='Bruta':s=d.Close; origem='Preço bruto (sem proventos)'
    else:s,origem=base_ajustada(d)
    # Índice de riqueza na unidade do preço inicial; cotas equivalentes fracionárias, não quantidade real.
    s=s/s.iloc[0]*d.Close.iloc[0]
    caixa=caixa_dca=0.; unidades=unidades_dca=0.;total=0.;ordem=False;mes_ant=None;comprado_mes=False;rows=[]
    for data,p in s.items():
        z=sinais_df.loc[data,'z'];mes=data.to_period('M');pe=float(p)*(1+custo_bps/10000);executada=False
        if ordem and caixa>0:unidades+=caixa/pe;caixa=0.;executada=True
        ordem=False
        if mes!=mes_ant:
            caixa+=aporte;caixa_dca+=aporte;total+=aporte;unidades_dca+=caixa_dca/pe;caixa_dca=0.;comprado_mes=False;mes_ant=mes
        if np.isfinite(z) and z<=limiar and caixa>0 and not comprado_mes:ordem=True;comprado_mes=True
        rows.append(dict(data=data,preco=float(d.loc[data,'Close']),indice_riqueza=float(p),base=origem,z=z,aporte_acumulado=total,compra_sinal=executada,sinal_para_proximo_pregao=ordem,cotas_sinal=unidades,caixa_sinal=caixa,patrimonio_sinal=unidades*p+caixa,cotas_dca=unidades_dca,patrimonio_dca=unidades_dca*p,diagnostico=sinais_df.loc[data,'diagnostico']))
    return pd.DataFrame(rows)

def simular(codigo,hist,inicio,modo,aporte=100.,custo_bps=0.,funcoes=None,selic=None,hoje=None,base='Ajustada se disponível'):
    if hoje is None:hoje=pd.Timestamp.now(tz='America/Sao_Paulo').tz_localize(None).normalize()
    hist=hist.loc[hist.index<pd.Timestamp(hoje)].copy()
    sig=sinais(codigo,hist,inicio,modo,funcoes,selic,hoje)
    return executar(hist,sig,aporte,custo_bps,base)

def comparar(codigo,hist,inicio,modos,aporte=100.,custo_bps=0.,funcoes=None,selic=None,hoje=None):
    if hoje is None:hoje=pd.Timestamp.now(tz='America/Sao_Paulo').tz_localize(None).normalize()
    hist=hist.loc[hist.index<pd.Timestamp(hoje)].copy()
    ss={m:sinais(codigo,hist,inicio,m,funcoes,selic,hoje) for m in modos}
    valid=pd.concat({m:s.z.notna() for m,s in ss.items()},axis=1).all(axis=1)
    if not valid.any():raise ValueError('Não há primeira data elegível comum aos métodos')
    primeiro=valid[valid].index[0]
    return {m:executar(hist,s.loc[s.index>=primeiro],aporte,custo_bps) for m,s in ss.items()}

def comparar_pesos_rolling(codigo,hist,inicio,aporte=100.,custo_bps=0.,selic=None,hoje=None):
    """Compara pesos dos horizontes, não Decision completo (sem fundamentos point-in-time)."""
    from data_sources import qualidade_historico
    from etf_scoring import oportunidade_confiavel
    hoje=pd.Timestamp.now(tz='America/Sao_Paulo').tz_localize(None).normalize() if hoje is None else pd.Timestamp(hoje)
    hist=hist.loc[hist.index<hoje].copy().sort_index();hist.attrs['ticker']=codigo
    cache={};rows=[]
    for alvo in hist.index[hist.index>=pd.Timestamp(inicio)]:
        passado=hist.loc[hist.index<=alvo];q=qualidade_historico(passado,alvo+pd.Timedelta(days=1),codigo);bs={}
        for t in ('MENSAL','SEMESTRAL','ANUAL'):
            try:bs[t]=avaliar(passado,alvo,t,cache,selic)
            except Exception:bs[t]=None
        op=oportunidade_confiavel(bs,q,codigo)
        notas=[i['Nota'] for i in op['itens']]
        completo=all(n is not None for n in notas)
        rows.append({'data':alvo,'novo':op['score'],'antigo':float(np.dot(notas,[.30,.35,.35])) if completo else np.nan})
    if not rows:raise ValueError('Sem sessões no período')
    d=pd.DataFrame(rows).set_index('data');ok=d.notna().all(axis=1)
    if not ok.any():raise ValueError('Sem data com os três horizontes confiáveis; não simular com pesos parciais')
    d=d.loc[ok[ok].index[0]:];out={}
    for nome,col in [('Pesos 30/35/35','antigo'),('Pesos 25/35/40','novo')]:
        sig=pd.DataFrame({'z':-d[col],'diagnostico':'Limiar de Opportunity 70, não Z bruto'})
        res=executar(hist,sig,aporte,custo_bps,limiar=-70.);res['opportunity']=-res.z;res['z']=np.nan;out[nome]=res
    return out

def main():
    from app import ATIVOS,baixar_historico_diario,selic_cache,agora_local
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--ticker',choices=ATIVOS,required=True);a.add_argument('--inicio',required=True)
    a.add_argument('--modo',choices=['Automático','Fixo','Dinâmico','Rolling GARCH'],default='Automático')
    a.add_argument('--aporte',type=float,default=100.);a.add_argument('--custo-bps',type=float,default=0.)
    args=a.parse_args();hist=baixar_historico_diario(args.ticker);hoje=agora_local().normalize()
    selic=selic_cache(hoje.isoformat())[0] if args.ticker in {'LFTS11','LLFT11'} else None
    df=simular(args.ticker,hist,args.inicio,args.modo,args.aporte,args.custo_bps,selic=selic,hoje=hoje)
    out=Path('resultados_backtest');out.mkdir(exist_ok=True);arq=out/f'{args.ticker}_{args.modo}.csv';df.to_csv(arq,index=False)
    print('Fonte:',hist.attrs.get('fonte'),'|',df.tail(1).to_string(index=False));print('CSV:',arq)
    print('Cotas equivalentes teóricas; sem IR/juros do caixa; base ajustada se disponível. Sem previsão futura.')
if __name__=='__main__':main()
