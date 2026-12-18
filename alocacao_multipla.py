"""Seleção multi-instrumento, v3.3. Política explícita, não execução de ordens.
Valores em centavos; scores ETF não são comparáveis a taxas de bancos.
Referências OFB não são ofertas. Nenhuma cotação ou rentabilidade é imputada.
"""
from __future__ import annotations
import math, re
from decimal import Decimal, ROUND_DOWN
import numpy as np
import pandas as pd
from etf_scoring import fin
from etf_fundamentals import REGISTRO
from fontes_automaticas import norm
from data_sources import bloco_contiguo, base_ajustada, qualidade_historico

BANCOS={'CDB','RDB','LCI','LCA'}
# Limites de planejamento (não limites regulatórios nem garantias).
PADROES={'valor_alvo':10000.,'limite_ativo_pct':40.,'limite_emissor_pct':20.,'correlacao_max':.98}


def cent(v):
    return int(Decimal(str(v)).quantize(Decimal('.01'))*100)


def piso_cent(v):
    return int((Decimal(str(v))*100).to_integral_value(rounding=ROUND_DOWN))


def politica_multipla(p):
    d={k:p.get(k,v) for k,v in PADROES.items()}
    if not all(fin(v) for v in d.values()) or not 100<=d['valor_alvo']<=1e12 or not 1<=d['limite_ativo_pct']<=100 or not 1<=d['limite_emissor_pct']<=100 or not .8<=d['correlacao_max']<=1:
        raise ValueError('Preferências de diversificação inválidas.')
    return {k:float(v) for k,v in d.items()}


def chaves_emissor(r):
    """CNPJ raiz e nome canônico: aproximação de identidade, NÃO conglomerado."""
    nome=norm(r.get('Ativo / instituição',''))
    nome=re.sub(r'[^a-z0-9]','',nome)
    raw=str(r.get('CNPJ emissor',''));doc=re.sub(r'\D','',raw)
    if not nome or nome in ('nan','none','naoidentificado'):return ()
    return tuple(['nome:'+nome]+(['cnpj:'+doc[:8]] if len(doc)==14 else []))


def chave_indice(t):
    """Metadado já documentado; não é uma medição de holdings."""
    if t not in REGISTRO:return ''
    return norm(REGISTRO[t][0])


def correlacoes_observadas(historicos,hoje,tickers):
    """Retornos ajustados de blocos consecutivos; ≥60 pares. Ausência fica NaN."""
    s={}
    for t in tickers:
        try:
            d=historicos[t];q=qualidade_historico(d,hoje,t)
            if not q['apto']:continue
            x,base=base_ajustada(bloco_contiguo(d.loc[d.index<pd.Timestamp(hoje).normalize()]))
            if not base.startswith('ajustado'):continue
            r=x.pct_change(fill_method=None).dropna().tail(252)
            if len(r)>=60:s[t]=r
        except Exception:continue
    return pd.concat(s,axis=1).corr(min_periods=60) if s else pd.DataFrame()


def fator_bruto(r,fator):
    """Reconstrói saldo bruto aproximado do cenário líquido somente com IR observado."""
    ir=r.get('IR %')
    if not fin(ir) or not 0<=float(ir)<100:return None
    return 1+max(0.,fator-1)/(1-float(ir)/100)


def candidatos_classe(g,pool,comparacao,valor,p,pol):
    """Normaliza alternativas, mantendo score ETF e saldo comparável em campos separados.
    Comparação sobre a classe: componentes lineares por capital no modo múltiplo;
    Tesouro calculado com custo conservador sobre todo valor (sem isenção Selic).
    """
    from alocacao_final import renda_compativel
    comp=renda_compativel(g,comparacao,p);todos=comp.copy();out=[]
    if p['liquidez']!='Diária para todo o capital':
        for e in pool:
            t=e['Ativo'];match=comp.loc[comp.Produto.eq('ETF')&comp['Ativo / instituição'].eq(t)] if not comp.empty else comp
            r=match.iloc[0].to_dict() if not match.empty else {}
            pr=float(e['Preço cotas']);giro=float(e['Giro'])
            # Participação de até 5% da mediana de giro da janela; não é garantia de execução.
            limite=min(float(p['capital'])*pol['limite_ativo_pct']/100,giro*.05)
            out.append(dict(id='ETF:'+t,tipo='ETF',nome=t,etf=e,ref=r,emissor=(),indice=chave_indice(t),
                            minimo=max(1,math.ceil(pr*100-1e-8)),limite=max(0,piso_cent(limite)),
                            fator=float(r['Saldo cenário R$'])/valor if r else None,score=float(e['Piso decisão'])))
    for _,r0 in comp.iterrows():
        r=r0.to_dict();tipo=str(r['Produto']);nome=str(r['Ativo / instituição'])
        if tipo not in BANCOS|{'Tesouro'}:continue
        keys=chaves_emissor(r) if tipo in BANCOS else ()
        if tipo in BANCOS and not keys:continue
        f=float(r['Saldo cenário R$'])/valor
        if not math.isfinite(f) or f<=0:continue
        minimo=r.get('Aplicação mínima R$');minimo=float(minimo) if fin(minimo) and minimo>=0 else None
        # Mínimo desconhecido não vira zero: permanece somente na tabela de alternativas.
        if minimo is None:continue
        limite=float(p['capital'])*pol['limite_emissor_pct']/100 if keys else float(p['capital'])*pol['limite_ativo_pct']/100
        fb=fator_bruto(r,f) if keys else None
        if keys and fb is not None:limite=min(limite,250000/fb) # teto prudencial de cenário, não FGC verificado
        if keys and fb is None:continue # não inferir IR/saldo bruto
        if tipo in BANCOS and not fin(r.get('Taxa referência %')):continue
        if tipo=='Tesouro' and not fin(r.get('Taxa compra publicada %')):continue
        ident=tipo+':'+(keys[0] if keys else norm(nome))+':'+str(r.get('Indexador'))+':'+str(r.get('Vencimento'))
        out.append(dict(id=ident,tipo=tipo,nome=nome,etf=None,ref=r,emissor=keys,indice='',minimo=max(1,math.ceil(minimo*100-1e-8)),limite=max(0,piso_cent(limite)),fator=f,score=None,bruto=fb))
    # Mesma referência/mesmo emissor, produto, indexador e faixa: melhor cenário publicado,
    # não assume que distintas linhas OFB sejam contratos diferentes.
    ded={}
    for x in out:
        old=ded.get(x['id'])
        if old is None or (x['fator'] or 0)>(old['fator'] or 0):ded[x['id']]=x
    return list(ded.values()),todos


def conflito(x,escolhidos,corr,pol):
    """Índice idêntico: evita duplicidade; correlação extrema em RV/ouro: filtro de triagem.
    Correlação ausente NÃO prova diversificação. Emissor repetido na classe não cria nova vaga.
    """
    for y in escolhidos:
        if x['id']==y['id']:return 'instrumento já utilizado'
        if x['emissor'] and set(x['emissor'])&set(y['emissor']):return 'emissor repetido'
        if x['tipo']==y['tipo']=='ETF':
            if x['indice'] and x['indice']==y['indice']:return 'mesmo índice documentado'
            a,b=x['nome'],y['nome'];g=x['etf']['Classe'];h=y['etf']['Classe']
            if g in {'Global','S&P 500','Nasdaq','Ouro'} and h in {'Global','S&P 500','Nasdaq','Ouro'} and a in corr.index and b in corr.columns:
                v=corr.loc[a,b]
                if fin(v) and v>=pol['correlacao_max']:return f'correlação observada {v:.3f} ≥ limite {pol["correlacao_max"]:.2f}'
    return ''


def capacidade(x,capital,pol,emissores,brutos):
    c=x['limite']
    for k in x['emissor']:
        c=min(c,piso_cent(capital*pol['limite_emissor_pct']/100)-emissores.get(k,0))
        if x.get('bruto') is not None:c=min(c,max(0,math.floor((25000000-brutos.get(k,0))/x['bruto'])))
    return max(0,c)


def melhor_candidato(pool):
    """ETF: mantém ordem de evidência/GARCH; banco/Tesouro: saldo líquido comparável.
    Merge entre famílias somente quando há cenário ETF. Referência sem oferta é condicional.
    """
    etf=next((x for x in pool if x['tipo']=='ETF'),None)
    rf=sorted((x for x in pool if x['tipo']!='ETF'),key=lambda x:(-x['fator'],x['minimo'],x['id']))
    if not rf:return etf
    if etf is None:return rf[0]
    if etf['fator'] is None:return etf # sem comparação válida, não declara banco vencedor
    return rf[0] if rf[0]['fator']>etf['fator'] else etf


def ratear_sobra(escolhidos,resto):
    """Após ocupar vagas-alvo, redistribui sobra até limites; inteiro e determinístico.
    Só pondera por piso de decisão quando todos os destinos são ETFs; mistos usam
    divisão igual, pois score e retorno não têm unidade comum.
    """
    while resto>0:
        dispon=[x for x in escolhidos if x['valor']<x['cap']]
        if not dispon:break
        apenas_etf=all(x['tipo']=='ETF' for x in dispon)
        w=[max(1.,x['score']) if apenas_etf else 1. for x in dispon];total=sum(w);antes=resto
        propostas=[min(x['cap']-x['valor'],math.floor(antes*v/total)) for x,v in zip(dispon,w)]
        if not sum(propostas):propostas[0]=1
        for x,n in zip(dispon,propostas):
            n=min(n,resto);x['valor']+=n;resto-=n
        if resto==antes:break
    return resto


def selecionar_classe(pool,valor,p,pol,anteriores,corr,emissores,brutos):
    """Ocupa parcelas-alvo e, se necessário, redistribui ou acrescenta vagas por limite.
    Distinção explícita entre candidatos escolhidos e capital sem destino admissível.
    """
    resto=cent(valor);lote=cent(pol['valor_alvo']);escolhidos=[];rejeitados=[]
    # Não explode em milhares de iterações: cada passagem seleciona candidato distinto.
    dispon=pool.copy()
    while resto>0 and dispon:
        alvo=min(resto,lote);aptos=[]
        for x in dispon:
            # Restrição de emissor repetido é local à classe; em outras classes usa teto agregado.
            ref_anteriores=[y for y in anteriores if y['tipo']=='ETF' or y['id']==x['id']]
            motivo=conflito(x,ref_anteriores+escolhidos,corr,pol)
            c=capacidade(x,p['capital'],pol,emissores,brutos)
            if motivo or c<x['minimo']:
                rejeitados.append((x['nome'],motivo or 'limite de concentração/giro abaixo do mínimo'));continue
            if x['minimo']>resto:continue
            aptos.append({**x,'cap':c})
        pequenos=[x for x in aptos if x['minimo']<=alvo]
        if pequenos:
            # Evita selecionar referência de mínimo superior à parcela quando há alternativa apta.
            x=melhor_candidato(pequenos)
        elif aptos:
            x=melhor_candidato(aptos) # mínimo maior que alvo, ainda cabe no saldo da classe
        else:break
        n=min(resto,x['cap'],max(alvo,x['minimo']))
        if n<x['minimo']:break
        x['valor']=n;escolhidos.append(x);resto-=n
        dispon=[y for y in dispon if y['id']!=x['id']]
    resto=ratear_sobra(escolhidos,resto)
    # Se nenhum lote pequeno coube, ou a redistribuição esgotou limites, um produto
    # com mínimo maior pode absorver saldo suficiente (sem romper limites).
    while resto>0:
        aptos=[]
        for x in dispon:
            motivo=conflito(x,[y for y in anteriores if y['tipo']=='ETF' or y['id']==x['id']]+escolhidos,corr,pol)
            c=capacidade(x,p['capital'],pol,emissores,brutos)
            if not motivo and x['minimo']<=min(c,resto):aptos.append({**x,'cap':c})
        x=melhor_candidato(aptos)
        if x is None:break
        x['valor']=min(resto,x['cap']);resto-=x['valor'];escolhidos.append(x);dispon=[y for y in dispon if y['id']!=x['id']]
    for x in escolhidos:
        for k in x['emissor']:
            emissores[k]=emissores.get(k,0)+x['valor']
            brutos[k]=brutos.get(k,0)+math.ceil(x['valor']*x['bruto'])
    return escolhidos,resto,list(dict.fromkeys(rejeitados))


def montar_multiplos(p,metas,decision,fund,precos,hoje,comparacoes=None,historicos=None):
    from alocacao_final import validar_perfil,distribuir_centavos,candidatos_etf,NOMES
    validar_perfil(p);pol=politica_multipla(p);comparacoes=comparacoes or {};cap=cent(p['capital']);res=cent(p['reserva']);disp=(cap-res)/100
    cand=candidatos_etf(decision,fund,precos,hoje,{**p,'metas':metas}) if not decision.empty and not fund.empty else []
    corr=correlacoes_observadas(historicos or {},hoje,[r['Ativo'] for r in cand]);rows=[];det=[];anteriores=[];emissores={};brutos={}
    def add(g,v,nome,status,just,**kw):
        rows.append({'Classe':NOMES.get(g,g),'Grupo':g,'Produto / ativo':nome,'Peso %':100*v/cap,'Valor alvo R$':v/100,'Situação':status,'Por quê / próximo passo':just,'Cotas':None,'Preço R$':None,'Valor cotas R$':None,'Saldo cenário R$':None,'Prazo cenário dias':None,'Fonte':None,'Data fonte':None,'Confirmado R$':0.,'Taxa referência %':None,'Indexador':None,'Vencimento':None,'Carência':None,'Distribuidor':None,'Fonte preço':None,'Fonte indexador':None,'Data indexador':None,'Tipo de comparação':None,'CNPJ emissor':None,'Aplicação mínima R$':None,'Liquidez':None,'Saldo residual cotas R$':None,**kw})
    if res:add('Reserva separada',res,'Manter reserva fora da carteira','Reserva','Disponibilidade conforme necessidade declarada.')
    if not metas:
        if disp:add('Não alocado',cent(disp),'Aguardar definição de fluxo de renda','Pendente','Renda periódica não validada neste universo.')
        return pd.DataFrame(rows),det
    for g,valor in distribuir_centavos(disp,metas).items():
        if not valor:continue
        pool_etf=[r for r in cand if r['Classe']==g and r['Preço cotas']<=valor]
        comp,dias=comparacoes.get(g,(pd.DataFrame(),None));pool,todos=candidatos_classe(g,pool_etf,comp,valor,p,pol)
        escolhidos,sobra,rejeitados=selecionar_classe(pool,valor,p,pol,anteriores,corr,emissores,brutos);anteriores.extend(escolhidos)
        for x in escolhidos:
            r=x['ref'];v=x['valor'];saldo=round(x['fator']*v/100,2) if x['fator'] is not None else None
            if x['tipo']=='ETF':
                e=x['etf'];pr=e['Preço cotas'];n=int(Decimal(v)/100/Decimal(str(pr)));custo=float((Decimal(n)*Decimal(str(pr))).quantize(Decimal('.01')))
                status='Candidato com dados completos' if e['Completo'] else 'Verificar ETF'
                motivo=('Ranking GARCH/fundamentos da classe; '+str(e.get('Adequação qualitativa',''))+'; '+e['Pendências']).rstrip('; ')
                if len(escolhidos)>1:motivo+='; sobreposição de holdings não verificada automaticamente.'
                add(g,v,x['nome'],status,motivo,**{'Cotas':n,'Preço R$':pr,'Valor cotas R$':custo,'Saldo residual cotas R$':round(v/100-custo,2),'Fonte':e.get('Fonte ETF'),'Data fonte':e.get('Data preço'),'Fonte preço':e.get('Fonte preço'),'Saldo cenário R$':saldo,'Prazo cenário dias':dias if saldo is not None else None,'Tipo de comparação':r.get('Tipo de comparação')})
            else:
                banco=x['tipo'] in BANCOS
                motivo='Referência de saldo líquido da classe; '
                motivo+=('confirmar produto, taxa, vencimento, carência, risco de crédito, emissor/conglomerado, FGC (inclusive teto global), exposição existente e disponibilidade na corretora.' if banco else 'confirmar título, taxa, preço, custos e condições de recompra. Títulos públicos compartilham risco soberano.')
                add(g,v,x['tipo']+' — '+x['nome'],'Confirmar oferta' if banco else 'Confirmar negociação',motivo,**{'Saldo cenário R$':saldo,'Prazo cenário dias':dias,'Fonte':r.get('Fonte'),'Data fonte':r.get('Data'),'Taxa referência %':r.get('Taxa referência %') if banco else r.get('Taxa compra publicada %'),'Indexador':r.get('Indexador'),'Vencimento':r.get('Vencimento'),'Carência':r.get('Carência'),'Distribuidor':r.get('Distribuidor'),'CNPJ emissor':r.get('CNPJ emissor'),'Aplicação mínima R$':r.get('Aplicação mínima R$'),'Liquidez':r.get('Liquidez'),'Fonte indexador':r.get('Fonte indexador'),'Data indexador':r.get('Data indexador'),'Tipo de comparação':r.get('Tipo de comparação')})
        if sobra:add(g,sobra,'Manter valor disponível','Pendente','Sem candidatos adicionais compatíveis ou limites de diversificação/giro/emissor atingidos. Não forçar alocação.')
        det.append({'classe':g,'valor':valor,'dias':dias,'candidatos':pd.DataFrame(pool_etf),'comparacao':todos,'comparacao_selecao':todos,'vagas desejadas':math.ceil(cent(valor)/cent(pol['valor_alvo'])),'vagas preenchidas':len(escolhidos),'saldo pendente':sobra/100,'exclusoes':rejeitados})
    return pd.DataFrame(rows),det
