# Auditoria técnica — GARCH Radar ETFs Brasil v2.0

## Escopo e evidência
Base: código integral anexado pelo usuário (`Texto colado(1).txt`, 2140 linhas). Repositório anterior usado como referência da configuração Streamlit. A revisão compara árvores sintáticas e diff textual; o patch mostra as modificações linha a linha. Não houve exclusão de funções originais: 50 funções originais, 29 mantidas com AST idêntica, 21 modificadas e 8 novas no app. Todos os 18 ativos e seus metadados permanecem idênticos. Código atualizado: 1851 linhas no app, mais módulo quantitativo, testes e backtest.

## Decisões técnicas e riscos residuais
- Dados: Yahoo Finance, segunda tentativa via history, fallback B3 COTAHIST. Apenas dados efetivos recebidos. B3 bruto não ajustado por proventos; fontes não são concatenadas. Sem cobertura não há preço inventado. A fallback só é usada quando Yahoo não fornece histórico utilizável, não garante preenchimento de lacunas. O histórico é limitado a dez anos. Datas e fonte exibidas; sinais suspensos para cotação atrasada mais de três pregões. Candles de hoje excluídos do treino para evitar uso de candle incompleto. Possíveis lacunas e eventos corporativos não são automaticamente reconciliados.
- GARCH: escala numérica, convergência zero, parâmetros e persistência válidos, variâncias positivas. Amostras de 252+ tentam (2,2), 100+ (1,1), fallback EWMA lambda 0,94. 21 retornos é limite técnico de previsão, não de exibição. O modelo continua normal; bandas são desvios modelados, não probabilidades calibradas. Não há garantia de estabilidade de amostra curta.
- Bandas fixas: P0*exp(±k*sigma total). Bandas dinâmicas: P0*exp(mu*t±k*sqrt(soma das variâncias até t)). Retornos logarítmicos em percentuais, variâncias em percentuais ao quadrado; divisão por 100 ao retornar à escala de preço. O centro representa trajetória geométrica, não esperança aritmética corrigida pela variância. Ajuste por período anterior ao início; âncora parcial posterior somente após amostra mínima. GARCH estima volatilidade, não reversão obrigatória. Para renda fixa, drift histórico até 252 retornos. LFTS11/LLFT11 usam proxy Selic efetiva SGS 11 e resíduos se cobertura suficiente. Renda fixa internacional em BRL, sem decomposição cambial. Bandas calculadas independentemente.
- Híbrido: pesos 70/30 e 21 pregões mantidos; até 252 valores históricos, mínimo 20 para rank/percentil. GARCH histórico com parâmetros de toda a amostra: descritivo, inadequado como backtest causal. Volatilidade absoluta e método informados. Rank indefinido se amplitude zero.
- Sinais: mantém ordenação e distância originais, inclui Z-Score. Proximidade de banda dinâmica por |Z| >=1,25 em vez de 1% absoluto para evitar alertas sistemáticos em fundos de baixa volatilidade. Classificação de banda não é recomendação de compra.
- UI: padding responsivo, dois botões de fechar, contraste da legenda, seleção de método, gráfico em linha ou candles, diagnóstico e exportação CSV. Teste visual em tablet depende de publicação.
- Backtest exploratório: preço bruto, aporte idêntico por mês, compra após sinal no fechamento seguinte, DCA comparador, caixa sem juros, sem proventos, impostos ou spread efetivo, custo opcional informado pelo usuário. Não há resultado de mercado validado. Não constitui estratégia comprovada.
- Não implementados: NAV/deságio, bid/ask real, tracking difference oficial, CDI independente, decomposição do câmbio e juros por curva. Não há fonte garantida desses dados para os 18 ativos; comparação Selic observada está disponível. Evita criar números ou rotular proxies como métricas oficiais.

## Inventário completo de funções originais e novas (linhas de origem e destino)
| Função | Original | Novo | Situação |
|---|---:|---:|---|
| `agora_local` | 394–395 | 398–399 | Preservada |
| `eh_cripto` | 398–399 | 402–403 | Preservada |
| `moeda_codigo` | 402–403 | 406–407 | Preservada |
| `ticker_yahoo` | 406–412 | 410–416 | Preservada |
| `achatar_colunas` | 415–419 | 419–423 | Preservada |
| `normalizar_timestamp` | 422–429 | 426–433 | Preservada |
| `numero_ptbr` | 432–438 | 436–442 | Preservada |
| `formatar_moeda` | 441–445 | 445–449 | Preservada |
| `formatar_distancia` | 448–451 | 452–455 | Preservada |
| `formatar_rank_percentual` | 454–458 | 458–462 | Preservada |
| `validar_pesos_hibridos` | 461–471 | 465–475 | Preservada |
| `baixar_historico_diario` | 483–527 | 498–530 | Adaptada |
| `baixar_preco_mais_recente` | 530–563 | 533–550 | Adaptada |
| `preparar_retornos_hibrido` | 570–587 | 557–559 | Adaptada |
| `calcular_volatilidade_realizada_21d` | 590–598 | 562–570 | Preservada |
| `calcular_serie_garch_21d` | 601–633 | 573–574 | Adaptada |
| `calcular_hybrid_rank` | 641–776 | 578–598 | Adaptada |
| `calcular_hybrid_rank_com_protecao` | 779–803 | 601–625 | Adaptada |
| `inicio_periodo` | 810–830 | 632–652 | Preservada |
| `fim_periodo` | 833–848 | 655–670 | Preservada |
| `rotulo_periodo` | 851–865 | 673–687 | Preservada |
| `sessoes_b3_no_periodo` | 868–880 | 690–702 | Preservada |
| `dias_corridos_no_periodo` | 883–886 | 705–708 | Preservada |
| `horizonte_periodo` | 889–896 | 711–718 | Preservada |
| `obter_ajuste_garch` | 903–974 | 725–756 | Adaptada |
| `calcular_bandas_periodo` | 977–1049 | 780–806 | Adaptada |
| `calcular_bandas_mes` | 1052–1066 | 809–823 | Preservada |
| `calcular_bandas_semestre` | 1069–1083 | 826–840 | Preservada |
| `calcular_bandas_ano` | 1086–1100 | 843–857 | Preservada |
| `calcular_bandas_atuais_cacheado` | 1108–1132 | 865–889 | Preservada |
| `analisar_status` | 1139–1170 | 896–927 | Adaptada |
| `calcular_resultado_horizonte` | 1173–1209 | 930–966 | Adaptada |
| `prioridade_geral` | 1212–1226 | 969–983 | Preservada |
| `inicializar_estado` | 1233–1247 | 990–1011 | Adaptada |
| `atualizar_dados` | 1254–1410 | 1018–1044 | Adaptada |
| `limpar_caches_e_atualizar` | 1413–1418 | 1074–1081 | Adaptada |
| `classe_status_css` | 1425–1433 | 1088–1096 | Preservada |
| `preparar_tabela_exibicao` | 1436–1477 | 1099–1146 | Adaptada |
| `estilizar_tabela` | 1480–1499 | 1149–1168 | Preservada |
| `extrair_linhas_selecionadas` | 1502–1509 | 1171–1178 | Preservada |
| `renderizar_cabecalho` | 1512–1534 | 1181–1203 | Adaptada |
| `renderizar_tabela` | 1537–1631 | 1206–1306 | Adaptada |
| `listar_inicios_periodos` | 1638–1661 | 1313–1336 | Preservada |
| `calcular_segmentos_historicos_cacheado` | 1669–1739 | 1344–1401 | Adaptada |
| `montar_grafico_dois_anos` | 1746–1942 | 1408–1609 | Adaptada |
| `renderizar_resumo_hibrido` | 1945–1997 | 1612–1666 | Adaptada |
| `renderizar_resumo_bandas` | 2000–2050 | 1669–1721 | Adaptada |
| `fechar_grafico` | 2053–2056 | 1724–1727 | Preservada |
| `renderizar_grafico` | 2059–2108 | 1730–1784 | Adaptada |
| `main` | 2115–2136 | 1826–1847 | Preservada |
| `cotahist_cache` | — | 483–488 | Nova |
| `selic_cache` | — | 491–495 | Nova |
| `datas_sessoes` | — | 759–765 | Nova |
| `modo_ativo` | — | 767–769 | Nova |
| `bandas_na_data` | — | 771–778 | Nova |
| `recalcular_visao` | — | 1046–1071 | Nova |
| `selecionar_modo` | — | 1787–1792 | Nova |
| `renderizar_diagnostico` | — | 1795–1819 | Nova |

## Módulos complementares

### radar_core.py
- `limpar_ohlc`: linhas 14–29.
- `retornos_log`: linhas 32–37.
- `ajustar_modelo`: linhas 40–77.
- `prever_variancias`: linhas 80–87.
- `serie_previsao_21`: linhas 90–95.
- `niveis_bandas`: linhas 98–107.
- `z_score`: linhas 110–112.
- `parse_cotahist`: linhas 115–133.
- `baixar_cotahist`: linhas 136–139.
- `baixar_selic`: linhas 142–155.

### backtest.py
- `simular`: linhas 14–54.
- `main`: linhas 57–70.

### test_radar.py
- `TestRadar`: linhas 8–51.

## Testes e limitações de execução
Compilação sintática dos quatro módulos: aprovada. Testes unitários: 11/11 aprovados, com fixtures numéricas isoladas (não são cotações de mercado, nunca usadas na aplicação). Não foi possível instalar/executar ARCH, Streamlit ou yfinance no ambiente; requisição de rede ao BCB falhou por DNS. Portanto, não há comprovação de convergência de modelos com os preços atuais, cobertura por ticker, ingestão real do COTAHIST, nem validação visual do Streamlit. O usuário deve verificar diagnóstico e executar backtest real após implantação. A lista de dependências do usuário foi preservada e requests explicitado; não houve resolução completa de dependências neste ambiente.

## Fontes documentais
- B3: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/
- Banco Central SGS 11: https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic
- Layout COTAHIST: https://github.com/desafio-itau/itau-material-adicional/blob/main/layout-cotahist-b3.md

O arquivo ALTERACOES.patch é a evidência textual linha a linha da revisão do app. O arquivo TESTES.txt contém a saída real do teste local.
