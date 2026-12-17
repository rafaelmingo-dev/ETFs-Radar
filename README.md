# ETF Decision Radar Brasil 3.0

Evolução do projeto `ETFs-Radar` publicado no GitHub e Streamlit. Base: ZIP do usuário `ETFs-Radar-main.zip`, commit `b47e75ebdcaa4512211164a56d97efab9dd80841`. Mantém os 17 ETFs e 1 BDR de ETF da B3, sem inclusão fictícia de ativos. Não administra patrimônio nem executa ordens. Software analítico experimental; não constitui recomendação ou garantia de retorno.

## Atualização no mesmo repositório

1. Extraia o ZIP da versão 3.0.
2. No **mesmo repositório** `rafaelmingo-dev/ETFs-Radar`, use Add file → Upload files e selecione todos os arquivos visíveis do ZIP, na raiz. Confirme a substituição dos arquivos existentes. Os ocultos `.streamlit/config.toml` e `.gitignore` são idênticos à versão do GitHub e podem permanecer como estão.
3. Commit changes na branch `main`. Não crie outro repositório nem apague o app existente.
4. Abra o Streamlit existente. Main file path `app.py`, Python 3.12. Se necessário, Manage app → Reboot app.
5. No primeiro teste, mantenha Automático; verifique 18 linhas, fontes, datas e erros. Depois selecione Rolling GARCH, abra um ETF, verifique os três horizontes e os gráficos de Z e desvio. Em ETF recente, horizontes longos poderão estar indisponíveis corretamente.
6. Se houver falha, preserve o log do Streamlit; volte ao commit anterior caso necessário. O ZIP original não foi alterado.

## Páginas

- **Radar GARCH**: preços, histórico, indicadores híbridos 70/30 de 21 pregões, volatilidade absoluta, status, distâncias, Z, origem/fonte, cobertura, oportunidade completa/parcial. Seleção de linha abre gráfico. Candles/linha, fechar em cima/embaixo, CSV. Modos Automático, Fixo, Dinâmico e Rolling GARCH.
- **Fundamentos**: fichas dos 18, registro documental com links, taxa de administração e taxa global separadas, métricas de liquidez e risco, política de rendimentos quando confirmada, importação de evidência e série NAV/benchmark. A consulta B3 por botão é opcional e pode não retornar campos. O CSV `evidencias_oficiais.csv` inclui dados pontuais reais, com data e fonte; não é feed ao vivo.
- **Decision Radar**: Quality, Opportunity, adequação a prazo e contribuição à carteira. Defina horizonte, perda tolerada e filtro de acumulação. Para Decision, selecione Rolling GARCH e defina pesos e alvos em Portfólio. Não há nota completa por imputação. A nota parcial é apenas cobertura descritiva.
- **Portfólio**: capital inicial editável R$ 30.000, reserva separada, alvos por classe, pesos existentes e propostos, cotas inteiras, residual, comparação por classe, risco/correlação e sobreposição. Salve alvos (100%) e posição atual (até 100%), proposta pode ser 0 até completar. Proposta por classe usa somente Decision completo e não força seleção. CSV de holdings oficial opcional para sobreposição exata. Sessão não é persistência financeira.
- **Renda fixa**: cenários ETF × CDB × LCI/LCA × Tesouro, IR, taxas, custo, prazo e vencimento, equivalente CDI. Taxas de ofertas e cenário são entradas do usuário, não cotações de bancos. Pode consultar CDI efetivo SGS 12 no período histórico do ETF; não desconta taxa do ETF novamente do retorno observado.
- **Backtest**: seleciona método ou compara todos em intervalo comum a partir da primeira data elegível. Sinal no fechamento e execução teórica no fechamento seguinte; mesmos aportes e custo. Exporta CSV. Não há resultados embutidos.

## Metodologia quantitativa

Máximo de dez anos de histórico, sem mínimo para exibição. Yahoo Finance (`.SA`), COTAHIST B3 alternativo; séries independentes, sem mesclar preços brutos e ajustados. A consulta alternativa é acionada por histórico ruim (cobertura abaixo de 97% ou atraso >1 sessão, ou falha). Cobertura mede o intervalo desde a primeira observação, não garante cobertura desde a estreia. O melhor histórico disponível é escolhido por data, cobertura e extensão; fonte e avisos são mantidos. COTAHIST anual pode ser pesado. Calendário BVMF 2000–2040; o radar original conserva fallback de dias úteis para visualização, mas sinais móveis e retornos não são liberados sem calendário válido.

Ajustes usam o último bloco de pregões consecutivos. Não interpolam preços, não tratam retorno de múltiplos pregões como um só. GARCH(2,2) a partir de 252 retornos; GARCH(1,1) a partir de 100; EWMA 0,94 a partir de 21 ou se GARCH falhar. Verifica convergência, persistência e variâncias positivas. Limites são heurísticos. Preço/volume podem existir sem sinal.

Bandas calendário originais continuam disponíveis. O modo Fixo usa variância de todo período; Dinâmico usa drift e variância acumulada. Treino usa retorno ajustado quando disponível, e janela com mudança de fator de ajuste bloqueia sinal calendário. Sem ajuste, preço bruto é identificado e sujeito a eventos. Rolling GARCH usa origem o=t-H, H=21/126/252 sessões; treina até o fechamento da origem, e o alvo é apenas avaliação. Previsão da variância diária agregada em escala decimal; centro geométrico = P0 × exp(H μ/100), bandas = centro × exp(±k σ), z=ln(Pt/centro)/σ. Ajuste de escala por fator Adj Close/Close do alvo é operação de evento conhecido na avaliação, não ajuste de parâmetros com o preço-alvo. Exige origem e alvo e ausência de lacunas na janela. Retorno ajustado Yahoo é proxy de retorno total, sujeito a revisões, não base point-in-time arquivada. B3 bruto não garante correção de eventos.

LFTS11/LLFT11: Selic SGS 11 como referência econômica quando cobertura suficiente; usa apenas datas anteriores à origem, fallback média histórica com identificação. Para outros ETFs, média de até 252 retornos, não projeção garantida. Rolling atual usa último fechamento completo (exclui o dia corrente inclusive após o pregão, por prudência). O preço intradiário mostrado é separado. Gráfico móvel padrão 6 meses, opção 3/12/24, custo de ajuste diário sob demanda. Os três horizontes não são encurtados artificialmente. Bandas móveis não prometem ausência total de saltos. ±2σ não significa intervalo de confiança calibrado de 95%.

Hybrid Rank/percentil: mantém metodologia 70% previsão 21 pregões + 30% realizada; janela até 252 observações e mínimo 20 para rank. Parâmetros ARCH da amostra atual na série histórica: descrição retrospectiva, não sinal histórico causal ou IV Rank. Backtest não usa Hybrid Rank.

## Pontuações e evidências

Opportunity: cada Z mapeado por `clip(50 - 50*z/3,0,100)`, pesos 30/35/35. Nota completa só nos três horizontes; parcial e cobertura separados. Um desvio negativo não prova subavaliação/reversão. Em Decision só Rolling com retorno ajustado e três horizontes válidos.

Quality: 20 índice/ativos, 10 PL, 10 liquidez, 10 taxa global declarada, 15 tracking, 10 diversificação, 10 governança, 10 tributação, 5 histórico. Escalas objetivas e rubricas explícitas em `etf_scoring.py` e `etf_fundamentals.py`. Para índice/diversificação/governança/tributação, requer avaliação documental informada, com fonte e justificativa. Não se presume qualidade de gestora. Ausência de dados não é 0 nem nota alta. Exige 100% de cobertura para nota final; critérios qualitativos são julgamento informado, não nota publicada pela fonte. Dados fornecidos pelo usuário passam por validação de formato e prazo, não verificação automática de autenticidade. Volume Yahoo × fechamento é proxy. PL B3 sem competência explícita não entra na nota; taxa de administração não é convertida em taxa global. Taxa global declarada pode não incluir todos os custos de fundos subjacentes.

Importação: cada campo com `ticker,campo,valor,fonte,data_referencia,justificativa`, UTF-8. Modelos vazios disponíveis no painel. Dados de mercado fundamentais vencem em 90 dias; estáticos/documentais em 365 dias. Fontes e data da consulta separadas da competência quando conhecida. NAV e benchmark oficiais TR na mesma moeda e base, pelo menos 60 retornos comuns consecutivos; TE = desvio padrão das diferenças diárias × sqrt(252); TD = diferença acumulada em pontos percentuais. Não substituir benchmark por ETF parecido. Holdings exigem composição final look-through, mesma data, 100% dos pesos e identificadores consistentes; overlap = soma dos mínimos dos pesos comuns. Não inferir composição pela correlação.

Decision = 45% Quality + 25% Opportunity + 15% adequação + 15% contribuição (déficit de classe em relação à meta). Bloqueia nota se Quality <65, dados incompletos, perfil qualitativamente inadequado ou filtro de acumulação não satisfeito. Pesos e escalas são hipóteses não validadas fora da amostra. Prazos: curto até 1 ano, médio até 5, longo acima; classificação qualitativa, não suitability. Não é rating ou previsão de retorno. Carteira histórica com pesos constantes e rebalanceamento diário teórico, janela até 252 retornos comuns, mínimo 60, sem custos; drawdown, vol, correlação, CVaR, CDI/Sharpe/Sortino quando série BCB disponível. O risco cambial é refletido no preço BRL dos veículos B3, sem decomposição. Custos e exposições look-through só quando informados.

## Fontes e limites

- Yahoo Finance: mercado; não fonte oficial da B3 e pode estar incompleto.
- B3: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/ e https://borainvestir.b3.com.br/cotacoes/etfs/ . Histórico bruto, não ajustado. Página pública opcional pode mudar HTML.
- Banco Central: https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic ; SGS 12 CDI: https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados .
- Gestoras: URLs individuais no registro e em `evidencias_oficiais.csv`. CVM/FNET/ANBIMA podem fornecer documentação; não há conector automático universal implementado. Alguns campos exigem importação manual. Não foram verificadas ofertas de corretoras ou todos os dados de fundamentos em tempo real.
- UCITS direto: candidatos VUAA, CSPX, VWRA, VALU, CNDX, IWDA, EIMI, IB01, AGGU. Nenhum incluído sem confirmação individual do BTG. GPUS11, VWRA11, MUND11 já são veículos B3 com fundo UCITS subjacente.
- Tributação: cenário tradicional de IR regressivo (22,5/20/17,5/15), ETF RF segundo regra do PMR e documentação. Referência oficial: https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf . Confirmar alíquotas vigentes/condição pessoal. LCI/LCA alíquota informada. IOF abaixo de 30 dias não disponibilizado na tela. Rolagens pressupõem mesma taxa e sessões divididas entre vencimentos iguais; é cenário, não oferta ou cronograma exato de contratação. Tesouro usa cenário de retorno total, não precificação por curva.
- Backtest: índice de riqueza ajustado quando disponível, cotas equivalentes fracionárias, não execução real. Sem IR, juros do caixa, spread real ou controle completo de eventos na série bruta. Sem viés de ajuste de parâmetros pelo alvo no Rolling; dados Yahoo revisáveis, universo sobrevivente, sem base point-in-time completa. Backtest não comprova validade econômica dos sinais. Sem execução local com cotações reais devido à rede indisponível.

## Instalação e testes

```bash
python -m venv .venv
# ativar o ambiente conforme seu sistema
python -m pip install -r requirements.txt
python -m unittest -v test_radar test_radar_v3
streamlit run app.py
```

Backtest CLI (dados consultados na execução):

```bash
python backtest.py --ticker LFTS11 --inicio 2024-01-01 --modo "Rolling GARCH" --aporte 100
```

Os testes unitários e de integração mock usam dados artificiais apenas como fixtures matemáticas e são separados do aplicativo. Veja `TESTES.txt`, `AUDITORIA.md`, `INVENTARIO_FUNCOES.md` e `ALTERACOES.patch` para a auditoria. O ambiente de elaboração não tem streamlit/yfinance/arch instalados nem acesso HTTP real a B3/BCB; sintaxe, matemática, testes com pandas/NumPy/SciPy/Plotly/calendário e integração simulada foram executados, não a implantação real.
