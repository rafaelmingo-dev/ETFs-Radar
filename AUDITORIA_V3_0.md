# ETF Decision Radar Brasil 3.0 — auditoria de implementação

Base: `ETFs-Radar-main.zip`, commit b47e75ebdcaa4512211164a56d97efab9dd80841; SHA-256 31e8a9ee9fe7f825f819865b165210789db81aa38993c10ce679ce5f7987066c. Data 17/12/2026. O ZIP original não foi alterado. Esta revisão complementa a auditoria v2 entregue separadamente; não representa homologação em produção.

## Preservação e rastreabilidade

- 18 códigos originais mantidos; nenhum UCITS direto acrescentado sem comprovação individual no BTG.
- 81 definições de topo/métodos de teste da v2: 61 AST idênticas, 20 adaptadas, nenhuma removida. A função auxiliar aninhada fica fora dessa contagem; ver patch. `INVENTARIO_FUNCOES.md` relaciona cada definição antiga e nova e respectivas linhas. Há 88 novas definições nesse mesmo escopo, incluindo testes e auxiliares.
- `test_radar.py`, `.gitignore` e `.streamlit/config.toml` mantidos. Documentação antiga substituída pela documentação atual. O patch anterior malformado é substituído por diff v2→v3 aplicável; o próprio patch é excluído do diff para evitar autorreferência. `ALTERACOES.patch` e o manifesto permitem conferir as demais alterações. A versão v2 permanece no ZIP original.
- Dependências novas: lxml para leitura opcional de tabelas públicas, SciPy para solução numérica de equivalência de renda fixa. Não há conexão com conta bancária, integração de ordens ou consultoria de clientes.

## Tratamento dos 27 achados da auditoria v2

| ID | Implementação e situação residual |
|---|---|
| A01 | Coleta avalia atraso/cobertura, tenta outra fonte, preserva histórico independente. Não confirma cobertura desde a estreia por falta de cadastro universal. Se a limpeza da B3 falhar após obter partes, a coleta ainda pode falhar mesmo havendo candidato Yahoo incompleto. |
| A02 | Calendário BVMF e bloco contíguo; lacuna não é preenchida nem convertida em retorno diário. |
| A03 | Série ajustada quando íntegra; escala no Rolling; bloqueio de mudança de fator no sinal calendário; B3 bruto rotulado. Eventos oficiais completos e vintages não disponíveis. |
| A04 | Data da cotação separada do fechamento completo, frescor do histórico e bloqueio de sinal. |
| A05 | Origem/alvo explícitos no Rolling; teste de invariância a anexação de dados futuros. Cache e relógio original nos modos calendário permanecem parcialmente dependentes da sessão. Não há arquivo point-in-time. |
| A06 | Alertas simétricos preservados; ranking independente por Opportunity direcional e Decision com filtros. |
| A07 | Hybrid original preservado e rotulado retrospectivo; não usado para sinal do backtest. |
| A08 | Validação do modo, finitude, variância, horizonte e parâmetros. Rolling separado. |
| A09 | Volume financeiro, quantidade e negócios preservados. Proxy Yahoo identificado. |
| A10 | Calendário explícito 2000–2040, sem fallback de dias úteis para retornos móveis. Fallback visual legado permanece. |
| A11 | Rolling Selic com cobertura e data anterior à origem; fallback histórico identificado. Não é benchmark contratual oficial nem base arquivada de publicação; modo calendário mantém lógica histórica. |
| A12 | Bandas móveis 21/126/252; preserva os três modos originais e não disfarça saltos legítimos. |
| A13 | Fonte/preço e data separados, sinal Rolling não usa intraday; reconciliação completa de ISIN/escala entre provedores ainda não universal. |
| A14 | Guarda de preço e data do marcador. |
| A15 | Proteções por ativo e diagnóstico; avisos de bibliotecas e falhas de rede ainda não cobertos integralmente. |
| A16 | Mantém validação de convergência e método, mostra amostra; não há calibração empírica de bandas ou teste residual com dados reais. |
| A17 | Cobertura, método, fonte e datas na UI; histórico híbrido é descritivo. |
| A18 | Backtest causal com execução posterior, custos informados e intervalo comum; sem IR, caixa remunerado, lotes reais e eventos completos. |
| A19 | Nenhum ativo externo adicionado; moeda/listagem/calendário/FX externos dependem de confirmação futura. |
| A20 | CLI desacoplada da UI; testes locais e integração simulada. Execução real ARCH/Streamlit/Yahoo pendente. |
| A21 | Patch novo verificável; original mantido no ZIP v2. |
| A22 | Migração de estado e modos existentes; teste simulado. |
| A23 | Seis páginas e gráfico móvel sob demanda, janela padrão de seis meses; confirmação visual em tablet pendente. |
| A24 | Cache, limite de tempo Yahoo, tentativa alternativa; COTAHIST anual continua pesado, sem pipeline incremental completo. |
| A25 | Preserva volume/quantidade/negócios e valida preços antes de deduplicar; tratamento de registro malformado parcial, identidade ISIN universal não implementada. |
| A26 | Ordenação programática de oportunidade numérica; parte da exibição legada mantém strings (ordenação manual pode ser lexicográfica). |
| A27 | Fundamentos, scoring, carteira, comparação de RF, backtest e interface acrescentados. Cobertura documental ainda incompleta e UCITS direto não incluído. |

## Contratos matemáticos e dados

Rolling: para alvo t, origem o=t−H em sessões BVMF, H=21/126/252. Modelo treinado somente até o, previsão da soma das variâncias no horizonte, centro geométrico e Z avaliado em t. Ajuste de escala do preço pela razão de ajuste conhecida no alvo, não retreinamento com o alvo. Previsão GARCH(2,2) com 252+ retornos, GARCH(1,1) com 100+, EWMA com 21+ ou fallback. Nenhuma previsão com histórico insuficiente. O gráfico histórico faz refit por origem e pode consumir tempo. A exclusão conservadora do dia corrente significa que o sinal não é intradiário. Ver `rolling_garch.py`, `data_sources.py`, `radar_core.py` e README para as hipóteses.

Fundamentos: o registro de evidências contém valores encontrados em fontes oficiais e datas, não valores inventados nem cobertura integral. Liquidez de negociação não é spread. Taxa de administração não é automaticamente taxa global. NAV, benchmark e holdings podem ser importados com evidência. Não existe integração automática uniforme CVM/ANBIMA ou composição look-through para todos os ativos. O patrimônio, valuation e outros dados não confirmados permanecem ausentes. Dados informados pelo usuário não são autenticados automaticamente.

Quality completo exige os nove componentes documentados; parcial e cobertura são separados. Quatro rubricas dependem de avaliação documental, não são classificações externas publicadas. Opportunity completo exige os três Z. Decision exige dados completos, qualidade mínima, adequação e carteira-alvo, além de sinal Rolling ajustado. Os pesos/escalas/limiares são hipóteses de implementação, ainda sem validação econômica. Pode não haver nenhum ETF com nota final inicialmente. Isso não é falha de cálculo nem prova de baixa qualidade. Não forçamos recomendação de carteira.

Portfólio: alocação informada pelo usuário, risco histórico em datas comuns, pesos constantes, correlação distinta de sobreposição. Sobreposição exata exige holdings verificáveis. Comparador de renda fixa é cenário com taxas e prazos informados pelo usuário, não consulta de ofertas. Premissas de IR e rolagem no README; IOF de prazo inferior a 30 dias não simulado. Backtest comparativo com aportes equivalentes e compra no fechamento seguinte ao sinal; resultados dependem dos dados baixados em execução. Sem resultado de rentabilidade embutido.

## Validação realizada e pendente

44 testes executados localmente (11 originais, 33 adicionais), log em `TESTES.txt`. O teste de integração usa interfaces simuladas de Streamlit, Yahoo e ARCH e séries de teste; usa Pandas, NumPy, SciPy, Plotly e calendário reais. Fixtures artificiais estão restritas aos testes, não são preços exibidos pelo app. A validação abrange retornos, lacunas, fonte/volume, causalidade e alinhamento Rolling, histórico curto, eventos, sinais, pontuações ausentes, carteira, comparação e backtest, além da integração simulada. Compilação Python e integridade do ZIP verificadas. O patch é verificado em cópia limpa. Ambiente não dispõe de arch, yfinance, streamlit; acesso HTTP direto a B3 e BCB indisponível (DNS). Não houve ajuste ARCH real, consulta real dos 18 históricos, backtest com cotações de mercado ou renderização real do Streamlit. Não se afirma cobertura de todos os dados fundamentais nem que os modelos geram retornos superiores. Primeira validação online deve seguir README. Sem homologação para decisões financeiras automáticas.
