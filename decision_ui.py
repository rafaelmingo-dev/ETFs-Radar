"""Páginas complementares. Estado do usuário mantido apenas na sessão Streamlit."""
from __future__ import annotations
import io
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from etf_fundamentals import REGISTRO, RUBRICAS, CAMPOS, analisar, carregar_evidencias, evidencias_oficiais, evidencias_nav, b3_publico
from etf_scoring import decision_score, decisao_categoria, qualidade_verificada, oportunidade_confiavel, fin, pesos_categoria
from portfolio import GRUPOS, adequacao, cotas, risco_carteira, contribuicao, proposta_por_classe, overlap_holdings
from comparador_renda_fixa import saldo, equivalente_cdi, cdi_real, ir_regressivo, ir_lci_lca
from data_sources import sessoes, diagnosticar, base_ajustada
from fontes_automaticas import fundamentos_publicos, consultar_bancos, tesouro_atual
from renda_fixa_auto import macro_atual, comparar_bancos, comparar_etfs, comparar_tesouro, referencia_cdi

@st.cache_data(ttl=21600,show_spinner=False,max_entries=36)
def b3_cache(ticker):
    try:return b3_publico(ticker),None
    except Exception as e:return {},str(e)

@st.cache_data(ttl=21600,show_spinner=False,max_entries=30)
def cdi_cache(inicio,fim):return cdi_real(inicio,fim)

@st.cache_data(ttl=21600,show_spinner=False,max_entries=5)
def auto_fund_cache(hoje,existentes):
    return fundamentos_publicos(REGISTRO,hoje,existentes)

@st.cache_data(ttl=3600,show_spinner=False,max_entries=5)
def macro_cache(hoje):return macro_atual(hoje)

@st.cache_data(ttl=21600,show_spinner=False,max_entries=5)
def bancos_cache(hoje):
    try:return consultar_bancos(hoje)
    except Exception as e:return pd.DataFrame(),{'descobertos':0,'consultados':0,'erros':[str(e)]}

@st.cache_data(ttl=21600,show_spinner=False,max_entries=5)
def tesouro_cache(hoje):
    try:return tesouro_atual(hoje),None
    except Exception as e:return pd.DataFrame(),str(e)

def fundamentos(hoje):
    ev,erros=evidencias_oficiais(hoje)
    # Uma consulta por dia/sessão, cache global de 6 h; sem ação manual.
    key=str(pd.Timestamp(hoje).date())
    if st.session_state.get('fund_auto_data')!=key:
        with st.spinner('Consultando fundamentos públicos (gestoras e CVM)...'):
            try:st.session_state['fund_auto_result']=auto_fund_cache(key,ev)
            except Exception as e:st.session_state['fund_auto_result']=({},[str(e)])
        st.session_state['fund_auto_data']=key
    auto,ae=st.session_state.get('fund_auto_result',({},[]));erros+=ae
    for t,fields in auto.items():
        for k,v in fields.items():
            old=ev.get(t,{}).get(k)
            if not old or pd.Timestamp(v['data'])>=pd.Timestamp(old['data']):ev.setdefault(t,{})[k]=v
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
    for r in rows:
        q=qualidade_verificada(r)
        r.update({'Quality verificado mínimo':q['piso'],'Quality verificado máximo':q['teto'],'Cobertura objetiva':q['cobertura'],'Núcleo documentado':q['core'],'Custo avaliado':q['custo'],'Faltam núcleo':q['ausentes']})
    return pd.DataFrame(rows),ev,erros

def render_fundamentos(hoje):
    st.header('Qualidade estrutural e dados documentais')
    if st.button('Atualizar fontes oficiais agora',key='fund_auto_refresh'):
        auto_fund_cache.clear();st.session_state.pop('fund_auto_data',None);st.rerun()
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
    with st.expander('Diagnóstico das fontes (inclui indisponibilidades)'):
        for e in erros:st.caption(e)
    filtro=st.selectbox('Rendimentos',['Todos','Acumulação','Distribuição','Não confirmado'],key='fund_filtro')
    vis=d if filtro=='Todos' else d.loc[d.Rendimentos.eq(filtro)]
    cols=['Ativo','Rendimentos','Quality Score','Quality verificado mínimo','Quality verificado máximo','Cobertura objetiva','PL R$ (evidência)','Taxa global % a.a.','Giro mediano R$','Vol anualizada %','Drawdown %']
    st.dataframe(vis[cols],hide_index=True,width='stretch',column_config={'Ativo':st.column_config.TextColumn(pinned=True),'Cobertura objetiva':st.column_config.NumberColumn(format='percent'),'Quality verificado mínimo':st.column_config.NumberColumn(format='%.1f'),'Quality verificado máximo':st.column_config.NumberColumn(format='%.1f'),'PL R$ (evidência)':st.column_config.NumberColumn(format='localized'),'Vol anualizada %':st.column_config.NumberColumn(format='%.2f'),'Drawdown %':st.column_config.NumberColumn(format='%.2f')})
    st.caption('Quality verificado mínimo/máximo é intervalo de pontuação de critérios objetivos (sem reponderar ausentes); não é nota estrutural completa nem aprovação. A ficha preserva todos os indicadores originais.')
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
    radar=st.session_state.radar.set_index('Ativo');rows=[]
    for _,r in d.iterrows():
        t=r.Ativo; h,m=adequacao(t,anos,perda);g=GRUPOS[t]
        raw=st.session_state.get('rolling_decisao',{}).get(t,{})
        qhist={**raw.get('qualidade',{}),'apto':bool(raw.get('qualidade',{}).get('apto') and r.get('Histórico apto',False)==True)}
        oc=oportunidade_confiavel(raw.get('bandas',{}),qhist,t,r.get('Spread %'))
        opp=oc['score'];p=contribuicao(t,atual,alvos) if alvos else np.nan
        q=r['Quality Score']; qmin=r.get('Quality verificado mínimo',np.nan); qmax=r.get('Quality verificado máximo',np.nan)
        apto=h>=50 and (not alvos or alvos.get(g,0)>0) and (not so_acum or r.Rendimentos=='Acumulação') and r.get('Histórico apto',False)==True and not str(r.get('Situação CVM','')).upper().startswith(('CANCEL','LIQUID'))
        dec=decisao_categoria(q,opp,h,p,g,apto and fin(q) and q>=65)
        # Triagem conservadora independente, sem tratar Quality objetivo como Quality integral.
        prelim=decisao_categoria(qmin,opp,h,p,g,apto and bool(r.get('Núcleo documentado',False)) and fin(qmin) and qmin>=50 and oc['confianca']>=.45)
        if fin(dec):status='Candidato com nota completa'
        elif fin(prelim):status='Candidato para investigar (fundamentos parciais)'
        elif not apto:status='Incompatível ou dados de mercado não aptos'
        elif not fin(opp):status='Sinal móvel insuficiente'
        else:status='Fundamentos inconclusivos'
        z=[x['Z'] for x in oc['itens']];dev=[x['Desvio %'] for x in oc['itens']]
        weights=pesos_categoria(g)
        rows.append({'Ativo':t,'Classe':g,'Quality':q,'Quality parcial':r['Quality parcial'],'Cobertura':r['Cobertura Quality'],'Quality mínimo objetivo':qmin,'Quality máximo objetivo':qmax,'Cobertura objetiva':r.get('Cobertura objetiva'),'Opportunity':opp,'Piso oportunidade':oc['piso'],'Cobertura sinal':oc['cobertura'],'Confiança sinal':oc['confianca'],'Prazo/risco':h,'Contribuição':p,'Decision':dec,'Triagem':prelim,'Conclusão':status,'Z mensal':z[0],'Z semestral':z[1],'Z anual':z[2],'Desvio mensal %':dev[0],'Desvio semestral %':dev[1],'Desvio anual %':dev[2],'Peso GARCH %':weights[1]*100,'Adequação qualitativa':m,'Curto (até 1a)':adequacao(t,1,perda)[0],'Médio (até 5a)':adequacao(t,5,perda)[0],'Longo (>5a)':adequacao(t,7,perda)[0],'Rendimentos':r.Rendimentos,'Apto pela regra':apto,'Dados ausentes':r.Faltam,'Preço':radar.loc[t,'Preço atual']})
    return pd.DataFrame(rows)

def render_decision(hoje):
    st.header('Decision Radar — qualidade, oportunidade e adequação')
    st.caption('Pontuações heurísticas, não validadas fora da amostra. Não são recomendação automática.')
    try:d,_,erros=fundamentos(hoje)
    except Exception as e:st.error(str(e));return
    with st.expander('Diagnóstico das fontes (inclui indisponibilidades)'):
        for e in erros:st.caption(e)
    p=controles_perfil('decision');anos,perda,so_acum=p['anos'],p['perda'],p['acum']
    atual=st.session_state.get('pesos_atuais',{});alvos=alocacao_estrategica(p['perfil'],anos,p['objetivo'],perda)
    out=montar_decision(d,anos,perda,so_acum,atual,alvos)
    if p['objetivo']=='Renda periódica':out['Decision']=np.nan;out['Triagem']=np.nan;out['Conclusão']='Fluxo de renda não validado'
    st.session_state['perfil_decision']=(anos,perda,so_acum)
    if so_acum:out=out.loc[out.Rendimentos.eq('Acumulação')]
    out=out.sort_values(['Decision','Triagem','Opportunity','Cobertura'],ascending=False,na_position='last')
    mostrar_decisao(out)
    st.caption('Padrão 40% fundamentos + 40% Rolling GARCH + 10% prazo/risco + 10% portfólio; Selic 40/20/30/10; RF exterior 45/35/10/10. Z 25/35/40 por horizonte. Triagem separada: piso objetivo; não é aprovação de compra.')
    if out.Decision.notna().sum()==0:st.info('Nenhuma nota final liberada com a cobertura atual. A triagem indica apenas candidatos para investigação, quando há evidência mínima; não há ranking artificial.')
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
    lir=st.number_input('LCI/LCA: IR aplicável confirmado (%)',min_value=0.,max_value=30.,value=ir_lci_lca(hoje)*100,key='rf_lir')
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

# =====================================================
# 3.1: Central e automação; módulos anteriores preservados.
# =====================================================
def alocacao_estrategica(perfil,anos,objetivo,perda):
    """Política inicial de alocação, não otimização calibrada; restrições conservadoras.
    Nenhum ETF é escolhido antes de passar pelas regras de decisão.
    """
    if anos<=1 or perda<5:return {'Selic':100.}
    if perfil=='Conservador' or perda<15:
        return {'Selic':65.,'IPCA+':25.,'Prefixado':10.}
    if objetivo=='Proteção cambial':
        return {'Selic':40.,'Global':30.,'RF exterior curta':20.,'Ouro':10.} if anos>5 else {'Selic':70.,'RF exterior curta':20.,'Ouro':10.}
    if objetivo=='Preservação patrimonial':return {'Selic':60.,'IPCA+':25.,'Global':10.,'Ouro':5.} if anos>5 else {'Selic':75.,'IPCA+':25.}
    if anos<=5:return {'Selic':50.,'IPCA+':25.,'Prefixado':10.,'Global':10.,'Ouro':5.}
    if perfil=='Arrojado' and perda>=25:return {'Selic':15.,'IPCA+':10.,'Global':55.,'Nasdaq':10.,'Ouro':10.}
    return {'Selic':25.,'IPCA+':25.,'Global':40.,'Ouro':10.}

def perfil_global():
    return st.session_state.get('perfil_global',dict(capital=30000.,anos=7.,perfil='Moderado',objetivo='Crescimento patrimonial',perda=15,acum=True,reserva=0.))

def controles_perfil(prefixo):
    p=perfil_global();c1,c2=st.columns(2)
    with c1:
        capital=st.number_input('Capital disponível (R$)',min_value=100.,value=float(p['capital']),step=500.,key=prefixo+'_capital')
        anos=st.selectbox('Prazo do objetivo',[.5,1.,2.,3.,5.,7.,10.,15.,20.],index=min(range(9),key=lambda i:abs([.5,1.,2.,3.,5.,7.,10.,15.,20.][i]-p['anos'])),format_func=lambda x:f'{x:g} anos',key=prefixo+'_anos')
    with c2:
        perfis=['Conservador','Moderado','Arrojado'];perfil=st.selectbox('Perfil de risco',perfis,index=perfis.index(p['perfil']),key=prefixo+'_perfil')
        objetivos=['Crescimento patrimonial','Preservação patrimonial','Proteção cambial','Renda periódica'];objetivo=st.selectbox('Objetivo',objetivos,index=objetivos.index(p['objetivo']),key=prefixo+'_obj')
    with st.expander('Preferências adicionais'):
        perda=st.slider('Perda temporária tolerada (%)',0,60,int(p['perda']),key=prefixo+'_perda');acum=st.checkbox('Priorizar exclusivamente acumulação comprovada',value=bool(p['acum']),key=prefixo+'_acum');reserva=st.number_input('Reserva separada (R$)',min_value=0.,max_value=float(capital),value=min(float(p['reserva']),float(capital)),step=500.,key=prefixo+'_res')
    p=dict(capital=capital,anos=anos,perfil=perfil,objetivo=objetivo,perda=perda,acum=acum,reserva=reserva);st.session_state['perfil_global']=p
    return p

def mostrar_decisao(out):
    cols=['Ativo','Conclusão','Decision','Triagem','Quality','Opportunity','Confiança sinal','Z mensal','Z semestral','Z anual','Rendimentos']
    st.dataframe(out[cols],hide_index=True,width='stretch',column_config={'Ativo':st.column_config.TextColumn(pinned=True),'Confiança sinal':st.column_config.NumberColumn(format='percent'),**{k:st.column_config.NumberColumn(format='%.1f') for k in ['Decision','Triagem','Quality','Opportunity','Z mensal','Z semestral','Z anual']}})
    with st.expander('Detalhes e justificativas do ranking'):
        st.dataframe(out.round(2),hide_index=True,width='stretch',column_config={'Ativo':st.column_config.TextColumn(pinned=True),'Cobertura':st.column_config.NumberColumn(format='percent'),'Cobertura objetiva':st.column_config.NumberColumn(format='percent'),'Cobertura sinal':st.column_config.NumberColumn(format='percent')})

def ranking_auto(hoje,p):
    d,ev,erros=fundamentos(hoje);a=alocacao_estrategica(p['perfil'],p['anos'],p['objetivo'],p['perda']); atual=st.session_state.get('pesos_atuais',{})
    out=montar_decision(d,p['anos'],p['perda'],p['acum'],atual,a)
    if p['objetivo']=='Renda periódica':
        # Sem validação de fluxos distribuídos, não forçar carteira ETF de acumulação.
        out['Decision']=np.nan;out['Triagem']=np.nan;out['Conclusão']='Renda periódica exige fluxo confirmado; não avaliado neste universo'
    return out.sort_values(['Decision','Triagem','Opportunity'],ascending=False,na_position='last'),a,d,erros

def render_central(hoje,atualizar):
    st.header('Central de Decisão · ETF Decision Radar 3.3')
    st.caption('Qualidade e GARCH definem a seleção; dados insuficientes impedem indicação. Painel experimental, não recomendação profissional.')
    if st.button('Atualizar dados de mercado e fontes públicas',key='central_update',type='primary'):
        for fn in [auto_fund_cache,macro_cache,bancos_cache,tesouro_cache,cdi_cache]:fn.clear()
        st.session_state.pop('fund_auto_data',None);atualizar();st.rerun()
    p=controles_perfil('central');out,a,d,erros=ranking_auto(hoje,p)
    valid=out.loc[out.Decision.notna()]; prelim=out.loc[out.Triagem.notna()]
    if not valid.empty:
        r=valid.iloc[0];st.success(f'Candidato prioritário pelos critérios do painel: {r.Ativo} — Decision {r.Decision:.1f}. Verifique riscos e custos antes de decidir.')
    elif not prelim.empty:
        r=prelim.iloc[0];st.info(f'Primeiro candidato para investigação: {r.Ativo} — triagem {r.Triagem:.1f}. Fundamentos ainda incompletos; não é indicação de compra.')
    else:st.warning('Nenhum ETF atende todos os critérios com dados comprovados. O painel não força uma compra. Veja o motivo individual abaixo.')
    c1,c2,c3=st.columns(3);c1.metric('ETFs analisados',len(out));c2.metric('Nota completa',len(valid));c3.metric('Sinal móvel completo',int(out.Opportunity.notna().sum()))
    mostrar_decisao(out)
    st.subheader('Renda fixa: comparação automática')
    st.caption('Capital e prazo compartilhados. A consulta a referências bancárias e Tesouro é feita ao abrir esta seção/página, sem digitar taxas.')
    if st.button('Comparar renda fixa agora',key='central_rf'):st.session_state['central_rf_show']=True
    if st.session_state.get('central_rf_show',False):render_renda_auto(hoje,prefixo='central_rf',perfil=p)
    st.subheader('Seleção por horizonte')
    for anos,nome in [(.5,'Curto'),(3.,'Médio'),(7.,'Longo')]:
        x=montar_decision(d,anos,p['perda'],p['acum'],st.session_state.get('pesos_atuais',{}),alocacao_estrategica(p['perfil'],anos,p['objetivo'],p['perda']))
        if p['objetivo']=='Renda periódica':x['Decision']=np.nan
        x=x.loc[x.Decision.notna()].sort_values('Decision',ascending=False)
        st.write(f'**{nome}:** '+(', '.join(x.Ativo.head(3)) if len(x) else 'Sem candidato com nota completa'))
    with st.expander('Diagnóstico dos dados e fontes'):
        for e in erros:st.caption(e)

def render_portfolio_auto(hoje):
    st.header('Carteira automática · visão técnica de ETFs')
    st.caption('Esta visão avançada preserva a seleção legada de um ETF por classe. Para múltiplos instrumentos, bancos e Tesouro, use Montar carteira na tela inicial.')
    p=controles_perfil('auto_port');out,alvos,d,erros=ranking_auto(hoje,p)
    st.dataframe(pd.DataFrame({'Classe':list(alvos),'Meta %':list(alvos.values())}),hide_index=True)
    if p['acum']:st.caption('Filtro estrito de acumulação pode excluir ouro (sem renda natural) e classes sem política comprovada; não redistribui a meta.')
    st.caption('Alocação estratégica inicial por regras transparentes, não otimização de retorno futuro. A renda fixa tradicional é comparada em aba própria.')
    pesos,faltam=proposta_por_classe(out,alvos);cap=max(0.,p['capital']-p['reserva']);rows=[];total=0.
    for t,w in pesos.items():
        r=out.loc[out.Ativo.eq(t)].iloc[0];v=st.session_state.precos.get(t,{});preco=v.get('preco');mom=v.get('momento')
        try:atraso=len(sessoes(pd.Timestamp(mom).normalize()+pd.Timedelta(days=1),pd.Timestamp(hoje)-pd.Timedelta(days=1)))
        except Exception:atraso=999
        if not fin(preco) or preco<=0 or pd.isna(mom) or atraso>1:continue
        n=int(cap*w/100//preco);valor=n*preco;total+=valor;rows.append({'Ativo':t,'Classe':GRUPOS[t],'Peso alvo %':w,'Cotas':n,'Preço R$':preco,'Valor R$':valor,'Decision':r.Decision,'Motivo':r['Adequação qualitativa']})
    st.metric('Capital ainda não alocado (inclui reserva)',f'R$ {p["capital"]-total:,.2f}')
    if faltam:st.warning('Classes sem candidato com nota completa: '+', '.join(faltam)+'. Valores permanecem em caixa, sem redistribuição forçada.')
    if rows:
        df=pd.DataFrame(rows);st.dataframe(df,hide_index=True,width='stretch');st.download_button('Exportar proposta automática',df.to_csv(index=False).encode('utf-8-sig'),'proposta_auto.csv','text/csv')
        if abs(sum(pesos.values())-100)<1e-6 and len(rows)==len(pesos):
            try:
                r=risco_carteira(st.session_state.historicos,pesos,hoje);st.write(f'Volatilidade anualizada observada: {r["vol"]:.2f}% | Drawdown: {r["drawdown"]:.2f}%');st.line_chart(r['curva']);st.dataframe(r['correlacao'].round(2))
                if abs(r['drawdown'])>p['perda']:st.error('Drawdown histórico supera tolerância declarada; proposta não aprovada pela regra de risco.')
            except Exception as e:st.warning('Risco não validado: '+str(e))
    else:st.info('Sem alocação automática aprovada; confira a Central de Decisão e os fundamentos.')
    candidatos=[]
    for g,w in alvos.items():
        x=out.loc[out.Classe.eq(g)&out['Apto pela regra']&out.Opportunity.notna()].sort_values(['Triagem','Opportunity'],ascending=False,na_position='last')
        if g in faltam and len(x):
            r=x.iloc[0];candidatos.append({'Classe':g,'Meta %':w,'Ativo para investigar':r.Ativo,'Opportunity':r.Opportunity,'Fundamentos ausentes':r['Dados ausentes']})
    if candidatos:
        st.subheader('Alternativas a investigar — sem alocação aprovada');st.dataframe(pd.DataFrame(candidatos).round(2),hide_index=True,width='stretch')
    if st.toggle('Candidatos para investigação (não alocados)'):mostrar_decisao(out)

def render_renda_auto(hoje,prefixo='rfauto',perfil=None):
    st.header('Renda fixa · comparador automático')
    p=perfil or perfil_global();cap=st.number_input('Capital (R$)',min_value=100.,value=float(p['capital']),step=500.,key=prefixo+'_cap')
    dias=st.selectbox('Prazo',[180,365,730,1825,3650],index=min(range(5),key=lambda i:abs([180,365,730,1825,3650][i]-p['anos']*365)),format_func=lambda x:{180:'6 meses',365:'1 ano',730:'2 anos',1825:'5 anos',3650:'10 anos'}[x],key=prefixo+'_dias')
    liq=st.radio('Liquidez',['Todas','Diária'],horizontal=True,key=prefixo+'_liq')
    try:pregoes=len(sessoes(pd.Timestamp(hoje)+pd.Timedelta(days=1),pd.Timestamp(hoje)+pd.Timedelta(days=dias)))
    except Exception as e:st.error(str(e));return
    key=str(pd.Timestamp(hoje).date())
    with st.spinner('Consultando BCB, referências bancárias e taxas do Tesouro...'):
        macro,me=macro_cache(key);bancos,bd=bancos_cache(key);tes,te=tesouro_cache(key);d,_,fe=fundamentos(hoje)
    for nome,r in macro.items():st.metric(f'{nome} {"observado 12 meses" if nome=="IPCA" else "efetivo anualizado"} · {r["data"]}',f'{r["aa"]*100:.2f}%')
    st.caption('Cenário: taxas diárias atuais mantidas; ETF usa retorno observado ou aderência histórica ao CDI, sem descontar novamente a taxa do fundo. Não é previsão. Bancos: distribuição de remunerações, não estoque de ofertas.')
    cdi=None
    try:cdi=cdi_cache(str((pd.Timestamp(hoje)-pd.Timedelta(days=550)).date()),key)
    except Exception as e:me.append('CDI histórico: '+str(e))
    e,ee=comparar_etfs(st.session_state.historicos,d,macro,cap,dias,pregoes,hoje,cdi)
    b=comparar_bancos(bancos,macro,cap,dias,pregoes,liq,hoje);t=comparar_tesouro(tes,macro,cap,dias,pregoes,hoje,conservador=True);ref=referencia_cdi(macro,cap,dias,pregoes)
    st.caption("LCI/LCA: nova emissão e integralização a partir de 01/01/2027, IR 5%; anteriores seguem transição da Lei 15.588/2026. Confirme a emissão real antes de contratar.")
    if not ref.empty:st.write(f"Referência de 100% CDI líquida (não oferta): R$ {ref.iloc[0]['Saldo cenário R$']:,.2f}")
    # Liquidez diária bancária não equivale a liquidação de bolsa; separar explicitamente.
    if liq=='Diária':st.caption('Filtro diária aplicado às referências bancárias. ETFs e Tesouro exibidos separadamente (liquidação/recompra, não disponibilidade imediata).')
    allrows=pd.concat([x for x in (e,b,t) if not x.empty],ignore_index=True) if any(not x.empty for x in (e,b,t)) else pd.DataFrame()
    if not allrows.empty:
        allrows['Lucro cenário R$']=allrows['Saldo cenário R$']-cap;allrows['Retorno líquido cenário %']=100*(allrows['Saldo cenário R$']/cap-1)
        allrows=allrows.sort_values('Saldo cenário R$',ascending=False)
        # Um líder de cada classe por referência; não garante compra ou resgate no prazo.
        best=allrows.groupby('Produto',sort=False).head(1)
        st.subheader('Maior saldo de cenário por produto')
        st.dataframe(best[['Produto','Ativo / instituição','Saldo cenário R$','Retorno líquido cenário %','Elegibilidade']].round(2),hide_index=True,width='stretch')
        for _,r in best.iterrows():st.write(f'**{r.Produto}: {r["Ativo / instituição"]}** — R$ {r["Saldo cenário R$"]:,.2f}; {r["Tipo de comparação"]}.')
        if liq!='Diária' and len(best)>1:
            r=best.iloc[0];st.info('Os líderes por produto têm riscos e prazos diferentes. Não há vencedor global; use Montar carteira para comparar dentro da finalidade de cada parcela.')
        with st.expander('Todos os resultados, datas, fontes e condições'):st.dataframe(allrows.round(2),hide_index=True,width='stretch');st.download_button('Exportar comparação',allrows.to_csv(index=False).encode('utf-8-sig'),'renda_fixa_auto.csv','text/csv',key=prefixo+'_export')
    else:st.warning('Nenhuma comparação elegível com as fontes disponíveis. Não foram geradas taxas fictícias.')
    if not e.empty:
        st.subheader('Quanto o CDB ou LCI/LCA precisa pagar para superar cada ETF?');st.dataframe(e[['Ativo / instituição','Saldo cenário R$','CDB equivalente % CDI','LCI/LCA equivalente % CDI','Pregões histórico','Tipo de comparação']].round(2),hide_index=True,width='stretch')
    st.caption(f'Open Finance: {bd["consultados"]}/{bd["descobertos"]} endpoints descobertos consultados; {len(bancos)} registros públicos normalizados. Não confirma oferta no BTG. FGC sujeito a emissor, conglomerado, limites e elegibilidade.')
    with st.expander('Taxas públicas do Tesouro (inclui títulos não comparáveis no prazo escolhido)'):
        st.dataframe(tes,hide_index=True,width='stretch');st.caption('IPCA+ sem cupom: cenário de inflação observada repetida, taxa real constante. Títulos com cupom não são projetados. Saída antecipada depende da curva de juros.')
    with st.expander('Cobertura, exclusões e diagnóstico das fontes'):
        for x in me+bd['erros']+([te] if te else [])+ee+fe:st.caption(x)
