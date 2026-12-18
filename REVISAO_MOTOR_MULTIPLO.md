# Revisão das funções da seleção múltipla

| Função | Entrada / processamento | Saída / proteção |
|---|---|---|
| `cent` / `piso_cent` | Decimal do valor em reais | Centavos arredondados ou piso, sem exceder capacidade |
| `politica_multipla` | Preferências opcionais | Defaults e validação de alvo, percentuais, correlação |
| `chaves_emissor` | Nome e CNPJ informado | Nome normalizado + raiz, não conglomerado inferido |
| `chave_indice` | Ticker | Registro documental da base, sem inventar índice |
| `correlacoes_observadas` | Históricos e data | Matriz por pares com dados ajustados, completos antes de hoje; mínimo 60 pares; faltantes não imputados |
| `fator_bruto` | Saldo líquido por real e IR de cenário | Aproximação bruto; IR ausente bloqueia referência bancária |
| `candidatos_classe` | ETFs triados, comparador, capital e política | Fila com mínimo, limite, score ETF e saldo por real separados, deduplicação, bloqueios de informação |
| `conflito` | Candidato, escolhidos, matriz, política | Bloqueia repetição, emissor local, índice idêntico e alta correlação nas classes previstas |
| `capacidade` | Limite por instrumento, exposição bancária acumulada | Centavos disponíveis; 250 mil de saldo bruto aproximado por identidade, não garantia |
| `melhor_candidato` | Fila elegível | ETF pela ordem existente; RF por saldo comparável; sem saldo ETF não declara banco vencedor |
| `ratear_sobra` | Candidatos com capacidade e saldo | Distribui em centavos até limites; pondera piso ETF apenas se homogêneo; termina se não há capacidade |
| `selecionar_classe` | Fila, valor, preferências, exposições anteriores | Lotes por alvo, mínimos, redistribuição, novas vagas se necessário, pendência e exclusões |
| `montar_multiplos` | Perfil, metas, decisão, fundamentos, preços, comparações, históricos | Carteira específica, percentuais, cotas inteiras, valor residual, taxa/condições/fonte, situação não executada e diagnóstico |
| `alocacao_final.renda_compativel` | Grupo, comparações, liquidez | Filtra IPCA+ sem cupom, bancos IPCA, ETFs da classe; exclui bolsa no caso de liquidez bancária diária |
| `alocacao_final.montar_carteira` | Argumentos anteriores + históricos e parâmetro de valor-alvo no perfil | Encaminha para novo motor apenas quando solicitado; compatibilidade legada |
| `renda_fixa_auto.macro_atual` | Data | BCB CDI/Selic existentes e IPCA 12 meses consecutivos, sem previsão; diagnósticos |
| `renda_fixa_auto.taxa_indexada` | Indexador, taxa, macro | IPCA combina inflação observada e cupom geometricamente; sem macro retorna None |
| `renda_fixa_auto.comparar_bancos` | Estatísticas OFB, macro, capital, prazo | Filtra mínimo/faixas e liquidez; saldo condicional, IPCA cenário, fonte/competência |
| `renda_fixa_auto.comparar_tesouro` | Títulos publicados, macro e cenário | Maturidade compatível e sem cupom; saída antecipada e inflação explícitas; custo integral conservador no novo modo |
| `allocation_ui.gerar_proposta` | Perfil + snapshot | Reaproveita caches, calcula cenários por classe, chama seleção múltipla, risco parcial e detalhes |
| `allocation_ui.render_alocacao` | Sessão, fontes, formulário | Tabela final por instrumento, taxas, status, limites opcionais, detalhes colapsados e CSV |

As demais funções estão listadas com linhas e alteração estrutural no INVENTARIO_FUNCOES.md. Os testes antigos e documentação anterior foram preservados para rastreabilidade. A análise estática e os testes simulados não substituem validação com dados reais e auditoria financeira independente.
