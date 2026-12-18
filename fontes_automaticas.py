"""Fontes públicas, sem credenciais. Esquemas estritos, sem imputação de dados.
Open Finance divulga distribuições históricas, NÃO ofertas executáveis.
"""
from __future__ import annotations
import io, re, unicodedata, zipfile, math
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import requests
import pandas as pd
import numpy as np
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DIRECTORY='https://data.directory.openbankingbrasil.org.br/participants'
SPEC='https://github.com/OpenBanking-Brasil/api-opendata-investments/blob/main/swagger.yaml'
CVM_CAD='https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip'
CVM_DAILY='https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/inf_diario_fi_{}.zip'
TESOURO='https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/precotaxatesourodireto.csv'
HEADERS={'User-Agent':'ETF-Decision-Radar/3.3 (consulta de dados publicos)','Accept':'*/*'}

def http(url,params=None,timeout=(5,20)):
    if urlparse(url).scheme!='https':raise ValueError('URL sem HTTPS')
    with requests.Session() as s:
        s.mount('https://',HTTPAdapter(max_retries=Retry(total=1,backoff_factor=.3,status_forcelist=[429,502,503,504],respect_retry_after_header=False)))
        r=s.get(url,params=params,timeout=timeout,headers=HEADERS);r.raise_for_status();return r

def norm(x):return ' '.join(unicodedata.normalize('NFKD',str(x)).encode('ascii','ignore').decode().lower().split())
def num(x):
    try:
        y=float(x);return y if math.isfinite(y) else None
    except (ValueError,TypeError):return None

def brnum(x):
    if pd.isna(x):return None
    if isinstance(x,(float,int,np.number)):return num(x)
    s=str(x).strip().replace('R$','').replace('%','').replace(' ','').replace('\xa0','')
    if ',' in s:s=s.replace('.','').replace(',','.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+',s):return None # ambíguo: não inferir escala
    return num(s)

def descobrir_endpoints(participantes):
    out={}
    for org in participantes:
        if org.get('Status') not in (None,'Active'):continue
        nome=org.get('OrganisationName') or org.get('RegisteredName') or 'Não identificado'
        for serv in org.get('AuthorisationServers',org.get('AuthorizationServers',[])):
            for api in serv.get('ApiResources',[]):
                for e in api.get('ApiDiscoveryEndpoints',[]):
                    url=e.get('ApiEndpoint','').rstrip('/')
                    if urlparse(url).scheme=='https' and re.search(r'/opendata-investments/v\d+(?:/bank-fixed-incomes)?$',url):
                        if not url.endswith('/bank-fixed-incomes'):url+='/bank-fixed-incomes'
                        out[url]=nome
    return out

def normalizar_banco(item,url,consulta):
    # Campos e unidades do swagger v1.1.0. Não confundir máximo histórico com oferta.
    if item.get('targetAudience')!='PESSOA_NATURAL' or item.get('investmentType') not in ('CDB','RDB','LCI','LCA'):return None
    ix=item.get('index',{}); cond=item.get('investmentConditions',{}); dist=ix.get('issueRemunerationRate',{})
    minimo,maximo=num(dist.get('minimum')),num(dist.get('maximum')); aporte=num(cond.get('minimumAmount'))
    emissor=item.get('issuerInstitutionName'); tipo=ix.get('indexer'); participante=item.get('participant',{})
    if None in (minimo,maximo,aporte) or not 0<minimo<=maximo or aporte<0 or not emissor:return None
    # Taxas em fração decimal segundo padrão OFB; rejeita escala absurda, não converte por palpite.
    if tipo in ('CDI','DI','SELIC') and maximo>3:return None
    if tipo in ('PRE_FIXADO','IPCA') and maximo>1:return None
    faixas=[]
    for p in dist.get('prices',[]):
        v,w=num(p.get('value')),num(p.get('operationRate'))
        if v is not None and w is not None and minimo<=v<=maximo and 0<=w<=1:faixas.append((v,w))
    # Média ponderada de medianas de faixas: proxy central, NÃO mediana geral.
    peso=sum(w for v,w in faixas); central=sum(v*w for v,w in faixas)/peso if .98<=peso<=1.02 else None
    return {'Produto':item['investmentType'],'Emissor':emissor,'CNPJ emissor':item.get('issuerInstitutionCnpjNumber'), 'Distribuidor':participante.get('brand') or participante.get('name'), 'Indexador':tipo,'Taxa mínima':minimo,'Taxa referência':central,'Taxa máxima':maximo,'Aplicação mínima':aporte,'Resgate':cond.get('redemptionTerm'),'Vencimento faixa':cond.get('expirationPeriod'),'Carência faixa':cond.get('gracePeriod'),'Fonte':url,'Consulta':str(consulta),'Natureza':'Estatística Open Finance; não é oferta individual'}

def consultar_bancos(hoje,limite=24):
    endpoints=descobrir_endpoints(http(DIRECTORY).json()); erros=[]; rows=[]
    # Prioriza instituições do interesse, demais por ordem estável; mostra cobertura/truncamento.
    ordenados=sorted(endpoints,key=lambda u:(not any(x in norm(endpoints[u]) for x in ['btg','brasil','caixa','itau','xp','bradesco','santander']),endpoints[u],u))
    def consulta(url):
        out=[]; vistos=set(); nxt=url
        try:
            for _ in range(12):
                if nxt in vistos:raise ValueError('Paginação circular')
                vistos.add(nxt); j=http(nxt,timeout=(4,9)).json()
                for item in j['data']:
                    v=normalizar_banco(item,url,hoje)
                    if v:out.append(v)
                nxt=j.get('links',{}).get('next')
                if not nxt:return out,None
                if urlparse(nxt).netloc!=urlparse(url).netloc or urlparse(nxt).scheme!='https':raise ValueError('Paginação fora da origem')
            return out,'Limite de 12 páginas; consulta parcial'
        except Exception as e:return out,str(e)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for url,(out,erro) in zip(ordenados[:limite],pool.map(consulta,ordenados[:limite])):
            rows.extend(out)
            if erro:erros.append(f'{endpoints[url]}: {erro}')
    return pd.DataFrame(rows).drop_duplicates(),dict(descobertos=len(endpoints),consultados=min(limite,len(endpoints)),erros=erros)

def tesouro_atual(hoje):
    df=pd.read_csv(io.BytesIO(http(TESOURO,timeout=(5,45)).content),sep=';',decimal=',',encoding='utf-8-sig')
    cols={norm(c):c for c in df.columns}
    req=['tipo titulo','data vencimento','data base','taxa compra manha','pu compra manha']
    if not all(c in cols for c in req):raise ValueError('Layout Tesouro mudou: '+str(list(df.columns)))
    df=df.rename(columns={cols[c]:c for c in req}); df['data base']=pd.to_datetime(df['data base'],dayfirst=True,errors='coerce');df['data vencimento']=pd.to_datetime(df['data vencimento'],dayfirst=True,errors='coerce')
    df=df.loc[df['data base']<=pd.Timestamp(hoje)]; data=df['data base'].max()
    if pd.isna(data) or (pd.Timestamp(hoje)-data).days>7:raise ValueError('Taxas Tesouro desatualizadas')
    df=df.loc[(df['data base']==data)&(df['data vencimento']>data),req].copy()
    df['taxa compra manha']=df['taxa compra manha'].map(brnum);df['pu compra manha']=df['pu compra manha'].map(brnum)
    df=df.loc[df['pu compra manha'].gt(0)&df['taxa compra manha'].notna()];df['Fonte']=TESOURO
    return df

def evidencia(valor,fonte,data,just):return dict(valor=valor,fonte=fonte,data=str(pd.Timestamp(data).date()),justificativa=just,origem='coleta pública automática')

def ler_cadastro_cvm(conteudo,tickers,cnpjs,nomes=None):
    """Vincula somente por CNPJ exato ou ticker literal na denominação da classe.
    Não usa similaridade de nomes; candidatos ambíguos não são aprovados.
    """
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        names=[n for n in z.namelist() if n.lower().endswith('registro_classe.csv')]
        if len(names)!=1:raise ValueError('Arquivo registro_classe.csv não identificado')
        d=pd.read_csv(z.open(names[0]),sep=';',encoding='latin1',dtype=str,low_memory=False)
    for c in ['CNPJ_Classe','Denominacao_Social','Situacao']:
        if c not in d:raise ValueError('Campo CVM ausente '+c)
    nomes=nomes or {}
    canon=lambda x:re.sub(r'[^a-z0-9]','',norm(x))
    digits=lambda x:re.sub(r'\D','',str(x))
    ids=d.CNPJ_Classe.map(digits);out={}
    for t in tickers:
        if t=='DOLL39':continue
        ident=digits(cnpjs.get(t,''))
        cand=d.loc[ids.eq(ident)] if len(ident)==14 else d.loc[d.Denominacao_Social.fillna('').str.contains(r'(?<![A-Z0-9])'+re.escape(t)+r'(?![A-Z0-9])',case=False,regex=True)]
        if len(cand)==0 and len(ident)!=14 and nomes.get(t):
            cand=d.loc[d.Denominacao_Social.map(canon).eq(canon(nomes[t]))]
        if len(cand)==1:out[t]=cand.iloc[0].to_dict()
    return out

def ler_diario_cvm(conteudo,ids,hoje):
    out={}; vistos={}; idmap={re.sub(r'\D','',str(v)):t for t,v in ids.items()}
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        for name in z.namelist():
            if not name.lower().endswith('.csv'):continue
            for df in pd.read_csv(z.open(name),sep=';',encoding='latin1',dtype=str,chunksize=100000):
                c=next((x for x in ['CNPJ_FUNDO_CLASSE','CNPJ_FUNDO'] if x in df),None)
                if not c or not {'DT_COMPTC','VL_PATRIM_LIQ'}.issubset(df):continue
                t=df[c].str.replace(r'\D','',regex=True).map(idmap);df=df.loc[t.notna()].copy();df['ticker']=t[t.notna()];df['data']=pd.to_datetime(df.DT_COMPTC,errors='coerce');df['pl']=pd.to_numeric(df.VL_PATRIM_LIQ,errors='coerce');df=df.loc[(df.data<pd.Timestamp(hoje))&df.pl.gt(0)]
                for (ticker,data),g in df.groupby(['ticker','data']):
                    # Não somar subclasses nem aceitar valores conflitantes.
                    vistos.setdefault((ticker,data),set()).update(float(v) for v in g.pl.unique())
    for (ticker,data),valores in vistos.items():
        if len(valores)==1 and (ticker not in out or data>out[ticker][0]):out[ticker]=(data,next(iter(valores)))
    return out

def ler_gestora(ticker,html,url,hoje):
    """Somente campos rotulados em tabelas/HTML oficial; nenhuma taxa estimada."""
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,'html.parser'); text=' '.join(soup.stripped_strings)
    titulo=' '.join(x.get_text(' ',strip=True) for x in soup.find_all(['title','h1','h2']))
    if not re.search(r'\b'+ticker+r'\b',titulo,re.I):return {}
    out={}
    def add(k,v,data,just):
        if v is not None:out[k]=evidencia(v,url,data,just)
    # Taxa global literal, com unidade anual próxima ao rótulo.
    for k,pat in [('taxa_global_pct',r'Taxa\s+Global\s*\*?\s*[:–-]?\s*(\d+[,.]\d+|\d+)\s*%\s*(?:a\.a\.|ao ano)'),('taxa_adm_pct',r'Taxa\s+de\s+Administra[çc][ãa]o\s*[:–-]?\s*(\d+[,.]\d+|\d+)\s*%\s*(?:a\.a\.|ao ano)')]:
        m=re.search(pat,text,re.I)
        if m:add(k,brnum(m.group(1)),hoje,'Rótulo explícito da gestora; data de consulta')
    # CNPJ só quando rótulo especifica o próprio fundo, nunca gestor/administrador.
    m=re.search(r'CNPJ\s+(?:do\s+)?(?:Fundo|Classe)\s*[:–-]?\s*(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})',text,re.I)
    if m:add('cnpj',m.group(1),hoje,'CNPJ rotulado do fundo/classe; confirmar identidade CVM')
    try:tables=pd.read_html(io.StringIO(html),flavor="lxml")
    except ValueError:tables=[]
    for df in tables:
        cols={norm(c):c for c in df.columns if not isinstance(c,tuple)}
        date=next((c for k,c in cols.items() if k=='data'),None); pl=next((c for k,c in cols.items() if k.startswith('patrimonio liquido')),None);nav=next((c for k,c in cols.items() if k.startswith('cota patrimonial')),None);bench=next((c for k,c in cols.items() if k.startswith('valor indice')),None)
        if date is None or pl is None:continue
        # tabela histórica individual da gestora, não tabela multi-fundos
        if any('ticker' in k or 'negociacao' in k for k in cols):continue
        x=df.copy();x['_data']=pd.to_datetime(x[date],dayfirst=True,errors='coerce');x=x.loc[x._data.lt(pd.Timestamp(hoje))].sort_values('_data');x=x.loc[x[pl].map(brnum).gt(0)]
        if x.empty:continue
        r=x.iloc[-1];dt=r['_data']
        if (pd.Timestamp(hoje)-dt).days>30:continue
        add('pl_brl',brnum(r[pl]),dt,'Patrimônio líquido da série histórica oficial')
        if nav is not None:add('nav_brl',brnum(r[nav]),dt,'Cota patrimonial da mesma competência')
        # Não calcular tracking sem confirmar natureza TR da série de índice.
    return out

def nome_b3(ticker,html):
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,'html.parser')
    for h in soup.find_all('h1'):
        t=h.get_text(' ',strip=True)
        if re.match(r'^'+re.escape(ticker)+r'\s+',t,re.I):
            nome=re.sub(r'^'+re.escape(ticker)+r'\s+','',t,flags=re.I).strip()
            if 'fundo' in norm(nome) and 'indice' in norm(nome):return nome
    return None

def fundamentos_publicos(registro,hoje,existentes):
    out={};erros=[];nomes={}

    def job(t):
        url=registro[t][2]
        ev={};nome=None;falhas=[]
        try:ev=ler_gestora(t,http(url,timeout=(4,12)).text,url,hoje)
        except Exception as e:falhas.append(str(e))
        try:nome=nome_b3(t,http('https://borainvestir.b3.com.br/cotacoes/etfs/'+t+'/',timeout=(4,9)).text)
        except Exception as e:falhas.append('B3: '+str(e))
        return t,ev,nome,falhas
    with ThreadPoolExecutor(max_workers=6) as pool:
        for t,ev,nome,falhas in pool.map(job,registro):
            if ev:out[t]=ev
            if nome:nomes[t]=nome
            for e in falhas:erros.append(f'{t}: {e}')
    cnpjs={t:(out.get(t,{}).get('cnpj') or existentes.get(t,{}).get('cnpj') or {}).get('valor','') for t in registro}
    try:
        try:r=http(CVM_CAD,timeout=(5,35))
        except Exception:r=http(CVM_CAD.replace('.zip','_.zip'),timeout=(5,35))
        cad=ler_cadastro_cvm(r.content,registro,cnpjs,nomes)
        for t,c in cad.items():
            fields=out.setdefault(t,{})
            fields['cnpj']=evidencia(c['CNPJ_Classe'],r.url,hoje,'Classe vinculada por identidade exata')
            fields['situacao_cvm']=evidencia(c['Situacao'],r.url,hoje,'Situação da classe no cadastro; não é rating')
            dt=pd.to_datetime(c.get('Data_Inicio'),errors='coerce')
            if pd.isna(dt):dt=pd.to_datetime(c.get('Data_Constituicao'),errors='coerce')
            if pd.notna(dt) and dt<=pd.Timestamp(hoje):fields['idade_anos']=evidencia((pd.Timestamp(hoje)-dt).days/365.25,r.url,hoje,'Idade calculada pela data cadastral')
        ids={t:c['CNPJ_Classe'] for t,c in cad.items()}
        if ids:
            for offset in (0,1):
                url=CVM_DAILY.format((pd.Timestamp(hoje)-pd.DateOffset(months=offset)).strftime('%Y%m'))
                try:
                    for t,(dt,pl) in ler_diario_cvm(http(url,timeout=(5,45)).content,ids,hoje).items():
                        old=out.setdefault(t,{}).get('pl_brl')
                        if not old or dt>=pd.Timestamp(old['data']):out[t]['pl_brl']=evidencia(pl,url,dt,'PL publicado para CNPJ da classe')
                except Exception as e:erros.append('CVM diário: '+str(e))
        erros.append(f'CVM: {len(cad)}/17 classes identificadas sem ambiguidade; informe diário pode não cobrir fundos de índice.')
    except Exception as e:erros.append('CVM cadastro: '+str(e))
    return out,erros
