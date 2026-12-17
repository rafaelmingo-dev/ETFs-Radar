"""Validação de séries B3. Nenhum preenchimento de preços ou substituição por índice."""
from __future__ import annotations
import functools
import numpy as np
import pandas as pd

@functools.lru_cache(maxsize=1)
def calendario_b3():
    import exchange_calendars as xcals
    return xcals.get_calendar('BVMF', start='2000-01-01', end='2040-12-31')

def sessoes(inicio, fim):
    a,b=pd.Timestamp(inicio).normalize(),pd.Timestamp(fim).normalize()
    if b<a: return pd.DatetimeIndex([])
    return pd.DatetimeIndex(calendario_b3().sessions_in_range(a,b)).tz_localize(None)

def diagnosticar(df, hoje):
    if df.empty: return dict(cobertura=0.,lacunas=0,atraso=None,calendario=False,ultimo=None)
    try:
        idx=sessoes(df.index.min(),pd.Timestamp(hoje)-pd.Timedelta(days=1))
        obs=df.index.intersection(idx)
        return dict(cobertura=len(obs)/len(idx) if len(idx) else np.nan,
                    lacunas=len(idx.difference(df.index)),atraso=len(idx[idx>obs.max()]) if len(obs) else len(idx),
                    calendario=True,ultimo=df.index.max(),fora_calendario=len(df.index.difference(sessoes(df.index.min(),df.index.max()))))
    except Exception as e:
        return dict(cobertura=np.nan,lacunas=None,atraso=None,calendario=False,ultimo=df.index.max(),erro=str(e))

def bloco_contiguo(df):
    """Último bloco de sessões consecutivas; sem comprimir lacunas em GARCH."""
    if df.empty:return df.copy()
    if not isinstance(df.index,pd.DatetimeIndex): return df.copy()
    idx=sessoes(df.index.min(),df.index.max())
    serie=df.loc[df.index.intersection(idx)].sort_index()
    if serie.empty:return serie
    idx=idx[idx<=serie.index.max()]
    ausentes=idx.difference(serie.index)
    if len(ausentes): serie=serie.loc[serie.index>ausentes[-1]]
    return serie

def base_ajustada(df):
    if 'Adj Close' in df and np.isfinite(df['Adj Close']).all() and (df['Adj Close']>0).all():
        return df['Adj Close'].astype(float), 'ajustado Yahoo (retorno total proxy)'
    return df.Close.astype(float), 'preço bruto; eventos não corrigidos'

def liquidez(df, hoje, janela=60):
    """Mediana do giro financeiro observado, não spread nem liquidez garantida."""
    if df.empty:return dict(volume=None,frequencia=None,n=0,metodo=None)
    try: idx=sessoes(pd.Timestamp(hoje)-pd.Timedelta(days=150),pd.Timestamp(hoje)-pd.Timedelta(days=1))[-janela:]
    except Exception:return dict(volume=None,frequencia=None,n=0,metodo=None)
    d=df.reindex(idx)
    if 'Volume financeiro' in d:
        v=d['Volume financeiro']; metodo='B3: giro financeiro efetivo'
    elif 'Volume' in d:
        v=d.Volume*d.Close; metodo='Yahoo: quantidade × fechamento (proxy, não giro real)'
    else:return dict(volume=None,frequencia=None,n=0,metodo=None)
    v=v.where(np.isfinite(v)&(v>=0)); n=int(v.notna().sum())
    # Ausência de linha não prova ausência de negócio.
    return dict(volume=float(v.median()) if n>=20 else None,frequencia=float((v.dropna()>0).mean()) if n else None,n=n,metodo=metodo,cobertura=n/len(idx) if len(idx) else 0.)

def verificar_eventos(df,ticker):
    """Alerta de salto econômico; não altera preços. Limiares de triagem, não prova de erro."""
    if df.empty:return []
    s,base=base_ajustada(df)
    # Eventos muito grandes em RF Brasil ou em demais ativos são investigados,
    # não removidos nem corrigidos por inferência. Só sessões adjacentes.
    r=s.pct_change(fill_method=None); idx=sessoes(s.index.min(),s.index.max()); prev=pd.Series(idx,index=idx).shift()
    anterior=pd.Series(s.index,index=s.index).shift(); consecutivo=anterior.eq(prev.reindex(s.index))
    lim=.08 if ticker in {'LFTS11','LLFT11','LFTB11','LIQB11','B5P211','PACC11','IRFM11'} else .25
    return [(str(t.date()),float(v*100),base) for t,v in r.loc[consecutivo & r.abs().gt(lim)].items()]

def qualidade_historico(df,hoje,ticker):
    q=diagnosticar(df,hoje)
    if df.empty or not q['calendario']:return {**q,'continuos':0,'eventos':[],'apto':False}
    d=df.loc[df.index<pd.Timestamp(hoje).normalize()]; bloco=bloco_contiguo(d)
    eventos=verificar_eventos(d,ticker)
    # Investiga os saltos do bloco efetivamente utilizado; não bloqueia para sempre evento antigo fora do treino.
    relevantes=[e for e in eventos if len(bloco) and pd.Timestamp(e[0])>=bloco.index.min()]
    return {**q,'continuos':max(0,len(bloco)-1),'eventos':eventos,'eventos_bloco':relevantes,'apto':bool(len(bloco)>21 and q['atraso']<=1 and not relevantes)}
