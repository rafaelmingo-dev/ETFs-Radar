# Inventário de funções — comparação v2 → v3

Escopo: definições Python de topo e métodos de classes de teste. Status por comparação AST sem números de linha; o patch apresenta cada linha alterada. Linhas numeradas na versão final.

## app.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `agora_local` | 398–399 | 402–403 | Preservada |
| `eh_cripto` | 402–403 | 406–407 | Preservada |
| `moeda_codigo` | 406–407 | 410–411 | Preservada |
| `ticker_yahoo` | 410–416 | 414–420 | Preservada |
| `achatar_colunas` | 419–423 | 423–427 | Preservada |
| `normalizar_timestamp` | 426–433 | 430–437 | Preservada |
| `numero_ptbr` | 436–442 | 440–446 | Preservada |
| `formatar_moeda` | 445–449 | 449–453 | Preservada |
| `formatar_distancia` | 452–455 | 456–459 | Preservada |
| `formatar_rank_percentual` | 458–462 | 462–466 | Preservada |
| `validar_pesos_hibridos` | 465–475 | 469–479 | Preservada |
| `cotahist_cache` | 483–488 | 487–492 | Preservada |
| `selic_cache` | 491–495 | 495–499 | Preservada |
| `baixar_historico_diario` | 498–530 | 502–543 | Adaptada |
| `baixar_preco_mais_recente` | 533–550 | 546–563 | Preservada |
| `preparar_retornos_hibrido` | 557–559 | 570–572 | Preservada |
| `calcular_volatilidade_realizada_21d` | 562–570 | 575–583 | Preservada |
| `calcular_serie_garch_21d` | 573–574 | 586–587 | Preservada |
| `calcular_hybrid_rank` | 578–598 | 591–611 | Preservada |
| `calcular_hybrid_rank_com_protecao` | 601–625 | 614–638 | Preservada |
| `inicio_periodo` | 632–652 | 645–665 | Preservada |
| `fim_periodo` | 655–670 | 668–683 | Preservada |
| `rotulo_periodo` | 673–687 | 686–700 | Preservada |
| `sessoes_b3_no_periodo` | 690–702 | 703–715 | Preservada |
| `dias_corridos_no_periodo` | 705–708 | 718–721 | Preservada |
| `horizonte_periodo` | 711–718 | 724–731 | Preservada |
| `obter_ajuste_garch` | 725–756 | 738–770 | Adaptada |
| `datas_sessoes` | 759–765 | 773–779 | Preservada |
| `modo_ativo` | 767–769 | 781–783 | Preservada |
| `bandas_na_data` | 771–778 | 785–792 | Preservada |
| `calcular_bandas_periodo` | 780–806 | 794–820 | Preservada |
| `calcular_bandas_mes` | 809–823 | 823–837 | Preservada |
| `calcular_bandas_semestre` | 826–840 | 840–854 | Preservada |
| `calcular_bandas_ano` | 843–857 | 857–871 | Preservada |
| `calcular_bandas_atuais_cacheado` | 865–889 | 879–903 | Preservada |
| `analisar_status` | 896–927 | 910–941 | Adaptada |
| `calcular_resultado_horizonte` | 930–966 | 944–980 | Preservada |
| `prioridade_geral` | 969–983 | 983–997 | Preservada |
| `inicializar_estado` | 990–1011 | 1004–1025 | Adaptada |
| `atualizar_dados` | 1018–1044 | 1032–1058 | Preservada |
| `rolling_atual_cache` | — | 1061–1071 | Nova |
| `rolling_hist_cache` | — | 1074–1076 | Nova |
| `recalcular_visao` | 1046–1071 | 1078–1130 | Adaptada |
| `limpar_caches_e_atualizar` | 1074–1081 | 1133–1142 | Adaptada |
| `classe_status_css` | 1088–1096 | 1149–1157 | Preservada |
| `preparar_tabela_exibicao` | 1099–1146 | 1160–1209 | Adaptada |
| `estilizar_tabela` | 1149–1168 | 1212–1231 | Preservada |
| `extrair_linhas_selecionadas` | 1171–1178 | 1234–1241 | Preservada |
| `renderizar_cabecalho` | 1181–1203 | 1244–1266 | Preservada |
| `renderizar_tabela` | 1206–1306 | 1269–1367 | Adaptada |
| `listar_inicios_periodos` | 1313–1336 | 1374–1397 | Preservada |
| `calcular_segmentos_historicos_cacheado` | 1344–1401 | 1405–1485 | Adaptada |
| `montar_grafico_dois_anos` | 1408–1609 | 1492–1694 | Adaptada |
| `renderizar_resumo_hibrido` | 1612–1666 | 1697–1751 | Preservada |
| `renderizar_resumo_bandas` | 1669–1721 | 1754–1806 | Adaptada |
| `fechar_grafico` | 1724–1727 | 1809–1812 | Preservada |
| `renderizar_grafico` | 1730–1784 | 1815–1873 | Adaptada |
| `renderizar_z_historico` | — | 1876–1900 | Nova |
| `selecionar_modo` | 1787–1792 | 1902–1908 | Adaptada |
| `renderizar_diagnostico` | 1795–1819 | 1911–1940 | Adaptada |
| `render_backtest_ui` | — | 1947–1969 | Nova |
| `main` | 1826–1847 | 1971–2000 | Adaptada |

## backtest.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `_legacy` | — | 13–15 | Nova |
| `sinais` | — | 17–44 | Nova |
| `executar` | — | 46–64 | Nova |
| `simular` | 14–54 | 66–70 | Adaptada |
| `comparar` | — | 72–79 | Nova |
| `main` | 57–70 | 81–92 | Adaptada |

## comparador_renda_fixa.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `ir_regressivo` | — | 8–9 | Nova |
| `cdi_real` | — | 11–21 | Nova |
| `saldo` | — | 23–38 | Nova |
| `equivalente_cdi` | — | 40–45 | Nova |

## data_sources.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `calendario_b3` | — | 8–10 | Nova |
| `sessoes` | — | 12–15 | Nova |
| `diagnosticar` | — | 17–26 | Nova |
| `bloco_contiguo` | — | 28–38 | Nova |
| `base_ajustada` | — | 40–43 | Nova |
| `liquidez` | — | 45–58 | Nova |

## decision_ui.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `b3_cache` | — | 15–17 | Nova |
| `cdi_cache` | — | 20–20 | Nova |
| `fundamentos` | — | 22–38 | Nova |
| `render_fundamentos` | — | 40–92 | Nova |
| `montar_decision` | — | 94–107 | Nova |
| `render_decision` | — | 109–126 | Nova |
| `render_portfolio` | — | 128–190 | Nova |
| `render_comparador` | — | 192–232 | Nova |

## etf_fundamentals.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `carregar_evidencias` | — | 41–67 | Nova |
| `evidencias_oficiais` | — | 69–75 | Nova |
| `numero_br` | — | 77–81 | Nova |
| `b3_publico` | — | 83–97 | Nova |
| `metricas_mercado` | — | 99–109 | Nova |
| `analisar` | — | 111–131 | Nova |
| `evidencias_nav` | — | 134–160 | Nova |

## etf_scoring.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `fin` | — | 7–9 | Nova |
| `opportunity_score` | — | 11–14 | Nova |
| `opportunity_partial` | — | 16–20 | Nova |
| `quality_score` | — | 22–28 | Nova |
| `decision_score` | — | 30–32 | Nova |
| `escala` | — | 34–36 | Nova |
| `componentes_objetivos` | — | 38–44 | Nova |

## portfolio.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `adequacao` | — | 9–20 | Nova |
| `cotas` | — | 22–30 | Nova |
| `risco_carteira` | — | 32–45 | Nova |
| `contribuicao` | — | 47–52 | Nova |
| `proposta_por_classe` | — | 55–63 | Nova |
| `overlap_holdings` | — | 66–84 | Nova |

## radar_core.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `limpar_ohlc` | 14–29 | 15–31 | Adaptada |
| `retornos_log` | 32–37 | 34–38 | Adaptada |
| `ajustar_modelo` | 40–77 | 41–78 | Preservada |
| `prever_variancias` | 80–87 | 81–88 | Preservada |
| `serie_previsao_21` | 90–95 | 91–96 | Preservada |
| `niveis_bandas` | 98–107 | 99–108 | Preservada |
| `z_score` | 110–112 | 111–113 | Preservada |
| `parse_cotahist` | 115–133 | 116–138 | Adaptada |
| `baixar_cotahist` | 136–139 | 141–144 | Preservada |
| `baixar_selic` | 142–155 | 147–160 | Preservada |

## rolling_garch.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `previsao_origem` | — | 11–28 | Nova |
| `avaliar` | — | 30–48 | Nova |
| `serie_historica` | — | 50–59 | Nova |

## test_radar.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `TestRadar.test_bandas_fixas` | 9–12 | 9–12 | Preservada |
| `TestRadar.test_bandas_dinamicas` | 13–17 | 13–17 | Preservada |
| `TestRadar.test_ancora` | 18–21 | 18–21 | Preservada |
| `TestRadar.test_ewma` | 22–27 | 22–27 | Preservada |
| `TestRadar.test_curto` | 28–29 | 28–29 | Preservada |
| `TestRadar.test_constante` | 30–31 | 30–31 | Preservada |
| `TestRadar.test_fallback_convergencia` | 32–36 | 32–36 | Preservada |
| `TestRadar.test_ohlc` | 37–39 | 37–39 | Preservada |
| `TestRadar.test_retorno` | 40–43 | 40–43 | Preservada |
| `TestRadar.test_cotahist` | 44–49 | 44–49 | Preservada |
| `TestRadar.test_universo` | 50–51 | 50–51 | Preservada |

## test_radar_v3.py

| Função | Linhas v2 | Linhas v3 | Status |
|---|---|---|---|
| `hist` | — | 16–20 | Nova |
| `falha` | — | 22–22 | Nova |
| `TestV3.test_volume_preservado` | — | 25–25 | Nova |
| `TestV3.test_duplicata_valida_prevalece` | — | 26–27 | Nova |
| `TestV3.test_lacuna` | — | 28–29 | Nova |
| `TestV3.test_giro` | — | 30–31 | Nova |
| `TestV3.test_giro_proxy` | — | 32–32 | Nova |
| `TestV3.test_rolling_horizontes` | — | 33–37 | Nova |
| `TestV3.test_causalidade` | — | 38–40 | Nova |
| `TestV3.test_rolling_evento` | — | 41–43 | Nova |
| `TestV3.test_rolling_sem_horizonte` | — | 44–47 | Nova |
| `TestV3.test_rolling_sem_lacuna` | — | 48–50 | Nova |
| `TestV3.test_serie_historica` | — | 51–52 | Nova |
| `TestV3.test_score_direcao` | — | 53–53 | Nova |
| `TestV3.test_score_ausente` | — | 54–54 | Nova |
| `TestV3.test_qualidade` | — | 55–57 | Nova |
| `TestV3.test_decision_gate` | — | 58–58 | Nova |
| `TestV3.test_cadastro` | — | 59–59 | Nova |
| `TestV3.test_evidencias_validas` | — | 60–61 | Nova |
| `TestV3.test_evidencia_invalida` | — | 62–64 | Nova |
| `TestV3.test_fundamentos_sem_historico` | — | 65–66 | Nova |
| `TestV3.test_numero_br` | — | 67–67 | Nova |
| `TestV3.test_nav_tracking` | — | 68–70 | Nova |
| `TestV3.test_cotas` | — | 71–72 | Nova |
| `TestV3.test_risco` | — | 73–74 | Nova |
| `TestV3.test_contribuicao` | — | 75–75 | Nova |
| `TestV3.test_proposta` | — | 76–77 | Nova |
| `TestV3.test_overlap` | — | 78–80 | Nova |
| `TestV3.test_ir_fronteiras` | — | 81–81 | Nova |
| `TestV3.test_cdb_etf` | — | 82–84 | Nova |
| `TestV3.test_rolagem` | — | 85–85 | Nova |
| `TestV3.test_backtest_execucao_posterior` | — | 86–88 | Nova |
| `TestV3.test_backtest_rolling` | — | 89–90 | Nova |
| `TestV3.test_original_funcoes` | — | 91–94 | Nova |
| `Dummy.__enter__` | — | 100–100 | Nova |
| `Dummy.__exit__` | — | 101–101 | Nova |
| `Dummy.__getattr__` | — | 102–102 | Nova |
| `cache_data` | — | 104–106 | Nova |
| `TestIntegracaoMock.test_app_radar_graph_and_fundamentos` | — | 109–128 | Nova |

## Totais

| Módulo | Originais | Inalteradas | Adaptadas | Novas |
|---|---:|---:|---:|---:|
| app.py | 58 | 43 | 15 | 4 |
| backtest.py | 2 | 0 | 2 | 4 |
| comparador_renda_fixa.py | 0 | 0 | 0 | 4 |
| data_sources.py | 0 | 0 | 0 | 6 |
| decision_ui.py | 0 | 0 | 0 | 8 |
| etf_fundamentals.py | 0 | 0 | 0 | 7 |
| etf_scoring.py | 0 | 0 | 0 | 7 |
| portfolio.py | 0 | 0 | 0 | 6 |
| radar_core.py | 10 | 7 | 3 | 0 |
| rolling_garch.py | 0 | 0 | 0 | 3 |
| test_radar.py | 11 | 11 | 0 | 0 |
| test_radar_v3.py | 0 | 0 | 0 | 39 |
