# Inventário comparativo de funções e métodos — 3.0 → 3.1

Inclui funções aninhadas, métodos e testes; AST idêntica ignora comentários e formatação. Linhas referem-se às definições do ZIP base e desta versão. O diff registra as alterações textuais; o código completo preserva a lógica.
Contagem total: preservada=146, adaptada=27, nova=76, removida=0.
## app.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `agora_local` | 402–403 | 402–403 | preservada | Ver corpo da função e diff |
| `eh_cripto` | 406–407 | 406–407 | preservada | Ver corpo da função e diff |
| `moeda_codigo` | 410–411 | 410–411 | preservada | Ver corpo da função e diff |
| `ticker_yahoo` | 414–420 | 414–420 | preservada | Ver corpo da função e diff |
| `achatar_colunas` | 423–427 | 423–427 | preservada | Ver corpo da função e diff |
| `normalizar_timestamp` | 430–437 | 430–437 | preservada | Ver corpo da função e diff |
| `numero_ptbr` | 440–446 | 440–446 | preservada | Ver corpo da função e diff |
| `formatar_moeda` | 449–453 | 449–453 | preservada | Ver corpo da função e diff |
| `formatar_distancia` | 456–459 | 456–459 | preservada | Ver corpo da função e diff |
| `formatar_rank_percentual` | 462–466 | 462–466 | preservada | Ver corpo da função e diff |
| `validar_pesos_hibridos` | 469–479 | 469–479 | preservada | Ver corpo da função e diff |
| `cotahist_cache` | 487–492 | 487–492 | preservada | Ver corpo da função e diff |
| `selic_cache` | 495–499 | 495–499 | preservada | Ver corpo da função e diff |
| `baixar_historico_diario` | 502–543 | 502–547 | adaptada | Ver corpo da função e diff |
| `escolher_historico` | — | 550–556 | nova | Prioriza dados aptos e ajustados, sem emendar fontes nem preencher lacunas. |
| `escolher_historico.chave` | — | 552–555 | nova | Ver corpo da função e diff |
| `baixar_preco_mais_recente` | 546–563 | 558–575 | preservada | Ver corpo da função e diff |
| `preparar_retornos_hibrido` | 570–572 | 582–584 | preservada | Ver corpo da função e diff |
| `calcular_volatilidade_realizada_21d` | 575–583 | 587–595 | preservada | Ver corpo da função e diff |
| `calcular_serie_garch_21d` | 586–587 | 598–599 | preservada | Ver corpo da função e diff |
| `calcular_hybrid_rank` | 591–611 | 603–623 | preservada | Ver corpo da função e diff |
| `calcular_hybrid_rank_com_protecao` | 614–638 | 626–650 | preservada | Ver corpo da função e diff |
| `inicio_periodo` | 645–665 | 657–677 | preservada | Ver corpo da função e diff |
| `fim_periodo` | 668–683 | 680–695 | preservada | Ver corpo da função e diff |
| `rotulo_periodo` | 686–700 | 698–712 | preservada | Ver corpo da função e diff |
| `sessoes_b3_no_periodo` | 703–715 | 715–727 | preservada | Ver corpo da função e diff |
| `dias_corridos_no_periodo` | 718–721 | 730–733 | preservada | Ver corpo da função e diff |
| `horizonte_periodo` | 724–731 | 736–743 | preservada | Ver corpo da função e diff |
| `obter_ajuste_garch` | 738–770 | 750–782 | preservada | Ver corpo da função e diff |
| `datas_sessoes` | 773–779 | 785–791 | preservada | Ver corpo da função e diff |
| `modo_ativo` | 781–783 | 793–795 | preservada | Ver corpo da função e diff |
| `bandas_na_data` | 785–792 | 797–804 | preservada | Ver corpo da função e diff |
| `calcular_bandas_periodo` | 794–820 | 806–832 | preservada | Ver corpo da função e diff |
| `calcular_bandas_mes` | 823–837 | 835–849 | preservada | Ver corpo da função e diff |
| `calcular_bandas_semestre` | 840–854 | 852–866 | preservada | Ver corpo da função e diff |
| `calcular_bandas_ano` | 857–871 | 869–883 | preservada | Ver corpo da função e diff |
| `calcular_bandas_atuais_cacheado` | 879–903 | 891–915 | preservada | Ver corpo da função e diff |
| `analisar_status` | 910–941 | 922–953 | preservada | Ver corpo da função e diff |
| `calcular_resultado_horizonte` | 944–980 | 956–992 | preservada | Ver corpo da função e diff |
| `prioridade_geral` | 983–997 | 995–1009 | preservada | Ver corpo da função e diff |
| `inicializar_estado` | 1004–1025 | 1016–1037 | adaptada | Ver corpo da função e diff |
| `atualizar_dados` | 1032–1058 | 1044–1070 | preservada | Ver corpo da função e diff |
| `rolling_atual_cache` | 1061–1071 | 1073–1083 | adaptada | Ver corpo da função e diff |
| `rolling_hist_cache` | 1074–1076 | 1086–1089 | adaptada | Ver corpo da função e diff |
| `recalcular_visao` | 1078–1130 | 1091–1158 | adaptada | Ver corpo da função e diff |
| `limpar_caches_e_atualizar` | 1133–1142 | 1161–1170 | preservada | Ver corpo da função e diff |
| `classe_status_css` | 1149–1157 | 1177–1185 | preservada | Ver corpo da função e diff |
| `preparar_tabela_exibicao` | 1160–1209 | 1188–1237 | adaptada | Ver corpo da função e diff |
| `estilizar_tabela` | 1212–1231 | 1240–1259 | preservada | Ver corpo da função e diff |
| `extrair_linhas_selecionadas` | 1234–1241 | 1262–1269 | preservada | Ver corpo da função e diff |
| `renderizar_cabecalho` | 1244–1266 | 1272–1294 | preservada | Ver corpo da função e diff |
| `renderizar_tabela` | 1269–1367 | 1297–1397 | adaptada | Ver corpo da função e diff |
| `listar_inicios_periodos` | 1374–1397 | 1404–1427 | preservada | Ver corpo da função e diff |
| `calcular_segmentos_historicos_cacheado` | 1405–1485 | 1435–1515 | preservada | Ver corpo da função e diff |
| `montar_grafico_dois_anos` | 1492–1694 | 1522–1724 | preservada | Ver corpo da função e diff |
| `renderizar_resumo_hibrido` | 1697–1751 | 1727–1781 | preservada | Ver corpo da função e diff |
| `renderizar_resumo_bandas` | 1754–1806 | 1784–1836 | preservada | Ver corpo da função e diff |
| `fechar_grafico` | 1809–1812 | 1839–1842 | preservada | Ver corpo da função e diff |
| `renderizar_grafico` | 1815–1873 | 1845–1904 | adaptada | Ver corpo da função e diff |
| `renderizar_z_historico` | 1876–1900 | 1907–1931 | preservada | Ver corpo da função e diff |
| `selecionar_modo` | 1902–1908 | 1933–1939 | preservada | Ver corpo da função e diff |
| `renderizar_diagnostico` | 1911–1940 | 1942–1973 | adaptada | Ver corpo da função e diff |
| `render_backtest_ui` | 1947–1969 | 1980–2004 | adaptada | Ver corpo da função e diff |
| `main` | 1971–2000 | 2006–2040 | adaptada | Ver corpo da função e diff |

## backtest.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `_legacy` | 13–15 | 13–15 | preservada | Ver corpo da função e diff |
| `sinais` | 17–44 | 17–44 | preservada | Ver corpo da função e diff |
| `executar` | 46–64 | 46–64 | preservada | Ver corpo da função e diff |
| `simular` | 66–70 | 66–70 | preservada | Ver corpo da função e diff |
| `comparar` | 72–79 | 72–79 | preservada | Ver corpo da função e diff |
| `comparar_pesos_rolling` | — | 81–104 | nova | Compara pesos dos horizontes, não Decision completo (sem fundamentos point-in-time). |
| `main` | 81–92 | 106–117 | preservada | Ver corpo da função e diff |

## comparador_renda_fixa.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `ir_regressivo` | 8–9 | 8–9 | preservada | Ver corpo da função e diff |
| `ir_lci_lca` | — | 11–15 | nova | PF: Lei 15.588/2026, arts. 36, 38, 40 IV. Nova emissão/integralização. |
| `cdi_real` | 11–21 | 17–27 | preservada | BCB SGS 12 CDI diário % a.d.; intervalos <=4 anos. |
| `saldo` | 23–38 | 29–44 | preservada | Taxas em decimal; taxa_aa é cenário bruto antes de despesas. Sem extrapolar taxa contratada. |
| `equivalente_cdi` | 40–45 | 46–51 | preservada | Ver corpo da função e diff |
| `equivalente_cdi.f` | 43–43 | 49–49 | preservada | Ver corpo da função e diff |

## data_sources.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `calendario_b3` | 8–10 | 8–10 | preservada | Ver corpo da função e diff |
| `sessoes` | 12–15 | 12–15 | preservada | Ver corpo da função e diff |
| `diagnosticar` | 17–26 | 17–26 | adaptada | Ver corpo da função e diff |
| `bloco_contiguo` | 28–38 | 28–38 | preservada | Último bloco de sessões consecutivas; sem comprimir lacunas em GARCH. |
| `base_ajustada` | 40–43 | 40–43 | preservada | Ver corpo da função e diff |
| `liquidez` | 45–58 | 45–58 | preservada | Mediana do giro financeiro observado, não spread nem liquidez garantida. |
| `verificar_eventos` | — | 60–69 | nova | Alerta de salto econômico; não altera preços. Limiares de triagem, não prova de erro. |
| `qualidade_historico` | — | 71–78 | nova | Ver corpo da função e diff |

## decision_ui.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `b3_cache` | 15–17 | 17–19 | preservada | Ver corpo da função e diff |
| `cdi_cache` | 20–20 | 22–22 | preservada | Ver corpo da função e diff |
| `auto_fund_cache` | — | 25–26 | nova | Ver corpo da função e diff |
| `macro_cache` | — | 29–29 | nova | Ver corpo da função e diff |
| `bancos_cache` | — | 32–34 | nova | Ver corpo da função e diff |
| `tesouro_cache` | — | 37–39 | nova | Ver corpo da função e diff |
| `fundamentos` | 22–38 | 41–72 | adaptada | Ver corpo da função e diff |
| `render_fundamentos` | 40–92 | 74–129 | adaptada | Ver corpo da função e diff |
| `render_fundamentos.consultar` | 53–55 | 89–91 | preservada | Ver corpo da função e diff |
| `montar_decision` | 94–107 | 131–152 | adaptada | Ver corpo da função e diff |
| `render_decision` | 109–126 | 154–171 | adaptada | Ver corpo da função e diff |
| `render_portfolio` | 128–190 | 173–235 | preservada | Ver corpo da função e diff |
| `render_comparador` | 192–232 | 237–277 | adaptada | Ver corpo da função e diff |
| `alocacao_estrategica` | — | 282–294 | nova | Política inicial de alocação, não otimização calibrada; restrições conservadoras. |
| `perfil_global` | — | 296–297 | nova | Ver corpo da função e diff |
| `controles_perfil` | — | 299–310 | nova | Ver corpo da função e diff |
| `mostrar_decisao` | — | 312–316 | nova | Ver corpo da função e diff |
| `ranking_auto` | — | 318–324 | nova | Ver corpo da função e diff |
| `render_central` | — | 326–352 | nova | Ver corpo da função e diff |
| `render_portfolio_auto` | — | 354–384 | nova | Ver corpo da função e diff |
| `render_renda_auto` | — | 386–426 | nova | Ver corpo da função e diff |

## etf_fundamentals.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `carregar_evidencias` | 41–67 | 41–67 | preservada | Ver corpo da função e diff |
| `evidencias_oficiais` | 69–75 | 69–75 | preservada | Ver corpo da função e diff |
| `numero_br` | 77–81 | 77–81 | preservada | Ver corpo da função e diff |
| `b3_publico` | 83–97 | 83–97 | preservada | Leitura defensiva do quadro público; se o HTML mudar, devolve erro, não inventa dados. |
| `metricas_mercado` | 99–109 | 99–109 | preservada | Ver corpo da função e diff |
| `analisar` | 111–131 | 111–134 | adaptada | Ver corpo da função e diff |
| `evidencias_nav` | 134–160 | 137–163 | preservada | Importação opcional de série oficial NAV e benchmark TR na mesma moeda/base. |

## etf_scoring.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `fin` | 7–9 | 7–9 | preservada | Ver corpo da função e diff |
| `opportunity_score` | 11–14 | 11–14 | adaptada | 0–100, neutro=50; -3=100, +3=0. Todos os três necessários. |
| `opportunity_partial` | 16–20 | 16–20 | adaptada | Ver corpo da função e diff |
| `quality_score` | 22–28 | 22–28 | preservada | Ver corpo da função e diff |
| `decision_score` | 30–32 | 30–32 | adaptada | Ver corpo da função e diff |
| `escala` | 34–36 | 34–36 | preservada | Ver corpo da função e diff |
| `componentes_objetivos` | 38–44 | 38–44 | preservada | Limites de política propostos, não estatísticas calibradas. Taxa/TE em % a.a. |
| `pesos_categoria` | — | 51–51 | nova | Ver corpo da função e diff |
| `oportunidade_confiavel` | — | 53–75 | nova | Pontuação conservadora: não redistribui peso de horizontes ausentes. |
| `decisao_categoria` | — | 77–79 | nova | Ver corpo da função e diff |
| `qualidade_verificada` | — | 81–96 | nova | Score objetivo complementar, não substitui Quality completo. |

## fontes_automaticas.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `http` | — | 21–25 | nova | Ver corpo da função e diff |
| `norm` | — | 27–27 | nova | Ver corpo da função e diff |
| `num` | — | 28–31 | nova | Ver corpo da função e diff |
| `brnum` | — | 33–39 | nova | Ver corpo da função e diff |
| `descobrir_endpoints` | — | 41–53 | nova | Ver corpo da função e diff |
| `normalizar_banco` | — | 55–71 | nova | Ver corpo da função e diff |
| `consultar_bancos` | — | 73–95 | nova | Ver corpo da função e diff |
| `consultar_bancos.consulta` | — | 77–90 | nova | Ver corpo da função e diff |
| `tesouro_atual` | — | 97–108 | nova | Ver corpo da função e diff |
| `evidencia` | — | 110–110 | nova | Ver corpo da função e diff |
| `ler_cadastro_cvm` | — | 112–133 | nova | Vincula somente por CNPJ exato ou ticker literal na denominação da classe. |
| `ler_diario_cvm` | — | 135–149 | nova | Ver corpo da função e diff |
| `ler_gestora` | — | 151–182 | nova | Somente campos rotulados em tabelas/HTML oficial; nenhuma taxa estimada. |
| `ler_gestora.add` | — | 158–159 | nova | Ver corpo da função e diff |
| `nome_b3` | — | 184–192 | nova | Ver corpo da função e diff |
| `fundamentos_publicos` | — | 194–233 | nova | Ver corpo da função e diff |
| `fundamentos_publicos.job` | — | 197–204 | nova | Ver corpo da função e diff |

## portfolio.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `adequacao` | 9–20 | 9–20 | preservada | Regra qualitativa de adequação proposta; não é suitability nem garantia de perda máxima. |
| `cotas` | 22–30 | 22–30 | preservada | Ver corpo da função e diff |
| `risco_carteira` | 32–45 | 32–47 | adaptada | Ver corpo da função e diff |
| `contribuicao` | 47–52 | 49–54 | preservada | Déficit de classe relativo ao alvo; sem inventar correlação/holdings. |
| `proposta_por_classe` | 55–63 | 57–65 | preservada | Ver corpo da função e diff |
| `overlap_holdings` | 66–84 | 68–86 | preservada | Sobreposição min(pesos) dos ativos finais, mesma competência e cobertura integral. |

## radar_core.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `limpar_ohlc` | 15–31 | 15–31 | preservada | Não preenche preços ausentes, não interpola nem elimina retornos extremos. |
| `retornos_log` | 34–38 | 34–38 | preservada | Ver corpo da função e diff |
| `ajustar_modelo` | 41–78 | 41–78 | preservada | Reescala internamente para evitar problemas numéricos em renda fixa. |
| `prever_variancias` | 81–88 | 81–88 | preservada | Ver corpo da função e diff |
| `serie_previsao_21` | 91–96 | 91–96 | preservada | Ver corpo da função e diff |
| `niveis_bandas` | 99–108 | 99–108 | preservada | Variâncias em %²; média diária em %. t é número de pregões decorridos. |
| `z_score` | 111–113 | 111–113 | preservada | Ver corpo da função e diff |
| `parse_cotahist` | 116–138 | 116–138 | preservada | Layout B3, registro 01, mercado 010, moeda BRL, fator de cotação. |
| `baixar_cotahist` | 141–144 | 141–153 | adaptada | Ver corpo da função e diff |
| `baixar_selic` | 147–160 | 156–169 | preservada | SGS 11: Selic efetiva diária (% a.d.), não a meta anual. |

## renda_fixa_auto.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `macro_atual` | — | 14–22 | nova | Ver corpo da função e diff |
| `taxa_indexada` | — | 24–28 | nova | Ver corpo da função e diff |
| `comparar_bancos` | — | 30–56 | nova | Faixas de prazo não comprovam vencimento. Resultados são referências condicionais. |
| `comparar_etfs` | — | 58–85 | nova | Ver corpo da função e diff |
| `comparar_tesouro` | — | 87–103 | nova | Ver corpo da função e diff |
| `referencia_cdi` | — | 106–110 | nova | Referência matemática de 100% CDI, não oferta de CDB. |

## rolling_garch.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `previsao_origem` | 11–28 | 11–29 | adaptada | Ver corpo da função e diff |
| `avaliar` | 30–48 | 31–50 | adaptada | Ver corpo da função e diff |
| `serie_historica` | 50–59 | 52–61 | preservada | Ver corpo da função e diff |

## test_radar.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `TestRadar.test_bandas_fixas` | 9–12 | 9–12 | preservada | Ver corpo da função e diff |
| `TestRadar.test_bandas_dinamicas` | 13–17 | 13–17 | preservada | Ver corpo da função e diff |
| `TestRadar.test_ancora` | 18–21 | 18–21 | preservada | Ver corpo da função e diff |
| `TestRadar.test_ewma` | 22–27 | 22–27 | preservada | Ver corpo da função e diff |
| `TestRadar.test_curto` | 28–29 | 28–29 | preservada | Ver corpo da função e diff |
| `TestRadar.test_constante` | 30–31 | 30–31 | preservada | Ver corpo da função e diff |
| `TestRadar.test_fallback_convergencia` | 32–36 | 32–36 | preservada | Ver corpo da função e diff |
| `TestRadar.test_fallback_convergencia.falha` | 33–33 | 33–33 | preservada | Ver corpo da função e diff |
| `TestRadar.test_ohlc` | 37–39 | 37–39 | preservada | Ver corpo da função e diff |
| `TestRadar.test_retorno` | 40–43 | 40–43 | preservada | Ver corpo da função e diff |
| `TestRadar.test_cotahist` | 44–49 | 44–49 | preservada | Ver corpo da função e diff |
| `TestRadar.test_universo` | 50–51 | 50–51 | preservada | Ver corpo da função e diff |

## test_radar_v3.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `hist` | 16–20 | 16–20 | preservada | Ver corpo da função e diff |
| `falha` | 22–22 | 22–22 | preservada | Ver corpo da função e diff |
| `TestV3.test_volume_preservado` | 25–25 | 25–25 | preservada | Ver corpo da função e diff |
| `TestV3.test_duplicata_valida_prevalece` | 26–27 | 26–27 | preservada | Ver corpo da função e diff |
| `TestV3.test_lacuna` | 28–29 | 28–29 | preservada | Ver corpo da função e diff |
| `TestV3.test_giro` | 30–31 | 30–31 | preservada | Ver corpo da função e diff |
| `TestV3.test_giro_proxy` | 32–32 | 32–32 | preservada | Ver corpo da função e diff |
| `TestV3.test_rolling_horizontes` | 33–37 | 33–37 | preservada | Ver corpo da função e diff |
| `TestV3.test_causalidade` | 38–40 | 38–40 | preservada | Ver corpo da função e diff |
| `TestV3.test_rolling_evento` | 41–43 | 41–43 | preservada | Ver corpo da função e diff |
| `TestV3.test_rolling_sem_horizonte` | 44–47 | 44–47 | preservada | Ver corpo da função e diff |
| `TestV3.test_rolling_sem_lacuna` | 48–50 | 48–50 | preservada | Ver corpo da função e diff |
| `TestV3.test_serie_historica` | 51–52 | 51–52 | preservada | Ver corpo da função e diff |
| `TestV3.test_score_direcao` | 53–53 | 53–53 | preservada | Ver corpo da função e diff |
| `TestV3.test_score_ausente` | 54–54 | 54–54 | preservada | Ver corpo da função e diff |
| `TestV3.test_qualidade` | 55–57 | 55–57 | preservada | Ver corpo da função e diff |
| `TestV3.test_decision_gate` | 58–58 | 58–58 | adaptada | Ver corpo da função e diff |
| `TestV3.test_cadastro` | 59–59 | 59–59 | preservada | Ver corpo da função e diff |
| `TestV3.test_evidencias_validas` | 60–61 | 60–61 | preservada | Ver corpo da função e diff |
| `TestV3.test_evidencia_invalida` | 62–64 | 62–64 | preservada | Ver corpo da função e diff |
| `TestV3.test_fundamentos_sem_historico` | 65–66 | 65–66 | preservada | Ver corpo da função e diff |
| `TestV3.test_numero_br` | 67–67 | 67–67 | preservada | Ver corpo da função e diff |
| `TestV3.test_nav_tracking` | 68–70 | 68–70 | preservada | Ver corpo da função e diff |
| `TestV3.test_cotas` | 71–72 | 71–72 | preservada | Ver corpo da função e diff |
| `TestV3.test_risco` | 73–74 | 73–74 | preservada | Ver corpo da função e diff |
| `TestV3.test_contribuicao` | 75–75 | 75–75 | preservada | Ver corpo da função e diff |
| `TestV3.test_proposta` | 76–77 | 76–77 | preservada | Ver corpo da função e diff |
| `TestV3.test_overlap` | 78–80 | 78–80 | preservada | Ver corpo da função e diff |
| `TestV3.test_ir_fronteiras` | 81–81 | 81–81 | preservada | Ver corpo da função e diff |
| `TestV3.test_cdb_etf` | 82–84 | 82–84 | preservada | Ver corpo da função e diff |
| `TestV3.test_rolagem` | 85–85 | 85–85 | preservada | Ver corpo da função e diff |
| `TestV3.test_backtest_execucao_posterior` | 86–88 | 86–88 | preservada | Ver corpo da função e diff |
| `TestV3.test_backtest_rolling` | 89–90 | 89–90 | preservada | Ver corpo da função e diff |
| `TestV3.test_original_funcoes` | 91–94 | 91–94 | preservada | Ver corpo da função e diff |
| `Dummy.__enter__` | 100–100 | 100–100 | preservada | Ver corpo da função e diff |
| `Dummy.__exit__` | 101–101 | 101–101 | preservada | Ver corpo da função e diff |
| `Dummy.__getattr__` | 102–102 | 102–102 | preservada | Ver corpo da função e diff |
| `cache_data` | 104–106 | 104–106 | preservada | Ver corpo da função e diff |
| `cache_data.wrap` | 105–105 | 105–105 | preservada | Ver corpo da função e diff |
| `TestIntegracaoMock.test_app_radar_graph_and_fundamentos` | 109–128 | 109–128 | adaptada | Ver corpo da função e diff |

## test_radar_v31.py

| Função | Linhas v3.0 | Linhas v3.1 | Estado | Descrição/documentação |
|---|---:|---:|---|---|
| `zipcsv` | — | 16–19 | nova | Ver corpo da função e diff |
| `item` | — | 21–22 | nova | Ver corpo da função e diff |
| `TestFontes.test_directory` | — | 25–27 | nova | Ver corpo da função e diff |
| `TestFontes.test_banco_proporcao` | — | 28–29 | nova | Ver corpo da função e diff |
| `TestFontes.test_banco_escala_rejeitada` | — | 30–31 | nova | Ver corpo da função e diff |
| `TestFontes.test_banco_incompleto` | — | 32–33 | nova | Ver corpo da função e diff |
| `TestFontes.test_identidade_cvm` | — | 34–36 | nova | Ver corpo da função e diff |
| `TestFontes.test_identidade_b3` | — | 37–38 | nova | Ver corpo da função e diff |
| `TestFontes.test_cvm_sem_soma` | — | 39–40 | nova | Ver corpo da função e diff |
| `TestFontes.test_gestora_taxas_distintas` | — | 41–42 | nova | Ver corpo da função e diff |
| `TestFontes.test_gestora_identidade` | — | 43–43 | nova | Ver corpo da função e diff |
| `TestFontes.test_num_ambiguo` | — | 44–44 | nova | Ver corpo da função e diff |
| `TestFontes.test_tesouro_data` | — | 45–49 | nova | Ver corpo da função e diff |
| `TestDecisao.bandas` | — | 52–52 | nova | Ver corpo da função e diff |
| `TestDecisao.test_pesos` | — | 53–53 | nova | Ver corpo da função e diff |
| `TestDecisao.test_curto_nao_pontua` | — | 54–54 | nova | Ver corpo da função e diff |
| `TestDecisao.test_ewma_penalizado` | — | 55–55 | nova | Ver corpo da função e diff |
| `TestDecisao.test_spread` | — | 56–56 | nova | Ver corpo da função e diff |
| `TestDecisao.test_faltantes_sem_reponderar` | — | 57–58 | nova | Ver corpo da função e diff |
| `TestDecisao.test_quality_piso` | — | 59–60 | nova | Ver corpo da função e diff |
| `TestDecisao.test_anomalia` | — | 61–64 | nova | Ver corpo da função e diff |
| `TestDecisao.test_intraday_nao_oculta_atraso` | — | 65–66 | nova | Ver corpo da função e diff |
| `TestDecisao.test_ausente_classe` | — | 67–68 | nova | Ver corpo da função e diff |
| `TestDecisao.test_risco_anomalia` | — | 69–71 | nova | Ver corpo da função e diff |
| `TestDecisao.test_backtest_sem_anual_confiavel` | — | 72–73 | nova | Ver corpo da função e diff |
| `TestRF.test_lei_transicao` | — | 76–76 | nova | Ver corpo da função e diff |
| `TestRF.test_banco_condicional_e_tributo` | — | 77–78 | nova | Ver corpo da função e diff |
| `TestRF.test_nao_inventa_referencia` | — | 79–79 | nova | Ver corpo da função e diff |
| `TestRF.test_cdi_benchmark` | — | 80–81 | nova | Ver corpo da função e diff |
| `TestRF.test_banco_sem_liquidez` | — | 82–83 | nova | Ver corpo da função e diff |
| `TestRF.test_etf_sem_ir` | — | 84–85 | nova | Ver corpo da função e diff |

