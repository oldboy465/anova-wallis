\# 📊 Análise Estatística de Coordenadas (GUI)



Este é um aplicativo desktop desenvolvido em \*\*Python\*\*, utilizando a arquitetura \*\*MVC (Model-View-Controller)\*\* e a biblioteca \*\*Tkinter\*\*. O objetivo principal é automatizar a análise estatística comparativa de séries temporais de coordenadas (E, N, U) provenientes de diferentes lançamentos, oferecendo uma interface gráfica amigável e relatórios corporativos exportáveis.



\## 🚀 Funcionalidades



\- \*\*Importação Dinâmica:\*\* Leitura automática de arquivos Excel (`.xlsx`, `.xls`), com tratamento inteligente de decimais (conversão de vírgula para ponto).

\- \*\*Seleção de Variáveis:\*\* Interface com checkboxes para escolha das variáveis a serem comparadas.

\- \*\*Pipeline Estatístico Completo:\*\*

&#x20; - Estatística Descritiva (Média, Mediana, Desvio Padrão, Mínimo e Máximo).

&#x20; - Teste de Normalidade (Shapiro-Wilk).

&#x20; - Teste de Homocedasticidade (Levene).

&#x20; - Testes Comparativos: \*\*ANOVA\*\* (Paramétrico) ou \*\*Kruskal-Wallis\*\* (Não Paramétrico), definidos automaticamente via lógica booleana do sistema.

\- \*\*Exportação Profissional:\*\* Geração de um novo arquivo Excel contendo planilhas separadas para cada teste, formatação limpa (estilo corporativo) e conclusão interpretativa clara (Diferença Significativa vs. Sem Diferença).



\## 🛠️ Tecnologias Utilizadas



\- \*\*Python 3.x\*\*

\- \*\*Tkinter / ttk:\*\* Para a Interface Gráfica (View).

\- \*\*Pandas:\*\* Manipulação e estruturação de DataFrames (Model).

\- \*\*Scipy (`scipy.stats`):\*\* Motor matemático para os testes de hipótese.

\- \*\*XlsxWriter:\*\* Exportação formatada para Excel.



\## ⚙️ Pré-requisitos e Instalação



Antes de executar, certifique-se de ter o Python instalado. Clone o repositório e instale as dependências executando o comando abaixo no seu terminal:



```bash

pip install pandas scipy openpyxl xlsxwriter

