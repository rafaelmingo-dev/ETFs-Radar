# GARCH Radar ETFs Brasil — v2.0

Radar de 17 ETFs e 1 BDR de ETF negociados na B3, em reais. Mantém o universo original, três horizontes (mensal, semestral e anual), bandas ±1,5σ e ±2σ, Hybrid Rank, Hybrid Percentil, atualização, ordenação e gráficos de até 24 meses.

## Instalação / publicação

Extraia o ZIP. Envie **todos** os arquivos (incluindo `radar_core.py` e `.streamlit/config.toml`) à raiz do repositório GitHub. Não envie apenas o ZIP. O `.gitignore` pode estar oculto. Para atualizar o app existente, use o mesmo repositório e confirme as substituições. Para um novo app, crie outro repositório.

No Streamlit Community Cloud: Repository = seu repositório; Branch = main; Main file path = app.py; Python = 3.12. As dependências são instaladas pelo requirements.txt. Não requer chaves API.

Localmente: `python -m pip install -r requirements.txt` e `streamlit run app.py`. Testes: `python -m unittest -v test_radar`.

## Fontes de dados

1. Yahoo Finance (via yfinance): download diário de até 10 anos; segunda tentativa via history(period=max), com corte em 10 anos; cotação intradiária quando disponível.
2. B3 COTAHIST anual, mercado à vista, moeda BRL: fonte alternativa se Yahoo não devolver série válida. Usa preços brutos oficiais, não ajustados por proventos. Não emenda Yahoo ajustado com B3 bruto. A disponibilidade depende de rede, cobertura e publicação. O download anual pode ser pesado.
3. BCB SGS 11: Selic efetiva diária, referência econômica para LFTS11 e LLFT11. Não é garantia de rendimento nem substitui índice oficial específico do fundo.

Referências: https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/ ; https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic .

Não há cotação fictícia, interpolação, preenchimento artificial de histórico ou API de demonstração no aplicativo. Candles inválidos são descartados; preço mais recente e fonte são identificados. Preços podem estar atrasados. Se nenhuma fonte devolver dados, mantém o ativo na tabela com diagnóstico, sem inventar números. Cache de dados: 6h; cálculos: 24h; botão Atualizar limpa os caches. A série de preço bruto pode refletir desdobramentos e proventos; o radar não valida automaticamente todos os eventos corporativos ou lacunas de pregões.

## Modelos e interpretação

- Não exige 500 observações para exibir ativos. Usa o máximo disponível até dez anos. Mínimo de 21 retornos para estimar volatilidade; 252+ tenta GARCH(2,2), 100–251 tenta GARCH(1,1), abaixo disso usa EWMA. GARCH(1,1) e EWMA são alternativas em caso de falha de ajuste. Verifica convergência, parâmetros, persistência e variâncias; reescala retornos para melhorar estabilidade numérica. Limites são escolhas de projeto, não garantias de robustez.
- Hybrid: 70% volatilidade prevista pelo modelo utilizado, 30% volatilidade realizada de 21 pregões; janela até 252 valores. Rank/percentil exigem pelo menos 20 valores híbridos; rank exige amplitude positiva. É proxy histórica, não IV Rank. As previsões históricas do híbrido GARCH usam parâmetros estimados na amostra completa: indicador descritivo, não backtest fora da amostra.
- Fixo: método original de bandas horizontais, P0 exp(±k sigma), com variância prevista para o período inteiro; usa retorno log de fechamento bruto para manter unidade com preço plotado.
- Dinâmico: P0 exp(mu*t ± k*sqrt(sum variâncias até t)); mu em unidades log diárias, variância em unidades compatíveis. O drift é média de até 252 retornos observados antes da âncora. Para LFTS11/LLFT11, quando há cobertura suficiente do SGS, usa Selic histórica mais desvio médio e modela resíduos; se indisponível, usa média histórica observada e informa fallback. A volatilidade é uma previsão, não intervalo de confiança calibrado.
- Automático: dinâmico para renda fixa brasileira e americana; fixo para ações, ouro e dólar. A renda fixa estrangeira é medida em BRL, incluindo câmbio no retorno observado; não há decomposição separada do risco cambial. Usuário pode alternar qualquer ativo para ambos os modos.
- Períodos são ajustados apenas com informações anteriores à data-base. Para ETF jovem, âncora posterior ao início do período é permitida e identificada como parcial; nunca desenha bandas antes dela. Falha de um horizonte não invalida outros. Calendário BVMF, com fallback dias úteis quando necessário.
- Z = ln(preço/centro)/sigma. Valores negativos indicam preço abaixo da trajetória, não preço intrinsecamente barato. Para bandas dinâmicas, alerta de proximidade usa |Z|>=1,25; para fixas, mantém limiar original de 1%.
- Não espere uma queda obrigatória para aplicar em ETF de Selic. O rendimento acumulado desloca a trajetória central. Compare custos, liquidez, taxa de juros, horizonte e valor da cota. Bandas não garantem reversão nem ganho.

## Backtest opcional

`python backtest.py --ticker LFTS11 --inicio 2024-01-01 --modo Dinâmico --aporte 100`

Usa apenas histórico real baixado na execução. Compara compras mensais com espera por Z<=-1,5, usando o fechamento seguinte ao sinal e aportes mensais iguais; caixa não investido permanece na conta simulada sem juros, cotas fracionárias teóricas. O comparador DCA usa o primeiro fechamento do mês. Não inclui proventos, tributos, custo de oportunidade do caixa ou eventos corporativos; aceita custo hipotético em pontos-base por compra. Resultado não demonstra executabilidade. Não há resultado de backtest real embutido.

## Limitações da entrega

Testes locais com fixtures artificiais isoladas verificam matemática e parsing, não rentabilidade. O ambiente de elaboração não dispõe de conexão direta às APIs nem de arch/streamlit/yfinance instalados. A execução real dos modelos ARCH, compatibilidade integral de dependências e renderização no Streamlit Cloud precisam de validação na publicação. NAV, bid/ask executável e tracking difference oficial não são fabricados: não implementados por falta de fonte confiável por ativo. O comparativo Selic observado é exibido quando há dados coincidentes, não tracking difference oficial. Não há decomposição por curva de juros, IPCA futuro ou risco cambial separado.
