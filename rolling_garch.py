"""Previsões H passos com origem t-H; ajuste apenas até a origem.
Histórico ajustado é proxy de retorno total e pode ser revisado pelo fornecedor.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from data_sources import sessoes, bloco_contiguo, base_ajustada, verificar_eventos
from radar_core import ajustar_modelo, prever_variancias, niveis_bandas, z_score, MIN_RETORNOS
HORIZONTES={'MENSAL':21,'SEMESTRAL':126,'ANUAL':252}

def previsao_origem(hist, origem, selic=None, arch_factory=None, politica_media="auto"):
    treino=bloco_contiguo(hist.loc[hist.index<=origem])
    if treino.empty or treino.index[-1]!=origem: raise ValueError('Origem sem cotação válida')
    if hist.attrs.get("ticker") and verificar_eventos(treino,hist.attrs["ticker"]):raise ValueError("Salto econômico no treino da origem; evento a verificar")
    s,metodo=base_ajustada(treino)
    r=(100*np.log(s/s.shift())).dropna()
    b=ajustar_modelo(r,arch_factory); mu=float(r.tail(252).mean()); referencia='Média log até 252 retornos'
    # Renda variável, ouro e câmbio: não anualizar uma alta transitória de uma
    # amostra jovem. Zero é hipótese do modelo, não retorno observado/previsto.
    # Mantém a média histórica explícita como opção de pesquisa.
    if politica_media not in ('auto','historica'):raise ValueError('Política de média inválida')
    if politica_media=='auto' and hist.attrs.get('ticker') in {'GOLD11','GLDX11','DOLA11','IVVB11','GPUS11','NASD11','WRLD11','VWRA11','MUND11','DOLL39','USDB11'}:
        mu=0.;referencia='Média zero (hipótese de referência para ativos voláteis)'
    if selic is not None and (politica_media=='historica' or hist.attrs.get('ticker') not in {'GOLD11','GLDX11','DOLA11','IVVB11','GPUS11','NASD11','WRLD11','VWRA11','MUND11','DOLL39','USDB11'}):
        # Um pregão de defasagem de publicação. Sem forward fill.
        taxas=selic.loc[selic.index<origem].reindex(r.index)
        alinhado=pd.concat([r.rename('r'),taxas.rename('s')],axis=1)
        alinhado=alinhado.loc[alinhado.index<origem]
        if alinhado.s.isna().any():alinhado=alinhado.loc[alinhado.index>alinhado.index[alinhado.s.isna()][-1]]
        resid=(alinhado.r-alinhado.s).dropna()
        if len(resid)>=MIN_RETORNOS and len(resid)>=.9*len(r):
            try:
                b=ajustar_modelo(resid,arch_factory);mu=float(alinhado.s.tail(63).mean()+resid.tail(63).mean());referencia='Selic SGS 11 + desvio médio, proxy'
            except ValueError: pass
    return dict(variancias=prever_variancias(b,252),mu=mu,modelo=b['modelo'],n=b['n'],referencia=referencia,base=metodo,avisos=b['avisos'])

def avaliar(hist, alvo, tipo, cache=None, selic=None, arch_factory=None, politica_media='auto'):
    alvo=pd.Timestamp(alvo).normalize(); h=HORIZONTES[tipo]
    if alvo not in hist.index: raise ValueError('Alvo sem fechamento')
    idx=sessoes(hist.index.min(),alvo)
    if len(idx)<=h or idx[-1]!=alvo: raise ValueError(f'Histórico insuficiente para {h} sessões')
    origem=idx[-h-1]
    janela=hist.reindex(idx[-h-1:])
    if janela.Close.isna().any():raise ValueError('Lacuna entre origem e alvo')
    if hist.attrs.get('ticker') and verificar_eventos(janela,hist.attrs['ticker']):raise ValueError('Salto econômico entre origem e alvo; evento a verificar')
    cache={} if cache is None else cache
    chave=origem if politica_media=='auto' else (origem,politica_media)
    if chave not in cache: cache[chave]=previsao_origem(hist,origem,selic,arch_factory,politica_media)
    b=cache[chave]
    # Ajuste na escala de preço do alvo via fator de evento, não usa retorno do alvo no ajuste.
    p0=float(hist.loc[origem,'Close']); pt=float(hist.loc[alvo,'Close'])
    if b['base'].startswith('ajustado'):
        a=janela.get('Adj Close')
        if a is None or a.isna().any() or (a<=0).any() or not np.isfinite(a).all():raise ValueError('Ajuste de eventos indisponível na janela')
        p0=float(a.iloc[0])*pt/float(a.iloc[-1])
    v=niveis_bandas(p0,b['variancias'][:h],b['mu'],'Dinâmico')
    return {**v,**{k:b[k] for k in ('modelo','n','referencia','base','avisos')},'modo':'Rolling GARCH','data_base':origem,'data_alvo':alvo,'preco_ancora':float(hist.loc[origem,'Close']),'parcial':False,'horizonte':h,'rotulo':f'{h} pregões','unidade_horizonte':'pregões','z':z_score(pt,v),'desvio_pct':100*(pt/v['preco_base']-1),'preco':pt,'tipo':tipo}

def serie_historica(hist,inicio=None,fim=None,tipos=None,selic=None,arch_factory=None,politica_media='auto'):
    cache={}; linhas=[]; erros=[]; tipos=tuple(HORIZONTES) if tipos is None else tipos
    datas=hist.index
    if inicio is not None: datas=datas[datas>=pd.Timestamp(inicio)]
    if fim is not None: datas=datas[datas<=pd.Timestamp(fim)]
    for alvo in datas:
        for tipo in tipos:
            try: linhas.append(avaliar(hist,alvo,tipo,cache,selic,arch_factory,politica_media))
            except Exception as e: erros.append((tipo,str(alvo.date()),str(e)))
    return pd.DataFrame(linhas),erros
