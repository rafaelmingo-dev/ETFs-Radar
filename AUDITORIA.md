# Auditoria técnica — ETF Decision Radar Brasil 3.3 — 18/12/2026

## Base e método

O anexo `ETF-Decision-Radar-Brasil-v3.1(2).zip` foi lido, descompactação íntegra, SHA-256 `5716b7dc3e595183150255b4de64eba870a8143a39de47002d019f4e70cc0bb4`, idêntico ao ZIP v3.1 original disponível nesta conversa. A v3.2 entregue já estava disponível localmente e seu manifesto foi conferido. A base imediata da edição é essa v3.2, evitando regressão na interface e na lógica. Inventários anteriores e auditorias v3.0, v3.1 e v3.2 preservados. Nenhum arquivo de evidências documentais ou dependência alterado. A revisão desta entrega é incremental: inspeção da cadeia de cálculo e dos módulos alterados, comparação de todos os arquivos e AST de todas as funções/métodos/testes, e reexecução da suíte anterior. Não se afirma uma nova homologação independente de todas as linhas antigas. `ALTERACOES.patch` contém o diff incremental de código/documentação operacional; `ALTERACOES_DESDE_V3_1.patch` contém o diff acumulado de código. Os inventários mostram linhas e status, inclusive funções aninhadas. Artefatos gerados de auditoria/inventário/manifestações excluídos do próprio diff por autorreferência.

## Achados verificados e tratamento

| Achado | Alteração efetiva | Limite residual |
|---|---|---|
| `montar_carteira` selecionava `pool[0]` e um único vencedor por classe | `montar_multiplos` usa fila de candidatos, parcelas-alvo e redistribuição | Seleção heurística, não otimização global de risco/retorno validada |
| Ausência de divisão por instrumento | Meta R$10 mil editável, quantidade desejada teto(capital da classe / alvo) | Pode exceder a meta para mínimo de produto, redistribuição ou quantidade maior por limites |
| ETFs de mesmo índice duplicariam exposição | Bloqueia índice documentado idêntico, ticker repetido e alta correlação em ações/ouro | Holdings não coletados automaticamente; correlação não mede sobreposição direta; ausência não prova diversificação |
| Risco de concentração bancária por referências distintas | Raiz CNPJ/nome canônico, uma referência por emissor na classe e limite agregado entre classes | Não identifica conglomerados completos, posição prévia, rating de crédito ou FGC efetivo |
| Aporte mínimo desconhecido | Exclui referência do plano se mínimo não observado | Faixas OFB não são disponibilidade nem vencimento específico |
| Selic x RF mista não são equivalentes | Preserva grupos e filtros de finalidade | RF mista não é inserida automaticamente no lugar de Selic pura |
| Comparação IPCA+ limitada a ETFs | SGS 433, cupom OFB IPCA, Tesouro sem cupom e filtros por vencimento | IPCA passado repetido e taxa real constante são cenário; não são previsão nem garantia de valor de resgate |
| Custódia Tesouro depende do valor consolidado | Cenário múltiplo conservador de custo integral 0,2% a.a.; proporcionalidade ao valor | Pode subestimar saldo Selic se houver isenção; agente/custos individuais não modelados |
| Excesso de dados na tela | Tabela com classe, instrumento, taxa quando disponível, peso, valor e situação; demais detalhes em expansores | Não homologada visualmente no tablet nesta sessão |
| Carteira antiga não distinguia múltiplas metas | Soma exata em centavos incluindo reserva/pendências, cotas inteiras e residual | Não gera ordens, não usa preços futuros |
| Proposta pode herdar informações de sessão | Versão do estado atualizada, proposta 3.3 por snapshot, novo formulário | Não é portal multiusuário nem gestor de carteira real |

## Política e invariantes

Meta estratégica anterior preservada. Exemplo de cálculo: capital R$200 mil, perfil moderado, 10 anos, crescimento, sem reserva e liquidez flexível -> R$50 mil Selic, R$50 mil IPCA+, R$80 mil global, R$20 mil ouro. Vagas desejadas 5/5/8/2. Não é proposta de compra real. Se dois ETFs globais de índices distintos, dados aptos e sem correlação impeditiva, scores iguais, capacidade suficiente, o algoritmo distribui R$40 mil em cada após ocupar lotes iniciais. Se só um candidato, pode receber a classe inteira apenas se os limites permitirem. Nenhuma necessidade de preencher vagas artificialmente.

- Ordem ETF herdada: completo, acumulação, piso, giro, ticker. Intervalo da decisão conserva pesos Quality/Opportunity/prazo/carteira = 40/40/10/10, Selic 40/20/30/10, RF exterior 45/35/10/10. Horizontes 25/35/40. Score parcial não equivale a nota integral. O GARCH influencia o ranking, e o piso de decisão influencia a divisão de sobra quando só há ETFs com capacidade. Bancos não recebem um score ETF artificial. Não muda GARCH, Hybrid, bandas ou backtest anterior.
- Limites padrão 40% por ETF/título público, 20% por identidade bancária, 5% giro mediano ETF, correlação máxima (bloqueio ≥) 0,98 para classes voláteis enumeradas. Editáveis exceto giro. São escolhas de política sem calibração econômica. Exposição pelo capital total incluindo reserva. Emissor: raiz CNPJ e nome; teto bruto aproximado por identidade 250 mil (IR de cenário conhecido). Não comprova FGC. Limite global de pagamentos FGC R$1 milhão em 4 anos e posições existentes não são conhecidos/garantidos. Confirmar em fonte oficial https://www.fgc.org.br/pt-br/sobre-garantia-fgc.
- Distribuição: primeiro vagas de até alvo (ou mínimo maior se não houver alternativa menor e couber), depois sobra proporcional ao piso de decisão apenas entre ETFs quando todos os destinos com capacidade são ETFs; mistura ou RF pura divide igualmente a sobra. Se precisar, novas vagas compatíveis até esgotar candidatos. Centavos e limites não excedidos. Sem instrumento admissível, 'Pendente'. Correlação calculada somente com retornos ajustados no bloco consecutivo anterior a hoje, até 252, ≥60 pares. Sem dados, não há correlação inferida. O agrupamento por índice usa registro já existente.
- RF: referências OFB somente PF e esquemas previstos, mínimo real conhecido, IR e taxa finitos; faixas não confirmam carência/vencimento. IPCA+ cupom sobre 100% do indexador conforme esquema oficial: https://raw.githubusercontent.com/OpenBanking-Brasil/api-opendata-investments/main/swagger.yaml (EnumInvestmentsFixedIncomeBankIndexer). SGS 433 mensal, 12 meses completos consecutivos, última competência até 2 meses de defasagem; sem IPCA, sem cenário para IPCA+. Tesouro: https://www.tesourotransparente.gov.br/temas/divida-publica-federal/tesouro-direto ; taxa publicada e vencimento >= fim do cenário, sem cupom; trajetória de juros constante, não preço futuro garantido; custódia integral conservadora para escalonamento. Sem rolagem. Selic revisa até 365 dias, demais prazos do objetivo quando calendário suporta. OFB `PRE_FIXADO` pode conter operação mista conforme esquema, logo continua referência condicional, não contrato comprovado.
- Uma referência bancária jamais tem `Confirmado R$ > 0`. Candidato ETF completo também não é execução. Produtos com risco de crédito, condições e documentação não verificadas são explicitamente condicionais. A parcela ETF de risco é contribuição histórica, não risco agregado completo; nenhuma indicação de garantia de perda máxima.

## Revisão por arquivo (código)

| Arquivo | Verificação/alteração |
|---|---|
| `app.py` | estado, versão e navegação 3.3; mantém histórico, gráficos e atualização |
| `allocation_ui.py` | pipeline preservado com comparador conservador e históricos para correlação; formulário e proposta múltipla; taxas/identidade, totais, contagem de vagas, pendências, risco e exportação |
| `alocacao_final.py` | `renda_compativel` inclui IPCA+; `montar_carteira` delega novo modo quando valor-alvo informado; legado intacto para chamadas antigas |
| `alocacao_multipla.py` | novo motor de seleção, identidade, filtros, capacidades, lotes, rateio, composição e detalhes |
| `renda_fixa_auto.py` | IPCA 12 meses, cupom, comparação IPCA+ e prefixado sem cupom com cenário; campos de identidade/mínimo/competência e custódia conservadora |
| `fontes_automaticas.py` | validação de escala cupom IPCA e identificação da versão; esquema e conectores anteriores preservados |
| `decision_ui.py` | rótulos atualizados e opção avançada RF com novo cenário; Portfólio técnico antigo explicitamente identificado |
| `etf_scoring.py` | sem alterações: pesos, Z, confiança, coberturas e filtros mantidos |
| `etf_fundamentals.py` | sem alterações: evidências/registro, fontes e fundamentos mantidos |
| `radar_core.py` | sem alterações: OHLC, COTAHIST, GARCH, EWMA, variâncias, bandas, retorno |
| `data_sources.py` | sem alterações: qualidade, calendário, base ajustada, giro, eventos |
| `rolling_garch.py` | sem alterações: origens causais, horizontes, política média da 3.2 |
| `portfolio.py` | sem alterações: adequação, cotas legadas, risco/correlação/holdings avançados |
| `comparador_renda_fixa.py` | sem alterações: saldo, tributos e equivalência; não revalidação legislativa nesta entrega |
| `backtest.py` | sem alterações: backtest exploratório e pesos originais; não valida alocação múltipla com cotações reais |
| `test_radar.py`, `test_radar_v31.py`, `test_radar_v32.py` | preservados |
| `test_radar_v3.py` | apenas expectativa da versão atualizada |
| `test_radar_v33.py` | novos testes de política, lotes, rateio, limites, RF, correlação, cotas, IPCA e pipeline |
| `requirements.txt`, `.gitignore`, `.streamlit/config.toml`, `evidencias_oficiais.csv` | idênticos à base v3.2 |

## Limitações / pendências

A suíte local passou; os testes são fixtures sintéticas, não cotações. Ambiente sem ARCH, Streamlit, yfinance, DNS de API BCB indisponível. Sem validação real do download de APIs, de ajuste ARCH, Streamlit, backtest, cobertura de fundamentos e disponibilidade dos produtos BTG. Não foram adicionadas cotações ou ofertas fixas ao código de produção. O universo permanece 18 ativos B3; não se acrescentou UCITS direto sem comprovação. A carteira proposta ainda pode ter capital pendente. A revisão não valida o desempenho dos pesos ou da estratégia de lotes, nem automatiza suitability profissional, controle global FGC, crédito bancário, liquidez efetiva ou holdings. Não considerar resultado como ordem de compra. Arquivo CONTEXTO_PROJETO.md mantém a continuidade do trabalho.
