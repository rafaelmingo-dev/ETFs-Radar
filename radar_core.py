"""Modelos adaptativos e fontes públicas. Não contém cotações embutidas."""
from __future__ import annotations
import io, math, zipfile
import numpy as np
import pandas as pd
import requests
from data_sources import bloco_contiguo, base_ajustada

MIN_RETORNOS = 21
LAMBDA_EWMA = .94
SELIC_ETFS = {'LLFT11', 'LFTS11'}
NIVEIS = {'mais_2': 2., 'mais_15': 1.5, 'preco_base': 0., 'menos_15': -1.5, 'menos_2': -2.}


def limpar_ohlc(df, hoje):
    """Não preenche preços ausentes, não interpola nem elimina retornos extremos."""
    df = df.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    obrig = ['Open','High','Low','Close']
    if not set(obrig).issubset(df.columns):
        raise ValueError('OHLC incompleto')
    df = df[[c for c in obrig + ['Adj Close','Volume','Volume financeiro','Negócios','Quantidade'] if c in df.columns]].apply(pd.to_numeric, errors='coerce')
    df.index = pd.DatetimeIndex(pd.to_datetime(df.index)).tz_localize(None).normalize()
    df = df.sort_index(kind='stable')
    valido = np.isfinite(df[obrig]).all(axis=1) & (df[obrig] > 0).all(axis=1)
    valido &= df.High.ge(df[['Open','Close','Low']].max(axis=1)) & df.Low.le(df[['Open','Close','High']].min(axis=1))
    df = df.loc[valido & (df.index <= pd.Timestamp(hoje).normalize())]
    df=df.loc[~df.index.duplicated(keep='last')]
    if df.empty: raise ValueError('Nenhuma cotação OHLC válida')
    return df


def retornos_log(df, ajustado=False):
    df=bloco_contiguo(df)
    if df.empty: return pd.Series(dtype=float)
    s=base_ajustada(df)[0] if ajustado else df.Close.astype(float)
    return (100*np.log(s/s.shift())).replace([np.inf,-np.inf],np.nan).dropna()


def ajustar_modelo(retornos, arch_factory=None):
    """Reescala internamente para evitar problemas numéricos em renda fixa."""
    r = retornos.dropna().astype(float)
    n = len(r)
    if n < MIN_RETORNOS: raise ValueError(f'Amostra insuficiente: {n} retornos; mínimo técnico {MIN_RETORNOS}.')
    if not np.isfinite(r).all(): raise ValueError('Retornos não finitos')
    media = float(r.mean())
    sd = float(r.std(ddof=0))
    if sd <= 1e-12: raise ValueError('Sem variação mensurável; não há banda estatística informativa.')
    fator = 1/sd
    avisos = []
    ordens = [(2,2),(1,1)] if n >= 252 else [(1,1)] if n >= 100 else []
    if arch_factory is None and ordens:
        try:
            from arch import arch_model
            arch_factory = arch_model
        except ImportError:
            avisos.append('ARCH indisponível; EWMA utilizado.')
            ordens = []
    for p,q in ordens:
        try:
            fit = arch_factory(r*fator, mean='Constant', vol='GARCH', p=p, o=0, q=q, dist='normal', rescale=False).fit(disp='off',show_warning=False, options={'maxiter':1000})
            if int(fit.convergence_flag) != 0: raise ValueError(f'convergência={fit.convergence_flag}')
            params = fit.params
            if not np.isfinite(params).all(): raise ValueError('Parâmetros inválidos')
            persist = sum(float(v) for k,v in params.items() if k.startswith(('alpha[','beta[')))
            if persist >= 1-1e-8 or any(float(v)<0 for k,v in params.items() if k.startswith(('alpha[','beta[')) or k=='omega'):
                raise ValueError(f'Persistência não estacionária ou parâmetros inválidos ({persist:.6f})')
            v = fit.forecast(horizon=252,method='analytic',reindex=False).variance.iloc[-1].to_numpy(float)/fator**2
            if len(v)!=252 or not np.isfinite(v).all() or (v<=0).any(): raise ValueError('Variância inválida')
            return dict(ajuste=fit, fator=fator, retornos=r, modelo=f'GARCH({p},{q})', n=n, mu=float(params['mu'])/fator, convergencia=0, avisos=avisos)
        except Exception as e: avisos.append(f'GARCH({p},{q}): {e}')
    # EWMA causal: média móvel exponencial do quadrado das inovações,
    # inicialização pelo primeiro quadrado observado, sem dados futuros.
    residuos = r - r.expanding(min_periods=1).mean().shift(1)
    variancia = residuos.pow(2).ewm(alpha=1-LAMBDA_EWMA,adjust=False,min_periods=1).mean().dropna()
    if variancia.empty or float(variancia.iloc[-1])<=0: raise ValueError('EWMA sem variância positiva')
    return dict(ajuste=None,fator=1.,retornos=r,modelo='EWMA(0,94)',n=n,mu=media,convergencia=None,avisos=avisos,serie_var=variancia)


def prever_variancias(base, horizonte):
    if horizonte<1: raise ValueError('Horizonte inválido')
    if base['ajuste'] is None:
        v=np.full(horizonte,float(base['serie_var'].iloc[-1]))
    else:
        v=base['ajuste'].forecast(horizon=horizonte,method='analytic',reindex=False).variance.iloc[-1].to_numpy(float)/base['fator']**2
    if len(v)!=horizonte or not np.isfinite(v).all() or (v<=0).any(): raise ValueError('Previsão de variância inválida')
    return v


def serie_previsao_21(base, janela=252):
    r=base['retornos']
    if base['ajuste'] is None: return np.sqrt(base['serie_var']*21)
    start=max(0,len(r)-janela-21-40)
    v=base['ajuste'].forecast(horizon=21,start=start,method='analytic',reindex=False).variance/base['fator']**2
    return np.sqrt(v.sum(axis=1,min_count=21)).replace([np.inf,-np.inf],np.nan)


def niveis_bandas(preco, variancias, mu_pct, modo, t=None):
    """Variâncias em %²; média diária em %. t é número de pregões decorridos."""
    v=np.asarray(variancias,float)
    if len(v)==0 or not np.isfinite(v).all() or (v<0).any() or preco<=0: raise ValueError('Dados inválidos para bandas')
    n=len(v) if t is None else int(np.clip(t,0,len(v)))
    if modo=='Fixo':
        sigma=math.sqrt(float(v.sum()))/100; centro=float(preco)
    else:
        sigma=math.sqrt(float(v[:n].sum()))/100; centro=float(preco)*math.exp(mu_pct*n/100)
    return {**{k:centro*math.exp(z*sigma) for k,z in NIVEIS.items()},'sigma':sigma,'vol_pct':sigma*100,'pregoes_decorridos':n}


def z_score(preco,banda):
    sigma=banda['sigma']; centro=banda['preco_base']
    return math.log(preco/centro)/sigma if preco>0 and centro>0 and sigma>0 else np.nan


def parse_cotahist(conteudo, codigos):
    """Layout B3, registro 01, mercado 010, moeda BRL, fator de cotação."""
    rows=[]; ativos=set(codigos); recusados=0
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        nomes=[n for n in z.namelist() if n.lower().endswith('.txt')]
        if not nomes: raise ValueError('COTAHIST sem TXT')
        for nome in nomes:
            with z.open(nome) as f:
                for linha in f:
                    if len(linha)<245 or linha[:2]!=b'01' or linha[24:27]!=b'010': continue
                    codigo=linha[12:24].decode('latin1').strip()
                    if codigo not in ativos or linha[52:56].strip()!=b'R$': continue
                    try:
                        fator=int(linha[210:217])
                        if fator<=0: raise ValueError('fator inválido')
                        precos=[int(linha[a:a+13])/100/fator for a in (56,69,82,108)]
                        optional=lambda x: int(x) if x.strip().isdigit() else np.nan
                        rows.append((codigo,linha[2:10].decode(),*precos,int(linha[170:188])/100,optional(linha[147:152]),optional(linha[152:170])))
                    except (ValueError,UnicodeError): recusados+=1
    df=pd.DataFrame(rows,columns=['Ativo','Data','Open','High','Low','Close','Volume financeiro','Negócios','Quantidade'])
    df.attrs['registros_recusados']=recusados
    if not df.empty: df['Data']=pd.to_datetime(df.Data,format='%Y%m%d')
    return df


def baixar_cotahist(ano,codigos):
    url=f'https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP'
    erros=[]
    for tentativa in range(2):
        try:
            with requests.get(url,timeout=(8,45),stream=True) as r:
                r.raise_for_status(); buf=io.BytesIO()
                for chunk in r.iter_content(chunk_size=1024*1024):
                    buf.write(chunk)
                    if buf.tell()>600*1024**2:raise ValueError('Arquivo B3 excede limite de 600 MB')
            return parse_cotahist(buf.getvalue(),codigos)
        except (requests.RequestException,zipfile.BadZipFile,OSError,ValueError) as e:erros.append(str(e))
    raise ValueError('COTAHIST: duas tentativas falharam: '+ ' | '.join(erros))


def baixar_selic(inicio,fim):
    """SGS 11: Selic efetiva diária (% a.d.), não a meta anual."""
    url='https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados'
    inicio=pd.Timestamp(inicio).normalize(); fim=pd.Timestamp(fim).normalize(); partes=[]
    while inicio<=fim:
        ate=min(fim,inicio+pd.DateOffset(years=4)-pd.Timedelta(days=1))
        r=requests.get(url,params={'formato':'json','dataInicial':inicio.strftime('%d/%m/%Y'),'dataFinal':ate.strftime('%d/%m/%Y')},timeout=(8,20)); r.raise_for_status()
        df=pd.DataFrame(r.json())
        if not df.empty:
            s=pd.Series(pd.to_numeric(df.valor,errors='coerce').to_numpy(),index=pd.to_datetime(df.data,format='%d/%m/%Y'))
            partes.append(100*np.log1p(s/100))
        inicio=ate+pd.Timedelta(days=1)
    if not partes: raise ValueError('BCB sem série Selic no período')
    s=pd.concat(partes).sort_index().dropna(); return s[~s.index.duplicated(keep='last')]
