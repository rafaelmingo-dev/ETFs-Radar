"""Comparações automáticas de referências, não catálogo de ofertas.
As taxas futuras são cenários transparentes. A ausência de um preço não vira zero.
"""
from __future__ import annotations
import math
import numpy as np
import pandas as pd
from comparador_renda_fixa import saldo,equivalente_cdi,ir_regressivo,cdi_real,ir_lci_lca
from fontes_automaticas import http,norm
from data_sources import sessoes,bloco_contiguo,base_ajustada,qualidade_historico
from portfolio import GRUPOS
RF={'Selic','RF mista','IPCA+','Prefixado','RF exterior curta','RF exterior'}

def macro_atual(hoje):
    hoje=pd.Timestamp(hoje).normalize();out={};erros=[]
    for nome,cod in [('CDI',12),('Selic',11)]:
        try:
            j=http(f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{cod}/dados/ultimos/10',params={'formato':'json'}).json();d=pd.DataFrame(j);d['data']=pd.to_datetime(d.data,dayfirst=True);d['valor']=pd.to_numeric(d.valor,errors='coerce');d=d.loc[(d.data<hoje)&d.valor.ge(0)].sort_values('data');r=d.iloc[-1]
            if (hoje-r.data).days>7:raise ValueError('Taxa diária defasada')
            out[nome]=dict(aa=float((1+r.valor/100)**252-1),data=str(r.data.date()),fonte=f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{cod}/dados/ultimos/10')
        except Exception as e:erros.append(f'{nome}: {e}')
    # IPCA mensal oficial (SGS 433); últimos 12 meses fechados, sem previsão implícita.
    try:
        url='https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/18'
        d=pd.DataFrame(http(url,params={'formato':'json'}).json());d['data']=pd.to_datetime(d.data,dayfirst=True);d['valor']=pd.to_numeric(d.valor,errors='coerce')
        d=d.loc[d.data.dt.to_period('M')<hoje.to_period('M')].sort_values('data').tail(12)
        meses=pd.PeriodIndex(d.data,freq='M')
        if len(d)!=12 or not meses.equals(pd.period_range(meses[0],periods=12,freq='M')) or not np.isfinite(d.valor).all() or (d.valor<=-100).any() or hoje.to_period('M').ordinal-meses[-1].ordinal>2:raise ValueError('IPCA acumulado de 12 meses indisponível/defasado')
        out['IPCA']=dict(aa=float(np.prod(1+d.valor/100)-1),data=str(meses[-1]),fonte=url,metodo='IPCA observado nos últimos 12 meses; repetição hipotética, não previsão')
    except Exception as e:erros.append(f'IPCA: {e}')
    return out,erros

def taxa_indexada(indexador,taxa,macro):
    if indexador=='PRE_FIXADO':return taxa
    if indexador=='IPCA':return (1+macro['IPCA']['aa'])*(1+taxa)-1 if 'IPCA' in macro else None
    nome='Selic' if indexador=='SELIC' else 'CDI' if indexador in ('CDI','DI') else None
    if nome not in macro:return None
    a=macro[nome]['aa'];return (1+((1+a)**(1/252)-1)*taxa)**252-1

def comparar_bancos(bancos,macro,capital,dias,pregoes,liquidez,hoje=None):
    """Faixas de prazo não comprovam vencimento. Resultados são referências condicionais.
    Produtos sem resgate diário não são elegíveis no ranking de liquidez diária.
    """
    hoje=pd.Timestamp.now(tz='America/Sao_Paulo').tz_localize(None).normalize() if hoje is None else pd.Timestamp(hoje)
    rows=[]
    for _,r in bancos.iterrows():
        if r['Aplicação mínima']>capital or r['Indexador'] not in ('CDI','DI','SELIC','PRE_FIXADO','IPCA'):continue
        resgate=r['Resgate']; faixa=r['Vencimento faixa']; car=r['Carência faixa']; ranges={'1_360':(1,360),'361_1080':(361,1080),'1081+':(1081,math.inf)}
        if faixa not in ranges:continue
        lo,hi=ranges[faixa]
        if dias>hi:continue # sem supor rolagem
        if liquidez=='Diária' and resgate!='DIARIA':continue
        if resgate=='DATA_VENCIMENTO' and dias<lo:continue
        if resgate=='DIARIA_PRAZO_CARENCIA' and (car not in ranges or dias<ranges[car][0]):continue
        if resgate not in ('DIARIA','DATA_VENCIMENTO','DIARIA_PRAZO_CARENCIA'):continue
        tx=r['Taxa referência'];
        if not np.isfinite(tx if tx is not None else np.nan):continue
        a=taxa_indexada(r['Indexador'],float(tx),macro)
        if a is None:continue
        ir=ir_lci_lca(hoje) if r.Produto in ('LCI','LCA') else ir_regressivo(dias)
        try:
            val=saldo(capital,a,dias,pregoes,ir);amin=taxa_indexada(r.Indexador,r['Taxa mínima'],macro);amax=taxa_indexada(r.Indexador,r['Taxa máxima'],macro)
            baixo=saldo(capital,amin,dias,pregoes,ir);alto=saldo(capital,amax,dias,pregoes,ir)
        except Exception:continue
        rows.append({'Produto':r.Produto,'Ativo / instituição':r.Emissor,'Distribuidor':r.Distribuidor,'CNPJ emissor':r.get('CNPJ emissor'),'Aplicação mínima R$':r['Aplicação mínima'],'Indexador':r.Indexador,'Taxa referência %':float(tx)*100,'Saldo cenário R$':val,'Faixa inferior R$':baixo,'Faixa superior R$':alto,'IR %':ir*100,'Liquidez':resgate,'Vencimento':faixa,'Carência':car,'Fonte':r.Fonte,'Data':r.Consulta,'Tipo de comparação':'Referência estatística; confirmar oferta, vencimento, carência e FGC'+('; IPCA 12m observado mantido no cenário; não previsão' if r.Indexador=='IPCA' else ''), 'Fonte indexador':macro.get('IPCA',{}).get('fonte') if r.Indexador=='IPCA' else None, 'Data indexador':macro.get('IPCA',{}).get('data') if r.Indexador=='IPCA' else None,'Elegibilidade':'Condicional — não é oferta'})
    return pd.DataFrame(rows)

def comparar_etfs(historicos,fundamentos,macro,capital,dias,pregoes,hoje,cdi_hist=None):
    rows=[];erros=[];f=fundamentos.set_index('Ativo')
    for t,g in GRUPOS.items():
        if g not in RF:continue
        try:
            hist=historicos[t];q=qualidade_historico(hist,hoje,t)
            if not q['apto']:raise ValueError('Histórico insuficiente/defasado ou salto a verificar')
            d=bloco_contiguo(hist.loc[hist.index<pd.Timestamp(hoje)]);s,base=base_ajustada(d);s=s.tail(253)
            if not base.startswith('ajustado') or len(s)<127:raise ValueError('Requer 126 retornos ajustados consecutivos; bruto não comparável')
            ir=f.loc[t,'IR % (reconfirmar)']
            if pd.isna(ir) or t=='DOLL39':raise ValueError('IR aplicável não confirmado')
            # Cenário baseado em retorno observado, ajustado à taxa CDI atual apenas para Selic.
            n=len(s)-1; ret=float(s.iloc[-1]/s.iloc[0]-1); anual=(1+ret)**(252/n)-1
            metodo=f'Repetição do retorno observado ({n} pregões); não previsão'
            if g=='Selic' and cdi_hist is not None and 'CDI' in macro:
                c=cdi_hist.reindex(s.index[1:]);
                if c.notna().all() and (c>0).all():
                    mult=math.log1p(ret)/float(np.log1p(c).sum());anual=math.expm1(math.log1p(macro['CDI']['aa'])*mult);metodo=f'CDI atual mantido + aderência histórica log ({mult:.1%}); cenário'
            val=saldo(capital,anual,dias,pregoes,float(ir)/100)
            eq=equivalente_cdi(val,capital,macro['CDI']['aa'],dias,pregoes) if 'CDI' in macro else np.nan
            # LCI/LCA equivalente para nova aplicação na data (mesma capitalização diária).
            lci=np.nan
            if 'CDI' in macro and val>=capital and macro['CDI']['aa']>0:
                bruto=capital+(val-capital)/(1-ir_lci_lca(hoje))
                lci=100*((bruto/capital)**(1/pregoes)-1)/((1+macro['CDI']['aa'])**(1/252)-1)
            rows.append({'Produto':'ETF','Ativo / instituição':t,'Classe':g,'Saldo cenário R$':val,'Retorno histórico %':ret*100,'Pregões histórico':n,'Taxa cenário % a.a.':anual*100,'IR %':ir,'CDB equivalente % CDI':eq,'LCI/LCA equivalente % CDI':lci,'Liquidez':'Bolsa; liquidação e spread','Data':str(s.index[-1].date()),'Fonte':hist.attrs.get('fonte',base),'Tipo de comparação':metodo,'Elegibilidade':'Estimativa; sem FGC, custos de negociação não incluídos'})
        except Exception as e:erros.append(f'{t}: {e}')
    return pd.DataFrame(rows),erros

def comparar_tesouro(titulos,macro,capital,dias,pregoes,hoje,conservador=False):
    rows=[];fim=pd.Timestamp(hoje)+pd.Timedelta(days=dias)
    for _,r in titulos.iterrows():
        nome=norm(r['tipo titulo']); venc=r['data vencimento'];tx=float(r['taxa compra manha'])/100
        if venc<fim:continue # não supõe rolagem
        if capital<max(30,float(r['pu compra manha'])/100):continue
        if 'selic' in nome and 'Selic' in macro:
            a=(1+macro['Selic']['aa'])*(1+tx)-1;taxa=.002; modo='Selic mantida e spread de compra constante; preço de venda pode variar'
            # aproxima taxa sobre excesso da posição, assumindo nenhum estoque anterior.
            bruto=capital*(1+a)**(pregoes/252);medio=(capital+bruto)/2
            if not conservador:taxa*=max(0,medio-10000)/medio
            else:modo+='; custo integral conservador (não presume isenção compartilhada)' 
        elif 'prefixado' in nome and 'juros' not in nome and (venc==fim or conservador):
            a=tx;taxa=.002;modo='Taxa de compra até vencimento; sem cupom' if venc==fim else 'Cenário de taxa constante até saída antecipada; marcação a mercado pode gerar perdas'
        elif conservador and 'ipca' in nome and 'juros' not in nome and 'IPCA' in macro:
            a=(1+macro['IPCA']['aa'])*(1+tx)-1;taxa=.002;modo='IPCA 12m observado repetido e taxa real constante; sem cupom; saída antecipada sujeita à marcação a mercado'
        else:continue # cupom/rolagem não modelados
        try:val=saldo(capital,a,dias,pregoes,taxa_fundo=taxa)
        except Exception:continue
        rows.append({'Produto':'Tesouro','Ativo / instituição':r['tipo titulo']+' '+str(venc.date()),'Saldo cenário R$':val,'Taxa compra publicada %':tx*100,'Aplicação mínima R$':max(30,float(r['pu compra manha'])/100),'Vencimento':str(venc.date()),'Indexador':'IPCA' if 'ipca' in nome else 'SELIC' if 'selic' in nome else 'PRE_FIXADO','Fonte indexador':macro.get('IPCA',{}).get('fonte') if 'ipca' in nome else None,'Data indexador':macro.get('IPCA',{}).get('data') if 'ipca' in nome else None,'IR %':ir_regressivo(dias)*100,'Liquidez':'Recompra sujeito a regras e preço de mercado','Data':str(r['data base'].date()),'Fonte':r.Fonte,'Tipo de comparação':modo,'Elegibilidade':'Referência pública; taxa agente não incluída'})
    return pd.DataFrame(rows)


def referencia_cdi(macro,capital,dias,pregoes):
    """Referência matemática de 100% CDI, não oferta de CDB."""
    if 'CDI' not in macro:return pd.DataFrame()
    c=macro['CDI'];ir=ir_regressivo(dias)
    return pd.DataFrame([{'Produto':'Referência CDI','Ativo / instituição':'100% CDI (benchmark tributável)','Saldo cenário R$':saldo(capital,c['aa'],dias,pregoes,ir),'IR %':ir*100,'Data':c['data'],'Fonte':c['fonte'],'Tipo de comparação':'CDI vigente mantido; referência matemática','Elegibilidade':'Não é oferta bancária'}])
