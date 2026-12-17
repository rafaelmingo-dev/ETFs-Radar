"""Páginas complementares. Estado do usuário mantido apenas na sessão Streamlit."""
from __future__ import annotations
import io
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from etf_fundamentals import REGISTRO, RUBRICAS, CAMPOS, analisar, carregar_evidencias, evidencias_oficiais, evidencias_nav, b3_publico
from etf_scoring import decision_score
from portfolio import GRUPOS, adequacao, cotas, risco_carteira, contribuicao, proposta_por_classe, overlap_holdings
from comparador_renda_fixa import saldo, equivalente_cdi, cdi_real, ir_regressivo
from data_sources import sessoes, diagnosticar, base_ajustada

@st.cache_data(ttl=21600,show_spinner=False,max_entries=36)
def b3_cache(ticker):
    try:return b3_publico(ticker),None
    except Exception as e:return {},str(e)

@st.cache_data(ttl=21600,show_spinner=False,max_entries=30)
def cdi_cache(inicio,fim):return cdi_real(inicio,fim)

def fundamentos(hoje):
    ev,erros=evidencias_oficiais(hoje)
    man,erros_man=carregar_evidencias(st.session_state.get('evidencias_csv',''),hoje);erros+=erros_man
    nav=st.session_state.get('nav_csv','')
    if nav:
        nd,ne=evidencias_nav(nav,hoje);erros+=ne
        for t,fields in nd.items():
            for k,v in fields.items():
                old=ev.get(t,{}).get(k)
                if not old or pd.Timestamp(v['data'])>=pd.Timestamp(old['data']):ev.setdefault(t,{})[k]=v
    for t,fields in man.items():
        for k,v in fields.items():
            old=ev.get(t,{}).get(k)
            if not old or pd.Timestamp(v['data'])>=pd.Timestamp(old['data']):ev.setdefault(t,{})[k]=v
    b3=st.session_state.get('fund_b3',{})
    rows=[analisar(t,st.session_state.historicos[t],hoje,ev,b3.get(t)) for t in REGISTRO]
    return pd.DataFrame(rows),ev,erros

def render_fundamentos(hoje):
    st.header('Qualidade estrutural e dados documentais')
    st.caption('Dados observados e fontes documentais. Score completo só com todos os critérios. Não é rating de crédito, nem garantia de saúde financeira.')
    with st.expander('Atualizar informações e importar evidências oficiais',expanded=False):
        t=st.selectbox('Consultar quadro público da B3',list(REGISTRO),key='fund_consulta')
        if st.button('Consultar B3 para este ativo'):
            d,e=b3_cache(t); st.session_state.setdefault('fund_b3',{})[t]=d
            if e:st.warning(e)
            elif not d:st.info('A página não retornou campos numéricos reconhecidos.')
            else:st.success('Consulta recebida; PL sem competência explícita não pontua.')
        if st.button('Consultar os 18 ativos na B3'):
            from concurrent.futures import ThreadPoolExecutor
            # Streamlit cache é chamado na thread principal; concorrência apenas HTTP puro.
            def consultar(t):
                try:return t,b3_publico(t),None
                except Exception as e:return t,{},str(e)
            with st.spinner('Consultando páginas públicas da B3...'):
                with ThreadPoolExecutor(max_workers=4) as ex:res=list(ex.map(consultar,REGISTRO))
            st.session_state['fund_b3']={t:d for t,d,e in res}
            for t,d,e in res:
                if e:st.caption(f'{t}: {e}')
        modelo='ticker,campo,valor,fonte,data_referencia,justificativa\n'
        st.download_button('Modelo CSV de evidências (vazio)',modelo,'evidencias.csv','text/csv')
        st.caption('Campos aceitos: '+', '.join(sorted(CAMPOS)))
        for k,v in RUBRICAS.items():st.write(f'**{k}** — {v}')
        arq=st.file_uploader('Importar CSV com campos extraídos de documentos oficiais',type='csv',key='fund_upload_'+str(st.session_state.get('fund_upload_version',0)))
        if arq is not None:
            try:st.session_state['evidencias_csv']=arq.getvalue().decode('utf-8-sig');st.caption('Arquivo recebido. Fonte, data e justificativa serão verificadas quanto ao formato; a autenticidade depende de sua conferência.')
            except UnicodeError:st.error('CSV deve estar em UTF-8')
        st.download_button('Modelo CSV de NAV/benchmark TR (vazio)','ticker,data,nav_total_return,benchmark_total_return,pl_brl,fonte,justificativa\n','nav_benchmark.csv','text/csv')
        st.caption('Série oficial em mesma moeda e retorno total; justificar metodologia. Não use cota de negociação no lugar de NAV. TE e TD calculados sem lacunas.')
        nav=st.file_uploader('Importar NAV e benchmark total return',type='csv',key='nav_upload_'+str(st.session_state.get('fund_upload_version',0)))
        if nav is not None:
            try:st.session_state['nav_csv']=nav.getvalue().decode('utf-8-sig')
            except UnicodeError:st.error('CSV deve estar em UTF-8')
        if st.button('Limpar evidências importadas'):st.session_state['evidencias_csv']='';st.session_state['nav_csv']='';st.session_state['fund_upload_version']=st.session_state.get('fund_upload_version',0)+1;st.rerun()
    try:d,ev,erros=fundamentos(hoje)
    except Exception as e:st.error(str(e));return
    for e in erros:st.warning(e)
    filtro=st.selectbox('Rendimentos',['Todos','Acumulação','Distribuição','Não confirmado'],key='fund_filtro')
    vis=d if filtro=='Todos' else d.loc[d.Rendimentos.eq(filtro)]
    cols=['Ativo','Indice','Subjacente','Rendimentos','Quality Score','Quality parcial','Cobertura Quality','PL R$ (evidência)','Taxa global % a.a.','Giro mediano R$','Vol anualizada %','Drawdown %','Faltam']
    st.dataframe(vis[cols],hide_index=True,width='stretch',column_config={'Cobertura Quality':st.column_config.NumberColumn(format='percent')})
    st.caption('Quality parcial é média apenas dos critérios observados; NÃO é equivalente à nota completa. Não utilizar para aprovar investimento.')
    t=st.selectbox('Ficha detalhada',list(REGISTRO),key='fund_ficha')
    r=d.loc[d.Ativo.eq(t)].iloc[0]
    st.write(f'**{t} — {r.Indice}**');st.markdown(f'[Documento da gestora/B3]({r.Fonte}) · consulta documental {r.Consulta}')
    st.dataframe(pd.DataFrame({'Campo':r.index,'Valor':[str(v) if pd.notna(v) else 'Indisponível' for v in r]}),hide_index=True,width='stretch')
    if ev.get(t):st.dataframe(pd.DataFrame(ev[t]).T,width='stretch')
    st.download_button('Exportar fundamentos (CSV)',d.to_csv(index=False,sep=';').encode('utf-8-sig'),'fundamentos.csv','text/csv')
    with st.expander('ETFs irlandeses e disponibilidade pelo BTG'):
        st.info('Não foi possível verificar o catálogo individual do BTG. VUAA, CSPX, VWRA, VALU, CNDX, IWDA, EIMI, IB01 e AGGU permanecem candidatos, fora do ranking. GPUS11, VWRA11 e MUND11 são veículos B3 já incluídos.')
        st.caption('Inclusão direta exige ISIN, bolsa, moeda, classe, fonte da corretora e tratamento fiscal/cambial; nenhum ticker internacional foi presumido negociável.')

def montar_decision(d,anos,perda,so_acum,atual,alvos):
    radar=st.session_state.radar.set_index('Ativo')
    rows=[]
    for _,r in d.iterrows():
        t=r.Ativo; h,m=adequacao(t,anos,perda)
        opp=radar.loc[t,'Opportunity Score']; p=contribuicao(t,atual,alvos) if alvos else np.nan
        apto=h>=50 and (not so_acum or r.Rendimentos=='Acumulação')
        # Oportunidade para decisão exige método móvel, e nota estrutural completa.
        if st.session_state.modo_bandas!='Rolling GARCH':opp=np.nan
        if r['Base retorno'] is None or not str(r['Base retorno']).startswith('ajustado'):opp=np.nan
        q=r['Quality Score']; dec=decision_score(q,opp,h,p,apto and pd.notna(q) and q>=65)
        rows.append({'Ativo':t,'Classe':GRUPOS[t],'Quality':q,'Quality parcial':r['Quality parcial'],'Cobertura':r['Cobertura Quality'],'Opportunity':opp,'Prazo/risco':h,'Contribuição':p,'Decision':dec,'Adequação qualitativa':m,'Curto (até 1a)':adequacao(t,1,perda)[0],'Médio (até 5a)':adequacao(t,5,perda)[0],'Longo (>5a)':adequacao(t,7,perda)[0],'Rendimentos':r.Rendimentos,'Apto pela regra':apto,'Dados ausentes':r.Faltam})
    out=pd.DataFrame(rows)
    return out

def render_decision(hoje):
    st.header('Decision Radar — qualidade, oportunidade e adequação')
    st.caption('Pontuações heurísticas, não validadas fora da amostra. Não são recomendação automática.')
    try:d,_,erros=fundamentos(hoje)
    except Exception as e:st.error(str(e));return
    for e in erros:st.warning(e)
    anos=st.number_input('Prazo do objetivo (anos)',min_value=.1,max_value=50.,value=7.,step=.5,key='decision_anos')
    perda=st.slider('Tolerância a perdas temporárias (%)',0,60,15,key='decision_perda')
    so_acum=st.checkbox('Somente acumulação documentalmente identificada',key='decision_acum')
    atual=st.session_state.get('pesos_atuais',{});alvos=st.session_state.get('alvos_grupos',{})
    if not alvos:st.info('Defina pesos atuais e alvos por classe na página Portfólio para calcular contribuição e Decision Score.')
    out=montar_decision(d,anos,perda,so_acum,atual,alvos)
    st.session_state['perfil_decision']=(anos,perda,so_acum)
    if so_acum:out=out.loc[out.Rendimentos.eq('Acumulação')]
    out=out.sort_values(['Decision','Opportunity','Cobertura'],ascending=False,na_position='last')
    st.dataframe(out,hide_index=True,width='stretch');st.caption('Decision = 45% Quality + 25% Opportunity + 15% prazo + 15% contribuição. Quality >=65, todos os critérios conhecidos e horizonte compatível; sem dados, nota vazia. Opportunity exige três horizontes móveis e histórico ajustado.')
    if out.Decision.notna().sum()==0:st.info('Nenhuma nota final liberada com a cobertura atual. Consulte as fichas e complete as evidências; não há ranking artificial.')
    st.download_button('Exportar Decision Radar',out.to_csv(index=False,sep=';').encode('utf-8-sig'),'decision.csv','text/csv')

def render_portfolio(hoje):
    st.header('Portfólio — planejamento e risco')
    st.caption('Defina alocação estratégica antes de escolher os ativos. Preços observados não garantem execução. Sem ordens automáticas.')
    capital=st.number_input('Capital total (R$)',min_value=100.,value=30000.,step=500.,key='portfolio_capital')
    reserva=st.number_input('Reserva mantida fora desta carteira (R$)',min_value=0.,max_value=capital,value=0.,step=500.,key='portfolio_reserva')
    grupos=list(dict.fromkeys(GRUPOS.values()))
    st.write('**Alocação-alvo por classe (%)**')
    old=st.session_state.get('alvos_grupos',{})
    g=st.data_editor(pd.DataFrame({'Classe':grupos,'Alvo %':[float(old.get(k,0.)) for k in grupos]}),disabled=['Classe'],column_config={'Alvo %':st.column_config.NumberColumn(min_value=0,max_value=100,step=1)},hide_index=True,key='portfolio_classes')
    st.write('**Posição atual e alocação proposta por ETF (%)**')
    base=pd.DataFrame({'Ativo':list(REGISTRO),'Classe':[GRUPOS[t] for t in REGISTRO],'Atual %':[float(st.session_state.get('pesos_atuais',{}).get(t,0)) for t in REGISTRO],'Proposta %':[float(st.session_state.get('pesos_propostos',{}).get(t,0)) for t in REGISTRO]})
    w=st.data_editor(base,disabled=['Ativo','Classe'],column_config={k:st.column_config.NumberColumn(min_value=0,max_value=100,step=1) for k in ['Atual %','Proposta %']},hide_index=True,key='portfolio_pesos')
    a=dict(zip(g.Classe,g['Alvo %'])); atuais=dict(zip(w.Ativo,w['Atual %'])); pesos=dict(zip(w.Ativo,w['Proposta %']))
    st.caption(f'Alvos: {sum(a.values()):.1f}% | Atual: {sum(atuais.values()):.1f}% | Proposta: {sum(pesos.values()):.1f}% (atual abaixo de 100% representa caixa)')
    if st.button('Salvar alvos e pesos na sessão'):
        if abs(sum(a.values())-100)>1e-6 or sum(atuais.values())>100+1e-6 or (abs(sum(pesos.values())-100)>1e-6 and sum(pesos.values())!=0):st.error('Alvos 100%; proposta 0% ou 100%; atual até 100%.')
        else:
            st.session_state.update(alvos_grupos=a,pesos_atuais=atuais,pesos_propostos=pesos);st.success('Alvos e pesos salvos nesta sessão.')
    if st.button('Gerar proposta indicativa por classe a partir do Decision Score'):
        try:
            if 'perfil_decision' not in st.session_state:raise ValueError('Defina primeiro prazo e tolerância na página Decision Radar')
            d,_,_=fundamentos(hoje);rank=montar_decision(d,*st.session_state['perfil_decision'],atuais,a);p,f=proposta_por_classe(rank,a)
            if f:st.warning('Sem candidato elegível nas classes: '+', '.join(f)+'. Nenhuma alocação foi forçada.')
            if p:st.dataframe(pd.DataFrame({'Ativo':list(p),'Peso indicativo %':list(p.values())}),hide_index=True)
            if not f and p:st.caption('Copie os pesos para a coluna proposta e avalie o risco. Não executa ordens.')
        except Exception as e:st.warning(str(e))
    if abs(sum(pesos.values())-100)>1e-6:return
    try:preco={t:float(v['preco']) for t,v in st.session_state.precos.items() if pd.notna(v['preco']) and pd.notna(v['momento']) and len(sessoes(pd.Timestamp(v['momento']).normalize()+pd.Timedelta(days=1),pd.Timestamp(hoje)-pd.Timedelta(days=1)))<=1}
    except Exception as e:preco={};st.warning(f'Calendário indisponível: {e}')
    try:
        c=cotas(capital-reserva,pesos,preco);st.dataframe(c,width='stretch',hide_index=True)
        st.metric('Caixa residual (antes de custos)',f'R$ {c.Residual.sum():,.2f}');st.download_button('Exportar alocação',c.to_csv(index=False).encode('utf-8-sig'),'carteira.csv','text/csv')
    except Exception as e:st.warning(str(e))
    by=w.groupby('Classe')[['Atual %','Proposta %']].sum().reindex(grupos).fillna(0);by['Alvo %']=pd.Series(a)
    st.bar_chart(by);st.dataframe(by,width='stretch')
    st.write('**Custos e sobreposição**')
    try:
        d,_,_=fundamentos(hoje);q=d.set_index('Ativo');tx={t:q.loc[t,'Taxa global % a.a.'] for t,w in pesos.items() if w>0}
        if all(pd.notna(v) for v in tx.values()):st.caption(f'Taxa global declarada ponderada: {sum(pesos[t]*v/100 for t,v in tx.items()):.3f}% a.a.; não inclui custos não divulgados dos subjacentes.')
        else:st.caption('Custo global ponderado indisponível: faltam taxas confirmadas.')
    except Exception as e:st.caption(str(e))
    with st.expander('Sobreposição exata (requer composição final oficial)'):
        st.download_button('Modelo CSV de holdings (vazio)','ticker,identificador,peso_pct,data,fonte,setor,pais\n','holdings.csv','text/csv')
        arq=st.file_uploader('Importar holdings look-through de todos os ETFs propostos, na mesma data',type='csv',key='holding_upload')
        if arq is not None:
            try:
                o=overlap_holdings(arq.getvalue().decode('utf-8-sig'),pesos,hoje);st.caption(f'Competência: {o["data"]:%d/%m/%Y}. Dados informados; autenticidade deve ser conferida.')
                st.dataframe(o['overlap'],width='stretch');st.dataframe(o['empresas'].head(15).rename('Peso %'));st.bar_chart(o['setores']);st.bar_chart(o['paises'])
            except Exception as e:st.warning(str(e))
    st.caption('Sobreposição qualitativa: S&P 500, Nasdaq e Global compartilham grandes empresas; fundos da mesma classe podem replicar exposição semelhante. Percentual exato requer holdings verificadas.')
    try:
        r=risco_carteira(st.session_state.historicos,pesos,hoje)
        st.caption(f'{r["n"]} retornos comuns; pesos constantes com rebalanceamento diário teórico, sem custos. Retorno observado da amostra, não projeção.')
        c1,c2,c3=st.columns(3);c1.metric('Vol anualizada',f'{r["vol"]:.2f}%');c2.metric('Drawdown',f'{r["drawdown"]:.2f}%');c3.metric('Retorno amostra',f'{r["retorno"]:.2f}%')
        st.line_chart(r['curva']);st.dataframe(r['correlacao'],width='stretch');st.write(r['bases'])
        p=r['retornos']; q=p.quantile(.05);st.caption(f'CVaR histórico diário 95% (cauda observada): {p[p<=q].mean()*100:.3f}%. Amostra curta não garante risco futuro.')
        if st.button('Comparar com CDI real e calcular Sharpe/Sortino'):
            try:
                rf=cdi_cache(str(p.index.min().date()),str(p.index.max().date())).reindex(p.index)
                if rf.isna().any():raise ValueError('CDI incompleto nas datas comuns')
                e=p-rf; sd=e.std(); down=np.sqrt(np.mean(np.minimum(e,0)**2));st.write({'Sharpe anualizado':float(e.mean()/sd*np.sqrt(252)) if sd>0 else None,'Sortino anualizado':float(e.mean()/down*np.sqrt(252)) if down>0 else None,'CDI acumulado %':float(((1+rf).prod()-1)*100)})
            except Exception as e:st.warning(str(e))
    except Exception as e:st.warning(f'Risco indisponível: {e}')

def render_comparador(hoje):
    st.header('Comparador de renda fixa — ETF × CDB × LCI/LCA × Tesouro')
    st.caption('Cenários informados pelo usuário; não são ofertas atuais, nem projeções. Taxas anuais efetivas; IR regressivo tradicional sujeito à confirmação legal. IOF abaixo de 30 dias não modelado nesta tela. Rolagens CDB pressupõem a mesma remuneração e vencimentos iguais; não representam novas ofertas confirmadas.')
    t=st.selectbox('ETF de referência',[t for t,g in GRUPOS.items() if g in {'Selic','RF mista','IPCA+','Prefixado','RF exterior curta','RF exterior'}],key='rf_ticker')
    try:d,_,_=fundamentos(hoje);r=d.loc[d.Ativo.eq(t)].iloc[0];st.write(f'ETF {t} · IR documental a reconfirmar: {r["IR % (reconfirmar)"]} · Taxa global comprovada: {r["Taxa global % a.a."]}')
    except Exception as e:st.caption(str(e))
    cap=st.number_input('Capital (R$)',min_value=100.,value=30000.,step=500.,key='rf_cap')
    dias=st.number_input('Dias corridos (mínimo 30)',min_value=30,max_value=3650,value=365,key='rf_dias')
    try:pregoes=len(sessoes(pd.Timestamp(hoje)+pd.Timedelta(days=1),pd.Timestamp(hoje)+pd.Timedelta(days=int(dias))))
    except Exception as e:st.error(f'Calendário indisponível: {e}');return
    st.caption(f'{pregoes} sessões de calendário B3 estimado para o cenário; calendário futuro pode mudar.')
    cdi=st.number_input('CDI anual hipotético informado (%)',min_value=0.,max_value=50.,value=0.,key='rf_cdi')
    cdb=st.number_input('Oferta CDB (% CDI) — informe a taxa encontrada',min_value=0.,max_value=300.,value=0.,key='rf_cdb')
    lci=st.number_input('Oferta LCI/LCA (% CDI)',min_value=0.,max_value=300.,value=0.,key='rf_lci')
    tes=st.number_input('Tesouro: retorno bruto anual de cenário (%)',min_value=-50.,max_value=100.,value=0.,key='rf_tes')
    tf=st.number_input('Tesouro: custo anual (%)',min_value=0.,max_value=5.,value=0.,key='rf_tf')
    er=st.number_input('ETF: retorno bruto anual de cenário ANTES de taxa (%)',min_value=-50.,max_value=100.,value=0.,key='rf_er')
    ef=st.number_input('ETF: taxa global anual confirmada (%)',min_value=0.,max_value=5.,value=0.,key='rf_ef')
    eir=st.selectbox('ETF: IR aplicável confirmado (%)',[15,20,25,30],key='rf_eir')
    lir=st.number_input('LCI/LCA: IR aplicável confirmado (%)',min_value=0.,max_value=30.,value=0.,key='rf_lir')
    custo=st.number_input('ETF: custo de compra e venda por lado (%)',min_value=0.,max_value=5.,value=0.,key='rf_custo')
    venc=st.number_input('Vencimento CDB em dias (0 = só no final)',min_value=0,max_value=10950,value=0,key='rf_venc')
    ok=st.checkbox('Confirmei as taxas, tributação e prazos; são hipóteses de cenário, não ofertas automáticas',key='rf_ok')
    if ok and st.button('Calcular cenário líquido'):
        try:
            taxa=lambda mult:(1+((1+cdi/100)**(1/252)-1)*mult/100)**252-1
            e=saldo(cap,er/100,dias,pregoes,eir/100,ef/100,custo_entrada=custo/100,custo_saida=custo/100)
            rows={'ETF':e,'CDB':saldo(cap,taxa(cdb),dias,pregoes,vencimento=venc or None),'LCI/LCA':saldo(cap,taxa(lci),dias,pregoes,lir/100),'Tesouro (cenário)':saldo(cap,tes/100,dias,pregoes,taxa_fundo=tf/100)}
            x=pd.DataFrame({'Produto':list(rows),'Saldo líquido R$':list(rows.values())});x['Lucro líquido R$']=x['Saldo líquido R$']-cap;st.dataframe(x,hide_index=True);st.caption(f'CDB equivalente ao ETF: {equivalente_cdi(e,cap,cdi/100,dias,pregoes):.2f}% do CDI (vencimento no final). Tesouro IPCA+/prefixado exige hipótese de retorno e prazo; não é marcação a mercado prevista.')
        except Exception as e:st.error(str(e))
    with st.expander('Comparação histórica observada com CDI efetivo'):
        hist=st.session_state.historicos[t]
        if not hist.empty and st.button('Calcular últimos até 252 pregões comuns'):
            try:
                s,base=base_ajustada(hist.loc[hist.index<pd.Timestamp(hoje)].tail(253));idx=sessoes(s.index.min(),s.index.max())
                if not idx.equals(s.index):raise ValueError('Lacunas no histórico ETF; comparação suspensa')
                rf=cdi_cache(str(s.index[1].date()),str(s.index[-1].date())).reindex(s.index[1:]);
                if rf.isna().any():raise ValueError('CDI incompleto')
                rr=float(s.iloc[-1]/s.iloc[0]-1); cd=float((1+rf).prod()-1)
                st.write({'ETF retorno observado % (taxa do fundo já embutida, antes de IR do cotista)':rr*100,'CDI acumulado %':cd*100,'Diferença p.p.':(rr-cd)*100,'Base':base,'Início':str(s.index[0].date()),'Fim':str(s.index[-1].date())})
            except Exception as e:st.warning(str(e))
