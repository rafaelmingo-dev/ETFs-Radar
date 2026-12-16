# GARCH Radar Brasil — Streamlit

Painel com:

- 17 ETFs e 1 BDR de ETF da B3;
- GARCH(2,2);
- bandas fixas mensais, semestrais e anuais de ±1,5σ e ±2σ;
- Hybrid Rank e Hybrid Percentil em uma janela de 252 observações;
- volatilidade híbrida composta por 70% da previsão GARCH de 21 dias e 30% da volatilidade realizada de 21 dias;
- tabela interativa com seleção de ativo;
- gráfico detalhado dos últimos 24 meses;
- botão para fechar o gráfico e retornar à tabela;
- cache de históricos e cálculos pesados;
- suporte a ETFs e BDR de ETF da B3, em reais.

## Estrutura do projeto

```text
garch-radar-brasil/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .streamlit/
    └── config.toml
```

## Etapa 1 — arquivos prontos

Todos os arquivos necessários para o Streamlit Community Cloud já estão nesta pasta.

Não coloque comandos `%pip`, `!pip`, `ipywidgets` ou `google.colab` no `app.py`. As bibliotecas são instaladas automaticamente a partir do `requirements.txt`.

## Etapa 2 — criar a conta e o repositório no GitHub

1. Acesse o GitHub pelo navegador.
2. Clique em **Sign up**.
3. Informe seu e-mail, crie uma senha e escolha um nome de usuário.
4. Confirme o e-mail enviado pelo GitHub.
5. Depois de entrar, clique no símbolo **+** no canto superior direito.
6. Clique em **New repository**.
7. Em **Repository name**, escreva:

   ```text
   garch-radar-brasil
   ```

8. Escolha **Private** para manter o código reservado, ou **Public** se não houver problema em deixá-lo visível.
9. Não é necessário adicionar README, `.gitignore` ou licença, pois esses arquivos já estão prontos nesta pasta.
10. Clique em **Create repository**.
11. Na página do repositório vazio, clique em **uploading an existing file** ou em **Add file → Upload files**.
12. Extraia o arquivo ZIP recebido antes do envio.
13. Envie o conteúdo da pasta `garch-radar-brasil`, preservando a pasta `.streamlit`.
14. Confirme que a estrutura no GitHub ficou assim:

   ```text
   .streamlit/config.toml
   .gitignore
   README.md
   app.py
   requirements.txt
   ```

15. No campo de confirmação, escreva algo como:

   ```text
   Primeira versão do GARCH Radar
   ```

16. Clique em **Commit changes**.

## Teste local opcional

Com Python 3.12 instalado:

```bash
python -m venv .venv
```

Ative o ambiente e execute:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Publicação no Streamlit Community Cloud

Depois de concluir a Etapa 2, conecte sua conta do GitHub ao Streamlit Community Cloud e selecione:

```text
Repository: seu-usuario/garch-radar-brasil
Branch: main
Main file path: app.py
Python: 3.12
```

O código não contém senhas, chaves de API ou dados privados.

## Observação técnica

Hybrid Rank e Hybrid Percentil são proxies baseadas no histórico do ativo. Não representam IV Rank nem volatilidade implícita observada diretamente nos preços das opções.
