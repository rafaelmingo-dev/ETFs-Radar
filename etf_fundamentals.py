"""Dados documentais, métricas observadas e importação explícita de evidências.
Não presume PL, taxa global, NAV, spread, composição nem disponibilidade BTG.
"""
from __future__ import annotations
import io, re
from pathlib import Path
import pandas as pd
import numpy as np
import requests
from data_sources import liquidez, bloco_contiguo, base_ajustada, qualidade_historico
from etf_scoring import componentes_objetivos,quality_score,fin

# Registro de características verificadas nas páginas das gestoras/B3; data de consulta, não competência financeira.
CONSULTA='2026-12-17'
INV='https://www.investoetf.com/etf/'
B3='https://borainvestir.b3.com.br/cotacoes/etfs/'
REGISTRO={
'LFTB11':('MarketVector Brazil Treasury 760 Day Target Duration','',INV+'lftb11/',.19,15,None),
'LLFT11':('Teva Tesouro Selic','','https://www.btgpactual.com/asset-management/etf-lft-lt',.15,None,None),
'LFTS11':('Teva Tesouro Selic','',INV+'lfts11/',.19,25,None),
'B5P211':('IMA-B5 P2','','https://www.itnow.com.br/b5p211/',.20,15,None),
'PACC11':('IMA-B5 P2','','https://www.btgpactual.com/asset-management/etf-inflacao-anbima-curta/composicao',.19,None,None),
'IRFM11':('IRF-M P2','','https://www.itnow.com.br/irfm11/caracteristicas/',.20,15,None),
'LIQB11':('Teva ITBR Target 750','','https://www.btgpactual.com/asset-management/etf/LIQB11',.15,None,None),
'DOLL39':('ICE 0-3 Month US Treasury Securities Index','',B3+'DOLL39/',None,None,None),
'USDB11':('Bloomberg US Aggregate Bond Float Adjusted (Net TR)','BND',INV+'usdb11/',None,None,None),
'DOLA11':('S&P/B3 BRL-USD Futures Index','','https://www.bb.com.br/site/bb-asset-management/fundos-de-investimento/etf/bb-etf-if-dolar/',None,None,None),
'GOLD11':('LBMA Gold Price','',B3+'GOLD11/',None,None,'Sem renda natural do ouro'),
'GLDX11':('Solactive Gold Spot','OUNZ',INV+'gldx11/',None,None,'Sem renda natural do ouro'),
'IVVB11':('S&P 500 Brazilian Real Index','IVV','https://www.blackrock.com/br/products/251902/ishares-sp-500-fundo-de-investimento-em-cotas-de-fundo-de-indice',.23,None,'Acumulação'),
'GPUS11':('S&P 500','VUAA',INV+'gpus11/',None,None,'Acumulação'),
'NASD11':('Nasdaq-100','',B3+'NASD11/',None,None,None),
'WRLD11':('FTSE Global All Cap','VT',INV+'wrld11/',None,None,'Acumulação'),
'VWRA11':('FTSE All-World','VWRA',INV+'vwra11/',None,None,'Acumulação'),
'MUND11':('FTSE Global All Cap','VALU',INV+'mund11/',None,None,'Acumulação'),
}
# Taxas acima são administração divulgada, NÃO total look-through salvo confirmação documental.
CAMPOS={'pl_brl','taxa_global_pct','tracking_error_pct','tracking_difference_pct','spread_pct','nav_brl','duration_anos','yield_pct','pl_agregado','roe_pct','concentracao_top10_pct','idade_anos','qualidade_indice','diversificacao','governanca','tributacao','ir_pct','politica_rendimentos','credito','cnpj','isin'}
RUBRICAS={'qualidade_indice':'0–100: avaliação documental do índice, metodologia, lastro/crédito e replicação; 0=grave problema, 50=parcial, 100=critérios integralmente documentados e avaliados.', 'diversificacao':'0–100: adequação da diversificação à função do fundo (não penalizar ouro só por ser monoativo); justificar com composição.', 'governanca':'0–100: situação cadastral, auditoria, custódia, transparência e documentos; justificar.', 'tributacao':'0–100: eficiência líquida para o objetivo comparado a alternativas equivalentes; justificar com regra e prazo.'}

def carregar_evidencias(texto, hoje):
    if not texto:return {},[]
    df=pd.read_csv(io.StringIO(texto),dtype=str,keep_default_na=False)
    obrig={'ticker','campo','valor','fonte','data_referencia','justificativa'}
    if not obrig.issubset(df.columns):raise ValueError('CSV precisa de '+', '.join(sorted(obrig)))
    out={}; erros=[]
    for i,r in df.iterrows():
        try:
            t=r.ticker.strip().upper(); campo=r.campo.strip(); data=pd.Timestamp(r.data_referencia).normalize()
            if t not in REGISTRO or campo not in CAMPOS:raise ValueError('ticker/campo não suportado')
            if not r.fonte.startswith('https://') or not r.justificativa.strip():raise ValueError('fonte HTTPS e justificativa obrigatórias')
            if data>pd.Timestamp(hoje).normalize():raise ValueError('data futura')
            if (pd.Timestamp(hoje).normalize()-data).days> (365 if campo in {'cnpj','isin','idade_anos','politica_rendimentos','taxa_global_pct','qualidade_indice','diversificacao','governanca','tributacao','ir_pct','credito'} else 90):raise ValueError('evidência vencida')
            v=r.valor.strip()
            if campo not in {'politica_rendimentos','credito','cnpj','isin'}:
                v=float(v.replace(',','.'))
                if not fin(v) or (campo not in {'tracking_difference_pct','yield_pct','roe_pct','pl_agregado'} and v<0):raise ValueError('valor inválido')
                if campo in RUBRICAS and v>100:raise ValueError('nota fora de 0–100')
                if campo in {'pl_brl','nav_brl'} and v<=0:raise ValueError('valor deve ser positivo')
                if campo in {'ir_pct','concentracao_top10_pct'} and v>100:raise ValueError('percentual inválido')
            if not str(v).strip():raise ValueError('valor vazio')
            old=out.get(t,{}).get(campo)
            if old and pd.Timestamp(old['data'])==data and old['valor']!=v:raise ValueError('conflito de evidências na mesma data')
            if not old or pd.Timestamp(old['data'])<=data:
                out.setdefault(t,{})[campo]=dict(valor=v,fonte=r.fonte,data=str(data.date()),justificativa=r.justificativa,origem='informado pelo usuário; não verificado automaticamente')
        except Exception as e:erros.append(f'Linha {i+2}: {e}')
    return out,erros

def evidencias_oficiais(hoje):
    caminho=Path(__file__).with_name('evidencias_oficiais.csv')
    if not caminho.exists():return {},[]
    d,erros=carregar_evidencias(caminho.read_text(encoding='utf-8'),hoje)
    for ativos in d.values():
        for campo in ativos.values():campo['origem']='documento público conferido na elaboração; snapshot, não tempo real'
    return d,erros

def numero_br(x):
    s=str(x).strip().replace('R$','').replace(' ','').replace('\xa0','')
    if ',' in s:s=s.replace('.','').replace(',','.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+',s):s=s.replace('.','')
    return float(s) if re.fullmatch(r'\d+(\.\d+)?',s) else None

def b3_publico(ticker):
    """Leitura defensiva do quadro público; se o HTML mudar, devolve erro, não inventa dados."""
    url=B3+ticker+'/'
    r=requests.get(url,timeout=(5,12),headers={'User-Agent':'Mozilla/5.0'});r.raise_for_status()
    # HTML pode depender de JS. Exigir ticker no título/texto e rótulos explícitos.
    if ticker not in r.text.upper():raise ValueError('Identidade do ativo não confirmada na página')
    tables=pd.read_html(io.StringIO(r.text)); out={}
    for df in tables:
        if df.shape[1]<2:continue
        for _,row in df.iterrows():
            k=str(row.iloc[0]).lower(); val=numero_br(row.iloc[1])
            if val is None:continue
            if 'patrimônio sob gestão' in k and val>0:out['pl_brl']=val
            if ('volúme diário' in k or 'volume diário' in k) and '6 meses' in k:out['volume_b3_6m']=val
    return out

def metricas_mercado(hist,hoje):
    l=liquidez(hist,hoje)
    if hist.empty:return dict(**l,vol=None,drawdown=None,idade=None,retorno=None,n_ret=0,base=None)
    try:
        d=bloco_contiguo(hist.loc[hist.index<pd.Timestamp(hoje).normalize()]); s,base=base_ajustada(d)
        r=s.pct_change().dropna().tail(252); s=s.tail(253)
        return dict(**l,vol=float(r.std()*np.sqrt(252)*100) if len(r)>=60 else None,
            drawdown=float((s/s.cummax()-1).min()*100) if len(r)>=60 else None,
            retorno=float((s.iloc[-1]/s.iloc[0]-1)*100) if len(r)>=60 else None,n_ret=len(r),base=base,
            idade=None,idade_observada=(hist.index.max()-hist.index.min()).days/365.25)
    except Exception:return dict(**l,vol=None,drawdown=None,idade=None,retorno=None,n_ret=0,base=None)

def analisar(ticker,hist,hoje,evidencias=None,b3=None):
    indice,alvo,url,taxa,ir,politica=REGISTRO[ticker]; ev=(evidencias or {}).get(ticker,{})
    get=lambda k:ev.get(k,{}).get('valor')
    m=metricas_mercado(hist,hoje); b3=b3 or {}
    qhist=qualidade_historico(hist,hoje,ticker)
    if qhist.get('eventos_bloco') or not qhist.get('apto'):
        m.update(vol=None,drawdown=None,retorno=None)
    # PL B3 sem competência explícita aparece como consulta, não alimenta nota oficial.
    pl=get('pl_brl'); tg=get('taxa_global_pct'); te=get('tracking_error_pct'); idade=get('idade_anos')
    nav=get('nav_brl'); agio=None
    if nav and not hist.empty:
        nd=pd.Timestamp(ev['nav_brl']['data'])
        if nd in hist.index and nd<pd.Timestamp(hoje).normalize():agio=100*(float(hist.loc[nd,'Close'])/nav-1)
    comps=componentes_objetivos(pl,m['volume'] if m.get('cobertura',0)>=.8 else None,tg,te,idade)
    for k in RUBRICAS:comps[k]=get(k)
    q=quality_score(comps)
    return dict(Ativo=ticker,Indice=indice,Subjacente=alvo or None,Fonte=url,Consulta=CONSULTA,
        **{'Administração % a.a. (documental)':get('taxa_adm_pct') if get('taxa_adm_pct') is not None else taxa,'Situação CVM':get('situacao_cvm'),'Idade documental anos':idade,'Cobertura histórico':qhist.get('cobertura'),'Retornos consecutivos':qhist.get('continuos',0),'Eventos a verificar':str(qhist.get('eventos_bloco',[])),'Histórico apto':qhist.get('apto',False),'Taxa global % a.a.':tg,'PL R$ (evidência)':pl,'PL B3 (data-base não confirmada)':b3.get('pl_brl'),
           'Giro mediano R$':m['volume'],'Giro fonte':m['metodo'],'Cobertura giro':m.get('cobertura'),'Giro médio B3 6m R$':b3.get('volume_b3_6m'),
           'Vol anualizada %':m['vol'],'Drawdown %':m['drawdown'],'Retorno observado %':m['retorno'],'n retornos':m['n_ret'],'Base retorno':m['base'],
           'Anos de histórico observado':m.get('idade_observada'),'Tracking error %':te,'Tracking difference %':get('tracking_difference_pct'),
           'Spread %':get('spread_pct'),'NAV R$':nav,'Ágio/deságio % (mesma data NAV)':agio,'Duration anos':get('duration_anos'),'Yield %':get('yield_pct'),'P/L agregado':get('pl_agregado'),'ROE %':get('roe_pct'),'Top 10 %':get('concentracao_top10_pct'),'Crédito':get('credito'),
           'CNPJ':get('cnpj'),'ISIN':get('isin'),'IR % (reconfirmar)':get('ir_pct') if get('ir_pct') is not None else ir,'Rendimentos':get('politica_rendimentos') or politica or 'Não confirmado',
           'Quality Score':q['score'],'Quality parcial':q['parcial'],'Cobertura Quality':q['cobertura'],'Faltam':', '.join(q['ausentes'])})


def evidencias_nav(texto,hoje):
    """Importação opcional de série oficial NAV e benchmark TR na mesma moeda/base.
    Exige datas consecutivas de pregão e 60 retornos; sem preencher dias ausentes.
    """
    from data_sources import sessoes
    df=pd.read_csv(io.StringIO(texto),dtype=str,keep_default_na=False)
    obrig={'ticker','data','nav_total_return','benchmark_total_return','pl_brl','fonte','justificativa'}
    if not obrig.issubset(df.columns):raise ValueError('CSV NAV precisa de '+', '.join(sorted(obrig)))
    out={};erros=[]
    for t,d in df.groupby('ticker'):
        try:
            t=t.strip().upper()
            if t not in REGISTRO or not d.fonte.str.startswith('https://').all() or not d.justificativa.str.strip().ne('').all():raise ValueError('identidade/fonte/justificativa inválida')
            if d.fonte.nunique()!=1 or d.justificativa.nunique()!=1:raise ValueError('use uma metodologia/fonte homogênea por série')
            d=d.copy();d['data']=pd.to_datetime(d.data,format='%Y-%m-%d');d=d.set_index('data').sort_index()
            if d.index.has_duplicates or d.index.max()>=pd.Timestamp(hoje).normalize() or (pd.Timestamp(hoje).normalize()-d.index.max()).days>90:raise ValueError('datas duplicadas, futuras/intraday ou série vencida')
            for k in ['nav_total_return','benchmark_total_return','pl_brl']:d[k]=pd.to_numeric(d[k],errors='coerce')
            d=d.tail(253);v=d[['nav_total_return','benchmark_total_return']]
            if len(d)<61 or not np.isfinite(v).all().all() or (v<=0).any().any() or not sessoes(d.index[0],d.index[-1]).equals(d.index):raise ValueError('exigidos 60 retornos comuns consecutivos, sem lacunas')
            r=v.pct_change().dropna();te=float((r.iloc[:,0]-r.iloc[:,1]).std(ddof=1)*np.sqrt(252)*100)
            td=float((v.iloc[-1,0]/v.iloc[0,0]-v.iloc[-1,1]/v.iloc[0,1])*100)
            fonte=d.fonte.iloc[-1];data=str(d.index[-1].date());just=f'{d.justificativa.iloc[-1]} | {len(r)} retornos comuns de {d.index[0].date()} a {data}. TD em p.p. acumulados; TE anualizado.'
            out[t]={k:dict(valor=val,fonte=fonte,data=data,justificativa=just,origem='série informada; metodologia/identidade a conferir pelo usuário') for k,val in [('tracking_error_pct',te),('tracking_difference_pct',td)]}
            pl=d.pl_brl.iloc[-1]
            if fin(pl) and pl>0:out[t]['pl_brl']=dict(valor=float(pl),fonte=fonte,data=data,justificativa='PL da última data da série informada',origem='informado pelo usuário')
        except Exception as e:erros.append(f'{t}: {e}')
    return out,erros
