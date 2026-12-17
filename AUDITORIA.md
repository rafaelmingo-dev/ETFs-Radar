# Auditoria técnica 3.1 — 17/12/2026

A base é o ZIP fornecido nesta solicitação, não um código reconstruído. Commit interno d71d2afbd8358e11165f56c2c889c8c0ded1a3c5 (ver comentário do ZIP original). A análise anterior é preservada em AUDITORIA_V3_0.md. O diff e o inventário AST cobrem todas as funções e linhas alteradas, incluindo auxiliares aninhados; consulte os arquivos completos para a lógica. Nenhuma função original removida intencionalmente. Não se afirma homologação financeira/online.

## Matriz de revisão: sintomas relatados e ações

| Achado v3.0 | Ação v3.1 | Limitação residual |
|---|---|---|
| LFTS11 sinal anual parcial com n=21 e Z -4,25 dominava ranking | Decisão exclusivamente Rolling de três horizontes, mínimo 100 por origem, shrink por modelo/amostra, bloqueio parcial | Pode continuar sem anual; não reduz exigência para aparecer |
| LFTS11 79,3% cobertura, bandas interrompidas | Cobertura/atraso pelo último fechamento; bloco consecutivo, duas fontes, sem preencher lacunas | Fonte pode não retornar história completa, data de estreia não universal |
| B5P211 e IRFM11 volatilidade suspeita 43,09%/53,64% | Triagem de saltos adjacentes ajustados e bloqueio da métrica/sinal/risco; não elimina retornos | Não comprovada causa desses números; exige reconciliação oficial |
| B3 IncompleteRead | Duas tentativas, transferência em chunks, limite de 600 MB, cache anual, mantém Yahoo quando limpeza alternativa falha | Serviço pode falhar; não testado ao vivo; custo de transferência |
| GARCH escolhido manualmente na decisão | Rolling sempre calculado para decisão; visualização independente | Alto custo de ajuste histórico; cache, gráfico sob demanda |
| Z extremo estatístico com diferença pequena em R$ | Desvio percentual separado e limite quando spread documentado supera desvio | Spread e custo de espera não verificados universalmente; não há calibração econômica |
| Quality parcial 100 com 10% cobertura | Piso/teto objetivo sem reponderar faltantes; nota integral somente quando completa; triagem separada | Rubricas qualitativas e tracking não plenamente automatizados |
| Fundamentos exigiam importação | Tentativa automática gestora/B3/CVM, datas/identidade exata, PL da competência | HTML dinâmico, dados sem data e cobertura CVM podem impedir coleta; manual opcional permanece |
| Renda fixa manual | BCB CDI/Selic, Open Finance, Tesouro CSV, ETFs observados, taxas equivalentes | Open Finance não estoque de ofertas; não identifica melhor oferta BTG; taxas futuras não conhecidas; IPCA/cupom sem projeção automática |
| Regra LCI/LCA | Lei 15.588, transição 2026/2027 e 5% nas novas emissões; comparação matemática de equivalência | confirmar datas de emissão e integralização reais; não consulta conta privada |
| Carteira manual | Metas automáticas por perfil e prazo, seleção com nota completa, alternativas para investigar e caixa não alocado | Política heurística, não otimização validada; pode não alocar nada; risco conjunto condicionado a dados comuns |
| Tabelas largas e indicadores técnicos | Central inicial, visão resumida, colunas fixas e formatos, diagnóstico/avançado opcional | Layout real tablet não reproduzido localmente |
| Pesos anteriores 25% GARCH | 40% padrão, Selic 20%, RF exterior 35%, pesos H 25/35/40 | Não validados economicamente; backtest adicional apenas Opportunity |
| Irish UCITS | Nenhum adicionado | Confirmação individual BTG pendente |

## Arquivo por arquivo

| Arquivo | Revisão |
|---|---|
| app.py | Estado v3.1, carregamento defensivo, ranking móvel independente, diagnóstico, central e sete páginas, backtest pesos; rotinas de gráfico e indicadores originais preservadas |
| radar_core.py | Transferência COTAHIST com retry; cálculo original GARCH/EWMA, parser e Selic preservados |
| data_sources.py | Atraso do fechamento, triagem de eventos e validade do bloco; não completa lacunas |
| rolling_garch.py | Valida salto na origem e horizonte com ticker; mantém causalidade original e ajuste de escala |
| etf_fundamentals.py | Métricas suspensas diante de série não apta, campos de fonte/CVM, snapshots documentais; campos sem prova em branco |
| etf_scoring.py | Pesos padrão e por categoria, confiança, piso objetivo e cobertura, preserva Quality original |
| fontes_automaticas.py | NOVO: HTTP HTTPS/timeout/retry; diretório OFB, parsing, paginação, CVM ZIP, identidade B3, gestora HTML, Tesouro CSV |
| renda_fixa_auto.py | NOVO: macro, comparações condicionais banco/ETF/Tesouro, benchmark CDI |
| comparador_renda_fixa.py | Regra de IR de novas LCI/LCA; simulador original mantido |
| portfolio.py | Bloqueio de saltos no risco; seleção por classe e sobreposição originais preservadas |
| decision_ui.py | Central e perfil compartilhado, coleta automática, ranking e carteira/renda fixa automáticas, manual opcional |
| backtest.py | Comparação dos pesos por horizonte sem fundamentos retrospectivos; antigo CLI e métodos mantidos |
| evidencias_oficiais.csv | Snapshots documentais anteriores mantidos; evidências LLFT11 CNPJ e reinvestimento B5P211/IRFM11 adicionadas. Sem mercado fictício |
| test_radar.py | Mantido byte a byte |
| test_radar_v3.py | Mantém testes existentes; atualiza expectativas de peso/versão e integração com mock de fonte |
| test_radar_v31.py | 28 novos testes offline |
| requirements.txt | BeautifulSoup4 acrescido; dependências anteriores mantidas |
| .streamlit/config.toml, .gitignore | Idênticos ao ZIP base |
| README.md, ETAPAS_1_E_2.txt | Atualização operacional e metodológica |
| AUDITORIA_V3_0.md | Cópia byte a byte da auditoria anterior |
| CONTEXTO_PROJETO.md | Checkpoint para nova conversa |
| INVENTARIO_FUNCOES.md | Inventário AST comparativo, linhas antigas/novas, status e docstrings |
| TESTES.txt | Saída real de execução e limitações |
| ALTERACOES.patch | Diff aplicável, exclui o próprio patch e manifesto (autorreferência); inclui novas linhas e arquivos |
| MANIFESTO_SHA256.txt | Hashes para todos os demais arquivos do pacote |

## Fontes verificadas na elaboração

Open Finance: esquema publicado em https://github.com/OpenBanking-Brasil/api-opendata-investments/blob/main/swagger.yaml (InvestmentsFixedIncomeBank, InvestmentsNoIdentificationFrequencyDistribution, investmentConditions), frequências e faixas, não ofertas. Cadastro CVM e informes: diretórios em README. B3 páginas individuais LFTS11, LFTB11 e B5P211 identificam nome do fundo e dizem que PL é atualização mensal, mas não foi imputada data a valores sem competência. Gestoras: https://www.investoetf.com/etf/lfts11/ e https://www.investoetf.com/etf/lftb11/; It Now B5P211 e IRFM11, BTG regulamento indicado no CSV. Lei 15.588/2026 texto Planalto, publicação 16/12, retificação 17/12, arts. 36, 38, 40 IV. Não foi realizado download de mercado no ambiente. Valores do CSV são dados documentais, não preenchimento de séries. Ver fontes linha a linha no próprio CSV.

## Validação e decisão de entrega

Todos os 72 testes locais passaram. Compilação sintática, manifesto, inventário e patch conferidos. O teste integrado é simulado; não há acesso a DNS BCB no ambiente, nem arch, yfinance, streamlit. Não executamos backtest real, nem afirmamos que todos os endpoints respondem, que haverá notas completas ou que a alocação será aprovada. A política de segurança pode deixar todos os Decision em branco. A versão é entregue para uso analítico e primeira validação online, sem exigir novo repositório. Limitações de modelos, projeção, impostos e riscos estão no README. Ainda não existe feed autenticado de ofertas BTG nem coleta completa de holdings/benchmark point-in-time; nenhuma dessas capacidades é apresentada como pronta.
