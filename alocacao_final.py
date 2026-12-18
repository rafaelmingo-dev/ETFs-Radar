"""Camada de saída 3.2. Política de alocação explícita; sem ordens, sem taxas fictícias.
A proposta (condicional) e o capital com confirmação suficiente são distintos.
Não há optimização de retorno futuro nem score total imputado.
"""
from __future__ import annotations
from decimal import Decimal, ROUND_DOWN
import math
import pandas as pd
import numpy as np
from etf_scoring import fin, pesos_categoria
from portfolio import GRUPOS
from data_sources import sessoes

RF_BR={'Selic','RF mista','IPCA+','Prefixado'}
NOMES={'Selic':'Liquidez e pós-fixados','IPCA+':'Proteção contra inflação','Prefixado':'Juros prefixados','RF mista':'Renda fixa mista','Global':'Ações globais','S&P 500':'Ações dos EUA','Nasdaq':'Crescimento tecnológico','Ouro':'Diversificação em ouro','Dólar':'Proteção cambial','RF exterior':'Renda fixa internacional','RF exterior curta':'Tesouro americano curto'}


def brl(v):
    return ('R$ '+f'{float(v):,.2f}'.replace(',','@').replace('.',',').replace('@','.')) if fin(v) else '—'


def validar_perfil(p):
    """O perfil é entrada, não suitability profissional. Reserva já incluída no capital."""
    if not all(fin(p.get(k)) for k in ('capital','anos','reserva','perda')):raise ValueError('Capital, prazo, reserva e tolerância válidos são necessários.')
    if not 100<=p['capital']<=1e12 or not .5<=p['anos']<=20 or not 0<=p['reserva']<=p['capital'] or not 0<=p['perda']<=60:raise ValueError('Valores fora dos limites do planejamento.')
    if p['perfil'] not in ('Conservador','Moderado','Arrojado') or p['objetivo'] not in ('Crescimento patrimonial','Preservação patrimonial','Proteção cambial','Renda periódica'):raise ValueError('Perfil/objetivo inválido.')
    if p.get('liquidez') not in ('Flexível','Diária para todo o capital'):raise ValueError('Necessidade de liquidez inválida.')
    return p


def metas_cliente(p,politica):
    validar_perfil(p)
    if p['objetivo']=='Renda periódica':return {}
    if p['liquidez']=='Diária para todo o capital':return {'Selic':100.} # fluxo líquido não modelado
    return politica(p['perfil'],p['anos'],p['objetivo'],p['perda'])


def distribuir_centavos(capital,metas):
    """Soma exata em centavos, sem redistribuir classes indisponíveis."""
    if not metas:return {}
    if any(not fin(v) or v<0 for v in metas.values()) or not math.isclose(sum(metas.values()),100,abs_tol=1e-8):raise ValueError('Metas devem somar 100%.')
    c=int(Decimal(str(capital)).quantize(Decimal('.01'))*100)
    ex={k:Decimal(c)*Decimal(str(v))/100 for k,v in metas.items()}
    base={k:int(v.to_integral_value(rounding=ROUND_DOWN)) for k,v in ex.items()}
    for k in sorted(ex,key=lambda k:(-(ex[k]-base[k]),k))[:c-sum(base.values())]:base[k]+=1
    return {k:v/100 for k,v in base.items()}


def intervalo_decisao(r):
    """Limites do score completo: ausentes podem variar de 0 a 100.
    Quality parcial só contribui pela cobertura ORIGINAL, não pelo proxy objetivo.
    Piso Opportunity já contém os pesos de horizonte e shrink; não reponderar.
    """
    q,o,h,c=pesos_categoria(r['Classe'])
    def intervalo(nota,parcial,cob,ja_piso=False):
        if fin(nota) and 0<=float(nota)<=100:return float(nota),float(nota)
        if not fin(parcial) or not fin(cob) or not 0<float(cob)<=1:return 0.,100.
        cob=float(cob);v=float(parcial) if ja_piso else float(parcial)*cob
        if not 0<=v<=100*cob+1e-7:return 0.,100.
        return v,min(100.,v+100*(1-cob))
    partes=[intervalo(r.get('Quality'),r.get('Quality parcial'),r.get('Cobertura')),
        intervalo(r.get('Opportunity'),r.get('Piso oportunidade'),r.get('Cobertura sinal'),True),
        intervalo(r.get('Prazo/risco'),None,None),intervalo(r.get('Contribuição'),None,None)]
    return sum(w*a for w,(a,b) in zip((q,o,h,c),partes)),sum(w*b for w,(a,b) in zip((q,o,h,c),partes))


def preco_recente(t,precos,hoje):
    v=precos.get(t,{})
    try:
        dt=pd.Timestamp(v.get('momento'));h=pd.Timestamp(hoje).normalize()
        if pd.isna(dt):return None
        if dt.tzinfo is not None:dt=dt.tz_convert('America/Sao_Paulo').tz_localize(None)
        dt=dt.normalize()
        if dt>h or len(sessoes(dt+pd.Timedelta(days=1),h-pd.Timedelta(days=1)))>1:return None
        pr=v.get('preco');return float(pr) if fin(pr) and pr>0 else None
    except Exception:return None


def candidatos_etf(decision,fund,precos,hoje,p):
    """Triagem por piso de evidência, nunca score completo fictício.
    ETF de acumulação não comprovada pode ser mostrado SOMENTE para investigar.
    Ouro não distribui renda natural: não é ETF acumulador, mas pode ser diversificador.
    """
    fmap=fund.set_index('Ativo').to_dict('index');rows=[]
    for _,r0 in decision.iterrows():
        r=r0.to_dict();t=r['Ativo'];f=fmap.get(t,{})
        if t not in GRUPOS or t=='DOLL39' and p['acum']:continue
        if not fin(r.get('Prazo/risco')) or r['Prazo/risco']<50:continue
        if not bool(f.get('Histórico apto')==True) or str(f.get('Situação CVM','')).upper().startswith(('CANCEL','LIQUID')):continue
        if not fin(f.get('n retornos')) or f['n retornos']<60 or not str(f.get('Base retorno','')).startswith('ajustado'):continue
        if not fin(f.get('Drawdown %')):continue
        # Limite declarado é da carteira, não de cada cota; usar contribuição da classe
        # como triagem, sem equipará-la ao drawdown agregado.
        peso=float(p.get('metas',{}).get(r['Classe'],100))/100
        if abs(min(0,float(f['Drawdown %'])))*peso>p['perda']:continue
        if not fin(f.get('Giro mediano R$')) or f['Giro mediano R$']<=0 or not fin(f.get('Cobertura giro')) or f['Cobertura giro']<.8:continue
        pr=preco_recente(t,precos,hoje)
        if pr is None:continue
        # Rendimentos pagos não satisfazem filtro estrito; ouro sem renda natural é permitido para investigar.
        rend=r.get('Rendimentos');acum_ok=not p['acum'] or rend=='Acumulação' or (r['Classe']=='Ouro' and rend=='Sem renda natural do ouro')
        if p['acum'] and rend=='Distribuição':continue
        lo,hi=intervalo_decisao(r)
        qok=fin(r.get('Quality')) and r['Quality']>=65
        if fin(r.get('Quality')) and not qok:continue
        # Um candidato estrutural pode aparecer sem sinal de entrada, mas nunca
        # recebe nota completa nem autorização de compra. O intervalo evidencia a lacuna.
        completo=fin(r.get('Decision')) and qok and acum_ok and bool(r.get('Apto pela regra')==True)
        motivos=[]
        if not qok:motivos.append('fundamentos incompletos')
        if not fin(r.get('Opportunity')):motivos.append('sinal móvel parcial/ausente')
        if not acum_ok:motivos.append('reinvestimento não confirmado')
        if not completo and not motivos:motivos.append('critérios de decisão não concluídos')
        if not fin(f.get('Spread %')):motivos.append('spread não verificado')
        # Score exato só se completo; piso é critério de triagem, não uma nova nota.
        rows.append({**r,'Piso decisão':lo,'Teto decisão':hi,'Preço cotas':pr,'Completo':bool(completo),'Pendências':'; '.join(motivos),'Fonte ETF':f.get('Fonte'),'Data preço':str(precos[t].get('momento')),'Fonte preço':precos[t].get('intervalo'),'Giro':f.get('Giro mediano R$'),'Drawdown':f.get('Drawdown %'),'Acum OK':acum_ok})
    return sorted(rows,key=lambda r:(-int(r['Completo']),-int(r['Acum OK']),-r['Piso decisão'],-r['Giro'],r['Ativo']))


def renda_compativel(g,comparacao,p):
    """Só concorrem alternativas economicamente comparáveis. Estatísticas bancárias
    são condicionais, não ofertas. Prefixados e IPCA não são substitutos de Selic.
    """
    if comparacao.empty:return comparacao.copy()
    d=comparacao.copy();prod=d['Produto'];nome=d['Ativo / instituição'].astype(str);idx=d.get('Indexador',pd.Series('',index=d.index));classe=d.get('Classe',pd.Series('',index=d.index))
    if g=='Selic':
        mask=(prod.isin(['CDB','LCI','LCA','RDB'])&idx.isin(['CDI','DI','SELIC'])) | (prod.eq('Tesouro')&nome.str.contains('Selic',case=False)) | (prod.eq('ETF')&classe.eq('Selic'))
    elif g=='Prefixado':mask=(prod.isin(['CDB','LCI','LCA','RDB'])&idx.eq('PRE_FIXADO'))|(prod.eq('Tesouro')&nome.str.contains('Prefixado',case=False))|(prod.eq('ETF')&classe.eq(g))
    elif g=='IPCA+':mask=(prod.isin(['CDB','LCI','LCA','RDB'])&idx.eq('IPCA'))|(prod.eq('Tesouro')&nome.str.contains('IPCA',case=False)&~nome.str.contains('Juros',case=False))|(prod.eq('ETF')&classe.eq(g))
    else:mask=prod.eq('ETF')&classe.eq(g)
    if p['liquidez']=='Diária para todo o capital':
        # Bolsa/Tesouro não equivalem a disponibilidade bancária imediata.
        mask &= prod.isin(['CDB','LCI','LCA','RDB'])&d.get('Liquidez',pd.Series('',index=d.index)).eq('DIARIA')
    d=d.loc[mask].copy();d['Saldo cenário R$']=pd.to_numeric(d['Saldo cenário R$'],errors='coerce')
    return d.loc[np.isfinite(d['Saldo cenário R$'])&d['Saldo cenário R$'].gt(0)].sort_values(['Saldo cenário R$','Ativo / instituição'],ascending=[False,True])


def montar_carteira(p,metas,decision,fund,precos,hoje,comparacoes=None,historicos=None):
    """Entrega o plano completo em 100% do capital. Não pressupõe execução de referência.
    comparacoes: classe -> (DataFrame, dias do cenário); computadas sobre valor da classe.
    """
    if 'valor_alvo' in p:
        from alocacao_multipla import montar_multiplos
        return montar_multiplos(p,metas,decision,fund,precos,hoje,comparacoes,historicos)
    # Compatibilidade API 3.2 para chamadas antigas sem valor-alvo.
    validar_perfil(p);comparacoes=comparacoes or {};cap=round(float(p['capital']),2);res=round(float(p['reserva']),2);disp=round(cap-res,2)
    cand=candidatos_etf(decision,fund,precos,hoje,{**p,'metas':metas});rows=[];detalhes=[];usados=set()
    def add(g,valor,produto,status,motivo,**kw):
        rows.append({'Classe':NOMES.get(g,g),'Grupo':g,'Produto / ativo':produto,'Peso %':100*valor/cap,'Valor alvo R$':valor,'Situação':status,'Por quê / próximo passo':motivo,'Cotas':None,'Preço R$':None,'Valor cotas R$':None,'Saldo cenário R$':None,'Prazo cenário dias':None,'Fonte':None,'Data fonte':None,'Confirmado R$':0.,'Taxa referência %':None,'Indexador':None,'Vencimento':None,'Carência':None,'Distribuidor':None,'Fonte preço':None,**kw})
    if res>0:add('Reserva separada',res,'Manter reserva fora da carteira','Reserva','Disponibilidade conforme necessidade declarada.')
    if not metas:
        if disp:add('Não alocado',disp,'Aguardar definição de fluxo de renda','Pendente','Renda periódica não validada neste universo.')
        return pd.DataFrame(rows),detalhes
    for g,valor in distribuir_centavos(disp,metas).items():
        if not valor:continue
        pool=[r for r in cand if r['Classe']==g and r['Ativo'] not in usados and r['Preço cotas']<=valor]
        etf=pool[0] if pool else None
        comp,dias=comparacoes.get(g,(pd.DataFrame(),None));comp=renda_compativel(g,comp,p)
        comp_todos=comp.copy()
        # ETF comparado por saldo não substitui filtro de qualidade/risco e ranking GARCH.
        if not comp.empty:
            comp=comp.loc[~comp.Produto.eq('ETF')|comp['Ativo / instituição'].eq(etf['Ativo'] if etf else '')]
        melhor=comp.iloc[0] if len(comp) else None
        # Vencedor de cenário bancário NÃO recebe confirmação nem é tratado como oferta.
        if melhor is not None and melhor.Produto!='ETF':
            nome=str(melhor['Ativo / instituição']);tipo=str(melhor.Produto)
            motivo='Maior saldo do cenário comparável consultado; '+('confirmar oferta, vencimento, carência, pagamento de rendimentos, FGC e limite por conglomerado.' if tipo!='Tesouro' else 'confirmar taxa, preço, custos e recompra.')
            if etf:motivo+=f' Alternativa ETF: {etf["Ativo"]}.'
            add(g,valor,f'{tipo} — {nome}','Confirmar oferta' if tipo!='Tesouro' else 'Confirmar negociação',motivo,**{'Saldo cenário R$':float(melhor['Saldo cenário R$']),'Prazo cenário dias':dias,'Fonte':melhor.get('Fonte'),'Data fonte':melhor.get('Data'),'Taxa referência %':melhor.get('Taxa referência %') if tipo!='Tesouro' else melhor.get('Taxa compra publicada %'),'Indexador':melhor.get('Indexador'),'Vencimento':melhor.get('Vencimento'),'Carência':melhor.get('Carência'),'Distribuidor':melhor.get('Distribuidor')})
        elif etf and p['liquidez']!='Diária para todo o capital':
            t=etf['Ativo'];usados.add(t);pr=etf['Preço cotas'];n=math.floor(valor/pr);v=round(n*pr,2)
            status='Candidato com dados completos' if etf['Completo'] else 'Verificar ETF'
            motivo=('Melhor piso de evidência da classe; ' if not etf['Completo'] else 'Melhor nota da classe; ')+str(etf.get('Adequação qualitativa',''))
            if etf['Pendências']:motivo+='; '+etf['Pendências']
            # Mesmo candidato completo não é execução/ordem: verificação de risco e custos posterior.
            add(g,valor,t,status,motivo,**{'Cotas':n,'Preço R$':pr,'Valor cotas R$':v,'Fonte':etf.get('Fonte ETF'),'Data fonte':etf.get('Data preço'),'Fonte preço':etf.get('Fonte preço'),'Saldo cenário R$':float(melhor['Saldo cenário R$']) if melhor is not None else None,'Prazo cenário dias':dias if melhor is not None else None})
        else:
            add(g,valor,'Manter valor disponível','Pendente','Sem instrumento comparável com dados suficientes para esta classe e restrição de liquidez.')
        detalhes.append({'classe':g,'valor':valor,'dias':dias,'candidatos':pd.DataFrame(pool),'comparacao':comp_todos,'comparacao_selecao':comp})
    return pd.DataFrame(rows),detalhes
