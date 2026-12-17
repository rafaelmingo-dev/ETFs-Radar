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
    return float(np.dot(np.clip(50-np.asarray(zs,float)*50/3,0,100),[.25,.35,.40]))

def opportunity_partial(zs):
    if len(zs)!=3:return np.nan,0.
    w=np.array([.25,.35,.40]);mask=np.array([fin(z) for z in zs]);c=float(w[mask].sum())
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
    return float(np.dot([quality,opportunity,horizonte,carteira],[.40,.40,.10,.10]))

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

# Política 3.1: pesos acordados; nenhuma interpretação como probabilidade de ganho.
PESOS_HORIZONTES=np.array([.25,.35,.40])
PESOS_DECISAO={'Selic':(.40,.20,.30,.10),'RF exterior':(.45,.35,.10,.10),'RF exterior curta':(.45,.35,.10,.10)}
PADRAO_DECISAO=(.40,.40,.10,.10)

def pesos_categoria(grupo):return PESOS_DECISAO.get(grupo,PADRAO_DECISAO)

def oportunidade_confiavel(bandas,qualidade,ticker,spread_pct=None):
    """Pontuação conservadora: não redistribui peso de horizontes ausentes.
    Exige treino >=100 e cobertura recente suficiente. EWMA reduz confiança.
    Intensidade do desvio e relevância econômica são distintas.
    """
    itens=[];score=0.;cob=0.;confianca=0.;validos=0
    for t,w in zip(('MENSAL','SEMESTRAL','ANUAL'),PESOS_HORIZONTES):
        b=bandas.get(t) or {};b=b.get('bandas') if 'bandas' in b else b
        motivo='';z=None;desvio=None;conf=0.;s=None
        if not b:motivo='Horizonte indisponível'
        elif not qualidade.get('apto'):motivo='Histórico defasado, insuficiente ou salto não reconciliado'
        elif b.get('parcial') or b.get('n',0)<100:motivo='Treino abaixo de 100 retornos ou período parcial'
        elif not str(b.get('base','')).startswith('ajustado'):motivo='Retorno bruto sem validação de eventos'
        elif not fin(b.get('z')) or not fin(b.get('desvio_pct')):motivo='Z ou desvio indisponível'
        else:
            z=float(b['z']);desvio=float(b['desvio_pct']);n=b['n'];mod=b.get('modelo','')
            conf=min(1.,n/252)*(.65 if mod.startswith('EWMA') else .85 if mod=='GARCH(1,1)' else 1.)
            # Shrink para neutro: evidência reduzida não amplifica o extremo.
            s=50+conf*(float(np.clip(50-z*50/3,0,100))-50)
            if z<0 and fin(spread_pct) and abs(desvio)<=float(spread_pct):s=min(s,50);motivo='Desvio inferior ao spread informado'
            score+=w*s;cob+=w;confianca+=w*conf;validos+=1
        itens.append({'Horizonte':t,'Z':z,'Desvio %':desvio,'Treino':b.get('n') if b else None,'Modelo':b.get('modelo') if b else None,'Confiança':conf,'Nota':s,'Motivo':motivo})
    return dict(score=score if validos==3 else np.nan, piso=score if validos else np.nan,cobertura=cob,confianca=confianca,itens=itens)

def decisao_categoria(q,o,h,p,grupo,apto=True):
    if not apto or not all(fin(v) and 0<=float(v)<=100 for v in [q,o,h,p]):return np.nan
    return float(np.dot([q,o,h,p],pesos_categoria(grupo)))

def qualidade_verificada(r):
    """Score objetivo complementar, não substitui Quality completo.
    Pesos e limites explícitos; pontuação mínima (não reponderada) e máxima teórica.
    """
    comps=componentes_objetivos(r.get('PL R$ (evidência)'),r.get('Giro mediano R$') if fin(r.get('Cobertura giro')) and r.get('Cobertura giro')>=.8 else None,r.get('Taxa global % a.a.'),r.get('Tracking error %'),r.get('Idade documental anos'))
    # Custos administrativos são proxy separado, nunca taxa global inventada.
    custo='global'
    if not fin(comps['taxa_global']) and fin(r.get('Administração % a.a. (documental)')):
        comps['taxa_global']=min(75.,escala(r['Administração % a.a. (documental)'],[(0,100),(.15,90),(.3,75),(.6,40),(1.5,0)]));custo='administração apenas (teto 75)'
    situacao=str(r.get('Situação CVM','')).upper(); registro=100. if situacao in {'EM FUNCIONAMENTO NORMAL','EM FUNCIONAMENTO','ATIVO'} else np.nan
    comps['registro']=registro
    weights={'pl':20,'liquidez':20,'taxa_global':15,'tracking':25,'historico':10,'registro':10}
    conhecidos={k:float(comps[k]) for k in weights if fin(comps.get(k))};cob=sum(weights[k] for k in conhecidos);piso=sum(weights[k]*v/100 for k,v in conhecidos.items());teto=piso+100-cob
    core=all(k in conhecidos for k in ('pl','liquidez','taxa_global','historico','registro'))
    # Permite investigação de candidatos, mas não substitui aprovação estrutural completa.
    return dict(piso=piso if cob else np.nan,teto=teto if cob else np.nan,cobertura=cob/100,core=core,custo=custo,ausentes=', '.join(k for k in weights if k not in conhecidos))
