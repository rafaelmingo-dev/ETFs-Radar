# Checkpoint — ETF Decision Radar Brasil 3.1 (17/12/2026)

## Objetivo e preferências acordadas
Rafael quer terminar o radar brasileiro, não começar projeto americano/consultoria agora. Universo 18 originais: LFTB11, LLFT11, LFTS11, B5P211, PACC11, IRFM11, LIQB11, DOLL39, USDB11, DOLA11, GOLD11, GLDX11, IVVB11, GPUS11, NASD11, WRLD11, VWRA11, MUND11. Prioriza crescimento patrimonial, acumulação e facilidade de decisão, capital padrão configurável R$30 mil. ETFs irlandeses diretos somente se disponibilidade individual BTG comprovada. Nenhum incluído sem prova.

Repo existente: `rafaelmingo-dev/ETFs-Radar`, Streamlit `https://etfs-radar.streamlit.app/`, branch main, app.py, Python 3.12. Não criar novo repo. Base ZIP `ETFs-Radar-main (1).zip`. Usuário quer uma entrega integrada, sem idas e vindas ou validações intermediárias desnecessárias. Não excluir funções sem justificar; não inventar dados; revisão por arquivo/linha/função; testes reais quando possíveis e distinção clara entre fixtures e mercado. Anexar ZIP em conversa futura permite retomar sem explicar tudo.

## Evolução
v2: histórico adaptativo, GARCH(2,2)/(1,1)/EWMA, modos fixo/dinâmico, Yahoo+B3, Selic, Hybrid. v3.0: Rolling 21/126/252, gráficos Z/desvio, fundamentos/Decision/portfólio/comparador/backtest; 44 testes. Usuário testou no Streamlit, 18 ativos, mas v3.0 exigia taxas e pesos manuais, cobertura fundamentos 10–20%, ausência de Decision, LFTS11 79,3% de cobertura e Z anual parcial n=21, vol B5P211/IRFM11 suspeitas, erro transferência B3. v3.1: central, coleta pública automática, comparador, carteira automática, confiabilidade, peso 40% GARCH +40% qualidade +10% prazo/risco +10% carteira (Selic 20/40/30/10, RF exterior 35/45/10/10, ordem GARCH/qualidade/prazo/carteira); horizontes 25/35/40. Regras completas no README, auditoria, patch e testes.

## Situação atual
72 testes locais aprovados; execução online não comprovada neste ambiente (DNS, arch/yfinance/streamlit ausentes). OFB disponibiliza estatísticas, não ofertas individuais; taxas futuras são hipóteses explicitadas; não há conexão autenticada BTG. Dados fundamentais parciais; nenhuma nota final artificial. Não há backtest real nem validação econômica dos pesos. Dados faltantes bloqueiam classificação e carteira, sem forçar alocação. Aguardar a execução real do usuário apenas como teste posterior, não como promessa de trabalho em background. Caso algo falhe, usar ZIP desta versão, logs de diagnóstico e capturas da Central, Fundamentos, Renda fixa e Radar. Não reconstruir projeto do zero.

## Expansão futura fora do escopo atual
Projeto separado Portfolio Advisory (consultoria, sem gestão de recursos); dependerá de autorização profissional aplicável, LGPD, dados protegidos e integração de extratos. Não implementado. Não misturar com objetivo atual.
