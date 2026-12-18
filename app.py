from __future__ import annotations

# ============================================================
# GARCH RADAR BRASIL — STREAMLIT
# ============================================================
#
# MENSAL + SEMESTRAL + ANUAL + ETFs/BDR
# GARCH(2,2)
# BANDAS FIXAS ±1,5σ E ±2σ
# HYBRID RANK + HYBRID PERCENTIL — 252 OBSERVAÇÕES
#
# Volatilidade híbrida:
#   70% da volatilidade prevista pelo modelo indicado para 21 dias
#   30% da volatilidade realizada dos últimos 21 dias
#
# Esta versão foi preparada para:
#   - execução local com: streamlit run app.py
#   - publicação no Streamlit Community Cloud
#
# O painel mantém:
#   - 17 ETFs e 1 BDR de ETF da B3;
#   - preço mais recente;
#   - Hybrid Rank e Hybrid Percentil;
#   - bandas mensais, semestrais e anuais;
#   - ordenação por relevância do sinal;
#   - seleção de ativo pela tabela;
#   - gráfico detalhado de 24 meses;
#   - retorno do gráfico para a tabela;
#   - cache de históricos e cálculos pesados;
#   - fallback de calendário caso exchange_calendars falhe.
# ============================================================

import math
import warnings
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from arch import arch_model
from data_sources import diagnosticar, sessoes, bloco_contiguo, qualidade_historico, verificar_eventos, base_ajustada
from etf_scoring import opportunity_score, opportunity_partial, oportunidade_confiavel
from decision_ui import render_fundamentos, render_decision, render_portfolio, render_comparador, render_central, render_renda_auto, render_portfolio_auto
from rolling_garch import avaliar as rolling_avaliar, serie_historica as rolling_serie, HORIZONTES
from radar_core import (MIN_RETORNOS, SELIC_ETFS, limpar_ohlc, retornos_log, ajustar_modelo,
    prever_variancias, serie_previsao_21, niveis_bandas, z_score, baixar_cotahist, baixar_selic)

try:
    import exchange_calendars as xcals
except Exception:
    xcals = None

warnings.filterwarnings("ignore")


# ============================================================
# 1. CONFIGURAÇÃO DA PÁGINA
# ============================================================

st.set_page_config(
    page_title="ETF Decision Radar Brasil 3.3",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ============================================================
# 2. ATIVOS MONITORADOS
# ============================================================

ATIVOS: dict[str, dict[str, str]] = {
    "LFTB11": {
        "nome": "Investo Tesouro Selic e IPCA+",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "LLFT11": {
        "nome": "BTG Teva Tesouro Selic",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "LFTS11": {
        "nome": "Investo Tesouro Selic",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "B5P211": {
        "nome": "It Now IMA-B5 P2",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "PACC11": {
        "nome": "BTG IMA-B 5 P2",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "IRFM11": {
        "nome": "It Now IRF-M P2",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "LIQB11": {
        "nome": "BTG Teva ITBR Target 750",
        "setor": "Renda fixa Brasil",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "DOLL39": {
        "nome": "iShares Treasury 0-3 meses (BDR)",
        "setor": "Renda fixa EUA",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "USDB11": {
        "nome": "Investo Bloomberg US Bond",
        "setor": "Renda fixa EUA",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "DOLA11": {
        "nome": "BB ETF Índice Futuro de Dólar",
        "setor": "Cambial",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "GOLD11": {
        "nome": "Trend LBMA Ouro",
        "setor": "Ouro",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "GLDX11": {
        "nome": "Investo Gold Spot",
        "setor": "Ouro",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "IVVB11": {
        "nome": "iShares S&P 500",
        "setor": "Ações EUA",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "GPUS11": {
        "nome": "Investo S&P 500 via UCITS VUAA",
        "setor": "Ações EUA",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "NASD11": {
        "nome": "Trend Nasdaq-100",
        "setor": "Ações EUA",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "WRLD11": {
        "nome": "Investo FTSE Global All Cap",
        "setor": "Ações globais",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "VWRA11": {
        "nome": "Investo FTSE All-World via UCITS VWRA",
        "setor": "Ações globais",
        "mercado": "B3",
        "moeda": "BRL",
    },
    "MUND11": {
        "nome": "Investo FTSE Global All Cap via UCITS VALU",
        "setor": "Ações globais",
        "mercado": "B3",
        "moeda": "BRL",
    },
}


# ============================================================
# 3. CONFIGURAÇÕES DO MODELO E DO PAINEL
# ============================================================

HISTORICO_ANOS = 10
MIN_OBSERVACOES = MIN_RETORNOS  # mínimo técnico de retornos; nunca para exibição
LIMIAR_PROXIMO_PCT = 1.0

JANELA_HYBRID_RANK = 252
HORIZONTE_HIBRIDO_DIAS = 21
PESO_GARCH_HIBRIDO = 0.70
PESO_REALIZADA_HIBRIDO = 0.30

DISTRIBUICAO_GARCH = "normal"
TIMEZONE_LOCAL = "America/Sao_Paulo"
PERIODOS_CALCULO = ("MENSAL", "SEMESTRAL", "ANUAL")
MESES_GRAFICO = 24

CACHE_HISTORICO_SEGUNDOS = 6 * 60 * 60
CACHE_CALCULOS_SEGUNDOS = 24 * 60 * 60


# ============================================================
# 4. CALENDÁRIO DA B3
# ============================================================

CAL_B3 = None
ERRO_CALENDARIO_B3 = None

if xcals is not None:
    try:
        CAL_B3 = xcals.get_calendar("BVMF", start="2000-01-01", end="2040-12-31")
    except Exception as erro:
        ERRO_CALENDARIO_B3 = str(erro)
else:
    ERRO_CALENDARIO_B3 = "exchange_calendars não pôde ser importado."


# ============================================================
# 5. ESTILOS DO GRÁFICO
# ============================================================

ESTILOS_HORIZONTES = {
    "MENSAL": {
        "nome": "Mensal",
        "dash": "dot",
        "width": 1.15,
        "opacity": 0.62,
        "cor_legenda": "#2563eb",
    },
    "SEMESTRAL": {
        "nome": "Semestral",
        "dash": "dash",
        "width": 2.0,
        "opacity": 0.80,
        "cor_legenda": "#7c3aed",
    },
    "ANUAL": {
        "nome": "Anual",
        "dash": "solid",
        "width": 3.0,
        "opacity": 0.95,
        "cor_legenda": "#b45309",
    },
}

NIVEIS_GRAFICO = (
    ("mais_2", "+2σ", "#b91c1c"),
    ("mais_15", "+1,5σ", "#f59e0b"),
    ("preco_base", "BASE", "#64748b"),
    ("menos_15", "-1,5σ", "#2563eb"),
    ("menos_2", "-2σ", "#6d28d9"),
)


# ============================================================
# 6. CSS DO APLICATIVO
# ============================================================

CSS_APP = """
<style>
    .block-container {
        padding-top: 5rem;
        scroll-margin-top: 5rem;
        padding-bottom: 2rem;
        max-width: 100%;
    }

    .garch-header {
        padding: 18px 20px;
        border-radius: 16px;
        background: #0f172a;
        color: white;
        margin: 2px 0 14px 0;
        font-family: Arial, sans-serif;
        border: 1px solid rgba(148, 163, 184, .18);
    }

    .garch-kicker {
        font-size: 12px;
        letter-spacing: .12em;
        color: #93c5fd;
        font-weight: 800;
    }

    .garch-title {
        font-size: 30px;
        font-weight: 900;
        margin-top: 4px;
    }

    .garch-subtitle {
        margin-top: 8px;
        color: #cbd5e1;
        line-height: 1.6;
    }

    .garch-note {
        margin-top: 10px;
        color: #94a3b8;
        font-family: Arial, sans-serif;
        font-size: 12px;
        line-height: 1.65;
    }

    .instruction-box {
        padding: 10px 13px;
        border: 1px solid #334155;
        background: #111827;
        border-radius: 10px;
        color: #cbd5e1;
        font-size: 13px;
        margin: 4px 0 10px 0;
    }

    .metric-card {
        border-radius: 12px;
        padding: 14px;
        min-height: 145px;
        border: 1px solid #334155;
        background: #111827;
    }

    .metric-label {
        color: #94a3b8;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: .05em;
    }

    .metric-value {
        color: #f8fafc;
        font-size: 27px;
        font-weight: 900;
        margin-top: 4px;
    }

    .metric-description {
        color: #94a3b8;
        font-size: 11px;
        line-height: 1.55;
        margin-top: 5px;
    }

    .band-card {
        border-radius: 12px;
        padding: 13px;
        min-height: 250px;
        font-family: Arial, sans-serif;
    }

    .band-title {
        font-size: 12px;
        font-weight: 900;
        letter-spacing: .04em;
    }

    .band-row {
        display: flex;
        justify-content: space-between;
        gap: 12px;
        padding: 4px 0;
        border-bottom: 1px solid rgba(100, 116, 139, .18);
        font-size: 12px;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #334155;
        border-radius: 12px;
        overflow: hidden;
    }

    div[data-testid="stDataFrame"] * {
        font-family: Arial, sans-serif;
    }

    div.stButton > button {
        font-weight: 800;
        border-radius: 10px;
    }

    @media (max-width: 1100px) { .block-container { padding-top: 6rem; padding-left: 1rem; padding-right: 1rem; } }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
"""

st.markdown(CSS_APP, unsafe_allow_html=True)


# ============================================================
# 7. FUNÇÕES AUXILIARES
# ============================================================

def agora_local() -> pd.Timestamp:
    return pd.Timestamp.now(tz=TIMEZONE_LOCAL).tz_localize(None)


def eh_cripto(codigo: str) -> bool:
    return ATIVOS.get(codigo, {}).get("mercado", "B3") == "CRIPTO"


def moeda_codigo(codigo: str) -> str:
    return ATIVOS.get(codigo, {}).get("moeda", "BRL")


def ticker_yahoo(codigo: str) -> str:
    codigo = codigo.upper().strip()
    if eh_cripto(codigo):
        return codigo
    if codigo.endswith(".SA") or codigo.endswith("=X"):
        return codigo
    return f"{codigo}.SA"


def achatar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = df.columns.get_level_values(0)
    return df


def normalizar_timestamp(ts: Any) -> pd.Timestamp:
    ts = pd.Timestamp(ts)
    if ts.tzinfo is not None:
        try:
            ts = ts.tz_convert(TIMEZONE_LOCAL).tz_localize(None)
        except Exception:
            ts = ts.tz_localize(None)
    return ts


def numero_ptbr(valor: float, casas: int = 2) -> str:
    return (
        f"{valor:,.{casas}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def formatar_moeda(valor: Any, codigo: str) -> str:
    if valor is None or pd.isna(valor):
        return "—"
    prefixo = "US$" if moeda_codigo(codigo) == "USD" else "R$"
    return f"{prefixo} {numero_ptbr(float(valor), 2)}"


def formatar_distancia(valor: Any) -> str:
    if valor is None or pd.isna(valor):
        return "—"
    return f"{float(valor):.2f}%"


def formatar_rank_percentual(valor: Any, incluir_sinal: bool = False) -> str:
    if valor is None or pd.isna(valor):
        return "—"
    sufixo = "%" if incluir_sinal else ""
    return f"{float(valor):.1f}{sufixo}"


def validar_pesos_hibridos() -> None:
    soma = PESO_GARCH_HIBRIDO + PESO_REALIZADA_HIBRIDO
    if (
        PESO_GARCH_HIBRIDO < 0
        or PESO_REALIZADA_HIBRIDO < 0
        or not np.isclose(soma, 1.0)
    ):
        raise ValueError(
            "Os pesos da volatilidade híbrida precisam ser não negativos "
            "e somar exatamente 1,0."
        )


# ============================================================
# 8. DOWNLOAD DOS DADOS
# ============================================================

@st.cache_data(ttl=CACHE_HISTORICO_SEGUNDOS, show_spinner=False, max_entries=12)
def cotahist_cache(ano):
    # Cacheia apenas os 18 códigos, nunca o arquivo integral descompactado.
    try:
        return baixar_cotahist(ano, tuple(ATIVOS)), None
    except Exception as e:
        return pd.DataFrame(), str(e)

@st.cache_data(ttl=CACHE_HISTORICO_SEGUNDOS, show_spinner=False, max_entries=10)
def selic_cache(hoje):
    try:
        return baixar_selic(pd.Timestamp(hoje)-pd.DateOffset(years=HISTORICO_ANOS), hoje), None
    except Exception as e:
        return pd.Series(dtype=float), str(e)

@st.cache_data(ttl=CACHE_HISTORICO_SEGUNDOS, show_spinner=False, max_entries=100)
def baixar_historico_diario(codigo: str) -> pd.DataFrame:
    ticker = ticker_yahoo(codigo)
    hoje = agora_local().normalize()
    erros=[]; candidatos=[]
    for nome, obter in [
        ('Yahoo Finance/download', lambda: yf.download(ticker,period=f'{HISTORICO_ANOS}y',interval='1d',auto_adjust=False,actions=False,progress=False,threads=False,timeout=12)),
        ('Yahoo Finance/history', lambda: yf.Ticker(ticker).history(period='max',interval='1d',auto_adjust=False,actions=False,timeout=12,raise_errors=True))]:
        try:
            df=limpar_ohlc(obter(),hoje)
            df=df.loc[df.index >= hoje-pd.DateOffset(years=HISTORICO_ANOS)].copy()
            if df.empty: raise ValueError('Histórico fora do intervalo')
            df.attrs.update(fonte=nome, avisos=erros, ajustado='Adj Close' in df and df['Adj Close'].notna().all())
            q=diagnosticar(df,hoje); candidatos.append(df)
            if q['calendario'] and q['atraso']<=1 and q['cobertura']>=.97 and not verificar_eventos(df,codigo) and df.attrs['ajustado']:
                return df
            erros.append(f'{nome}: cobertura {q["cobertura"]:.1%}; atraso {q["atraso"]}; tentando alternativa')
        except Exception as e: erros.append(f'{nome}: {e}')
    # Fonte independente oficial. Não emenda séries ajustadas e brutas.
    partes=[]
    for ano in range(hoje.year,hoje.year-HISTORICO_ANOS-1,-1):
        todos, erro=cotahist_cache(ano)
        if erro:
            erros.append(f'B3 {ano}: {erro}')
            # Não dispara dez downloads em caso de indisponibilidade da fonte.
            if not partes and ano<=hoje.year-1: break
            continue
        if todos.empty: continue
        df=todos.loc[todos.Ativo.eq(codigo)].set_index('Data')
        if not df.empty: partes.append(df)
        # Não encerra em um ano vazio: pode haver lacuna de publicação.
    if not partes:
        if candidatos:
            melhor=escolher_historico(candidatos,hoje,codigo); melhor.attrs['avisos']=erros; return melhor
        raise ValueError(' | '.join(erros+['B3: nenhum negócio encontrado']))
    try:
        df=limpar_ohlc(pd.concat(partes),hoje)
        df=df.loc[df.index>=hoje-pd.DateOffset(years=HISTORICO_ANOS)].copy()
        if df.empty: raise ValueError('B3 sem preços válidos no intervalo')
        df.attrs.update(fonte='B3 COTAHIST (fechamento bruto)',avisos=erros,ajustado=False)
        candidatos.append(df)
    except Exception as e:
        erros.append('B3: '+str(e))
        if not candidatos:raise ValueError(' | '.join(erros))
    melhor=escolher_historico(candidatos,hoje,codigo)
    melhor.attrs['avisos']=erros
    return melhor


def escolher_historico(candidatos,hoje,codigo):
    """Prioriza dados aptos e ajustados, sem emendar fontes nem preencher lacunas."""
    def chave(d):
        q=qualidade_historico(d,hoje,codigo)
        ajustado=base_ajustada(d)[1].startswith('ajustado')
        return (bool(q.get('calendario') and q.get('atraso',999)<=1),q.get('apto',False) and ajustado,q.get('apto',False),ajustado,q.get('continuos',0),q.get('cobertura',0),len(d))
    return max(candidatos,key=chave)

def baixar_preco_mais_recente(codigo, historico):
    ticker=ticker_yahoo(codigo)
    candidatos=[]
    if not historico.empty:
        candidatos.append((float(historico.Close.iloc[-1]),'1d · '+historico.attrs.get('fonte','Histórico'),normalizar_timestamp(historico.index[-1])))
    for periodo, intervalo in [('1d','1m'),('5d','5m')]:
        try:
            df=achatar_colunas(yf.download(ticker,period=periodo,interval=intervalo,auto_adjust=False,actions=False,prepost=False,progress=False,threads=False,timeout=8))
            serie=pd.to_numeric(df['Close'],errors='coerce').dropna()
            serie=serie.loc[np.isfinite(serie)&(serie>0)]
            if not serie.empty:
                momento=normalizar_timestamp(serie.index[-1])
                if momento <= agora_local()+pd.Timedelta(minutes=2):
                    candidatos.append((float(serie.iloc[-1]),intervalo+' · Yahoo Finance',momento))
                    break
        except Exception: pass
    if not candidatos: return np.nan,'Indisponível',pd.NaT
    return max(candidatos,key=lambda c:c[2])


# ============================================================
# 9. HYBRID RANK E HYBRID PERCENTIL
# ============================================================

def preparar_retornos_hibrido(historico):
    # Exclui o candle de hoje, possivelmente ainda em formação.
    return retornos_log(historico.loc[historico.index < agora_local().normalize()],ajustado=True)


def calcular_volatilidade_realizada_21d(retornos: pd.Series) -> pd.Series:
    serie = (
        retornos.rolling(
            window=HORIZONTE_HIBRIDO_DIAS,
            min_periods=HORIZONTE_HIBRIDO_DIAS,
        ).std(ddof=0)
        * math.sqrt(HORIZONTE_HIBRIDO_DIAS)
    )
    return serie.replace([np.inf, -np.inf], np.nan)


def calcular_serie_garch_21d(ajuste, retornos):
    return serie_previsao_21(ajuste,JANELA_HYBRID_RANK)


@st.cache_data(ttl=CACHE_CALCULOS_SEGUNDOS,show_spinner=False,max_entries=100)
def calcular_hybrid_rank(codigo,historico):
    validar_pesos_hibridos()
    retornos=preparar_retornos_hibrido(historico)
    base=ajustar_modelo(retornos,arch_model)
    prevista=calcular_serie_garch_21d(base,retornos)
    realizada=calcular_volatilidade_realizada_21d(retornos)
    componentes=pd.concat([prevista.rename('p'),realizada.rename('r')],axis=1,join='inner').dropna()
    janela=(PESO_GARCH_HIBRIDO*componentes.p+PESO_REALIZADA_HIBRIDO*componentes.r).tail(JANELA_HYBRID_RANK)
    vol_p=math.sqrt(float(prever_variancias(base,21).sum()))
    vol_r=float(realizada.iloc[-1]); atual=PESO_GARCH_HIBRIDO*vol_p+PESO_REALIZADA_HIBRIDO*vol_r
    minimo=float(janela.min()) if len(janela) else np.nan
    maximo=float(janela.max()) if len(janela) else np.nan
    # Janela de pelo menos 20 valores; volatilidade absoluta continua disponível antes disso.
    rank=(atual-minimo)/(maximo-minimo)*100 if len(janela)>=20 and maximo>minimo else np.nan
    percentil=float((janela<atual).mean()*100) if len(janela)>=20 else np.nan
    return dict(ok=True,rank=float(np.clip(rank,0,100)),rank_bruto=rank,percentil=percentil,
        vol_hibrida_atual_pct_21d=atual,vol_hibrida_min_pct_21d=minimo,vol_hibrida_max_pct_21d=maximo,
        vol_garch_atual_pct_21d=vol_p,vol_realizada_atual_pct_21d=vol_r,peso_garch=PESO_GARCH_HIBRIDO,
        peso_realizada=PESO_REALIZADA_HIBRIDO,horizonte_dias=21,janela=len(janela),data_referencia=retornos.index[-1],
        convergencia=base['convergencia'],modelo=base['modelo'],n=base['n'],avisos=base['avisos'],
        erro=None if np.isfinite(rank) else 'Rank indisponível: janela curta ou sem amplitude.')


def calcular_hybrid_rank_com_protecao(
    codigo: str,
    historico: pd.DataFrame,
) -> dict[str, Any]:
    try:
        return calcular_hybrid_rank(codigo, historico)
    except Exception as erro:
        return {
            "ok": False,
            "rank": np.nan,
            "rank_bruto": np.nan,
            "percentil": np.nan,
            "vol_hibrida_atual_pct_21d": np.nan,
            "vol_hibrida_min_pct_21d": np.nan,
            "vol_hibrida_max_pct_21d": np.nan,
            "vol_garch_atual_pct_21d": np.nan,
            "vol_realizada_atual_pct_21d": np.nan,
            "peso_garch": PESO_GARCH_HIBRIDO,
            "peso_realizada": PESO_REALIZADA_HIBRIDO,
            "horizonte_dias": HORIZONTE_HIBRIDO_DIAS,
            "janela": 0,
            "data_referencia": pd.NaT,
            "convergencia": 9,
            "erro": str(erro),
        }


# ============================================================
# 10. PERÍODOS E HORIZONTES
# ============================================================

def inicio_periodo(tipo: str, data: Any = None) -> pd.Timestamp:
    if data is None:
        data = agora_local()
    else:
        data = pd.Timestamp(data)
        if data.tzinfo is not None:
            data = data.tz_localize(None)

    tipo = tipo.upper()

    if tipo == "MENSAL":
        return pd.Timestamp(year=data.year, month=data.month, day=1)

    if tipo == "SEMESTRAL":
        mes = 1 if data.month <= 6 else 7
        return pd.Timestamp(year=data.year, month=mes, day=1)

    if tipo == "ANUAL":
        return pd.Timestamp(year=data.year, month=1, day=1)

    raise ValueError(f"Período desconhecido: {tipo}")


def fim_periodo(tipo: str, inicio: Any) -> pd.Timestamp:
    tipo = tipo.upper()
    inicio = inicio_periodo(tipo, inicio)

    if tipo == "MENSAL":
        return inicio + pd.offsets.MonthEnd(0)

    if tipo == "SEMESTRAL":
        if inicio.month == 1:
            return pd.Timestamp(year=inicio.year, month=6, day=30)
        return pd.Timestamp(year=inicio.year, month=12, day=31)

    if tipo == "ANUAL":
        return pd.Timestamp(year=inicio.year, month=12, day=31)

    raise ValueError(f"Período desconhecido: {tipo}")


def rotulo_periodo(tipo: str, inicio: Any) -> str:
    tipo = tipo.upper()
    inicio = inicio_periodo(tipo, inicio)

    if tipo == "MENSAL":
        return inicio.strftime("%m/%Y")

    if tipo == "SEMESTRAL":
        numero = 1 if inicio.month == 1 else 2
        return f"{numero}º semestre/{inicio.year}"

    if tipo == "ANUAL":
        return str(inicio.year)

    raise ValueError(f"Período desconhecido: {tipo}")


def sessoes_b3_no_periodo(tipo: str, inicio: Any) -> int:
    inicio = inicio_periodo(tipo, inicio).normalize()
    fim = fim_periodo(tipo, inicio).normalize()

    if CAL_B3 is not None:
        try:
            sessoes = CAL_B3.sessions_in_range(inicio, fim)
            if len(sessoes) > 0:
                return int(len(sessoes))
        except Exception:
            pass

    return max(1, len(pd.bdate_range(inicio, fim)))


def dias_corridos_no_periodo(tipo: str, inicio: Any) -> int:
    inicio = inicio_periodo(tipo, inicio).normalize()
    fim = fim_periodo(tipo, inicio).normalize()
    return int((fim - inicio).days + 1)


def horizonte_periodo(
    codigo: str,
    tipo: str,
    inicio: Any,
) -> tuple[int, str]:
    if eh_cripto(codigo):
        return dias_corridos_no_periodo(tipo, inicio), "dias"
    return sessoes_b3_no_periodo(tipo, inicio), "pregões"


# ============================================================
# 11. AJUSTE GARCH E BANDAS
# ============================================================

def obter_ajuste_garch(codigo,historico,data_corte,ajustes_cache):
    data_corte=pd.Timestamp(data_corte).normalize()
    chave=(codigo,data_corte.isoformat())
    if chave in ajustes_cache: return ajustes_cache[chave]
    treino=bloco_contiguo(historico.loc[historico.index < data_corte])
    retornos=retornos_log(treino,ajustado=True)
    if len(retornos)<MIN_RETORNOS: raise ValueError(f'{len(retornos)} retornos antes de {data_corte:%d/%m/%Y}; mínimo técnico {MIN_RETORNOS}.')
    base=ajustar_modelo(retornos,arch_model)
    base.update(preco_base=float(treino.Close.iloc[-1]),data_base=treino.index[-1],data_corte=data_corte,
                mu_dinamico=float(retornos.tail(252).mean()),referencia='Média dos últimos até 252 retornos log (ajustados se disponíveis)',modelo_dinamico=base['modelo'])
    # Selic é referência econômica, não promessa de remuneração nem benchmark oficial do ETF.
    # Ajuste adicional sobre desvios em relação à Selic, preservando o modelo fixo.
    if codigo in SELIC_ETFS:
        selic,erro=selic_cache(agora_local().normalize().isoformat())
        selic=selic.loc[selic.index < data_corte]
        if erro is None and not selic.empty:
            # Exclui o último dia conhecido do benchmark por prudência quanto à publicação.
            selic=selic.iloc[:-1]
            taxas=selic.reindex(retornos.index)
            alinhado=pd.concat([retornos.rename('r'),taxas.rename('s')],axis=1)
            alinhado=alinhado.loc[alinhado.index<=selic.index.max()]
            if alinhado.s.isna().any(): alinhado=alinhado.loc[alinhado.index>alinhado.index[alinhado.s.isna()][-1]]
            residuos=(alinhado.r-alinhado.s).dropna()
            if len(residuos)>=MIN_RETORNOS and len(residuos)>=.9*len(retornos):
                try:
                    desvios=ajustar_modelo(residuos,arch_model)
                    base.update(dinamico=desvios,mu_dinamico=float(selic.tail(63).mean()+residuos.tail(63).mean()),
                                referencia='Selic SGS 11 (até 63 pregões) + desvio médio observado; proxy',modelo_dinamico=desvios['modelo'])
                except Exception as e: base['avisos'].append(f'Selic: {e}; usada média histórica do ETF.')
            else: base['avisos'].append('Cobertura Selic insuficiente; usada média histórica do ETF.')
        else: base['avisos'].append(f'Selic indisponível: {erro}; usada média histórica do ETF.')
    ajustes_cache[chave]=base
    return base


def datas_sessoes(inicio,fim):
    inicio=pd.Timestamp(inicio).normalize(); fim=pd.Timestamp(fim).normalize()
    if fim<inicio: return pd.DatetimeIndex([])
    if CAL_B3 is not None:
        try: return pd.DatetimeIndex(CAL_B3.sessions_in_range(inicio,fim)).tz_localize(None)
        except Exception: pass
    return pd.bdate_range(inicio,fim)

def modo_ativo(codigo,modo):
    if modo=='Automático': return 'Dinâmico' if ATIVOS[codigo]['setor'].startswith('Renda fixa') else 'Fixo'
    return modo

def bandas_na_data(bandas,data,modo):
    if bandas is None: return None
    efetivo=modo_ativo(bandas['codigo'],modo)
    t=int((pd.DatetimeIndex(bandas['sessoes'])<=pd.Timestamp(data).normalize()).sum())
    if t==0: raise ValueError('Ainda não há pregão após a âncora do período.')
    v=bandas['variancias_dinamicas'] if efetivo=='Dinâmico' else bandas['variancias']
    return {**bandas,**niveis_bandas(bandas['preco_ancora'],v,bandas['mu'],efetivo,t),
            'modo':efetivo,'modelo':bandas['modelo_dinamico'] if efetivo=='Dinâmico' else bandas['modelo_fixo']}

def calcular_bandas_periodo(codigo,historico,tipo,periodo_inicio,ajustes_cache,bandas_cache):
    tipo=tipo.upper(); periodo_inicio=inicio_periodo(tipo,periodo_inicio)
    chave=(tipo,codigo,periodo_inicio.isoformat())
    if chave in bandas_cache: return bandas_cache[chave]
    fim=fim_periodo(tipo,periodo_inicio)
    corte=periodo_inicio
    # Se o ETF nasceu recentemente, usa a primeira âncora possível dentro do período.
    # Jamais calcula bandas para datas anteriores à formação da amostra.
    conhecidos=historico.loc[historico.index < agora_local().normalize()]
    treino=conhecidos.loc[conhecidos.index<corte]
    if len(retornos_log(treino))<MIN_RETORNOS:
        primeiros=retornos_log(conhecidos.loc[conhecidos.index<=fim])
        if len(primeiros)<MIN_RETORNOS: raise ValueError(f'{len(primeiros)} retornos disponíveis até o período; mínimo {MIN_RETORNOS}.')
        corte=max(corte,primeiros.index[MIN_RETORNOS-1]+pd.Timedelta(days=1))
    if corte>fim or corte>agora_local().normalize(): raise ValueError('Sem âncora válida no período.')
    base=obter_ajuste_garch(codigo,conhecidos,corte,ajustes_cache)
    sessoes=datas_sessoes(base['data_base']+pd.Timedelta(days=1),fim)
    if not len(sessoes): raise ValueError('Sem pregões após a âncora')
    v=prever_variancias(base,len(sessoes)); vd=prever_variancias(base.get('dinamico',base),len(sessoes))
    resultado=dict(codigo=codigo,tipo=tipo,rotulo=rotulo_periodo(tipo,periodo_inicio),periodo_inicio=periodo_inicio,
        periodo_fim=fim,data_base=base['data_base'],preco_ancora=base['preco_base'],data_corte=corte,sessoes=sessoes,
        variancias=v,variancias_dinamicas=vd,mu=base['mu_dinamico'],referencia=base['referencia'],
        horizonte=len(sessoes),unidade_horizonte='pregões',convergencia=base['convergencia'],
        modelo_fixo=base['modelo'],modelo_dinamico=base['modelo_dinamico'],n=base['n'],avisos=base['avisos'],parcial=corte!=periodo_inicio)
    resultado.update(niveis_bandas(base['preco_base'],v,0,'Fixo'))
    bandas_cache[chave]=resultado
    return resultado


def calcular_bandas_mes(
    codigo: str,
    historico: pd.DataFrame,
    data: Any,
    ajustes_cache: dict[tuple[Any, ...], dict[str, Any]],
    bandas_cache: dict[tuple[Any, ...], dict[str, Any]],
) -> dict[str, Any]:
    return calcular_bandas_periodo(
        codigo,
        historico,
        "MENSAL",
        inicio_periodo("MENSAL", data),
        ajustes_cache,
        bandas_cache,
    )


def calcular_bandas_semestre(
    codigo: str,
    historico: pd.DataFrame,
    data: Any,
    ajustes_cache: dict[tuple[Any, ...], dict[str, Any]],
    bandas_cache: dict[tuple[Any, ...], dict[str, Any]],
) -> dict[str, Any]:
    return calcular_bandas_periodo(
        codigo,
        historico,
        "SEMESTRAL",
        inicio_periodo("SEMESTRAL", data),
        ajustes_cache,
        bandas_cache,
    )


def calcular_bandas_ano(
    codigo: str,
    historico: pd.DataFrame,
    data: Any,
    ajustes_cache: dict[tuple[Any, ...], dict[str, Any]],
    bandas_cache: dict[tuple[Any, ...], dict[str, Any]],
) -> dict[str, Any]:
    return calcular_bandas_periodo(
        codigo,
        historico,
        "ANUAL",
        inicio_periodo("ANUAL", data),
        ajustes_cache,
        bandas_cache,
    )


@st.cache_data(
    ttl=CACHE_CALCULOS_SEGUNDOS,
    show_spinner=False,
    max_entries=200,
)
def calcular_bandas_atuais_cacheado(
    codigo: str,
    historico: pd.DataFrame,
    data_referencia_iso: str,
) -> dict[str, dict[str, Any]]:
    data_referencia = pd.Timestamp(data_referencia_iso)
    ajustes_cache: dict[tuple[Any, ...], dict[str, Any]] = {}
    bandas_cache: dict[tuple[Any, ...], dict[str, Any]] = {}
    resultados: dict[str, dict[str, Any]] = {}

    for tipo in PERIODOS_CALCULO:
        try:
            bandas = calcular_bandas_periodo(
                codigo,
                historico,
                tipo,
                inicio_periodo(tipo, data_referencia),
                ajustes_cache,
                bandas_cache,
            )
            resultados[tipo] = {"bandas": bandas, "erro": None}
        except Exception as erro:
            resultados[tipo] = {"bandas": None, "erro": str(erro)}

    return resultados


# ============================================================
# 12. STATUS E ORDENAÇÃO
# ============================================================

def analisar_status(
    preco: float,
    bandas: dict[str, Any],
) -> tuple[str, str, float, int]:
    if preco >= bandas["mais_2"]:
        return "🚨 ACIMA +2σ", "+2σ", 0.0, 0

    if preco >= bandas["mais_15"]:
        distancia = abs(bandas["mais_2"] / preco - 1.0) * 100.0
        return "🚨 ACIMA +1,5σ", "+2σ", distancia, 1

    if preco <= bandas["menos_2"]:
        return "🚨 ABAIXO -2σ", "-2σ", 0.0, 0

    if preco <= bandas["menos_15"]:
        distancia = abs(bandas["menos_2"] / preco - 1.0) * 100.0
        return "🚨 ABAIXO -1,5σ", "-2σ", distancia, 1

    distancia_superior = abs(bandas["mais_15"] / preco - 1.0) * 100.0
    distancia_inferior = abs(bandas["menos_15"] / preco - 1.0) * 100.0

    if distancia_superior <= distancia_inferior:
        proxima = "+1,5σ"
        distancia = distancia_superior
    else:
        proxima = "-1,5σ"
        distancia = distancia_inferior

    if (abs(z_score(preco, bandas)) >= 1.25 if bandas.get("modo") in ('Dinâmico','Rolling GARCH') else distancia <= LIMIAR_PROXIMO_PCT):
        return f"🟠 PRÓXIMO {proxima}", proxima, distancia, 2

    return "🟢 NORMAL", proxima, distancia, 3


def calcular_resultado_horizonte(
    preco: float,
    bandas: dict[str, Any] | None,
    erro: str | None,
) -> dict[str, Any]:
    if bandas is None or not np.isfinite(preco) or preco <= 0:
        return {
            "ok": False,
            "bandas": None,
            "status": "⚠️ INDISPONÍVEL",
            "proxima": "—",
            "distancia": np.nan,
            "prioridade": 9,
            "erro": erro or "Bandas indisponíveis.",
        }

    try:
        status, proxima, distancia, prioridade = analisar_status(preco, bandas)
        return {
            "ok": True,
            "bandas": bandas,
            "status": status,
            "proxima": proxima,
            "distancia": distancia,
            "prioridade": prioridade,
            "erro": None,
        }
    except Exception as erro_status:
        return {
            "ok": False,
            "bandas": bandas,
            "status": "⚠️ INDISPONÍVEL",
            "proxima": "—",
            "distancia": np.nan,
            "prioridade": 9,
            "erro": str(erro_status),
        }


def prioridade_geral(
    resultados: dict[str, dict[str, Any]],
) -> tuple[int, float]:
    prioridades = [resultado["prioridade"] for resultado in resultados.values()]
    melhor_prioridade = min(prioridades)

    distancias = [
        resultado["distancia"]
        for resultado in resultados.values()
        if resultado["prioridade"] == melhor_prioridade
        and not pd.isna(resultado["distancia"])
    ]

    melhor_distancia = min(distancias) if distancias else 999999.0
    return melhor_prioridade, melhor_distancia


# ============================================================
# 13. ESTADO DA SESSÃO
# ============================================================

def inicializar_estado() -> None:
    if st.session_state.get("versao_motor") != "3.3":
        for chave in ("radar", "historicos", "precos", "bandas_atuais", "hybrid_rank_atuais", "ativo_selecionado", "diagnosticos", "bandas_brutas", "modo_interface", "versao_motor", "rolling_decisao", "proposta_32", "proposta_33", "pagina_v3"):
            st.session_state.pop(chave, None)
    valores_padrao = {
        "radar": None,
        "historicos": {},
        "precos": {},
        "bandas_atuais": {},
        "hybrid_rank_atuais": {},
        "ativo_selecionado": None,
        "ultimo_update": None,
        "versao_tabela": 0,
        "modo_bandas": "Automático",
        "diagnosticos": {},
        "bandas_brutas": {},
        "versao_motor": "3.3",
    }

    for chave, valor in valores_padrao.items():
        if chave not in st.session_state:
            st.session_state[chave] = valor


# ============================================================
# 14. ATUALIZAÇÃO DO RADAR
# ============================================================

def atualizar_dados():
    historicos={}; precos={}; brutas={}; hibridos={}; diagnosticos={}
    barra=st.progress(0,text='Preparando atualização...'); mensagem=st.empty()
    for i,(codigo,info) in enumerate(ATIVOS.items(),1):
        mensagem.info(f'[{i}/{len(ATIVOS)}] Atualizando {codigo} — {info["nome"]}...')
        erros=[]
        try: hist=baixar_historico_diario(codigo)
        except Exception as e:
            hist=pd.DataFrame(); erros.append(str(e))
        historicos[codigo]=hist
        preco,intervalo,momento=baixar_preco_mais_recente(codigo,hist)
        precos[codigo]=dict(preco=preco,intervalo=intervalo,momento=momento)
        hibridos[codigo]=calcular_hybrid_rank_com_protecao(codigo,hist) if not hist.empty else dict(ok=False,rank=np.nan,percentil=np.nan,erro='Histórico indisponível')
        # Avalia períodos na data da última cotação real, não em data fictícia.
        ref=normalizar_timestamp(momento).normalize() if pd.notna(momento) else agora_local().normalize()
        brutas[codigo]=calcular_bandas_atuais_cacheado(codigo,hist,ref.isoformat()) if not hist.empty else {t:dict(bandas=None,erro='Histórico indisponível') for t in PERIODOS_CALCULO}
        diagnosticos[codigo]=dict(fonte=hist.attrs.get('fonte','Indisponível'),observacoes=len(hist),
            primeira=hist.index.min() if not hist.empty else pd.NaT,ultima=hist.index.max() if not hist.empty else pd.NaT,
            erros=erros+hist.attrs.get('avisos',[]),ajustado=hist.attrs.get('ajustado',False))
        barra.progress(int(i/len(ATIVOS)*100),text=f'Concluído: {codigo}')
    st.session_state.historicos=historicos; st.session_state.precos=precos
    st.session_state.bandas_brutas=brutas; st.session_state.hybrid_rank_atuais=hibridos
    st.session_state.diagnosticos=diagnosticos
    st.session_state.ultimo_update=datetime.now(ZoneInfo(TIMEZONE_LOCAL))
    st.session_state.ativo_selecionado=None
    barra.empty(); mensagem.empty()
    return recalcular_visao()

@st.cache_data(ttl=CACHE_CALCULOS_SEGUNDOS,show_spinner=False,max_entries=100)
def rolling_atual_cache(codigo,hist,hoje):
    hist=hist.loc[hist.index<pd.Timestamp(hoje)].copy();hist.attrs['ticker']=codigo
    resultado={}; cache={}
    selic=selic_cache(hoje)[0] if codigo in SELIC_ETFS else None
    for t in PERIODOS_CALCULO:
        try:
            if hist.empty: raise ValueError('Sem fechamento completo')
            b=rolling_avaliar(hist,hist.index[-1],t,cache,selic,arch_model)
            resultado[t]=dict(bandas=b,erro=None)
        except Exception as e: resultado[t]=dict(bandas=None,erro=str(e))
    return resultado

@st.cache_data(ttl=CACHE_CALCULOS_SEGUNDOS,show_spinner=False,max_entries=30)
def rolling_hist_cache(codigo,hist,inicio,fim,tipos,hoje):
    selic=selic_cache(hoje)[0] if codigo in SELIC_ETFS else None
    hist=hist.loc[hist.index<pd.Timestamp(hoje)].copy();hist.attrs['ticker']=codigo
    return rolling_serie(hist,inicio,fim,tipos,selic,arch_model)

def recalcular_visao():
    linhas=[]; bandas_atuais={}
    for codigo,info in ATIVOS.items():
        p=st.session_state.precos[codigo]; preco=p['preco']; h=st.session_state.hybrid_rank_atuais[codigo]; d=st.session_state.diagnosticos[codigo]
        modo=st.session_state.modo_bandas
        resultados={}
        hist=st.session_state.historicos[codigo]
        qualidade=qualidade_historico(hist,agora_local(),codigo)
        rolling=modo=='Rolling GARCH'
        rb=rolling_atual_cache(codigo,hist,agora_local().normalize().isoformat()) if not hist.empty else {t:dict(bandas=None,erro='Histórico indisponível') for t in PERIODOS_CALCULO}
        br=rb if rolling else st.session_state.bandas_brutas[codigo]
        for t in PERIODOS_CALCULO:
            b=br[t]; erro=b['erro']
            try: vista=b['bandas'] if rolling else bandas_na_data(b['bandas'],p['momento'],modo) if b['bandas'] is not None and pd.notna(p['momento']) else None
            except Exception as e: vista=None; erro=str(e)
            if not rolling and pd.notna(p['momento']) and len(datas_sessoes(p['momento'].normalize()+pd.Timedelta(days=1),agora_local().normalize()))>3:
                vista=None; erro='Cotação defasada em mais de três pregões; sinal suspenso.'
            aval=preco
            if vista is not None:
                if rolling: aval=vista['preco']
                if hist.empty or not qualidade['calendario']:
                    vista=None; erro='Calendário não confirmado; sinal suspenso.'
                elif qualidade.get('eventos_bloco'):
                    vista=None; erro='Salto econômico no bloco de treino; conferir evento corporativo antes do sinal.'
                elif qualidade['atraso']>1 or (rolling and len(sessoes(vista['data_alvo']+pd.Timedelta(days=1),agora_local().normalize()-pd.Timedelta(days=1)))>1):
                    vista=None; erro='Histórico defasado; sinal suspenso.'
                elif not rolling and len(sessoes(vista['data_base']+pd.Timedelta(days=1),p['momento'].normalize()-pd.Timedelta(days=1)).difference(hist.index))>0:
                    vista=None; erro='Lacuna entre âncora e cotação; sinal suspenso.'
                elif not rolling and 'Adj Close' in hist:
                    j=hist.loc[(hist.index>=vista['data_base']) & (hist.index<=p['momento'].normalize())]
                    f=j['Adj Close']/j.Close
                    if len(f)>1 and (f.isna().any() or (f/f.iloc[0]-1).abs().max()>.0001):
                        vista=None; erro='Evento/ajuste na janela; use Rolling GARCH.'
            resultados[t]=calcular_resultado_horizonte(aval,vista,erro)
            resultados[t]['preco_avaliado']=aval
        bandas_atuais[codigo]={t:r['bandas'] for t,r in resultados.items()}
        prioridade,distancia=prioridade_geral(resultados)
        linha={'Ativo':codigo,'Empresa':info['nome'],'Setor':info['setor'],'Moeda':info['moeda'],'Preço atual':preco,
            'Hybrid Rank':h.get('rank',np.nan),'Hybrid Percentil':h.get('percentil',np.nan),'Hybrid Erro':h.get('erro'),
            'Observações':d['observacoes'],'Fonte':d['fonte'],'Data preço':p['momento'],'Modelo':h.get('modelo','—'),
            'Vol 21d':h.get('vol_hibrida_atual_pct_21d',np.nan),'Modo':modo_ativo(codigo,modo),
            '_prioridade':prioridade,'_distancia_ordenacao':distancia}
        for t,r in resultados.items():
            prefix=t.title(); linha.update({prefix+' Banda':r['proxima'],prefix+' Distância':r['distancia'],prefix+' Status':r['status'],prefix+' Erro':r['erro'],prefix+' Z':z_score(r['preco_avaliado'],r['bandas']) if r['ok'] else np.nan})
        zs=[linha[t.title()+' Z'] for t in PERIODOS_CALCULO]
        linha['Opportunity Score']=opportunity_score(zs)
        linha['Opportunity parcial'],linha['Cobertura Opportunity']=opportunity_partial(zs)
        linha['Cobertura histórico']=qualidade['cobertura']
        oc=oportunidade_confiavel(rb,qualidade,codigo)
        linha['Opportunity observado']=linha['Opportunity Score']
        linha['Opportunity Score']=oc['score']
        linha['Opportunity parcial']=oc['piso']
        linha['Cobertura Opportunity']=oc['cobertura']
        linha['Confiança sinal']=oc['confianca']
        linha['Retornos consecutivos']=qualidade.get('continuos',0)
        linha['Eventos a verificar']=len(qualidade.get('eventos_bloco',[]))
        linha['Sinais válidos']=sum(x['Nota'] is not None for x in oc['itens'])
        st.session_state.setdefault('rolling_decisao',{})[codigo]={'bandas':rb,'qualidade':qualidade,'score':oc}
        for t in PERIODOS_CALCULO:
            z=rb[t].get('bandas')
            linha['Rolling '+t.title()+' Z']=z.get('z',np.nan) if z else np.nan

        linha['Data sinal']=next((r['bandas'].get('data_alvo',p['momento']) for r in resultados.values() if r['ok']),pd.NaT)
        linha['Preço sinal']=next((r['preco_avaliado'] for r in resultados.values() if r['ok']),np.nan)
        linhas.append(linha)
    radar=pd.DataFrame(linhas).sort_values(['Opportunity Score','Cobertura Opportunity','Opportunity parcial','Ativo'],ascending=[False,False,False,True],na_position='last').reset_index(drop=True)
    st.session_state.radar=radar; st.session_state.bandas_atuais=bandas_atuais; st.session_state.versao_tabela+=1
    return radar


def limpar_caches_e_atualizar() -> pd.DataFrame:
    baixar_historico_diario.clear()
    cotahist_cache.clear()
    selic_cache.clear()
    calcular_hybrid_rank.clear()
    calcular_bandas_atuais_cacheado.clear()
    calcular_segmentos_historicos_cacheado.clear()
    rolling_atual_cache.clear()
    rolling_hist_cache.clear()
    return atualizar_dados()


# ============================================================
# 15. TABELA DO RADAR
# ============================================================

def classe_status_css(valor: Any) -> str:
    texto = str(valor)
    if "🚨" in texto:
        return "background-color:#fee2e2;color:#991b1b;font-weight:900;"
    if "🟠" in texto:
        return "background-color:#ffedd5;color:#9a3412;font-weight:900;"
    if "🟢" in texto:
        return "background-color:#dcfce7;color:#166534;font-weight:900;"
    return "background-color:#f1f5f9;color:#475569;font-weight:800;"


def preparar_tabela_exibicao(radar: pd.DataFrame) -> pd.DataFrame:
    dados = pd.DataFrame(
        {
            "Ativo": radar["Ativo"],
            "Empresa": radar["Empresa"],
            "Setor": radar["Setor"],
            "Preço atual": [
                formatar_moeda(valor, codigo)
                for valor, codigo in zip(
                    radar["Preço atual"],
                    radar["Ativo"],
                )
            ],
            "HÍBRIDO · Rank": [
                formatar_rank_percentual(valor)
                for valor in radar["Hybrid Rank"]
            ],
            "HÍBRIDO · Percentil": [
                formatar_rank_percentual(valor, incluir_sinal=True)
                for valor in radar["Hybrid Percentil"]
            ],
            "MENSAL · Próxima banda": radar["Mensal Banda"],
            "MENSAL · Distância": [
                formatar_distancia(valor)
                for valor in radar["Mensal Distância"]
            ],
            "MENSAL · Status": radar["Mensal Status"],
            "SEMESTRAL · Próxima banda": radar["Semestral Banda"],
            "SEMESTRAL · Distância": [
                formatar_distancia(valor)
                for valor in radar["Semestral Distância"]
            ],
            "SEMESTRAL · Status": radar["Semestral Status"],
            "ANUAL · Próxima banda": radar["Anual Banda"],
            "ANUAL · Distância": [
                formatar_distancia(valor)
                for valor in radar["Anual Distância"]
            ],
            "ANUAL · Status": radar["Anual Status"],
        }
    )
    for c in ('Observações','Modelo','Modo','Fonte','Data preço'):
        dados[c]=radar[c]
    for c in ('Opportunity Score','Opportunity parcial','Cobertura Opportunity','Preço sinal','Cobertura histórico','Confiança sinal','Retornos consecutivos','Eventos a verificar'): dados[c]=radar[c].round(2)
    dados['Data sinal']=radar['Data sinal']
    dados['Vol. híbrida 21d (%)']=radar['Vol 21d'].round(3)
    for t in PERIODOS_CALCULO:
        dados[t+' · Z']=radar[t.title()+' Z'].round(2)
    for t in PERIODOS_CALCULO:
        dados['Rolling '+t.title()+' Z']=radar['Rolling '+t.title()+' Z'].round(2)
    dados['Sinal para decisão']=radar.apply(lambda r: 'Completo' if pd.notna(r['Opportunity Score']) else ('Parcial' if r['Cobertura Opportunity']>0 else 'Insuficiente'),axis=1)
    dados['Diagnóstico']=radar.apply(lambda r: ' | '.join(str(r[c]) for c in ['Hybrid Erro','Mensal Erro','Semestral Erro','Anual Erro'] if pd.notna(r[c])) or 'OK',axis=1)
    return dados


def estilizar_tabela(dados: pd.DataFrame) -> pd.io.formats.style.Styler:
    colunas_status = [
        "MENSAL · Status",
        "SEMESTRAL · Status",
        "ANUAL · Status",
    ]

    styler = dados.style
    styler = styler.map(classe_status_css, subset=colunas_status)
    styler = styler.set_properties(
        subset=["Ativo", "Preço atual", "HÍBRIDO · Rank", "HÍBRIDO · Percentil"],
        **{"font-weight": "800"},
    )
    styler = styler.set_properties(
        **{
            "text-align": "center",
            "white-space": "nowrap",
        }
    )
    return styler


def extrair_linhas_selecionadas(evento: Any) -> list[int]:
    try:
        return list(evento.selection.rows)
    except Exception:
        try:
            return list(evento["selection"]["rows"])
        except Exception:
            return []


def renderizar_cabecalho() -> None:
    atualizado = st.session_state.ultimo_update
    if atualizado is None:
        texto_atualizacao = "Aguardando a primeira atualização"
    else:
        texto_atualizacao = atualizado.strftime("%d/%m/%Y %H:%M:%S")

    st.markdown(
        f"""
        <div class="garch-header">
            <div class="garch-kicker">GARCH ADAPTATIVO • VISÃO CONSOLIDADA</div>
            <div class="garch-title">
                GARCH RADAR — MENSAL • SEMESTRAL • ANUAL
            </div>
            <div class="garch-subtitle">
                Atualizado em {texto_atualizacao}
                • {len(ATIVOS)} ativos B3 (ETFs e BDR de ETF)
                • Hybrid Rank e Hybrid Percentil
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def renderizar_tabela() -> None:
    radar = st.session_state.radar
    if radar is None or radar.empty:
        st.warning("O radar ainda não possui dados.")
        return

    renderizar_cabecalho()

    coluna_botao, coluna_info = st.columns([1, 4])
    with coluna_botao:
        atualizar = st.button(
            "🔄 ATUALIZAR RADAR",
            type="primary",
            use_container_width=True,
        )
    with coluna_info:
        st.markdown(
            """
            <div class="instruction-box">
                Clique em qualquer linha da tabela para abrir o gráfico detalhado
                do ativo. Ao fechar o gráfico, a tabela volta automaticamente.
            </div>
            """,
            unsafe_allow_html=True,
        )

    if atualizar:
        with st.spinner(
            "Atualizando históricos, preços, Hybrid Rank e bandas GARCH..."
        ):
            limpar_caches_e_atualizar()
        st.rerun()

    selecionar_modo()
    radar=st.session_state.radar
    dados = preparar_tabela_exibicao(radar)
    detalhe=st.toggle('Mostrar tabela técnica completa',value=False,key='radar_detalhe')
    if not detalhe:st.caption('A decisão usa Z móvel, não o Z do calendário. Opportunity parcial é piso de evidência; não é nota completa. Confiança não é probabilidade de lucro.')
    styler = estilizar_tabela(dados) if detalhe else dados[['Ativo','Preço atual','Sinal para decisão','Opportunity Score','Opportunity parcial','Cobertura Opportunity','Rolling Mensal Z','Rolling Semestral Z','Rolling Anual Z','Confiança sinal']]

    evento = st.dataframe(
        styler,
        width="stretch",
        height=min(900, 90 + 35 * len(dados)),
        hide_index=True,
        key=f"radar_tabela_{st.session_state.versao_tabela}",
        on_select="rerun",
        selection_mode="single-row",
        row_height=34,
        column_config={"Ativo":st.column_config.TextColumn(pinned=True),"Cobertura histórico":st.column_config.NumberColumn(format="percent"),"Confiança sinal":st.column_config.NumberColumn(format="percent"),"Cobertura Opportunity":st.column_config.NumberColumn(format="percent"),"Opportunity Score":st.column_config.NumberColumn(format="%.1f"),"Opportunity parcial":st.column_config.NumberColumn(format="%.1f")},
    )

    selecionadas = extrair_linhas_selecionadas(evento)
    if selecionadas:
        posicao = selecionadas[0]
        if 0 <= posicao < len(radar):
            st.session_state.ativo_selecionado = str(
                radar.iloc[posicao]["Ativo"]
            )
            st.rerun()

    st.markdown(
        f"""
        <div class="garch-note">
            <b>Ordenação:</b> Opportunity de decisão usa sempre Rolling e qualidade da amostra; o Z da tabela segue a visualização selecionada. Score parcial é piso sem reponderar lacunas. Z negativo não significa preço justo.
            <br><br>
            <b>Hybrid Rank:</b> posição da volatilidade híbrida atual entre a
            mínima e a máxima de até {JANELA_HYBRID_RANK} observações válidas.
            <br>
            <b>Hybrid Percentil:</b> percentual dessas observações cuja
            volatilidade híbrida ficou abaixo da atual.
            <br>
            A volatilidade híbrida combina {PESO_GARCH_HIBRIDO:.0%} da
            volatilidade prevista pelo modelo indicado para {HORIZONTE_HIBRIDO_DIAS} dias e
            {PESO_REALIZADA_HIBRIDO:.0%} da volatilidade realizada nos últimos
            {HORIZONTE_HIBRIDO_DIAS} dias. O rank histórico GARCH usa parâmetros estimados na amostra atual (descritivo, não sinal histórico causal). É uma proxy baseada no histórico do
            ativo; não é IV Rank nem volatilidade implícita observada nas opções.
            <br><br>
            <b>Mensal:</b> usa informações anteriores ao início do mês, ou âncora posterior identificada se a série for curta.
            <br>
            <b>Semestral:</b> usa, quando possível, informações anteriores a 1º de janeiro ou
            1º de julho.
            <br>
            <b>Anual:</b> usa, quando possível, informações anteriores a 1º de janeiro do ano.
            <br><br>
            <b>ETFs e BDR de ETF da B3:</b> horizontes em pregões da B3.
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander('Diagnóstico completo dos 18 ativos'):
        for codigo in ATIVOS:
            renderizar_diagnostico(codigo)
    st.download_button('Exportar radar completo (CSV)', radar.to_csv(index=False,sep=';',decimal=',').encode('utf-8-sig'), 'radar_etfs.csv','text/csv')
    if ERRO_CALENDARIO_B3:
        with st.expander("Informação sobre o calendário da B3"):
            st.info(
                "O calendário BVMF não pôde ser carregado. O painel está usando "
                "o fallback de segunda a sexta-feira. Detalhes: "
                f"{ERRO_CALENDARIO_B3}"
            )


# ============================================================
# 16. BANDAS HISTÓRICAS DO GRÁFICO
# ============================================================

def listar_inicios_periodos(
    tipo: str,
    data_inicio: Any,
    data_fim: Any,
) -> list[pd.Timestamp]:
    tipo = tipo.upper()
    atual = inicio_periodo(tipo, data_inicio)
    ultimo = inicio_periodo(tipo, data_fim)

    if tipo == "MENSAL":
        passo_meses = 1
    elif tipo == "SEMESTRAL":
        passo_meses = 6
    elif tipo == "ANUAL":
        passo_meses = 12
    else:
        raise ValueError(f"Período desconhecido: {tipo}")

    periodos: list[pd.Timestamp] = []
    while atual <= ultimo:
        periodos.append(atual)
        atual = atual + pd.DateOffset(months=passo_meses)

    return periodos


@st.cache_data(
    ttl=CACHE_CALCULOS_SEGUNDOS,
    show_spinner=False,
    max_entries=100,
)
def calcular_segmentos_historicos_cacheado(
    codigo: str,
    historico: pd.DataFrame,
    data_inicio_iso: str,
    data_fim_iso: str,
    modo: str = "Automático",
) -> tuple[dict[str, dict[str, dict[str, list[Any]]]], list[tuple[str, str, str]]]:
    data_inicio = pd.Timestamp(data_inicio_iso)
    data_fim = pd.Timestamp(data_fim_iso)
    if modo=='Rolling GARCH':
        df,erros=rolling_hist_cache(codigo,historico,data_inicio_iso,data_fim_iso,tuple(PERIODOS_CALCULO),agora_local().normalize().isoformat())
        out={}
        for t in PERIODOS_CALCULO:
            d=df.loc[df.tipo.eq(t)] if not df.empty else df
            out[t]={k:{'x':d.data_alvo.tolist(),'y':d[k].tolist(),'texto':[f'{t} • {m} • n={n}' for m,n in zip(d.modelo,d.n)]} if not d.empty else {'x':[],'y':[],'texto':[]} for k,_,_ in NIVEIS_GRAFICO}
        # Insert None at missing sessions, rather than connecting across failures.
        for t,levels in out.items():
            for k,v in levels.items():
                if not v['x']: continue
                idx=sessoes(data_inicio,data_fim); series=pd.Series(v['y'],index=v['x']).reindex(idx)
                txt=pd.Series(v['texto'],index=v['x']).reindex(idx);v['x']=list(idx); v['y']=series.tolist(); v['texto']=txt.fillna(t).tolist()
        return out,erros


    ajustes_cache: dict[tuple[Any, ...], dict[str, Any]] = {}
    bandas_cache: dict[tuple[Any, ...], dict[str, Any]] = {}
    todos_segmentos: dict[str, dict[str, dict[str, list[Any]]]] = {}
    todos_erros: list[tuple[str, str, str]] = []

    for tipo in PERIODOS_CALCULO:
        segmentos = {
            chave: {"x": [], "y": [], "texto": []}
            for chave, _, _ in NIVEIS_GRAFICO
        }

        inicios = listar_inicios_periodos(tipo, data_inicio, data_fim)

        for periodo_inicio in inicios:
            try:
                bandas = calcular_bandas_periodo(
                    codigo,
                    historico,
                    tipo,
                    periodo_inicio,
                    ajustes_cache,
                    bandas_cache,
                )
            except Exception as erro:
                todos_erros.append(
                    (
                        tipo,
                        rotulo_periodo(tipo, periodo_inicio),
                        str(erro),
                    )
                )
                continue

            efetivo=modo_ativo(codigo,modo)
            x0=max(pd.Timestamp(bandas['data_corte']),data_inicio)
            x1=min(pd.Timestamp(bandas['periodo_fim']),data_fim)
            if x1<x0: continue
            datas=[d for d in bandas['sessoes'] if x0<=d<=x1]
            if not datas: continue
            vistas=[]
            for d in datas:
                try:
                    j=historico.loc[(historico.index>=bandas['data_base'])&(historico.index<=d)]
                    if 'Adj Close' in j:
                        f=j['Adj Close']/j.Close
                        if f.isna().any() or (f/f.iloc[0]-1).abs().max()>.0001:raise ValueError('Evento na janela calendário')
                    vistas.append(bandas_na_data(bandas,d,modo))
                except Exception:
                    vistas.append({k:np.nan for k,_,_ in NIVEIS_GRAFICO}|{'modelo':'indisponível'})
            for chave,nome_nivel,_ in NIVEIS_GRAFICO:
                segmentos[chave]['x'].extend(datas+[None])
                segmentos[chave]['y'].extend([v[chave] for v in vistas]+[None])
                segmentos[chave]['texto'].extend([f"{tipo} • {bandas['rotulo']} • {v['modelo']} • {efetivo} • {nome_nivel} • n={bandas['n']}" for v in vistas]+[None])

        todos_segmentos[tipo] = segmentos

    return todos_segmentos, todos_erros


# ============================================================
# 17. GRÁFICO DETALHADO
# ============================================================

def montar_grafico_dois_anos(
    codigo: str,
) -> tuple[go.Figure, list[tuple[str, str, str]]]:
    if codigo not in st.session_state.historicos or st.session_state.historicos[codigo].empty:
        raise ValueError("O histórico do ativo não está carregado.")
    if codigo not in st.session_state.precos:
        raise ValueError("O preço atual do ativo não está carregado.")

    historico = st.session_state.historicos[codigo]
    preco_atual = float(st.session_state.precos[codigo]["preco"])
    momento_preco = pd.Timestamp(st.session_state.precos[codigo]["momento"])

    agora = agora_local()
    mes_atual = inicio_periodo("MENSAL", agora)
    meses=st.session_state.get("meses_rolling",6) if st.session_state.modo_bandas=="Rolling GARCH" else MESES_GRAFICO
    data_inicio = mes_atual - pd.DateOffset(months=meses - 1)
    data_fim = pd.Timestamp(historico.index.max()).normalize()
    if pd.notna(momento_preco): data_fim=max(data_fim,momento_preco.normalize())
    data_inicio=max(data_inicio,pd.Timestamp(historico.index.min()).normalize())

    historico_visivel = historico.loc[
        (historico.index >= data_inicio)
        & (historico.index <= data_fim + pd.Timedelta(days=1))
    ].copy()

    if historico_visivel.empty:
        raise ValueError("Não existem candles no intervalo do gráfico.")

    segmentos_por_tipo, erros_grafico = calcular_segmentos_historicos_cacheado(
        codigo,
        historico,
        data_inicio.isoformat(),
        data_fim.isoformat(),
        st.session_state.modo_bandas,
    )

    fig = go.Figure()

    if st.session_state.get('tipo_grafico','Candles')=='Linha (fechamento)':
        fig.add_trace(go.Scatter(x=historico_visivel.index,y=historico_visivel.Close,mode='lines',name=codigo,line={'color':'#22c55e','width':2},legendgroup='PRECO'))
    else:
        fig.add_trace(
        go.Candlestick(
            x=historico_visivel.index,
            open=historico_visivel["Open"],
            high=historico_visivel["High"],
            low=historico_visivel["Low"],
            close=historico_visivel["Close"],
            name=codigo,
            increasing_line_color="#16a34a",
            decreasing_line_color="#dc2626",
            legendgroup="PRECO",
            showlegend=True,
        )
    )

    for tipo in PERIODOS_CALCULO:
        estilo = ESTILOS_HORIZONTES[tipo]
        segmentos = segmentos_por_tipo[tipo]

        fig.add_trace(
            go.Scatter(
                x=[None],
                y=[None],
                mode="lines",
                line={
                    "color": estilo["cor_legenda"],
                    "width": max(estilo["width"], 2),
                    "dash": estilo["dash"],
                },
                name=estilo["nome"],
                legendgroup=tipo,
                showlegend=True,
                hoverinfo="skip",
                legendrank=10 + PERIODOS_CALCULO.index(tipo),
                visible=True if st.session_state.modo_bandas!="Rolling GARCH" or tipo==st.session_state.get("bandas_visiveis_32","MENSAL") or st.session_state.get("bandas_visiveis_32")=="TODOS" else "legendonly",
            )
        )

        for chave, nome_nivel, cor in NIVEIS_GRAFICO:
            dados = segmentos[chave]
            if not dados["x"]:
                continue

            fig.add_trace(
                go.Scatter(
                    x=dados["x"],
                    y=dados["y"],
                    text=dados["texto"],
                    mode="lines",
                    line={
                        "color": cor,
                        "width": estilo["width"],
                        "dash": estilo["dash"],
                    },
                    opacity=estilo["opacity"],
                    name=f"{estilo['nome']} {nome_nivel}",
                    legendgroup=tipo,
                    showlegend=False,
                    visible=True if st.session_state.modo_bandas!="Rolling GARCH" or tipo==st.session_state.get("bandas_visiveis_32","MENSAL") or st.session_state.get("bandas_visiveis_32")=="TODOS" else "legendonly",
                    connectgaps=False,
                    hovertemplate=(
                        "%{text}<br>"
                        f"{nome_nivel}: %{{y:,.2f}}"
                        "<extra></extra>"
                    ),
                )
            )

    fig.add_trace(
        go.Scatter(
            x=[momento_preco],
            y=[preco_atual],
            mode="markers+text",
            text=[f"  ATUAL {formatar_moeda(preco_atual, codigo)}"],
            textposition="middle right",
            marker={
                "size": 12,
                "color": "#111827",
                "line": {"color": "#ffffff", "width": 1.5},
            },
            name="Preço atual",
            legendgroup="PRECO",
            showlegend=True,
            hovertemplate=(
                f"{codigo}<br>"
                f"Preço atual: {formatar_moeda(preco_atual, codigo)}<br>"
                f"Momento: {str(momento_preco)}"
                "<extra></extra>"
            ),
        )
    )

    titulo_eixo_y = "Preço (US$)" if moeda_codigo(codigo) == "USD" else "Preço (R$)"

    fig.update_layout(
        title={
            "text": (
                f"<b>{codigo} — {ATIVOS[codigo]['nome']}</b><br>"
                f"<sup>Gráfico diário de {meses} meses"
                " • Bandas mensais, semestrais e anuais"
                f" • Preço atual: {formatar_moeda(preco_atual, codigo)}</sup>"
            ),
            "x": 0.01,
        },
        template="plotly_dark",
        paper_bgcolor="#0f172a", plot_bgcolor="#0f172a", font={"color":"#e2e8f0"},
        height=780,
        margin={"l": 55, "r": 35, "t": 105, "b": 75},
        xaxis_rangeslider_visible=False,
        xaxis_title="Data",
        yaxis_title=titulo_eixo_y,
        hovermode="closest",
        legend={
            "orientation": "h",
            "y": 1.02,
            "x": 0.01,
            "groupclick": "togglegroup",
            "bgcolor": "rgba(15,23,42,.92)",
            "font": {"color":"#e2e8f0"},
            "bordercolor": "rgba(148,163,184,.35)",
            "borderwidth": 1,
        },
        annotations=[
            {
                "x": 0,
                "y": -0.17,
                "xref": "paper",
                "yref": "paper",
                "showarrow": False,
                "xanchor": "left",
                "align": "left",
                "font": {"size": 11, "color": "#64748b"},
                "text": (
                    "<b>Padrão:</b> Mensal = fina/pontilhada • "
                    "Semestral = média/tracejada • Anual = grossa/contínua"
                    "<br><b>Cores:</b> +2σ vermelho • +1,5σ laranja • "
                    "BASE cinza • -1,5σ azul • -2σ roxo"
                    "<br>Clique em Mensal, Semestral ou Anual na legenda "
                    "para ocultar ou exibir o grupo."
                ),
            }
        ],
    )

    configuracao_x: dict[str, Any] = {
        "range": [
            data_inicio,
            max(data_fim, momento_preco) + pd.Timedelta(days=3),
        ],
        "showgrid": True,
        "gridcolor": "rgba(148,163,184,.15)",
    }

    if not eh_cripto(codigo):
        configuracao_x["rangebreaks"] = [{"bounds": ["sat", "mon"]}]

    fig.update_xaxes(**configuracao_x)
    fig.update_yaxes(
        showgrid=True,
        gridcolor="rgba(148,163,184,.15)",
        tickformat=",.2f",
    )

    return fig, erros_grafico


def renderizar_resumo_hibrido(codigo: str) -> None:
    resultado = st.session_state.hybrid_rank_atuais.get(codigo)

    if resultado is None or not resultado.get("ok", False):
        erro = "Dados indisponíveis."
        if resultado is not None:
            erro = resultado.get("erro", erro)
        st.warning(f"Hybrid Rank / Percentil indisponível: {erro}")
        return

    st.caption(f"{resultado.get('modelo','—')} • {resultado.get('n',0)} retornos • Volatilidade absoluta prevista/híbrida de 21 pregões. Rank histórico descritivo, não backtest.")
    if resultado.get("erro"): st.info(resultado["erro"])
    coluna_rank, coluna_percentil = st.columns(2)

    with coluna_rank:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">
                    HYBRID RANK — {resultado['janela']} OBSERVAÇÕES
                </div>
                <div class="metric-value">
                    {formatar_rank_percentual(resultado['rank'])}
                </div>
                <div class="metric-description">
                    Vol. híbrida 21d atual:
                    {numero_ptbr(resultado['vol_hibrida_atual_pct_21d'], 3)}%
                    • mínima:
                    {numero_ptbr(resultado['vol_hibrida_min_pct_21d'], 3)}%
                    • máxima:
                    {numero_ptbr(resultado['vol_hibrida_max_pct_21d'], 3)}%
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with coluna_percentil:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">
                    HYBRID PERCENTIL — {resultado['janela']} OBSERVAÇÕES
                </div>
                <div class="metric-value">
                    {formatar_rank_percentual(resultado['percentil'], True)}
                </div>
                <div class="metric-description">
                    Percentual da janela cuja volatilidade híbrida ficou abaixo
                    do valor híbrido atual.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def renderizar_resumo_bandas(codigo: str) -> None:
    classes = {
        "MENSAL": ("#eff6ff", "#1e3a8a", "#bfdbfe"),
        "SEMESTRAL": ("#f5f3ff", "#5b21b6", "#ddd6fe"),
        "ANUAL": ("#fffbeb", "#92400e", "#fde68a"),
    }

    colunas = st.columns(3)

    for coluna, tipo in zip(colunas, PERIODOS_CALCULO):
        bandas = st.session_state.bandas_atuais.get(codigo, {}).get(tipo)
        fundo, texto, borda = classes[tipo]

        if bandas is None:
            conteudo = (
                '<div style="margin-top:10px;color:#64748b;font-size:12px;">'
                "Dados indisponíveis.</div>"
            )
            rotulo = tipo.title()
        else:
            rotulo = f"{tipo.title()} • {bandas['rotulo']}"
            linhas = "".join(
                f"""
                <div class="band-row">
                    <span>{nome_nivel}</span>
                    <b>{formatar_moeda(bandas[chave], codigo)}</b>
                </div>
                """
                for chave, nome_nivel, _ in NIVEIS_GRAFICO
            )
            conteudo = f"""
                <div style="margin-top:6px;margin-bottom:7px;font-size:12px;font-weight:700;">
                    Volatilidade acumulada: {bandas['vol_pct']:.2f}% • {bandas['modelo']} • n={bandas['n']}<br>
                    {bandas['modo']} • âncora {bandas['data_base']:%d/%m/%Y} • {"Parcial" if bandas['parcial'] else "Móvel" if bandas['modo']=="Rolling GARCH" else "Calendário"}<br>
                    Z: {z_score(bandas.get('preco',st.session_state.precos[codigo]['preco']),bandas):.2f}
                </div>
                {linhas}
            """

        with coluna:
            st.markdown(
                f"""
                <div class="band-card" style="
                    background:{fundo};
                    color:{texto};
                    border:1px solid {borda};
                ">
                    <div class="band-title">{rotulo}</div>
                    {conteudo}
                </div>
                """,
                unsafe_allow_html=True,
            )


def fechar_grafico() -> None:
    st.session_state.ativo_selecionado = None
    st.session_state.versao_tabela += 1
    st.rerun()


def renderizar_grafico(codigo: str) -> None:
    topo_esquerda, topo_direita = st.columns([1, 4])

    with topo_esquerda:
        if st.button(
            "← FECHAR GRÁFICO",
            type="primary",
            use_container_width=True,
        ):
            fechar_grafico()

    with topo_direita:
        st.markdown(
            f"""
            <div class="instruction-box">
                <b>{codigo} — {ATIVOS[codigo]['nome']}</b>
                • Clique em “Fechar gráfico” para retornar à tabela completa.
            </div>
            """,
            unsafe_allow_html=True,
        )

    selecionar_modo()
    with st.expander("Diagnóstico técnico e fontes"):
        renderizar_diagnostico(codigo)
    renderizar_resumo_hibrido(codigo)
    renderizar_resumo_bandas(codigo)
    if st.session_state.modo_bandas=='Rolling GARCH':
        st.selectbox('Meses do gráfico móvel (ajuste diário, custo computacional)',[3,6,12,24],index=1,key='meses_rolling')
        st.caption('Rolling avaliado no último fechamento completo; preço intradiário é apenas referência.')
        st.selectbox('Bandas visíveis inicialmente',['MENSAL','SEMESTRAL','ANUAL','TODOS'],key='bandas_visiveis_32')
    st.radio("Visualização do preço",["Candles","Linha (fechamento)"],key="tipo_grafico",horizontal=True)

    with st.spinner(
        "Calculando ou recuperando as bandas históricas do gráfico..."
    ):
        try:
            figura, erros = montar_grafico_dois_anos(codigo)
            st.plotly_chart(
                figura,
                width="stretch",
                config={
                    "displaylogo": False,
                    "scrollZoom": True,
                    "responsive": True,
                },
            )

            if erros:
                with st.expander(
                    f"Avisos do gráfico ({len(erros)})",
                    expanded=False,
                ):
                    for tipo, periodo, erro in erros:
                        st.write(f"**{tipo} — {periodo}:** {erro}")

        except Exception as erro:
            st.error(f"Não foi possível montar o gráfico: {erro}")

    renderizar_z_historico(codigo)
    if st.button('← FECHAR GRÁFICO',key='fechar_inferior',type='primary',use_container_width=True): fechar_grafico()


def renderizar_z_historico(codigo):
    hist=st.session_state.historicos[codigo]
    if hist.empty:return
    st.subheader('Z-Score histórico e desvio percentual — Rolling GARCH')
    if st.session_state.modo_bandas!='Rolling GARCH':
        st.caption('Selecione Rolling GARCH para calcular as séries móveis; os modos originais permanecem disponíveis.')
        return
    meses=st.session_state.get('meses_rolling',6)
    inicio=max(inicio_periodo('MENSAL',agora_local())-pd.DateOffset(months=meses-1),hist.index.min())
    fim=pd.Timestamp(hist.index.max()).normalize(); p=st.session_state.precos[codigo]['momento']
    if pd.notna(p):fim=max(fim,p.normalize())
    df,erros=rolling_hist_cache(codigo,hist,inicio.isoformat(),fim.isoformat(),tuple(PERIODOS_CALCULO),agora_local().normalize().isoformat())
    if df.empty:st.warning('Sem amostra suficiente para os horizontes móveis.');return
    tipo=st.selectbox('Horizonte do Z-Score',list(PERIODOS_CALCULO),key='z_horizonte')
    d=df.loc[df.tipo.eq(tipo)].sort_values('data_alvo')
    if d.empty:st.info('Horizonte sem previsões válidas.');return
    idx=sessoes(inicio,fim); d=d.set_index('data_alvo').reindex(idx)
    for col,titulo in [('z','Z-Score (desvios-padrão)'),('desvio_pct','Desvio percentual da trajetória (%)')]:
        fig=go.Figure(go.Scatter(x=d.index,y=d[col],mode='lines',name=titulo,connectgaps=False))
        fig.add_hline(y=0,line_dash='dot')
        if col=='z':
            for lim in [-2,-1.5,1.5,2]:fig.add_hline(y=lim,line_dash='dash',line_color='#64748b')
            e=d.loc[d.z<=-1.5];fig.add_scatter(x=e.index,y=e.z,mode='markers',name='Desvio negativo ≤ -1,5',marker=dict(color='#22c55e',size=6))
        fig.update_layout(template='plotly_dark',height=350,title=titulo,margin=dict(l=30,r=20,t=50,b=30));st.plotly_chart(fig,width='stretch')
    st.download_button('Exportar previsões móveis (CSV)',df.to_csv(index=False).encode('utf-8-sig'),f'{codigo}_rolling.csv','text/csv')

def selecionar_modo():
    opcoes=['Automático','Fixo','Dinâmico','Rolling GARCH']
    if st.session_state.modo_bandas not in opcoes: st.session_state.modo_bandas='Automático'
    escolha=st.radio('Metodologia das bandas',opcoes,index=opcoes.index(st.session_state.modo_bandas),horizontal=True,key='modo_interface')
    if escolha!=st.session_state.modo_bandas:
        st.session_state.modo_bandas=escolha; recalcular_visao()
    st.caption('Automático: renda fixa dinâmica; demais ativos fixos. Fixo: volatilidade do período inteiro. Dinâmico: retorno esperado e variância acumulada até a data. Rolling: origens de 21/126/252 pregões, fechamento completo; média zero em ativos voláteis, referência Selic/histórica em RF Brasil. Desvio não é garantia de reversão.')


def renderizar_diagnostico(codigo):
    d=st.session_state.diagnosticos[codigo]; p=st.session_state.precos[codigo]; h=st.session_state.hybrid_rank_atuais[codigo]
    st.write(f"**{codigo}** | {d['observacoes']} candles válidos | {d['fonte']} | Preço: {formatar_moeda(p['preco'],codigo)} ({p['intervalo']}) | Data: {p['momento']}")
    if pd.notna(d['primeira']): st.caption(f"Histórico: {d['primeira']:%d/%m/%Y} a {d['ultima']:%d/%m/%Y}; retorno {'ajustado' if d['ajustado'] else 'bruto'} quando disponível; bandas em preços de negociação; modo calendário pode sofrer eventos.")
    if pd.notna(p['momento']) and (agora_local().normalize()-p['momento'].normalize()).days>4: st.warning('Cotação antiga; não interpretar como preço executável atual.')
    for e in d['erros']+h.get('avisos',[]): st.caption(str(e))
    if h.get('erro'): st.caption('Híbrido: '+str(h['erro']))
    for tipo,b in st.session_state.bandas_brutas[codigo].items():
        if b['erro']: st.caption(f"{tipo}: {b['erro']}")
        else:
            banda=b['bandas']; st.caption(f"{tipo}: {banda['referencia']} | {banda['modelo_fixo']} / {banda['modelo_dinamico']} | n={banda['n']} | {'período parcial' if banda['parcial'] else 'período completo'}")
            for aviso in banda['avisos']: st.caption(aviso)
    q=diagnosticar(st.session_state.historicos[codigo],agora_local())
    st.caption(f"Cobertura observada: {q['cobertura']:.1%}; pregões ausentes: {q['lacunas']}; atraso: {q['atraso']}. Não comprova data de estreia.")
    if st.session_state.modo_bandas=='Rolling GARCH':
        for tipo,registro in st.session_state.get('rolling_decisao',{}).get(codigo,{}).get('bandas',{}).items():
            b=registro.get('bandas')
            if b is None:st.caption(f'{tipo} móvel: {registro.get("erro")}')
            if b is not None:st.caption(f"{tipo} móvel: {b['data_base']:%d/%m/%Y} → {b['data_alvo']:%d/%m/%Y}; {b['modelo']}; {b['base']}; {b['referencia']}")
    if codigo in SELIC_ETFS:
        hist=st.session_state.historicos[codigo]
        if not hist.empty:
            selic,erro=selic_cache(agora_local().normalize().isoformat())
            if erro is None and not selic.empty:
                fech=hist.Close.loc[hist.index < agora_local().normalize()]
                fech=fech.loc[fech.index<=selic.index.max()].tail(22)
                if len(fech)>=2 and fech.index[0]>=selic.index.min():
                    taxas=selic.loc[(selic.index>fech.index[0])&(selic.index<=fech.index[-1])]
                    if not taxas.empty:
                        real=(fech.iloc[-1]/fech.iloc[0]-1)*100; ref=math.expm1(float(taxas.sum())/100)*100
                        st.caption(f'Retorno bruto observado ({fech.index[0]:%d/%m} a {fech.index[-1]:%d/%m}): ETF {real:.3f}% | Selic efetiva {ref:.3f}% | diferença {real-ref:+.3f} p.p. (não é tracking difference oficial).')
        st.caption('Selic usada como referência econômica quando disponível. Deságio/NAV e spread dependem de dados de mercado verificáveis; não inferidos por este radar.')


# ============================================================
# 18. APLICAÇÃO PRINCIPAL
# ============================================================

def render_backtest_ui():
    from backtest import simular, comparar, comparar_pesos_rolling
    st.header('Backtest exploratório — mesmo aporte e execução posterior ao sinal')
    codigo=st.selectbox('ETF',list(ATIVOS),key='bt_ticker');hist=st.session_state.historicos[codigo]
    if hist.empty:st.warning('Histórico indisponível');return
    inicio=st.date_input('Início',value=max(hist.index.min().date(),(agora_local()-pd.DateOffset(years=1)).date()),min_value=hist.index.min().date(),max_value=agora_local().date(),key='bt_inicio')
    modo=st.selectbox('Método',['Rolling GARCH','Automático','Fixo','Dinâmico','Comparar todos','Comparar pesos 3.0 × 3.1'],key='bt_modo')
    aporte=st.number_input('Aporte mensal R$',min_value=1.,value=100.,key='bt_aporte');custo=st.number_input('Custo por compra (bps)',min_value=0.,value=0.,key='bt_custo')
    st.caption('Índice de riqueza ajustado quando disponível (proxy de retorno total); cotas equivalentes fracionárias, caixa sem juros, sem IR. Base bruta identificada quando não há ajuste. Não é recomendação.')
    if st.button('Executar backtest com histórico carregado'):
        try:
            hoje=agora_local().normalize(); selic=selic_cache(hoje.isoformat())[0] if codigo in SELIC_ETFS else None
            funcoes=(calcular_bandas_periodo,bandas_na_data,inicio_periodo,agora_local)
            if modo=='Comparar pesos 3.0 × 3.1':
                res=comparar_pesos_rolling(codigo,hist,str(inicio),aporte,custo,selic,hoje);st.caption('Comparação de pesos dos horizontes do Opportunity, limiar 70; não valida o Decision integral nem usa fundamentos atuais como históricos.')
            elif modo=='Comparar todos':
                res=comparar(codigo,hist,str(inicio),['Rolling GARCH','Automático','Fixo','Dinâmico'],aporte,custo,funcoes,selic,hoje)
            else:res={modo:simular(codigo,hist,str(inicio),modo,aporte,custo,funcoes,selic,hoje)}
            curvas={}; resumo=[]; arquivos=[]
            for m,df in res.items():
                curvas[m]=df.set_index('data').patrimonio_sinal;curvas['Aporte periódico']=df.set_index('data').patrimonio_dca
                resumo.append(dict(Método=m,Início=df.data.iloc[0],Fim=df.data.iloc[-1],Base=df.base.iloc[0],Patrimônio=df.patrimonio_sinal.iloc[-1],DCA=df.patrimonio_dca.iloc[-1],Aportes=df.aporte_acumulado.iloc[-1],Caixa=df.caixa_sinal.iloc[-1],Compras=int(df.compra_sinal.sum()),Sinais_válidos=int(df.get('opportunity',df.z).notna().sum()),Pregões=len(df)))
                arquivos.append(df.assign(metodo=m))
            st.line_chart(pd.DataFrame(curvas));st.dataframe(pd.DataFrame(resumo),width='stretch');st.download_button('Exportar backtest',pd.concat(arquivos).to_csv(index=False).encode('utf-8-sig'),'backtest.csv','text/csv')
        except Exception as e:st.error(str(e))

def main() -> None:
    inicializar_estado()

    ativo = st.session_state.ativo_selecionado

    if ativo:
        renderizar_grafico(ativo)
    else:
        avancado=st.toggle('Modo avançado — indicadores e simulações',key='modo_avancado_32')
        pagina=st.radio('ETF Decision Radar Brasil 3.3',['Montar carteira','Central de Decisão','Radar GARCH','Fundamentos','Decision Radar','Portfólio','Renda fixa','Backtest'],horizontal=True,key='pagina_v3') if avancado else 'Montar carteira'
        hoje=agora_local().normalize()
        if pagina!='Montar carteira' and st.session_state.radar is None:
            renderizar_cabecalho()
            st.info(
                "Primeiro carregamento: o painel baixará os históricos e executará "
                "os cálculos GARCH dos 18 ativos. Esse primeiro processamento pode "
                "levar alguns minutos."
            )
            with st.spinner(
                "Carregando históricos, preços e modelos GARCH pela primeira vez..."
            ):
                atualizar_dados()
            st.rerun()

        if pagina=='Montar carteira':
            from allocation_ui import render_alocacao
            render_alocacao(hoje,limpar_caches_e_atualizar,atualizar_dados)
        elif pagina=='Central de Decisão':render_central(hoje,limpar_caches_e_atualizar)
        elif pagina=='Radar GARCH':renderizar_tabela()
        elif pagina=='Fundamentos':render_fundamentos(hoje)
        elif pagina=='Decision Radar':
            render_decision(hoje)
        elif pagina=='Portfólio':
            render_portfolio_auto(hoje)
            if st.toggle('Planejamento manual e análise avançada (opcional)'):render_portfolio(hoje)
        elif pagina=='Renda fixa':
            render_renda_auto(hoje)
            if st.toggle('Simulador manual avançado (opcional)'):render_comparador(hoje)
        else:render_backtest_ui()


if __name__ == "__main__":
    main()
