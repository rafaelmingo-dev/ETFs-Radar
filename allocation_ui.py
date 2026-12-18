"""Interface executiva: um formulário, uma proposta; detalhes sob demanda."""
from __future__ import annotations
import pandas as pd
import streamlit as st
from alocacao_final import montar_carteira, metas_cliente, distribuir_centavos, brl, RF_BR, renda_compativel
from decision_ui import (fundamentos,montar_decision,alocacao_estrategica,macro_cache,bancos_cache,tesouro_cache,cdi_cache,auto_fund_cache,perfil_global,mostrar_decisao)
from renda_fixa_auto import comparar_bancos,comparar_etfs,comparar_tesouro,referencia_cdi
from data_sources import sessoes
from portfolio import risco_carteira
from etf_scoring import fin
from alocacao_multipla import PADROES


def gerar_proposta(p,hoje):
    """Um único pipeline com snapshot compartilhado; cálculo por valor de cada classe.
    O bloco Selic usa janela de revisão de até 1 ano, não promete renovação por 10 anos.
    Demais RF comparam o prazo do objetivo; fontes indisponíveis não viram zero.
    """
    metas=metas_cliente(p,alocacao_estrategica);d,ev,erros=fundamentos(hoje)
    # Novo capital: não herdar posições de outro cliente ou simulação.
    out=montar_decision(d,p['anos'],p['perda'],False,{},metas)
    # Filtro de acumulação e distinção sem renda natural aplicados pelo motor final.
    key=str(pd.Timestamp(hoje).date());macro={};bancos=tes=pd.DataFrame();bd={};cdi=None;comparacoes={}
    if any(g in RF_BR for g in metas) and p['capital']>p['reserva']:
        macro,me=macro_cache(key);erros+=me
        bancos,bd=bancos_cache(key);erros+=bd.get('erros',[])
        tes,te=tesouro_cache(key)
        if te:erros.append('Tesouro: '+str(te))
        try:cdi=cdi_cache(str((pd.Timestamp(hoje)-pd.Timedelta(days=550)).date()),key)
        except Exception as e:erros.append('CDI histórico: '+str(e))
        for g,v in distribuir_centavos(p['capital']-p['reserva'],metas).items():
            if g not in RF_BR or not v:continue
            dias=int(round(p['anos']*365.25));dias=min(dias,365) if g=='Selic' else dias
            try:n=len(sessoes(pd.Timestamp(hoje)+pd.Timedelta(days=1),pd.Timestamp(hoje)+pd.Timedelta(days=dias)))
            except Exception as e:
                erros.append(f'{g}: horizonte fora do calendário suportado; comparação indisponível: {e}');continue
            if n<=0:erros.append(f'{g}: calendário sem sessões');continue
            liq='Diária' if p['liquidez']=='Diária para todo o capital' else 'Todas'
            partes=[]
            for nome,fn in [('Bancos',lambda:comparar_bancos(bancos,macro,v,dias,n,liq,hoje)),('Tesouro',lambda:comparar_tesouro(tes,macro,v,dias,n,hoje,conservador='valor_alvo' in p)),('ETFs',lambda:comparar_etfs(st.session_state.historicos,d,macro,v,dias,n,hoje,cdi))]:
                try:
                    x=fn()
                    if nome=='ETFs':x,ee=x;erros.extend(ee)
                    if not x.empty:partes.append(x)
                except Exception as e:erros.append(f'{g} {nome}: {e}')
            comparacoes[g]=(pd.concat(partes,ignore_index=True) if partes else pd.DataFrame(),dias)
    rows,det=montar_carteira(p,metas,out,d,st.session_state.precos,hoje,comparacoes,historicos=st.session_state.historicos)
    risco=None;risco_msg='Risco agregado não validado para carteira mista; risco de crédito, liquidez e correlação não podem ser inferidos.'
    etfs=rows.loc[rows['Cotas'].notna()] if not rows.empty else rows
    if not etfs.empty:
        try:
            # Apenas parcela ETF, peso real sobre o capital total; resto não é simulado como produto sem risco.
            pesos={r['Produto / ativo']:100*r['Valor cotas R$']/p['capital'] for _,r in etfs.iterrows() if r['Cotas']>0}
            if pesos:
                risco=risco_carteira(st.session_state.historicos,pesos,hoje)
                risco_msg='Contribuição histórica da parcela ETF, saldo restante excluído (retorno zero na simulação); não é risco da carteira integral.'
                if abs(risco['drawdown'])>p['perda']:
                    risco_msg+=' ATENÇÃO: mesmo a parcela ETF supera a tolerância declarada; rever alocação antes de implementar.'
                    mask=rows['Cotas'].notna();rows.loc[mask,'Situação']='Rever risco';rows.loc[mask,'Por quê / próximo passo']=rows.loc[mask,'Por quê / próximo passo']+'; risco agregado exige revisão.'
        except Exception as e:risco_msg+=' '+str(e)
    return {'p':dict(p),'rows':rows,'det':det,'out':out,'fund':d,'erros':list(dict.fromkeys(map(str,erros))),'macro':macro,'bd':bd,'risco':risco,'risco_msg':risco_msg,'data':key,'update':str(st.session_state.get('ultimo_update')),'comparacoes':comparacoes}


def render_alocacao(hoje,atualizar,inicial=None):
    st.header('Montar carteira')
    st.caption('Informe o perfil. O painel consulta e compara automaticamente; propostas condicionais não são ordens nem ofertas confirmadas.')
    p0=perfil_global()
    with st.form('alocacao_33_form'):
        c1,c2=st.columns(2)
        with c1:
            cap=st.number_input('Capital disponível (R$)',min_value=100.,max_value=1e12,value=float(p0['capital']),step=1000.)
            anos=st.number_input('Prazo (anos)',min_value=.5,max_value=20.,value=float(p0['anos']),step=.5)
        with c2:
            perf=['Conservador','Moderado','Arrojado'];perfil=st.selectbox('Perfil',perf,index=perf.index(p0['perfil']))
            obj=['Crescimento patrimonial','Preservação patrimonial','Proteção cambial','Renda periódica'];objetivo=st.selectbox('Objetivo',obj,index=obj.index(p0['objetivo']))
        liq=st.radio('Precisa de liquidez diária para todo o capital?',['Flexível','Diária para todo o capital'],horizontal=True,index=1 if p0.get('liquidez')=='Diária para todo o capital' else 0)
        with st.expander('Preferências opcionais'):
            reserva=st.number_input('Reserva incluída no capital, a manter separada (R$)',min_value=0.,value=float(p0['reserva']),step=500.)
            perda=st.selectbox('Tolerância a perda temporária',['Padrão do perfil','5%','10%','15%','20%','25%','30%','40%','50%'],index=0)
            acum=st.checkbox('Priorizar reinvestimento automático comprovado',value=bool(p0['acum']))
            alvo=st.number_input('Valor-alvo por investimento (R$)',min_value=100.,max_value=1e12,value=float(p0.get('valor_alvo',PADROES['valor_alvo'])),step=1000.)
            max_ativo=st.number_input('Limite por ETF ou título público (% do capital)',min_value=1.,max_value=100.,value=float(p0.get('limite_ativo_pct',PADROES['limite_ativo_pct'])),step=5.)
            max_emissor=st.number_input('Limite por emissor bancário identificado (%)',min_value=1.,max_value=100.,value=float(p0.get('limite_emissor_pct',PADROES['limite_emissor_pct'])),step=5.)
            corr=st.number_input('Limite de correlação para ações/ouro',min_value=.8,max_value=1.,value=float(p0.get('correlacao_max',PADROES['correlacao_max'])),step=.01,format='%.2f')
            st.caption('R$ 10 mil é uma meta flexível. Limites são regras prudenciais ajustáveis, não garantias de risco/FGC. Índices idênticos não são duplicados.')
        enviar=st.form_submit_button('GERAR CARTEIRA',type='primary',use_container_width=True)
    if enviar:
        limites={'Conservador':5,'Moderado':15,'Arrojado':30}
        p=dict(capital=cap,anos=anos,perfil=perfil,objetivo=objetivo,liquidez=liq,reserva=reserva,perda=limites[perfil] if perda=='Padrão do perfil' else int(perda[:-1]),acum=acum,valor_alvo=alvo,limite_ativo_pct=max_ativo,limite_emissor_pct=max_emissor,correlacao_max=corr)
        st.session_state.pop('proposta_33',None)
        try:
            with st.spinner('Comparando investimentos e calculando a alocação…'):
                ultimo=st.session_state.get('ultimo_update')
                if st.session_state.get('radar') is None:
                    (inicial or atualizar)()
                elif ultimo is None or pd.Timestamp(ultimo).date()!=pd.Timestamp(hoje).date():
                    atualizar()
                st.session_state['proposta_33']=gerar_proposta(p,hoje)
            st.session_state['perfil_global']=p
        except Exception as e:st.error('Não foi possível concluir a proposta: '+str(e))
    r=st.session_state.get('proposta_33')
    if not r:
        st.info('Clique em Gerar carteira para receber percentuais, valores e instrumentos a verificar. As ferramentas técnicas ficam no modo avançado.')
        return
    if r['data']!=str(pd.Timestamp(hoje).date()) or r['update']!=str(st.session_state.get('ultimo_update')):
        st.warning('A proposta é de um snapshot anterior. Gere novamente antes de utilizar.');return
    p=r['p'];d=r['rows'];st.subheader('Carteira proposta')
    st.caption(f"{p['perfil']} · {p['anos']:g} anos · {p['objetivo']} · {r['data']} · tolerância declarada {p['perda']}%")
    if d.empty:st.warning('Não há capital para alocar.');return
    candidatos=d.Situação.eq('Candidato com dados completos');pend=d.Situação.isin(['Pendente','Verificar ETF','Confirmar oferta','Confirmar negociação','Rever risco'])
    c1,c2,c3=st.columns(3);c1.metric('Capital total',brl(p['capital']));c2.metric('ETFs com critérios completos (valor-alvo)',brl(d.loc[candidatos,'Valor alvo R$'].sum()));c3.metric('A confirmar / não alocado',brl(d.loc[pend,'Valor alvo R$'].sum()))
    st.caption(f"Valor-alvo por instrumento: {brl(p.get('valor_alvo',10000))} · valores maiores somente por redistribuição ou mínimo de aplicação, respeitando limites.")
    resumo=d[['Classe','Produto / ativo','Peso %','Valor alvo R$','Situação']].copy()
    resumo['Peso %']=d['Peso %'].map(lambda v:f'{v:.2f}%');resumo['Valor alvo R$']=d['Valor alvo R$'].map(brl)
    # Nome/ticker e condições essenciais na primeira tela; detalhes continuam no expander.
    for i,x in d.iterrows():
        tx=x.get('Taxa referência %');idx=x.get('Indexador');nome=str(x['Produto / ativo'])
        if fin(tx):
            rotulo=f'IPCA + {tx:.2f}% a.a.' if idx=='IPCA' else f'{tx:.2f}% do {idx}' if idx in ('CDI','DI','SELIC') and not nome.startswith('Tesouro') else f'Selic + {tx:.2f}% a.a.' if idx=='SELIC' else f'{tx:.2f}% a.a.'
            resumo.loc[i,'Produto / ativo']=nome+' · '+rotulo
    st.dataframe(resumo,hide_index=True,width='stretch',column_config={'Produto / ativo':st.column_config.TextColumn(pinned=True,width='medium')})
    for item in r['det']:
        if 'vagas desejadas' in item:
            st.caption(f"{item['classe']}: {item['vagas preenchidas']} instrumentos para {brl(item['valor'])} (meta {item['vagas desejadas']}); sem destino {brl(item['saldo pendente'])}.")
    if r['risco'] and abs(r['risco']['drawdown'])>p['perda']:st.error('A parcela ETF supera a tolerância histórica declarada. Não implementar esta composição sem revisão.')
    if pend.any():st.warning('A alocação é uma proposta de planejamento, não uma carteira executável integral. Valores pendentes ficam disponíveis até confirmação; não os some como compras concluídas.')
    with st.expander('Justificativas por investimento'):
        for _,x in d.iterrows():
            st.caption(f"{x['Produto / ativo']}: {x['Por quê / próximo passo']}")
    if r['risco'] is None:st.caption('Risco agregado ainda não verificado; confira a análise antes de implementar.')
    st.caption('Correlação e índice são filtros de redundância, não uma análise completa de holdings. Risco de crédito, conglomerado, saldo existente e FGC (inclusive teto global) exigem confirmação.')
    st.caption('Os pesos são metas sobre o capital total, não compras realizadas. O perfil informado não substitui análise de suitability. Não há retorno futuro garantido.')
    # Uma frase por classe com saldo comparável, quando existente; sem vencedor entre classes distintas.
    rf=d.loc[d['Saldo cenário R$'].notna()]
    if len(rf):
        with st.expander('Renda fixa: comparação no valor de cada parcela'):
            for _,x in rf.iterrows():
                taxa=x.get('Taxa referência %');idx=x.get('Indexador'); rotulo=(' % do '+str(idx)) if idx in ('CDI','DI','SELIC') and not str(x['Produto / ativo']).startswith('Tesouro') else '% a.a. real + IPCA' if idx=='IPCA' else '% a.a.'
                extra=f' · referência {float(taxa):.2f}{rotulo}' if fin(taxa) else ''
                st.write(f"**{x['Produto / ativo']}** — cenário líquido {brl(x['Saldo cenário R$'])} em {int(x['Prazo cenário dias'])} dias, sobre {brl(x['Valor alvo R$'])}{extra}. Não é promessa de rentabilidade nem oferta contratável.")
            for item in r['det']:
                x=item['comparacao']
                if x.empty:continue
                # Um líder por tipo, no mesmo sleeve; não são ofertas.
                best=x.groupby('Produto',sort=False).head(1)
                # O melhor ETF por cenário pode não ser o escolhido pelos fundamentos/GARCH.
                st.caption('Os líderes por saldo não substituem a seleção quantitativa e fundamentalista.')
                st.caption(f"Alternativas comparáveis — {item['classe']} ({item['dias']} dias)")
                st.dataframe(best[['Produto','Ativo / instituição','Saldo cenário R$','Elegibilidade']].assign(**{'Saldo cenário R$':best['Saldo cenário R$'].map(brl)}),hide_index=True,width='stretch')
            st.caption('Pós-fixados: revisão em até um ano. IPCA: cenário com inflação observada repetida, não previsão. Bancos: estatísticas Open Finance, não ofertas. Tesouro: custo integral conservador, sem supor isenção compartilhada.')
            st.caption('Taxas, vencimentos e fontes das referências selecionadas')
            campos=['Produto / ativo','Taxa referência %','Indexador','Vencimento','Carência','Liquidez','Aplicação mínima R$','Distribuidor','CNPJ emissor','Fonte','Data fonte','Fonte indexador','Data indexador','Tipo de comparação']
            st.dataframe(rf.reindex(columns=campos),hide_index=True,width='stretch')
    with st.expander('Cotas e execução estimada'):
        e=d.loc[d.Cotas.notna(),['Produto / ativo','Cotas','Preço R$','Valor cotas R$','Valor alvo R$','Situação']].copy()
        if not e.empty:
            e['Residual R$']=e['Valor alvo R$']-e['Valor cotas R$'];st.dataframe(e.round(2),hide_index=True,width='stretch');st.caption('Cotas inteiras, preços observados; custos e spread podem reduzir quantidade. Não é ordem de compra.')
        else:st.info('Nenhum ETF com cotação e triagem suficientes para estimar cotas.')
    with st.expander('Por que estes ativos? Alternativas, risco e dados'):
        st.write(r['risco_msg']);risk=r['risco']
        if risk:st.write(f"Parcela ETF: vol. anualizada {risk['vol']:.2f}%, drawdown observado {risk['drawdown']:.2f}%, {risk['n']} retornos comuns.");st.dataframe(risk['correlacao'].round(2))
        for item in r['det']:
            st.markdown('**'+item['classe']+'**')
            c=item['candidatos'];x=item['comparacao']
            if not c.empty:st.dataframe(c[['Ativo','Piso decisão','Teto decisão','Completo','Pendências']].round(2),hide_index=True,width='stretch')
            if not x.empty:st.dataframe(x.round(2),hide_index=True,width='stretch')
            if item.get('exclusoes'):st.write(pd.DataFrame(item['exclusoes'],columns=['Ativo / emissor','Motivo de exclusão']))
        st.caption('Piso/teto: intervalo de evidência com pesos acordados; ausência não é zero de qualidade nem nota integral. Ranking de investigação não autoriza compra.')
        mostrar_decisao(r['out'])
        st.write(f"Open Finance: {r['bd'].get('consultados',0)}/{r['bd'].get('descobertos',0)} endpoints tentados; não representa todo o mercado.")
        for e in r['erros']:st.caption(e)
    st.download_button('Baixar proposta (CSV)',d.to_csv(index=False,sep=';',decimal=',').encode('utf-8-sig'),'carteira_proposta.csv','text/csv')
    with st.expander('Atualização de fontes'):
        if st.button('Atualizar históricos e fontes públicas',key='aloc33_atualizar'):
            for fn in [auto_fund_cache,macro_cache,bancos_cache,tesouro_cache,cdi_cache]:fn.clear()
            for k in ['fund_auto_data','proposta_33']:st.session_state.pop(k,None)
            atualizar();st.rerun()
