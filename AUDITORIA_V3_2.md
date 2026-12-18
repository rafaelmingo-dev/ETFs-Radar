# Auditoria técnica — 3.2 — 18/12/2026

Base única: `ETF-Decision-Radar-Brasil-v3.1(1).zip`, fornecido pelo usuário. Este relatório cruza o código com as capturas de produção; não é homologação financeira. O ZIP anterior fica preservado; as auditorias 3.0/3.1, respectivos testes e o diff 3.1 foram mantidos. O inventário AST identifica todas as funções (incluindo aninhadas e testes), intervalos de linhas e alterações; o diff permite conferir cada linha modificada. Não se confunde análise estática com prova de que todas as linhas funcionarão em produção.

## Achados e decisões

| Achado nas imagens e no código | Alteração | Limite |
|---|---|---|
| Central da 3.1 exige várias telas para escolher carteira | Tela Montar carteira antes do download; um formulário, um botão, tabela de quatro colunas e motivos breves. Todas as telas anteriores em modo avançado | Primeira coleta ainda pode demorar devido a históricos, ajustes e fontes públicas |
| Carteira automática anterior só seleciona ativos com nota integral; a insuficiência de dados pode deixar tudo em branco | Metas estratégicas preservadas, valor exato por classe; candidatos condicionais por intervalo de evidência, sem aprovar compra | Não preenche a falta de fundamentos ou disponibilidade; pode haver classes sem candidato |
| Comparador de RF separado da carteira; usa capital inteiro | Integra comparador por parcela e finalidade, filtros de liquidez e indexador, melhores referências compatíveis, candidatos ETF por score | OFB não é catálogo de ofertas; não comprova prazo exato, crédito ou disponibilidade BTG. Selic comparada em até 365 dias, sem prometer reinvestimento pela mesma taxa durante 10 anos |
| Opportunity vazio junto de Z calendário | Exibe Z móvel e piso/cobertura, com rótulo Completo/Parcial/Insuficiente. Decision integral preservado | Não reduz arbitrariamente requisitos do Opportunity nem inventa anual |
| GLDX11 gráfico móvel com centros muito distantes da cotação | Média zero para ações/ouro/dólar/RF exterior como política de referência, sem extrapolar a média recente por 252 dias; variância original preservada; política histórica disponível em parâmetro. Gráfico abre com mensal, sem excluir outras bandas | Não comprovada a causa específica de cada extremo da captura; volatilidade legítima ou ajustada pode manter bandas largas; nenhum dado foi alisado/removido. Média zero não é previsão nem calibrada economicamente |
| Backtest Rolling poderia usar média distinta por não propagar ticker | `sinais` define ticker, aplica mesma política automática que gráfico/radar | Não há validação econômica com dados reais nem teste de vintage; nenhuma rentabilidade nova declarada |
| Grau de risco/qualidade insuficiente | Filtros de série ajustada, atualidade, ≥60 retornos, liquidez observada, cobertura giro ≥80%, adequação ≥50 e triagem de contribuição da classe ao drawdown; risco da parcela ETF calculado se amostra comum, status Rever risco quando supera perda tolerada | Critérios de triagem não são suitability, drawdown não é perda máxima futura, risco de carteira mista não integralmente modelado |
| Filtro de acumulação poderia impedir ouro ou escolher renda distribuída | Exclui distribuição comprovada com filtro; ouro sem renda natural permitido como diversificador; não confirmado apenas como pendência | Não inventa política de rendimentos, não assume que bancos reinvestem automaticamente |
| Sessão poderia reaproveitar alocação de outro cliente | Nova proposta sem posições herdadas; resultado guardado por data/snapshot, não por identificação pessoal; invalida ao atualizar | Não é módulo multiusuário, não armazena clientes |
| Necessidade de liquidez diária | Meta Selic e somente referência bancária com resgate diário explicitado; reserva contabilizada separadamente | Não confirma resgate efetivo/carência; não confunde bolsa com caixa imediato |
| Objetivo renda periódica não validado | Mantém valor pendente, mesmo se liquidez diária | Não cria fluxos de renda fictícios |
| Horizonte além do calendário existente | Exclui comparação naquele horizonte e informa motivo | Não inventa pregões futuros; alocação ainda pode ser exibida |

## Regras exatas da saída

- Meta estratégica é a função preexistente `alocacao_estrategica`; escolha padrão de tolerância de perda 5/15/30% por perfil, explicitada e alterável. Exemplo puramente matemático: R$200 mil, moderado, 10 anos, crescimento, liquidez flexível: Selic R$50 mil, IPCA+ R$50 mil, global R$80 mil, ouro R$20 mil. Isso não representa seleção atual de produtos nem carteira otimizada.
- Pesos de decisão originais 40/40/10/10, Selic 40/20/30/10 e RF exterior 45/35/10/10 na ordem Quality, Opportunity, prazo, carteira. Horizontes 25/35/40. Para cada componente parcial de peso w e cobertura c: piso = w × valor conhecido (Quality parcial × c; Opportunity já ponderado); teto = piso + w × 100(1−c). Não atribui valor central aos ausentes. Candidato completo é prioritário; em seguida acumulação compatível, maior piso, giro e ticker. Ranking é heurístico de investigação, não prova de superioridade. Opportunity sem sinal não implica nota neutra ou boa oportunidade.
- Comparação Selic: referências CDI/DI/Selic de bancos, Tesouro Selic e ETFs Selic. Prefixado: referência prefixada e títulos/ETFs comparáveis; IPCA/RF mista: ETFs da classe, porque não há cenário de inflação/curva/cupom validado para outros produtos. Renda fixa internacional permanece análise avançada (risco cambial não equivale a CDI). Ranking de retorno não substitui seleção estrutural dos ETFs. Dados públicos bancários são referências condicionais, nunca oferta; não há integração autenticada. Candidato escolhido por nota/piso pode não ser ETF de maior retorno projetado. Valores sem oferta confirmada ou dados ficam pendentes; não inventa execução.
- Capital e reserva arredondados em centavos, alocação por maior resto; cotas inteiras calculadas sobre valor-alvo, residual separado. Sem ajuste de spread não se afirma custo executável. O risco calculado pondera somente as parcelas ETF pelo capital total, com demais parcelas a retorno zero para fins matemáticos: não é risco da carteira inteira. Não gera ordens.

## Revisão arquivo por arquivo

| Arquivo | Revisão/alteração |
|---|---|
| app.py | Navegação, carregamento sob demanda, estado 3.2, distinção de Z móvel/calendário, metadados do hover, visibilidade inicial das bandas. Funções de histórico, cache, cotação, indicadores e calendário preservadas |
| alocacao_final.py | Novo motor puro: validação, centavos, intervalo de evidência, preço recente, candidatos, comparáveis e plano completo condicional |
| allocation_ui.py | Novo fluxo de interface e pipeline; dados compartilhados, comparações por classe, risco, exportação e estado |
| rolling_garch.py | Política de média explícita para ativos voláteis, parâmetros anteriores preservados, chave de cache distinta na política histórica. H e causalidade preservados |
| backtest.py | Ticker propagado para a nova política; funções e CLI anteriores preservados |
| renda_fixa_auto.py | Preserva CNPJ emissor e aplicação mínima no resultado; fórmulas e comparação original preservadas |
| decision_ui.py | Mantém abas originais; remove sugestão de vencedor global entre riscos diferentes |
| radar_core.py | Sem alteração: parser B3, OHLC, ajuste GARCH/EWMA e variância preservados |
| data_sources.py | Sem alteração: calendário, blocos consecutivos, qualidade, eventos, giro e base ajustada |
| etf_scoring.py | Sem alteração: pesos acordados e gate de nota integral; novo intervalo em módulo separado |
| etf_fundamentals.py | Sem alteração: registro, evidências, métricas, NAV e tracking |
| fontes_automaticas.py | Sem alteração: diretório OFB, estatísticas, paginação, HTTP, gestoras, CVM e Tesouro; não se inventou nova fonte |
| portfolio.py | Sem alteração: adequação, cotas, risco, contribuição e overlap; funções chamadas pelo novo motor |
| comparador_renda_fixa.py | Sem alteração: fórmulas e regras fiscais da base; nenhuma nova afirmação de legislação, confirmar vigência e condições antes de contratar |
| evidencias_oficiais.csv | Idêntico: snapshots documentais da base, sem adição de taxas/cotações fictícias |
| test_radar.py / test_radar_v31.py | Idênticos |
| test_radar_v3.py | Expectativa de versão 3.2 atualizada, demais testes preservados |
| test_radar_v32.py | 27 novos testes de política, capital, filtros, comparações, ausência de dados, risco implícito e integração simulada |
| requirements.txt / .gitignore / .streamlit/config.toml | Idênticos; nenhuma dependência nova |
| README.md / ETAPAS_1_E_2.txt / CONTEXTO_PROJETO.md | Operação, fórmulas, limitações e checkpoint atualizados |
| AUDITORIA_V3_0.md / AUDITORIA_V3_1.md / ALTERACOES_V3_1.patch / TESTES_V3_1.txt / INVENTARIO_FUNCOES_V3_1.md | Histórico preservado |
| INVENTARIO_FUNCOES.md / ALTERACOES.patch / TESTES.txt / MANIFESTO_SHA256.txt | Novo inventário AST, diff aplicável, log real dos testes e verificação de integridade |

## Limitações e validação

99 testes locais passaram (72 da base +27 novos), com fixtures sintéticas exclusivamente para testar software, nunca no aplicativo de mercado. Bibliotecas arch, streamlit e yfinance não estão instaladas; DNS BCB falhou. Sem teste de coleta online, renderização Streamlit, ajuste ARCH real nem backtest de mercado neste ambiente. As capturas confirmam apenas que a 3.1 executou e retornou referências; não validam 3.2. A comparação automática existente usa as fontes públicas e limites documentados no README (24 endpoints OFB, até 12 páginas). Fundamentos podem continuar incompletos, não se garante oferta do BTG, renda periódica, decomposição cambial, crédito, custos reais ou suitability. UCITS diretos excluídos até prova individual de disponibilidade. Não é produto homologado para uso profissional, não administra recursos. Nada de novos valores de mercado foi embutido; não foi alterada a carteira de ativos nem removida funcionalidade anterior. O resultado é uma proposta de planejamento com pendências claras, não promessa de uma carteira executável para todo perfil.
