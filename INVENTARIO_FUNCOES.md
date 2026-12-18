# Inventário integral de funções — base imediata v3.2 × v3.3

Comparação estrutural AST de todas as funções, métodos, aninhadas e testes. A revisão incremental não é nova homologação das funções preservadas. A descrição é a primeira linha da docstring quando existe. Consulte o código e auditorias anteriores para a implementação integral.

Totais: Alterada: 15, Igual AST: 276, Nova: 54


## allocation_ui.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `gerar_proposta` | 13–60 | 14–61 | Alterada | Um único pipeline com snapshot compartilhado; cálculo por valor de cada classe. |
| `render_alocacao` | 63–153 | 64–177 | Alterada | Consultar código |

## alocacao_final.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `brl` | 18–19 | 18–19 | Igual AST | Consultar código |
| `validar_perfil` | 22–28 | 22–28 | Igual AST | O perfil é entrada, não suitability profissional. Reserva já incluída no capital. |
| `metas_cliente` | 31–35 | 31–35 | Igual AST | Consultar código |
| `distribuir_centavos` | 38–46 | 38–46 | Igual AST | Soma exata em centavos, sem redistribuir classes indisponíveis. |
| `intervalo_decisao` | 49–64 | 49–64 | Igual AST | Limites do score completo: ausentes podem variar de 0 a 100. |
| `intervalo_decisao.intervalo` | 55–60 | 55–60 | Igual AST | Consultar código |
| `preco_recente` | 67–76 | 67–76 | Igual AST | Consultar código |
| `candidatos_etf` | 79–116 | 79–116 | Igual AST | Triagem por piso de evidência, nunca score completo fictício. |
| `renda_compativel` | 119–133 | 119–134 | Alterada | Só concorrem alternativas economicamente comparáveis. Estatísticas bancárias |
| `montar_carteira` | 136–174 | 137–179 | Alterada | Entrega o plano completo em 100% do capital. Não pressupõe execução de referência. |
| `montar_carteira.add` | 142–143 | 147–148 | Igual AST | Consultar código |

## alocacao_multipla.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `cent` | — | 20–21 | Nova | Consultar código |
| `piso_cent` | — | 24–25 | Nova | Consultar código |
| `politica_multipla` | — | 28–32 | Nova | Consultar código |
| `chaves_emissor` | — | 35–41 | Nova | CNPJ raiz e nome canônico: aproximação de identidade, NÃO conglomerado. |
| `chave_indice` | — | 44–47 | Nova | Metadado já documentado; não é uma medição de holdings. |
| `correlacoes_observadas` | — | 50–62 | Nova | Retornos ajustados de blocos consecutivos; ≥60 pares. Ausência fica NaN. |
| `fator_bruto` | — | 65–69 | Nova | Reconstrói saldo bruto aproximado do cenário líquido somente com IR observado. |
| `candidatos_classe` | — | 72–113 | Nova | Normaliza alternativas, mantendo score ETF e saldo comparável em campos separados. |
| `conflito` | — | 116–129 | Nova | Índice idêntico: evita duplicidade; correlação extrema em RV/ouro: filtro de triagem. |
| `capacidade` | — | 132–137 | Nova | Consultar código |
| `melhor_candidato` | — | 140–149 | Nova | ETF: mantém ordem de evidência/GARCH; banco/Tesouro: saldo líquido comparável. |
| `ratear_sobra` | — | 152–167 | Nova | Após ocupar vagas-alvo, redistribui sobra até limites; inteiro e determinístico. |
| `selecionar_classe` | — | 170–215 | Nova | Ocupa parcelas-alvo e, se necessário, redistribui ou acrescenta vagas por limite. |
| `montar_multiplos` | — | 218–249 | Nova | Consultar código |
| `montar_multiplos.add` | — | 223–224 | Nova | Consultar código |

## app.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `agora_local` | 402–403 | 402–403 | Igual AST | Consultar código |
| `eh_cripto` | 406–407 | 406–407 | Igual AST | Consultar código |
| `moeda_codigo` | 410–411 | 410–411 | Igual AST | Consultar código |
| `ticker_yahoo` | 414–420 | 414–420 | Igual AST | Consultar código |
| `achatar_colunas` | 423–427 | 423–427 | Igual AST | Consultar código |
| `normalizar_timestamp` | 430–437 | 430–437 | Igual AST | Consultar código |
| `numero_ptbr` | 440–446 | 440–446 | Igual AST | Consultar código |
| `formatar_moeda` | 449–453 | 449–453 | Igual AST | Consultar código |
| `formatar_distancia` | 456–459 | 456–459 | Igual AST | Consultar código |
| `formatar_rank_percentual` | 462–466 | 462–466 | Igual AST | Consultar código |
| `validar_pesos_hibridos` | 469–479 | 469–479 | Igual AST | Consultar código |
| `cotahist_cache` | 487–492 | 487–492 | Igual AST | Consultar código |
| `selic_cache` | 495–499 | 495–499 | Igual AST | Consultar código |
| `baixar_historico_diario` | 502–547 | 502–547 | Igual AST | Consultar código |
| `escolher_historico` | 550–556 | 550–556 | Igual AST | Prioriza dados aptos e ajustados, sem emendar fontes nem preencher lacunas. |
| `escolher_historico.chave` | 552–555 | 552–555 | Igual AST | Consultar código |
| `baixar_preco_mais_recente` | 558–575 | 558–575 | Igual AST | Consultar código |
| `preparar_retornos_hibrido` | 582–584 | 582–584 | Igual AST | Consultar código |
| `calcular_volatilidade_realizada_21d` | 587–595 | 587–595 | Igual AST | Consultar código |
| `calcular_serie_garch_21d` | 598–599 | 598–599 | Igual AST | Consultar código |
| `calcular_hybrid_rank` | 603–623 | 603–623 | Igual AST | Consultar código |
| `calcular_hybrid_rank_com_protecao` | 626–650 | 626–650 | Igual AST | Consultar código |
| `inicio_periodo` | 657–677 | 657–677 | Igual AST | Consultar código |
| `fim_periodo` | 680–695 | 680–695 | Igual AST | Consultar código |
| `rotulo_periodo` | 698–712 | 698–712 | Igual AST | Consultar código |
| `sessoes_b3_no_periodo` | 715–727 | 715–727 | Igual AST | Consultar código |
| `dias_corridos_no_periodo` | 730–733 | 730–733 | Igual AST | Consultar código |
| `horizonte_periodo` | 736–743 | 736–743 | Igual AST | Consultar código |
| `obter_ajuste_garch` | 750–782 | 750–782 | Igual AST | Consultar código |
| `datas_sessoes` | 785–791 | 785–791 | Igual AST | Consultar código |
| `modo_ativo` | 793–795 | 793–795 | Igual AST | Consultar código |
| `bandas_na_data` | 797–804 | 797–804 | Igual AST | Consultar código |
| `calcular_bandas_periodo` | 806–832 | 806–832 | Igual AST | Consultar código |
| `calcular_bandas_mes` | 835–849 | 835–849 | Igual AST | Consultar código |
| `calcular_bandas_semestre` | 852–866 | 852–866 | Igual AST | Consultar código |
| `calcular_bandas_ano` | 869–883 | 869–883 | Igual AST | Consultar código |
| `calcular_bandas_atuais_cacheado` | 891–915 | 891–915 | Igual AST | Consultar código |
| `analisar_status` | 922–953 | 922–953 | Igual AST | Consultar código |
| `calcular_resultado_horizonte` | 956–992 | 956–992 | Igual AST | Consultar código |
| `prioridade_geral` | 995–1009 | 995–1009 | Igual AST | Consultar código |
| `inicializar_estado` | 1016–1037 | 1016–1037 | Alterada | Consultar código |
| `atualizar_dados` | 1044–1070 | 1044–1070 | Igual AST | Consultar código |
| `rolling_atual_cache` | 1073–1083 | 1073–1083 | Igual AST | Consultar código |
| `rolling_hist_cache` | 1086–1089 | 1086–1089 | Igual AST | Consultar código |
| `recalcular_visao` | 1091–1158 | 1091–1158 | Igual AST | Consultar código |
| `limpar_caches_e_atualizar` | 1161–1170 | 1161–1170 | Igual AST | Consultar código |
| `classe_status_css` | 1177–1185 | 1177–1185 | Igual AST | Consultar código |
| `preparar_tabela_exibicao` | 1188–1240 | 1188–1240 | Igual AST | Consultar código |
| `estilizar_tabela` | 1243–1262 | 1243–1262 | Igual AST | Consultar código |
| `extrair_linhas_selecionadas` | 1265–1272 | 1265–1272 | Igual AST | Consultar código |
| `renderizar_cabecalho` | 1275–1297 | 1275–1297 | Igual AST | Consultar código |
| `renderizar_tabela` | 1300–1401 | 1300–1401 | Igual AST | Consultar código |
| `listar_inicios_periodos` | 1408–1431 | 1408–1431 | Igual AST | Consultar código |
| `calcular_segmentos_historicos_cacheado` | 1439–1519 | 1439–1519 | Igual AST | Consultar código |
| `montar_grafico_dois_anos` | 1526–1730 | 1526–1730 | Igual AST | Consultar código |
| `renderizar_resumo_hibrido` | 1733–1787 | 1733–1787 | Igual AST | Consultar código |
| `renderizar_resumo_bandas` | 1790–1842 | 1790–1842 | Igual AST | Consultar código |
| `fechar_grafico` | 1845–1848 | 1845–1848 | Igual AST | Consultar código |
| `renderizar_grafico` | 1851–1911 | 1851–1911 | Igual AST | Consultar código |
| `renderizar_z_historico` | 1914–1938 | 1914–1938 | Igual AST | Consultar código |
| `selecionar_modo` | 1940–1946 | 1940–1946 | Igual AST | Consultar código |
| `renderizar_diagnostico` | 1949–1980 | 1949–1980 | Igual AST | Consultar código |
| `render_backtest_ui` | 1987–2011 | 1987–2011 | Igual AST | Consultar código |
| `main` | 2013–2051 | 2013–2051 | Alterada | Consultar código |

## backtest.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `_legacy` | 13–15 | 13–15 | Igual AST | Consultar código |
| `sinais` | 17–44 | 17–44 | Igual AST | Consultar código |
| `executar` | 46–64 | 46–64 | Igual AST | Consultar código |
| `simular` | 66–70 | 66–70 | Igual AST | Consultar código |
| `comparar` | 72–79 | 72–79 | Igual AST | Consultar código |
| `comparar_pesos_rolling` | 81–104 | 81–104 | Igual AST | Compara pesos dos horizontes, não Decision completo (sem fundamentos point-in-time). |
| `main` | 106–117 | 106–117 | Igual AST | Consultar código |

## comparador_renda_fixa.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `ir_regressivo` | 8–9 | 8–9 | Igual AST | Consultar código |
| `ir_lci_lca` | 11–15 | 11–15 | Igual AST | PF: Lei 15.588/2026, arts. 36, 38, 40 IV. Nova emissão/integralização. |
| `cdi_real` | 17–27 | 17–27 | Igual AST | BCB SGS 12 CDI diário % a.d.; intervalos <=4 anos. |
| `saldo` | 29–44 | 29–44 | Igual AST | Taxas em decimal; taxa_aa é cenário bruto antes de despesas. Sem extrapolar taxa contratada. |
| `equivalente_cdi` | 46–51 | 46–51 | Igual AST | Consultar código |
| `equivalente_cdi.f` | 49–49 | 49–49 | Igual AST | Consultar código |

## data_sources.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `calendario_b3` | 8–10 | 8–10 | Igual AST | Consultar código |
| `sessoes` | 12–15 | 12–15 | Igual AST | Consultar código |
| `diagnosticar` | 17–26 | 17–26 | Igual AST | Consultar código |
| `bloco_contiguo` | 28–38 | 28–38 | Igual AST | Último bloco de sessões consecutivas; sem comprimir lacunas em GARCH. |
| `base_ajustada` | 40–43 | 40–43 | Igual AST | Consultar código |
| `liquidez` | 45–58 | 45–58 | Igual AST | Mediana do giro financeiro observado, não spread nem liquidez garantida. |
| `verificar_eventos` | 60–69 | 60–69 | Igual AST | Alerta de salto econômico; não altera preços. Limiares de triagem, não prova de erro. |
| `qualidade_historico` | 71–78 | 71–78 | Igual AST | Consultar código |

## decision_ui.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `b3_cache` | 17–19 | 17–19 | Igual AST | Consultar código |
| `cdi_cache` | 22–22 | 22–22 | Igual AST | Consultar código |
| `auto_fund_cache` | 25–26 | 25–26 | Igual AST | Consultar código |
| `macro_cache` | 29–29 | 29–29 | Igual AST | Consultar código |
| `bancos_cache` | 32–34 | 32–34 | Igual AST | Consultar código |
| `tesouro_cache` | 37–39 | 37–39 | Igual AST | Consultar código |
| `fundamentos` | 41–72 | 41–72 | Igual AST | Consultar código |
| `render_fundamentos` | 74–129 | 74–129 | Igual AST | Consultar código |
| `render_fundamentos.consultar` | 89–91 | 89–91 | Igual AST | Consultar código |
| `montar_decision` | 131–152 | 131–152 | Igual AST | Consultar código |
| `render_decision` | 154–171 | 154–171 | Igual AST | Consultar código |
| `render_portfolio` | 173–235 | 173–235 | Igual AST | Consultar código |
| `render_comparador` | 237–277 | 237–277 | Igual AST | Consultar código |
| `alocacao_estrategica` | 282–294 | 282–294 | Igual AST | Política inicial de alocação, não otimização calibrada; restrições conservadoras. |
| `perfil_global` | 296–297 | 296–297 | Igual AST | Consultar código |
| `controles_perfil` | 299–310 | 299–310 | Igual AST | Consultar código |
| `mostrar_decisao` | 312–316 | 312–316 | Igual AST | Consultar código |
| `ranking_auto` | 318–324 | 318–324 | Igual AST | Consultar código |
| `render_central` | 326–352 | 326–352 | Alterada | Consultar código |
| `render_portfolio_auto` | 354–384 | 354–385 | Alterada | Consultar código |
| `render_renda_auto` | 386–426 | 387–427 | Alterada | Consultar código |

## etf_fundamentals.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `carregar_evidencias` | 41–67 | 41–67 | Igual AST | Consultar código |
| `evidencias_oficiais` | 69–75 | 69–75 | Igual AST | Consultar código |
| `numero_br` | 77–81 | 77–81 | Igual AST | Consultar código |
| `b3_publico` | 83–97 | 83–97 | Igual AST | Leitura defensiva do quadro público; se o HTML mudar, devolve erro, não inventa dados. |
| `metricas_mercado` | 99–109 | 99–109 | Igual AST | Consultar código |
| `analisar` | 111–134 | 111–134 | Igual AST | Consultar código |
| `evidencias_nav` | 137–163 | 137–163 | Igual AST | Importação opcional de série oficial NAV e benchmark TR na mesma moeda/base. |

## etf_scoring.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `fin` | 7–9 | 7–9 | Igual AST | Consultar código |
| `opportunity_score` | 11–14 | 11–14 | Igual AST | 0–100, neutro=50; -3=100, +3=0. Todos os três necessários. |
| `opportunity_partial` | 16–20 | 16–20 | Igual AST | Consultar código |
| `quality_score` | 22–28 | 22–28 | Igual AST | Consultar código |
| `decision_score` | 30–32 | 30–32 | Igual AST | Consultar código |
| `escala` | 34–36 | 34–36 | Igual AST | Consultar código |
| `componentes_objetivos` | 38–44 | 38–44 | Igual AST | Limites de política propostos, não estatísticas calibradas. Taxa/TE em % a.a. |
| `pesos_categoria` | 51–51 | 51–51 | Igual AST | Consultar código |
| `oportunidade_confiavel` | 53–75 | 53–75 | Igual AST | Pontuação conservadora: não redistribui peso de horizontes ausentes. |
| `decisao_categoria` | 77–79 | 77–79 | Igual AST | Consultar código |
| `qualidade_verificada` | 81–96 | 81–96 | Igual AST | Score objetivo complementar, não substitui Quality completo. |

## fontes_automaticas.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `http` | 21–25 | 21–25 | Igual AST | Consultar código |
| `norm` | 27–27 | 27–27 | Igual AST | Consultar código |
| `num` | 28–31 | 28–31 | Igual AST | Consultar código |
| `brnum` | 33–39 | 33–39 | Igual AST | Consultar código |
| `descobrir_endpoints` | 41–53 | 41–53 | Igual AST | Consultar código |
| `normalizar_banco` | 55–71 | 55–71 | Alterada | Consultar código |
| `consultar_bancos` | 73–95 | 73–95 | Igual AST | Consultar código |
| `consultar_bancos.consulta` | 77–90 | 77–90 | Igual AST | Consultar código |
| `tesouro_atual` | 97–108 | 97–108 | Igual AST | Consultar código |
| `evidencia` | 110–110 | 110–110 | Igual AST | Consultar código |
| `ler_cadastro_cvm` | 112–133 | 112–133 | Igual AST | Vincula somente por CNPJ exato ou ticker literal na denominação da classe. |
| `ler_diario_cvm` | 135–149 | 135–149 | Igual AST | Consultar código |
| `ler_gestora` | 151–182 | 151–182 | Igual AST | Somente campos rotulados em tabelas/HTML oficial; nenhuma taxa estimada. |
| `ler_gestora.add` | 158–159 | 158–159 | Igual AST | Consultar código |
| `nome_b3` | 184–192 | 184–192 | Igual AST | Consultar código |
| `fundamentos_publicos` | 194–233 | 194–233 | Igual AST | Consultar código |
| `fundamentos_publicos.job` | 197–204 | 197–204 | Igual AST | Consultar código |

## portfolio.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `adequacao` | 9–20 | 9–20 | Igual AST | Regra qualitativa de adequação proposta; não é suitability nem garantia de perda máxima. |
| `cotas` | 22–30 | 22–30 | Igual AST | Consultar código |
| `risco_carteira` | 32–47 | 32–47 | Igual AST | Consultar código |
| `contribuicao` | 49–54 | 49–54 | Igual AST | Déficit de classe relativo ao alvo; sem inventar correlação/holdings. |
| `proposta_por_classe` | 57–65 | 57–65 | Igual AST | Consultar código |
| `overlap_holdings` | 68–86 | 68–86 | Igual AST | Sobreposição min(pesos) dos ativos finais, mesma competência e cobertura integral. |

## radar_core.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `limpar_ohlc` | 15–31 | 15–31 | Igual AST | Não preenche preços ausentes, não interpola nem elimina retornos extremos. |
| `retornos_log` | 34–38 | 34–38 | Igual AST | Consultar código |
| `ajustar_modelo` | 41–78 | 41–78 | Igual AST | Reescala internamente para evitar problemas numéricos em renda fixa. |
| `prever_variancias` | 81–88 | 81–88 | Igual AST | Consultar código |
| `serie_previsao_21` | 91–96 | 91–96 | Igual AST | Consultar código |
| `niveis_bandas` | 99–108 | 99–108 | Igual AST | Variâncias em %²; média diária em %. t é número de pregões decorridos. |
| `z_score` | 111–113 | 111–113 | Igual AST | Consultar código |
| `parse_cotahist` | 116–138 | 116–138 | Igual AST | Layout B3, registro 01, mercado 010, moeda BRL, fator de cotação. |
| `baixar_cotahist` | 141–153 | 141–153 | Igual AST | Consultar código |
| `baixar_selic` | 156–169 | 156–169 | Igual AST | SGS 11: Selic efetiva diária (% a.d.), não a meta anual. |

## renda_fixa_auto.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `macro_atual` | 14–22 | 14–31 | Alterada | Consultar código |
| `taxa_indexada` | 24–28 | 33–38 | Alterada | Consultar código |
| `comparar_bancos` | 30–56 | 40–66 | Alterada | Faixas de prazo não comprovam vencimento. Resultados são referências condicionais. |
| `comparar_etfs` | 58–85 | 68–95 | Igual AST | Consultar código |
| `comparar_tesouro` | 87–103 | 97–117 | Alterada | Consultar código |
| `referencia_cdi` | 106–110 | 120–124 | Igual AST | Referência matemática de 100% CDI, não oferta de CDB. |

## rolling_garch.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `previsao_origem` | 11–35 | 11–35 | Igual AST | Consultar código |
| `avaliar` | 37–57 | 37–57 | Igual AST | Consultar código |
| `serie_historica` | 59–68 | 59–68 | Igual AST | Consultar código |

## test_radar.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `TestRadar.test_bandas_fixas` | 9–12 | 9–12 | Igual AST | Consultar código |
| `TestRadar.test_bandas_dinamicas` | 13–17 | 13–17 | Igual AST | Consultar código |
| `TestRadar.test_ancora` | 18–21 | 18–21 | Igual AST | Consultar código |
| `TestRadar.test_ewma` | 22–27 | 22–27 | Igual AST | Consultar código |
| `TestRadar.test_curto` | 28–29 | 28–29 | Igual AST | Consultar código |
| `TestRadar.test_constante` | 30–31 | 30–31 | Igual AST | Consultar código |
| `TestRadar.test_fallback_convergencia` | 32–36 | 32–36 | Igual AST | Consultar código |
| `TestRadar.test_fallback_convergencia.falha` | 33–33 | 33–33 | Igual AST | Consultar código |
| `TestRadar.test_ohlc` | 37–39 | 37–39 | Igual AST | Consultar código |
| `TestRadar.test_retorno` | 40–43 | 40–43 | Igual AST | Consultar código |
| `TestRadar.test_cotahist` | 44–49 | 44–49 | Igual AST | Consultar código |
| `TestRadar.test_universo` | 50–51 | 50–51 | Igual AST | Consultar código |

## test_radar_v3.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `hist` | 16–20 | 16–20 | Igual AST | Consultar código |
| `falha` | 22–22 | 22–22 | Igual AST | Consultar código |
| `TestV3.test_volume_preservado` | 25–25 | 25–25 | Igual AST | Consultar código |
| `TestV3.test_duplicata_valida_prevalece` | 26–27 | 26–27 | Igual AST | Consultar código |
| `TestV3.test_lacuna` | 28–29 | 28–29 | Igual AST | Consultar código |
| `TestV3.test_giro` | 30–31 | 30–31 | Igual AST | Consultar código |
| `TestV3.test_giro_proxy` | 32–32 | 32–32 | Igual AST | Consultar código |
| `TestV3.test_rolling_horizontes` | 33–37 | 33–37 | Igual AST | Consultar código |
| `TestV3.test_causalidade` | 38–40 | 38–40 | Igual AST | Consultar código |
| `TestV3.test_rolling_evento` | 41–43 | 41–43 | Igual AST | Consultar código |
| `TestV3.test_rolling_sem_horizonte` | 44–47 | 44–47 | Igual AST | Consultar código |
| `TestV3.test_rolling_sem_lacuna` | 48–50 | 48–50 | Igual AST | Consultar código |
| `TestV3.test_serie_historica` | 51–52 | 51–52 | Igual AST | Consultar código |
| `TestV3.test_score_direcao` | 53–53 | 53–53 | Igual AST | Consultar código |
| `TestV3.test_score_ausente` | 54–54 | 54–54 | Igual AST | Consultar código |
| `TestV3.test_qualidade` | 55–57 | 55–57 | Igual AST | Consultar código |
| `TestV3.test_decision_gate` | 58–58 | 58–58 | Igual AST | Consultar código |
| `TestV3.test_cadastro` | 59–59 | 59–59 | Igual AST | Consultar código |
| `TestV3.test_evidencias_validas` | 60–61 | 60–61 | Igual AST | Consultar código |
| `TestV3.test_evidencia_invalida` | 62–64 | 62–64 | Igual AST | Consultar código |
| `TestV3.test_fundamentos_sem_historico` | 65–66 | 65–66 | Igual AST | Consultar código |
| `TestV3.test_numero_br` | 67–67 | 67–67 | Igual AST | Consultar código |
| `TestV3.test_nav_tracking` | 68–70 | 68–70 | Igual AST | Consultar código |
| `TestV3.test_cotas` | 71–72 | 71–72 | Igual AST | Consultar código |
| `TestV3.test_risco` | 73–74 | 73–74 | Igual AST | Consultar código |
| `TestV3.test_contribuicao` | 75–75 | 75–75 | Igual AST | Consultar código |
| `TestV3.test_proposta` | 76–77 | 76–77 | Igual AST | Consultar código |
| `TestV3.test_overlap` | 78–80 | 78–80 | Igual AST | Consultar código |
| `TestV3.test_ir_fronteiras` | 81–81 | 81–81 | Igual AST | Consultar código |
| `TestV3.test_cdb_etf` | 82–84 | 82–84 | Igual AST | Consultar código |
| `TestV3.test_rolagem` | 85–85 | 85–85 | Igual AST | Consultar código |
| `TestV3.test_backtest_execucao_posterior` | 86–88 | 86–88 | Igual AST | Consultar código |
| `TestV3.test_backtest_rolling` | 89–90 | 89–90 | Igual AST | Consultar código |
| `TestV3.test_original_funcoes` | 91–94 | 91–94 | Igual AST | Consultar código |
| `Dummy.__enter__` | 100–100 | 100–100 | Igual AST | Consultar código |
| `Dummy.__exit__` | 101–101 | 101–101 | Igual AST | Consultar código |
| `Dummy.__getattr__` | 102–102 | 102–102 | Igual AST | Consultar código |
| `cache_data` | 104–106 | 104–106 | Igual AST | Consultar código |
| `cache_data.wrap` | 105–105 | 105–105 | Igual AST | Consultar código |
| `TestIntegracaoMock.test_app_radar_graph_and_fundamentos` | 109–128 | 109–128 | Alterada | Consultar código |

## test_radar_v31.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `zipcsv` | 16–19 | 16–19 | Igual AST | Consultar código |
| `item` | 21–22 | 21–22 | Igual AST | Consultar código |
| `TestFontes.test_directory` | 25–27 | 25–27 | Igual AST | Consultar código |
| `TestFontes.test_banco_proporcao` | 28–29 | 28–29 | Igual AST | Consultar código |
| `TestFontes.test_banco_escala_rejeitada` | 30–31 | 30–31 | Igual AST | Consultar código |
| `TestFontes.test_banco_incompleto` | 32–33 | 32–33 | Igual AST | Consultar código |
| `TestFontes.test_identidade_cvm` | 34–36 | 34–36 | Igual AST | Consultar código |
| `TestFontes.test_identidade_b3` | 37–38 | 37–38 | Igual AST | Consultar código |
| `TestFontes.test_cvm_sem_soma` | 39–40 | 39–40 | Igual AST | Consultar código |
| `TestFontes.test_gestora_taxas_distintas` | 41–42 | 41–42 | Igual AST | Consultar código |
| `TestFontes.test_gestora_identidade` | 43–43 | 43–43 | Igual AST | Consultar código |
| `TestFontes.test_num_ambiguo` | 44–44 | 44–44 | Igual AST | Consultar código |
| `TestFontes.test_tesouro_data` | 45–49 | 45–49 | Igual AST | Consultar código |
| `TestDecisao.bandas` | 52–52 | 52–52 | Igual AST | Consultar código |
| `TestDecisao.test_pesos` | 53–53 | 53–53 | Igual AST | Consultar código |
| `TestDecisao.test_curto_nao_pontua` | 54–54 | 54–54 | Igual AST | Consultar código |
| `TestDecisao.test_ewma_penalizado` | 55–55 | 55–55 | Igual AST | Consultar código |
| `TestDecisao.test_spread` | 56–56 | 56–56 | Igual AST | Consultar código |
| `TestDecisao.test_faltantes_sem_reponderar` | 57–58 | 57–58 | Igual AST | Consultar código |
| `TestDecisao.test_quality_piso` | 59–60 | 59–60 | Igual AST | Consultar código |
| `TestDecisao.test_anomalia` | 61–64 | 61–64 | Igual AST | Consultar código |
| `TestDecisao.test_intraday_nao_oculta_atraso` | 65–66 | 65–66 | Igual AST | Consultar código |
| `TestDecisao.test_ausente_classe` | 67–68 | 67–68 | Igual AST | Consultar código |
| `TestDecisao.test_risco_anomalia` | 69–71 | 69–71 | Igual AST | Consultar código |
| `TestDecisao.test_backtest_sem_anual_confiavel` | 72–73 | 72–73 | Igual AST | Consultar código |
| `TestRF.test_lei_transicao` | 76–76 | 76–76 | Igual AST | Consultar código |
| `TestRF.test_banco_condicional_e_tributo` | 77–78 | 77–78 | Igual AST | Consultar código |
| `TestRF.test_nao_inventa_referencia` | 79–79 | 79–79 | Igual AST | Consultar código |
| `TestRF.test_cdi_benchmark` | 80–81 | 80–81 | Igual AST | Consultar código |
| `TestRF.test_banco_sem_liquidez` | 82–83 | 82–83 | Igual AST | Consultar código |
| `TestRF.test_etf_sem_ir` | 84–85 | 84–85 | Igual AST | Consultar código |

## test_radar_v32.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `dados` | 14–21 | 14–21 | Igual AST | Consultar código |
| `ref` | 23–24 | 23–24 | Igual AST | Consultar código |
| `TestAlocacao32.test_centavos` | 27–27 | 27–27 | Igual AST | Consultar código |
| `TestAlocacao32.test_meta_invalida` | 28–29 | 28–29 | Igual AST | Consultar código |
| `TestAlocacao32.test_perfil` | 30–31 | 30–31 | Igual AST | Consultar código |
| `TestAlocacao32.test_diaria` | 32–32 | 32–32 | Igual AST | Consultar código |
| `TestAlocacao32.test_renda_periodica` | 33–33 | 33–33 | Igual AST | Consultar código |
| `TestAlocacao32.test_piso_teto` | 34–35 | 34–35 | Igual AST | Consultar código |
| `TestAlocacao32.test_peso_garch` | 36–37 | 36–37 | Igual AST | Consultar código |
| `TestAlocacao32.test_peso_selic` | 38–39 | 38–39 | Igual AST | Consultar código |
| `TestAlocacao32.test_parcial_nao_automatico` | 40–41 | 40–41 | Igual AST | Consultar código |
| `TestAlocacao32.test_reinvestimento` | 42–43 | 42–43 | Igual AST | Consultar código |
| `TestAlocacao32.test_reinvestimento_desconhecido` | 44–45 | 44–45 | Igual AST | Consultar código |
| `TestAlocacao32.test_hist_inapto` | 46–47 | 46–47 | Igual AST | Consultar código |
| `TestAlocacao32.test_preco` | 48–48 | 48–48 | Igual AST | Consultar código |
| `TestAlocacao32.test_proposta_200k` | 49–50 | 49–50 | Igual AST | Consultar código |
| `TestAlocacao32.test_reserva` | 51–52 | 51–52 | Igual AST | Consultar código |
| `TestAlocacao32.test_banco_condicional` | 53–54 | 53–54 | Igual AST | Consultar código |
| `TestAlocacao32.test_etf_vence` | 55–56 | 55–56 | Igual AST | Consultar código |
| `TestAlocacao32.test_comparavel` | 57–58 | 57–58 | Igual AST | Consultar código |
| `TestAlocacao32.test_liquidez_bancaria` | 59–60 | 59–60 | Igual AST | Consultar código |
| `TestAlocacao32.test_sem_dados` | 61–62 | 61–62 | Igual AST | Consultar código |
| `TestAlocacao32.test_cotas` | 63–64 | 63–64 | Igual AST | Consultar código |
| `TestAlocacao32.test_rolling_media` | 65–66 | 65–66 | Igual AST | Consultar código |
| `TestAlocacao32.test_rolling_media_selic` | 67–68 | 67–68 | Igual AST | Consultar código |
| `TestAlocacao32.test_completo_nao_e_execucao` | 69–70 | 69–70 | Igual AST | Consultar código |
| `TestAlocacao32.test_compara_todos_etfs_sem_trocar_score` | 71–72 | 71–72 | Igual AST | Consultar código |
| `TestAlocacao32.test_sem_sinal_nao_inventa_nota` | 73–74 | 73–74 | Igual AST | Consultar código |
| `TestAlocacao32.test_pipeline_sem_rede` | 75–88 | 75–88 | Igual AST | Consultar código |

## test_radar_v33.py

| Função | Linhas v3.2 | Linhas v3.3 | Situação | Descrição documental |
|---|---:|---:|---|---|
| `banco` | — | 15–16 | Nova | Consultar código |
| `etf_ref` | — | 18–19 | Nova | Consultar código |
| `run` | — | 21–22 | Nova | Consultar código |
| `TestMultipla33.test_regras_padrao` | — | 25–25 | Nova | Consultar código |
| `TestMultipla33.test_regras_invalidas` | — | 26–28 | Nova | Consultar código |
| `TestMultipla33.test_exemplo_200mil` | — | 29–33 | Nova | Consultar código |
| `TestMultipla33.test_unico_global_redistribui` | — | 34–35 | Nova | Consultar código |
| `TestMultipla33.test_cap_nao_forca` | — | 36–37 | Nova | Consultar código |
| `TestMultipla33.test_oito_candidatos_fixture` | — | 38–41 | Nova | Consultar código |
| `TestMultipla33.test_sobra_centavos` | — | 42–44 | Nova | Consultar código |
| `TestMultipla33.test_reserva_total` | — | 45–46 | Nova | Consultar código |
| `TestMultipla33.test_sem_aprovados` | — | 47–48 | Nova | Consultar código |
| `TestMultipla33.test_bank_distintos` | — | 49–51 | Nova | Consultar código |
| `TestMultipla33.test_mesma_raiz` | — | 52–53 | Nova | Consultar código |
| `TestMultipla33.test_mesmo_emissor_nome` | — | 54–55 | Nova | Consultar código |
| `TestMultipla33.test_minimo_desconhecido` | — | 56–57 | Nova | Consultar código |
| `TestMultipla33.test_minimo_maior_que_alvo` | — | 58–59 | Nova | Consultar código |
| `TestMultipla33.test_minimo_maior_com_outro_candidato` | — | 60–61 | Nova | Consultar código |
| `TestMultipla33.test_emissor_agregado_entre_classes` | — | 62–65 | Nova | Consultar código |
| `TestMultipla33.test_teto_bruto` | — | 66–67 | Nova | Consultar código |
| `TestMultipla33.test_diaria_exclui_bolsa_e_carencia` | — | 68–69 | Nova | Consultar código |
| `TestMultipla33.test_cotas_e_residual` | — | 70–71 | Nova | Consultar código |
| `TestMultipla33.test_giro_limita` | — | 72–73 | Nova | Consultar código |
| `TestMultipla33.test_etf_ordem_garch` | — | 74–75 | Nova | Consultar código |
| `TestMultipla33.test_correlacao_real_calculada_fixture` | — | 76–78 | Nova | Consultar código |
| `TestMultipla33.test_correlacao_sem_dados` | — | 79–79 | Nova | Consultar código |
| `TestMultipla33.test_rf_comparacao_etf_preserva_score` | — | 80–81 | Nova | Consultar código |
| `TestMultipla33.test_ref_banco_sem_ir_nao_imputa` | — | 82–83 | Nova | Consultar código |
| `TestMultipla33.test_ipca_filtro` | — | 84–85 | Nova | Consultar código |
| `TestMultipla33.test_ipca_sem_inflacao` | — | 86–86 | Nova | Consultar código |
| `TestMultipla33.test_ipca_cupom` | — | 87–87 | Nova | Consultar código |
| `TestMultipla33.test_ipca_banco` | — | 88–89 | Nova | Consultar código |
| `TestMultipla33.test_ipca_tesouro` | — | 90–91 | Nova | Consultar código |
| `TestMultipla33.test_tesouro_custo_linear_multi` | — | 92–93 | Nova | Consultar código |
| `TestMultipla33.test_macro_ipca_12_meses` | — | 94–102 | Nova | Consultar código |
| `TestMultipla33.test_macro_ipca_12_meses.R.__init__` | — | 96–96 | Nova | Consultar código |
| `TestMultipla33.test_macro_ipca_12_meses.R.json` | — | 97–97 | Nova | Consultar código |
| `TestMultipla33.test_macro_ipca_12_meses.http_mock` | — | 98–100 | Nova | Consultar código |
| `TestMultipla33.test_pipeline_multi` | — | 103–114 | Nova | Consultar código |

