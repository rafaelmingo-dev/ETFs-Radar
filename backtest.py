"""Backtest exploratório com preços reais obtidos via Yahoo Finance ou B3.
Execução: python backtest.py --ticker LFTS11 --inicio 2023-01-01 --modo Dinâmico
Não executa ordens. Não confundir com validação de investimento.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from app import (ATIVOS, baixar_historico_diario, calcular_bandas_periodo,
                 bandas_na_data, inicio_periodo, agora_local)


def simular(codigo, hist, inicio, modo, aporte=100., custo_bps=0.):
    hist=hist.loc[hist.index < agora_local().normalize()].copy().sort_index()
    if hist.empty: raise ValueError('Sem histórico de pregões encerrados')
    datas=hist.index[hist.index>=pd.Timestamp(inicio)]
    if len(datas)<2: raise ValueError('Histórico insuficiente para o backtest solicitado')
    # Aporte idêntico no primeiro pregão observado de cada mês. Sinal observado
    # no fechamento; ordem simulada somente no fechamento do pregão seguinte.
    # Caixa não aplicado rende zero em ambas as estratégias; sem dividendos.
    caixa=caixa_dca=0.; unidades=unidades_dca=0.; total=0.; ordem=False
    mes_anterior=None; comprado_mes=False; bandas=None; motivo=''; rows=[]
    ajustes={}; cache={}
    for data in datas:
        p=float(hist.loc[data,'Close']); mes=inicio_periodo('MENSAL',data)
        preco_exec=p*(1+custo_bps/10000)
        novo_mes=mes!=mes_anterior
        executada=False
        if ordem and caixa>0:
            unidades+=caixa/preco_exec; caixa=0.; executada=True
        ordem=False
        if novo_mes:
            caixa+=aporte; caixa_dca+=aporte; total+=aporte
            unidades_dca+=caixa_dca/preco_exec; caixa_dca=0.
            comprado_mes=False; mes_anterior=mes
            try:
                # Apenas observações anteriores ao mês; sem âncora retrospectiva.
                bandas=calcular_bandas_periodo(codigo,hist.loc[hist.index<mes], 'MENSAL',mes,ajustes,cache)
                motivo=''
            except Exception as e: bandas=None; motivo=str(e)
        z=np.nan
        if bandas is not None:
            try:
                b=bandas_na_data(bandas,data,modo)
                if b['sigma']>0: z=float(np.log(p/b['preco_base'])/b['sigma'])
                if z<=-1.5 and caixa>0 and not comprado_mes:
                    ordem=True; comprado_mes=True
            except Exception as e: motivo=str(e)
        rows.append(dict(data=data,preco=p,z=z,aporte_acumulado=total,compra_sinal=executada,
                         sinal_para_proximo_pregao=ordem,cotas_sinal=unidades,caixa_sinal=caixa,
                         patrimonio_sinal=unidades*p+caixa,cotas_dca=unidades_dca,
                         patrimonio_dca=unidades_dca*p+caixa_dca,diagnostico=motivo))
    return pd.DataFrame(rows)


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--ticker',choices=ATIVOS,required=True); a.add_argument('--inicio',required=True)
    a.add_argument('--modo',choices=['Automático','Fixo','Dinâmico'],default='Automático')
    a.add_argument('--aporte',type=float,default=100.); a.add_argument('--custo-bps',type=float,default=0.)
    args=a.parse_args()
    if args.aporte<=0 or args.custo_bps<0: a.error('aporte positivo e custo não negativo exigidos')
    hist=baixar_historico_diario(args.ticker)
    print('Fonte:',hist.attrs.get('fonte','não informada'),'| candles:',len(hist))
    df=simular(args.ticker,hist,args.inicio,args.modo,args.aporte,args.custo_bps)
    out=Path('resultados_backtest');out.mkdir(exist_ok=True)
    arq=out/f'{args.ticker}_{args.modo}.csv';df.to_csv(arq,index=False)
    print(df.tail(1).to_string(index=False));print('CSV:',arq)
    print('Comparação de preço bruto, sem proventos, impostos, spread real ou juros do caixa. Amostra histórica não garante desempenho futuro.')

if __name__=='__main__': main()
