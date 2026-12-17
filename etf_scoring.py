"""Rubricas de decisão explícitas (heurísticas, não rating certificado)."""
from __future__ import annotations
import math
import numpy as np
QUALITY_WEIGHTS={'qualidade_indice':20,'pl':10,'liquidez':10,'taxa_global':10,'tracking':15,'diversificacao':10,'governanca':10,'tributacao':10,'historico':5}

def fin(v):
    try:return math.isfinite(float(v))
    except (TypeError,ValueError):return False

def opportunity_score(zs):
    """0–100, neutro=50; -3=100, +3=0. Todos os três necessários."""
    if len(zs)!=3 or not all(fin(z) for z in zs):return np.nan
    return float(np.dot(np.clip(50-np.asarray(zs,float)*50/3,0,100),[.30,.35,.35]))

def opportunity_partial(zs):
    if len(zs)!=3:return np.nan,0.
    w=np.array([.30,.35,.35]);mask=np.array([fin(z) for z in zs]);c=float(w[mask].sum())
    if not c:return np.nan,c
    vals=np.asarray([float(z) for z,m in zip(zs,mask) if m]);return float(np.dot(np.clip(50-vals*50/3,0,100),w[mask])/c),c

def quality_score(componentes, inaplicaveis=()):
    # Inaplicabilidade exige justificativa no chamador; ausente não é zero.
    pesos={k:v for k,v in QUALITY_WEIGHTS.items() if k not in inaplicaveis}
    conhecidos={k:float(componentes[k]) for k in pesos if fin(componentes.get(k)) and 0<=float(componentes[k])<=100}
    total=sum(pesos.values()); cob=sum(pesos[k] for k in conhecidos)/total if total else 0
    parcial=sum(pesos[k]*v for k,v in conhecidos.items())/sum(pesos[k] for k in conhecidos) if conhecidos else np.nan
    return dict(score=parcial if cob==1 else np.nan,parcial=parcial,cobertura=cob,ausentes=[k for k in pesos if k not in conhecidos],componentes=conhecidos)

def decision_score(quality,opportunity,horizonte,carteira,apto=True):
    if not apto or not all(fin(x) and 0<=float(x)<=100 for x in (quality,opportunity,horizonte,carteira)):return np.nan
    return float(np.dot([quality,opportunity,horizonte,carteira],[.45,.25,.15,.15]))

def escala(x, pontos):
    if not fin(x):return np.nan
    return float(np.interp(float(x),[a for a,b in pontos],[b for a,b in pontos]))

def componentes_objetivos(pl=None,volume=None,taxa_global=None,tracking_error=None,idade=None):
    """Limites de política propostos, não estatísticas calibradas. Taxa/TE em % a.a."""
    return dict(pl=escala(pl,[(0,0),(10e6,30),(50e6,60),(200e6,85),(1e9,100)]),
        liquidez=escala(volume,[(0,0),(50000,25),(250000,55),(1e6,80),(5e6,100)]),
        taxa_global=escala(taxa_global,[(0,100),(.15,90),(.3,75),(.6,40),(1.5,0)]),
        tracking=escala(tracking_error,[(0,100),(.25,90),(.75,70),(2,35),(5,0)]),
        historico=escala(idade,[(0,0),(1,40),(3,75),(5,100)]))
