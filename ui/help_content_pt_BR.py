"""
Quantyx Documentation System - Repositório de Conteúdo (Português - Brasil)
Documentação técnica completa dos 25 tópicos do Quantyx em Português (BR).
"""

TOPICS = [
    {
        "id": "intro",
        "title": "1. Introdução e Visão Geral do Sistema",
        "category": "Visão Geral",
        "keywords": ["introdução", "quantyx", "visão geral", "arquitetura", "eda", "pyqt6", "pyqtgraph", "alto desempenho"],
        "summary": "Visão geral do Quantyx, sua arquitetura, objetivos industriais e recursos de alto desempenho.",
        "content_html": r"""
<h2>1. Introdução e Visão Geral do Sistema</h2>
<p>O <b>Quantyx</b> é uma plataforma desktop corporativa de alto desempenho projetada para <b>Análise Exploratória de Dados (EDA)</b>, <b>Pré-processamento</b>, <b>Remoção de Outliers</b>, <b>Controle Estatístico de Processo (Minitab)</b>, <b>Machine Learning</b> e <b>Otimização</b> em ambientes industriais e científicos.</p>
<div class="note-box">
    <b>Missão Principal:</b> Fornecer um ambiente unificado, ágil e interativo onde engenheiros de processo, cientistas de dados e analistas possam carregar grandes volumes de dados, filtrar variáveis dinamicamente, criar gráficos de nível de publicação (estilo Minitab/Excel/Tableau), treinar modelos preditivos e gerar apresentações em PowerPoint em segundos — sem escrever código.
</div>
<h3>Destaques da Arquitetura</h3>
<ul>
    <li><b>Gráficos Acelerados por Hardware (PyQtGraph &amp; PyQt6):</b> Renderiza milhões de pontos com zoom e pan fluidos.</li>
    <li><b>Exportação para Publicação (Matplotlib 300/600 DPI):</b> Exportação vetorial (SVG/PDF) e raster de alta resolução (PNG) mantendo a fidelidade visual das customizações.</li>
    <li><b>Integração com Databricks SQL:</b> Conector nativo com credenciais salvas com segurança e execução em segundo plano.</li>
    <li><b>Hub de Machine Learning e Otimização:</b> PCA, K-Means, KNN, Random Forest, XGBoost (Single e Multi-Output), Auto-Tune e Otimização Meta-heurística (GA/PSO).</li>
    <li><b>Automação de PowerPoint (Galeria):</b> Captura de gráficos em alta resolução e compilação automática em modelos corporativos <code>.pptx</code>.</li>
    <li><b>Internacionalização Completa:</b> Troca dinâmica de idioma em tempo real entre <b>English</b>, <b>Português (BR)</b> e <b>Español</b>.</li>
</ul>
"""
    },
    {
        "id": "requirements",
        "title": "2. Instalação e Requisitos do Sistema",
        "category": "Configuração",
        "keywords": ["requisitos", "instalação", "hardware", "python", "windows", "dependências"],
        "summary": "Pré-requisitos de hardware, dependências de software e formatos de instalação do Quantyx.",
        "content_html": r"""
<h2>2. Instalação e Requisitos do Sistema</h2>
<h3>Requisitos de Hardware</h3>
<table class="doc-table">
    <tr><th>Componente</th><th>Mínimo</th><th>Recomendado</th></tr>
    <tr><td>Sistema Operacional</td><td>Windows 10 (64 bits)</td><td>Windows 11 (64 bits)</td></tr>
    <tr><td>Processador (CPU)</td><td>Intel Core i3 / AMD Ryzen 3</td><td>Intel Core i7 / AMD Ryzen 7 (8+ núcleos)</td></tr>
    <tr><td>Memória RAM</td><td>8 GB</td><td>16 GB a 32 GB (para grandes bases industriais)</td></tr>
    <tr><td>Espaço em Disco</td><td>1 GB livre</td><td>5 GB livres (SSD recomendado)</td></tr>
    <tr><td>Resolução</td><td>1366 x 768</td><td>1920 x 1080 (Full HD) ou superior</td></tr>
</table>
<h3>Dependências Principais</h3>
<ul>
    <li><code>PyQt6</code>, <code>pyqtgraph</code>, <code>matplotlib</code>, <code>pandas</code>, <code>numpy</code>, <code>scipy</code></li>
    <li><code>scikit-learn</code>, <code>xgboost</code>, <code>pyarrow</code>, <code>openpyxl</code>, <code>python-pptx</code>, <code>python-docx</code>, <code>databricks-sql-connector</code></li>
</ul>
"""
    },
    {
        "id": "interface",
        "title": "3. Arquitetura da Interface e Navegação",
        "category": "Interface",
        "keywords": ["interface", "navegação", "docks", "menus", "barra de ferramentas", "workspace"],
        "summary": "Visão detalhada dos painéis encaixáveis (docks), menus principais e barra de ferramentas.",
        "content_html": r"""
<h2>3. Arquitetura da Interface e Navegação</h2>
<p>O Quantyx utiliza painéis modulares (<code>QDockWidget</code>) que podem ser redimensionados, acoplados, flutuantes ou empilhados em abas conforme a preferência do usuário.</p>
<ul>
    <li><b>Página Inicial (Welcome / Home):</b> Ao abrir, o Quantyx exibe uma tela inicial limpa com ações rápidas (<code>Carregar Dados</code>, <code>Databricks SQL</code>, <code>Abrir Projeto</code>) e 6 cards para acessar todos os hubs (<b>Gráficos e Qualidade</b>, <b>Machine Learning</b>, <b>Pré-processamento</b>, <b>Otimização</b>, <b>Tabela Dinâmica</b> e <b>Ajuda</b>). Use o botão <b>🏠 Início</b> na toolbar para voltar a qualquer momento.</li>
    <li><b>Barra de Menus:</b> <code>Arquivo</code>, <code>Dados SQL</code>, <code>Pré-processamento</code> (inclui Colunas Calculadas <code>fx</code> e Pivot Hub), <code>Ferramentas de IA</code> (Machine Learning e Otimização), <code>Configurações</code> (Tema e Idioma) e <code>Ajuda</code>.</li>
    <li><b>Painel de Variáveis (Esquerda):</b> Seleção de <b>Eixo X</b>, <b>Eixo Y</b>, <b>Eixo Y2 (Secundário)</b>, <b>Colorir por</b>, <b>Regra Booleana de Cor</b>, <b>Painel por (Facetas)</b> e o botão <code>Atualizar Gráfico</code>.</li>
    <li><b>Painel de Propriedades do Gráfico (Direita):</b> Seções recolhíveis para Presets de Estilo, Opções do Gráfico, Cores/Séries, Escala de Cor, Eixos X/Y/Y2, Referências e Anotações, Legenda e Texto/Figura.</li>
    <li><b>Painel de Filtros, Galeria de Relatório e Tabela de Dados:</b> Acessíveis simultaneamente sem perder o contexto visual.</li>
</ul>
"""
    },
    {
        "id": "ingestion",
        "title": "4. Importação de Dados e Formatos Suportados",
        "category": "Dados",
        "keywords": ["importação", "csv", "excel", "xlsx", "parquet", "feather", "carregar"],
        "summary": "Formatos de arquivos suportados, carregamento assíncrono e exportação de dados filtrados.",
        "content_html": r"""
<h2>4. Importação de Dados e Formatos Suportados</h2>
<p>Acesse <b>Arquivo → Carregar Dados...</b> para importar datasets em segundo plano sem travar a interface:</p>
<ul>
    <li><b>CSV / TXT (<code>.csv</code>, <code>.txt</code>):</b> Detecção automática de delimitador e codificação.</li>
    <li><b>Excel (<code>.xlsx</code>, <code>.xls</code>):</b> Leitura direta de planilhas corporativas.</li>
    <li><b>Parquet / Feather (<code>.parquet</code>, <code>.feather</code>):</b> Formatos colunares ultrarrápidos para milhões de linhas.</li>
</ul>
<p>Para salvar o subconjunto filtrado atual, use <b>Arquivo → Exportar Dados Filtrados...</b>.</p>
"""
    },
    {
        "id": "databricks",
        "title": "5. Integração com Databricks SQL",
        "category": "Dados",
        "keywords": ["databricks", "sql", "lakehouse", "consulta", "token", "credenciais"],
        "summary": "Conexão nativa com Databricks SQL, armazenamento de credenciais e consultas salvas.",
        "content_html": r"""
<h2>5. Integração com Databricks SQL</h2>
<p>Acesse <b>Dados SQL → Importar do Databricks SQL...</b> para consultar diretamente seu Lakehouse:</p>
<ol>
    <li>Informe o <b>Hostname do Servidor</b>, <b>Caminho HTTP (HTTP Path)</b> e <b>Token de Acesso</b>.</li>
    <li>Marque <b>Salvar Credenciais</b> para reutilização futura com segurança.</li>
    <li>Use o gerenciador de <b>Consultas Salvas</b> (<code>Salvar Consulta Como...</code> / <code>Excluir</code>) para manter suas queries frequentes.</li>
    <li>Clique em <b>Executar Consulta</b> para carregar o resultado diretamente no Quantyx.</li>
</ol>
"""
    },
    {
        "id": "exploration",
        "title": "6. Exploração de Dados e Tabela de Dados",
        "category": "Exploração",
        "keywords": ["tabela", "dados", "estatísticas", "descritivas", "exploração", "seleção"],
        "summary": "Visualização tabular de alta performance, destaque por clique no gráfico e estatísticas descritivas.",
        "content_html": r"""
<h2>6. Exploração de Dados e Tabela de Dados</h2>
<p>O painel <b>Tabela de Dados</b> exibe o dataset filtrado usando um modelo virtualizado que suporta grandes volumes sem consumo excessivo de memória.</p>
<ul>
    <li><b>Clique no Gráfico → Linha na Tabela:</b> Ao clicar em um ponto do gráfico de dispersão, a linha correspondente é destacada automaticamente na Tabela de Dados.</li>
    <li><b>Arredondamento Rápido de Colunas (10³ a 10⁻³):</b> Clique no cabeçalho (ou com o botão direito em qualquer célula) de uma coluna numérica para arredondar todos os valores para a potência de 10 desejada (<code>10³</code>, <code>10²</code>, <code>10¹</code>, <code>10⁰</code>, <code>10⁻¹</code>, <code>10⁻²</code>, <code>10⁻³</code>) com arredondamento clássico (ex.: 80/81/83 → 80, 85 → 90), totalmente reversível via <b>↩ Restaurar Valores Originais</b> ou como nova coluna.</li>
    <li><b>Aba Estatísticas Descritivas:</b> Exibe contagem, ausentes, média, mediana, desvio padrão, variância, quartis (Q1/Q2/Q3), mínimo, máximo, assimetria, curtose e Top 10 frequências para variáveis categóricas.</li>
    <li><b>Hub Dedicado de Tabela Dinâmica (Pivot Hub):</b> Acesse pelo card <b>Tabela Dinâmica e Dados</b> na Página Inicial (ou <b>Pré-processamento → Abrir Hub de Tabela Dinâmica</b>). Monte tabelas dinâmicas com <b>arrastar e soltar (drag-and-drop)</b> para Linhas, Colunas e Valores, duplo clique inteligente, badges de tipo (<code>[Abc]</code>/<code>[123]</code>), chips com botão <code>×</code>, guia em 3 passos com <b>✨ Montar Tabela Dinâmica Sugerida</b>, painel de <b>Filtros</b> ao vivo na lateral direita, 13 agregações (incluindo P10/Q1/Q3/P90), percentuais, Totais, Heatmap condicional, cópia para Excel, exportação <code>.xlsx/.csv</code> e <b>📊 Enviar para os Gráficos</b> (com restauração do dataset original em 1 clique).</li>
</ul>
"""
    },
    {
        "id": "filters",
        "title": "7. Filtros Interativos em Cascata",
        "category": "Filtragem",
        "keywords": ["filtros", "cascata", "numérico", "categórico", "data", "período"],
        "summary": "Filtragem combinada para colunas numéricas, categóricas e temporais com atualização em cascata.",
        "content_html": r"""
<h2>7. Filtros Interativos em Cascata</h2>
<p>No painel <b>Filtros</b>, selecione qualquer coluna para aplicar critérios adaptados automaticamente ao tipo de dado:</p>
<ul>
    <li><b>Numérico:</b> Operadores <code>&gt;</code>, <code>&lt;</code>, <code>==</code>, <code>&gt;=</code>, <code>&lt;=</code>, <code>!=</code>.</li>
    <li><b>Categórico:</b> Lista com caixas de seleção e botões <code>Selecionar Todos</code> / <code>Desmarcar Todos</code>.</li>
    <li><b>Data/Hora:</b> Seletor de calendário para Data Inicial e Data Final.</li>
</ul>
<p>Todos os filtros ativos são listados na parte inferior e podem ser removidos individualmente ou limpos de uma vez.</p>
"""
    },
    {
        "id": "plots",
        "title": "8. Gráficos Estatísticos, Qualidade e Visualização",
        "category": "Visualização",
        "keywords": ["scatter", "histograma", "boxplot", "barras", "linha", "correlação", "imr", "probabilidade", "minitab", "cpk"],
        "summary": "Todos os tipos de gráficos disponíveis: Dispersão, Histograma + Capacidade, Box Plot, Barras, Linha, Correlação, Carta I-MR e Gráfico de Probabilidade Normal.",
        "content_html": r"""
<h2>8. Gráficos Estatísticos, Qualidade e Visualização</h2>
<ul>
    <li><b>Gráfico de Dispersão (Scatter):</b> Suporte a tamanho por variável, rótulos de dados, linha de tendência (Linear, Polinomial 2/3, LOESS) com IC 95%, elipse de confiança 95%, eixo Y2 secundário, escala de cor contínua e facetas.</li>
    <li><b>Histograma + Capacidade (Minitab):</b> Métodos de binning (Auto, Sturges, Scott, Freedman-Diaconis, Fixo), escala (Contagem, %, Densidade, Acumulada), ajuste Normal/KDE e cálculo completo de capacidade (<b>LSL, USL, Alvo, Cp, Cpk, Pp, Ppk, Cpm, % dentro da especificação e PPM</b>).</li>
    <li><b>Box Plot:</b> Bigodes configuráveis (1.5×IQR, P5–P95, Mín–Máx), ordenação, marcador de média (◆), conexão de médias, sobreposição de pontos (jitter), contagem (n), orientação horizontal e tabela de dados no eixo X.</li>
    <li><b>Gráfico de Barras:</b> Agregações (Contagem, Média, Soma, Mediana, Mín, Máx), barras de erro (DP, EP, IC 95%), layouts (Agrupado, Empilhado, Empilhado 100%), rótulos de valor e modo horizontal.</li>
    <li><b>Gráfico de Linhas:</b> Agregação em X, faixa de dispersão (±DP, IC 95%, Mín–Máx), modo degrau/área, média móvel, destaque de extremos e eixo Y2 secundário.</li>
    <li><b>Matriz de Correlação:</b> Mapa de calor interativo das correlações numéricas.</li>
    <li><b>Carta de Controle (I-MR):</b> Cartas sincronizadas de Valores Individuais (I) e Amplitude Móvel (MR) com limites UCL/LCL e destaque em vermelho para pontos fora de controle.</li>
    <li><b>Gráfico de Probabilidade Normal:</b> Escala de probabilidade normal estilo Minitab, bandas de confiança de 95% e teste de Anderson-Darling (AD e P-Value).</li>
    <li><b>Gráfico de Pizza / Rosca (Pie / Donut):</b> Proporções por categoria (contagem ou soma/média/mediana de uma variável Y), modo Rosca ajustável (0–75%), agrupamento automático Top N ("Outros"), destaque da maior fatia e exportação em alta resolução.</li>
    <li><b>Gráfico Radar (Spider):</b> Perfil multivariado comparando 3+ variáveis numéricas selecionadas (normalização Min-Max 0–100%, Máximo ou Bruto), com comparação por grupo via <b>Colorir por</b>, preenchimento translúcido e anéis configuráveis.</li>
</ul>
"""
    },
    {
        "id": "properties",
        "title": "9. Customização de Gráficos, Presets, Anotações e Interatividade",
        "category": "Visualização",
        "keywords": ["customização", "propriedades", "presets", "anotações", "crosshair", "desfazer", "eixos", "legenda", "matplotlib"],
        "summary": "Guia completo do painel Propriedades do Gráfico, Presets locais, Anotações ilimitadas, Mira (Crosshair), Desfazer/Refazer e Exportação para Publicação.",
        "content_html": r"""
<h2>9. Customização de Gráficos, Presets, Anotações e Interatividade</h2>
<ul>
    <li><b>Presets de Estilo Locais:</b> Salve, aplique e exclua configurações completas de estilo (em <code>%APPDATA%\Quantyx\presets\</code>) ou use os presets integrados (<i>Minitab Classic</i>, <i>Tableau Clean</i>, <i>Publication Grayscale</i>, <i>Executive Dark</i>).</li>
    <li><b>Opções do Gráfico:</b> Controles dinâmicos específicos para cada aba (marcadores, tamanho, opacidade, binning, LSL/USL, agregação, etc.).</li>
    <li><b>Eixos X, Y e Y2 Avançados:</b> Escala Linear/Log, inversão de eixo, limites Mín/Máx, formato de ticks (Auto, Fixo, Científico, Percentual, Milhares), casas decimais, rotação, fonte e grade.</li>
    <li><b>Referências e Anotações Ilimitadas:</b> Adicione linhas horizontais/verticais, faixas sombreadas e notas de texto livres com cor, estilo e opacidade.</li>
    <li><b>Interatividade:</b> Mira (Crosshair) com leitura precisa, duplo clique em qualquer elemento do gráfico (título, eixo, legenda) para abrir diretamente a seção correspondente nas Propriedades, menu de contexto (botão direito) e <b>Desfazer/Refazer (Ctrl+Z / Ctrl+Y)</b>.</li>
    <li><b>Exportação para Publicação:</b> Use <b>Arquivo → Exportar Gráfico (Qualidade de Publicação)...</b> para gerar PNG (150/300/600 DPI), SVG ou PDF via Matplotlib, ou <b>Ctrl+Shift+C</b> para copiar direto para a área de transferência.</li>
</ul>
"""
    },
    {
        "id": "preprocessing",
        "title": "10. Pré-processamento e Limpeza de Dados",
        "category": "Pré-processamento",
        "keywords": ["pré-processamento", "imputação", "escalonamento", "normalização", "nan", "knn", "minmax", "standard"],
        "summary": "Imputação de valores ausentes (Média, Mediana, Moda, KNN) e escalonamento de variáveis (MinMax, Padronização).",
        "content_html": r"""
<h2>10. Pré-processamento e Limpeza de Dados</h2>
<p>Acesse <b>Pré-processamento de Dados → Abrir Ferramentas de Pré-processamento</b>:</p>
<ul>
    <li><b>Imputação de Valores Ausentes:</b> Selecione as colunas numéricas e escolha entre <b>Média</b>, <b>Mediana</b>, <b>Moda</b> ou <b>KNN</b> (5 vizinhos mais próximos).</li>
    <li><b>Escalonamento e Normalização:</b> Aplique <b>MinMax</b> ([0, 1]) ou <b>Padronização (Z-Score)</b> (média 0, desvio padrão 1).</li>
    <li><b>Colunas Calculadas (fx):</b> Clique no botão <code>fx</code> no painel Variáveis (ou em <b>Pré-processamento → Colunas Calculadas (fx)...</b>) para criar colunas derivadas com fórmulas seguras estilo Excel/Minitab (ex: <code>([YS]/[TS])*100</code>, <code>if([Temp]&gt;800, "Alto", "Normal")</code>, <code>zscore([X])</code>, <code>rolling_mean([Y], 5)</code>) e prévia ao vivo.</li>
    <li>Clique em <b>Voltar para os Gráficos</b> para continuar a análise com o dataset limpo.</li>
</ul>
"""
    },
    {
        "id": "outliers",
        "title": "11. Gerenciamento de Outliers (Isolation Forest e Seleção Manual)",
        "category": "Pré-processamento",
        "keywords": ["outliers", "anomalias", "isolation forest", "remoção", "manual"],
        "summary": "Detecção automática via Isolation Forest e seleção/remoção interativa de pontos anômalos.",
        "content_html": r"""
<h2>11. Gerenciamento de Outliers</h2>
<ul>
    <li><b>Detecção Automática (Isolation Forest):</b> Identifica registros anômalos automaticamente (taxa de contaminação de 5%) destacando-os em vermelho.</li>
    <li><b>Seleção Manual:</b> Clique diretamente em pontos do gráfico no modo de pré-processamento para marcá-los em laranja.</li>
    <li><b>Remoção Segura:</b> Clique em <code>Remover Pontos Selecionados</code> para excluir definitivamente os outliers do dataset ativo ou <code>Limpar Seleção</code> para cancelar.</li>
</ul>
"""
    },
    {
        "id": "ml_hub",
        "title": "12. Visão Geral do Hub de Machine Learning",
        "category": "Machine Learning",
        "keywords": ["machine learning", "ml", "hub", "supervisionado", "não supervisionado"],
        "summary": "Arquitetura do Hub de Machine Learning para modelagem não supervisionada e supervisionada.",
        "content_html": r"""
<h2>12. Visão Geral do Hub de Machine Learning</h2>
<p>Acesse <b>Machine Learning → Abrir Hub de Machine Learning</b> para treinar e avaliar modelos sem código:</p>
<ul>
    <li><b>Não Supervisionado:</b> PCA (Análise de Componentes Principais) e K-Means (Clusterização).</li>
    <li><b>Supervisionado:</b> K-Nearest Neighbors (KNN), Random Forest e XGBoost para <b>Classificação</b> ou <b>Regressão</b>.</li>
</ul>
"""
    },
    {
        "id": "ml_models",
        "title": "13. Referência de Modelos de Machine Learning",
        "category": "Machine Learning",
        "keywords": ["pca", "kmeans", "knn", "random forest", "xgboost", "modelos", "hiperparâmetros"],
        "summary": "Descrição técnica dos algoritmos e hiperparâmetros disponíveis no Hub de ML.",
        "content_html": r"""
<h2>13. Referência de Modelos de Machine Learning</h2>
<ul>
    <li><b>PCA:</b> Redução de dimensionalidade linear exibindo variância explicada e projeção 2D.</li>
    <li><b>K-Means:</b> Agrupamento particional controlado pelo parâmetro <code>K</code> (número de clusters).</li>
    <li><b>KNN:</b> Classificação ou regressão baseada nos <code>K</code> vizinhos mais próximos.</li>
    <li><b>Random Forest:</b> Conjunto de árvores de decisão controlado por <code>Árvores</code> e <code>Profundidade Máx.</code>, com gráfico de <b>Importância das Variáveis</b>.</li>
    <li><b>XGBoost:</b> Gradient Boosting de alta performance controlado por <code>Árvores</code>, <code>Profundidade Máx.</code> e <code>Taxa de Aprendizado</code>.</li>
</ul>
"""
    },
    {
        "id": "ml_training",
        "title": "14. Treinamento de Modelos e Auto-Otimização",
        "category": "Machine Learning",
        "keywords": ["treinamento", "auto-tune", "hiperparâmetros", "validação cruzada"],
        "summary": "Como configurar variáveis de entrada, alvo(s), treinar modelos e usar o Auto-Tune.",
        "content_html": r"""
<h2>14. Treinamento de Modelos e Auto-Otimização</h2>
<ol>
    <li>Selecione a aba do algoritmo desejado no Hub de ML.</li>
    <li>Defina a <b>Tarefa</b> (Classificação ou Regressão) e selecione um ou mais <b>Alvos (Y)</b>.</li>
    <li>Ajuste os hiperparâmetros manualmente ou clique em <b>✨ Auto-Otimizar</b> (RandomizedSearchCV com validação cruzada 3-fold).</li>
    <li>Clique em <b>Treinar Modelo</b> para executar em segundo plano.</li>
</ol>
"""
    },
    {
        "id": "ml_eval",
        "title": "15. Avaliação de Modelos e Métricas de Desempenho",
        "category": "Machine Learning",
        "keywords": ["avaliação", "métricas", "r2", "rmse", "acurácia", "matriz de confusão", "importância"],
        "summary": "Interpretação das métricas de Regressão (R², RMSE), Classificação (Acurácia, Matriz de Confusão) e Importância das Variáveis.",
        "content_html": r"""
<h2>15. Avaliação de Modelos e Métricas de Desempenho</h2>
<ul>
    <li><b>Regressão:</b> Gráfico Real vs. Previsto com linha ideal 45° e métricas <b>R²</b> e <b>RMSE</b>.</li>
    <li><b>Classificação:</b> <b>Acurácia</b> global e <b>Matriz de Confusão</b> detalhada.</li>
    <li><b>Importância das Variáveis:</b> Disponível para Random Forest e XGBoost para validar a relevância física/operacional de cada variável.</li>
</ul>
"""
    },
    {
        "id": "ml_predict",
        "title": "16. Previsões e Fluxo de Inferência em Produção",
        "category": "Machine Learning",
        "keywords": ["previsão", "inferência", "pkl", "salvar modelo", "carregar modelo"],
        "summary": "Como salvar modelos treinados (.pkl), carregá-los posteriormente e gerar previsões em novos dados.",
        "content_html": r"""
<h2>16. Previsões e Fluxo de Inferência em Produção</h2>
<ol>
    <li>Após treinar um modelo, clique em <b>Salvar Modelo</b> para exportar o arquivo <code>.pkl</code> com metadados e nomes das variáveis.</li>
    <li>Em uma nova sessão, clique em <b>Carregar Modelo</b> para restaurar o modelo instantaneamente.</li>
    <li>Clique em <b>Prever</b> para aplicar o modelo sobre um novo arquivo de dados e baixar os resultados em Excel (<code>.xlsx</code>).</li>
</ol>
"""
    },
    {
        "id": "ml_multioutput",
        "title": "17. Machine Learning Multi-Output e Exportação Estruturada",
        "category": "Machine Learning",
        "keywords": ["multi-output", "múltiplos alvos", "excel", "exportar resultados"],
        "summary": "Treinamento simultâneo de múltiplos alvos (Y) e geração de relatório Excel multi-abas.",
        "content_html": r"""
<h2>17. Machine Learning Multi-Output e Exportação Estruturada</h2>
<p>Segure <code>Ctrl</code> ou <code>Shift</code> na lista <b>Alvo(s) (Y)</b> para selecionar múltiplas variáveis alvo simultaneamente.</p>
<p>Ao clicar em <b>Baixar Resultados</b>, o Quantyx gera uma pasta de trabalho Excel (<code>.xlsx</code>) organizada com abas de Previsões, Métricas por Alvo e Configurações do Modelo.</p>
"""
    },
    {
        "id": "projects",
        "title": "18. Gerenciamento de Projetos e Serialização (.quantyx)",
        "category": "Projetos",
        "keywords": ["projeto", "quantyx", "salvar projeto", "carregar projeto", "persistência"],
        "summary": "Salvamento completo do estado da análise (dados, filtros, propriedades de gráficos, galeria e modelos) em um único arquivo .quantyx.",
        "content_html": r"""
<h2>18. Gerenciamento de Projetos (.quantyx)</h2>
<p>Use <b>Arquivo → Salvar Projeto (.quantyx)...</b> e <b>Abrir Projeto (.quantyx)...</b> para arquivar ou compartilhar sua sessão completa:</p>
<ul>
    <li>Dataset original e filtrado, além da lista de filtros ativos.</li>
    <li>Customizações completas de gráficos (<code>PlotConfig</code>) de todas as abas.</li>
    <li>Imagens da Galeria de Relatório e modelo de Machine Learning treinado.</li>
</ul>
"""
    },
    {
        "id": "gallery",
        "title": "19. Automação de Apresentações Executivas (Galeria PowerPoint)",
        "category": "Relatórios",
        "keywords": ["galeria", "powerpoint", "pptx", "modelos", "apresentação", "central de modelos"],
        "summary": "Captura de gráficos em alta resolução e geração automática de slides PowerPoint com modelos corporativos.",
        "content_html": r"""
<h2>19. Automação de Apresentações (Galeria PowerPoint)</h2>
<ol>
    <li>Clique em <b>📸 Adicionar Gráfico à Apresentação</b> na barra de ferramentas para enviar o gráfico atual (renderizado em alta resolução 300 DPI) para a Galeria.</li>
    <li>Gerencie modelos corporativos em <b>Arquivo → Central de Modelos...</b>.</li>
    <li>No painel <b>Galeria de Relatório</b>, escolha o modelo e clique em <b>Gerar PowerPoint (PPTX)</b>.</li>
</ol>
"""
    },
    {
        "id": "settings",
        "title": "20. Configurações, Temas, Idioma e Atualizações",
        "category": "Configurações",
        "keywords": ["configurações", "tema", "escuro", "claro", "idioma", "português", "espanhol", "inglês", "atualizações"],
        "summary": "Alternância entre Modo Claro/Escuro, seleção dinâmica de idioma (EN/PT-BR/ES) e verificação de atualizações.",
        "content_html": r"""
<h2>20. Configurações, Temas, Idioma e Atualizações</h2>
<ul>
    <li><b>Modo Escuro / Claro:</b> Em <b>Configurações → Alternar Modo Escuro</b>. Por padrão, a área do gráfico permanece branca mesmo no Modo Escuro para legibilidade técnica e exportação imediata.</li>
    <li><b>Menu de Idioma:</b> Em <b>Configurações → Idioma</b>, selecione entre <b>English</b> (padrão), <b>Português (BR)</b> e <b>Español</b>. Toda a interface, menus, painéis, gráficos e documentação são atualizados em tempo real e a preferência é salva automaticamente.</li>
    <li><b>Atualizações:</b> O Quantyx verifica automaticamente novas versões disponíveis ao iniciar.</li>
</ul>
"""
    },
    {
        "id": "tutorials",
        "title": "21. Tutoriais Passo a Passo",
        "category": "Tutoriais",
        "keywords": ["tutorial", "passo a passo", "exemplo", "fluxo", "estudo de caso"],
        "summary": "Fluxos guiados completos para EDA, Análise de Capacidade Minitab e Modelagem Preditiva.",
        "content_html": r"""
<h2>21. Tutoriais Passo a Passo</h2>
<div class="tutorial-box">
    <b>Tutorial 1 — Análise de Capacidade de Processo (Estilo Minitab):</b><br/>
    1. Carregue seu arquivo CSV/Excel em <b>Arquivo → Carregar Dados...</b>.<br/>
    2. Abra a aba <b>Histograma</b> e selecione a variável de processo no <b>Eixo X</b>.<br/>
    3. Em <b>Propriedades do Gráfico → Opções do Gráfico</b>, informe <b>LSL</b>, <b>USL</b> e opcionalmente o <b>Alvo</b>.<br/>
    4. Clique em <b>Atualizar Gráfico</b> para visualizar a curva Normal, região sombreada e os índices <b>Cp, Cpk, Pp, Ppk, Cpm e PPM</b>.<br/>
    5. Exporte em 300 DPI via <b>Arquivo → Exportar Gráfico (Qualidade de Publicação)...</b>.
</div>
"""
    },
    {
        "id": "context_help",
        "title": "22. Referência de Atalhos e Ajuda Contextual",
        "category": "Referência",
        "keywords": ["atalhos", "teclado", "tooltips", "duplo clique", "menu de contexto"],
        "summary": "Principais atalhos de teclado e interações rápidas disponíveis no Quantyx.",
        "content_html": r"""
<h2>22. Referência de Atalhos e Ajuda Contextual</h2>
<table class="doc-table">
    <tr><th>Atalho / Ação</th><th>Função</th></tr>
    <tr><td><code>Ctrl+Z</code> / <code>Ctrl+Y</code></td><td>Desfazer / Refazer alterações de estilo no gráfico</td></tr>
    <tr><td><code>Ctrl+Shift+C</code></td><td>Copiar gráfico de alta resolução para a área de transferência</td></tr>
    <tr><td><code>Ctrl+F</code> (na Ajuda)</td><td>Focar busca rápida na documentação</td></tr>
    <tr><td>Duplo clique no título, eixo ou legenda</td><td>Abre diretamente a seção de formatação correspondente</td></tr>
    <tr><td>Botão direito no gráfico</td><td>Menu de contexto (Redefinir Visualização, Alternar Mira, Formatar...)</td></tr>
</table>
"""
    },
    {
        "id": "troubleshooting",
        "title": "23. Solução de Problemas e Diagnóstico",
        "category": "Suporte",
        "keywords": ["erro", "problema", "diagnóstico", "troubleshooting", "log"],
        "summary": "Soluções rápidas para erros comuns de importação, SQL, gráficos e modelos de ML.",
        "content_html": r"""
<h2>23. Solução de Problemas e Diagnóstico</h2>
<ul>
    <li><b>Gráfico vazio após selecionar colunas:</b> Verifique se clicou em <b>Atualizar Gráfico</b> e se há valores não nulos nas colunas selecionadas.</li>
    <li><b>Escala Log desabilitada:</b> A escala logarítmica exige valores estritamente positivos (&gt; 0).</li>
    <li><b>Erro de conexão Databricks SQL:</b> Confirme o Hostname (sem <code>https://</code>), o HTTP Path do SQL Warehouse e se o Token pessoal ainda é válido.</li>
</ul>
"""
    },
    {
        "id": "faq",
        "title": "24. Perguntas Frequentes (FAQ)",
        "category": "Suporte",
        "keywords": ["faq", "perguntas", "dúvidas", "frequentes"],
        "summary": "Respostas às dúvidas mais comuns sobre uso, desempenho e compatibilidade do Quantyx.",
        "content_html": r"""
<h2>24. Perguntas Frequentes (FAQ)</h2>
<div class="faq-item">
    <b>P: Meus presets e projetos .quantyx continuam funcionando se eu mudar o idioma?</b><br/>
    <b>R:</b> Sim! Todas as configurações internas são armazenadas em chaves neutras de idioma, garantindo 100% de compatibilidade entre Inglês, Português e Espanhol.
</div>
<div class="faq-item">
    <b>P: Qual a diferença entre Exportar Gráfico (Imagem) e Exportar Gráfico (Qualidade de Publicação)?</b><br/>
    <b>R:</b> A exportação padrão captura diretamente o canvas PyQtGraph; a exportação de Qualidade de Publicação usa Matplotlib para gerar PNG em 300/600 DPI ou vetores SVG/PDF com dimensões físicas exatas (cm/polegadas).
</div>
"""
    },
    {
        "id": "best_practices",
        "title": "25. Boas Práticas e Diretrizes Analíticas",
        "category": "Diretrizes",
        "keywords": ["boas práticas", "diretrizes", "qualidade", "ml", "relatórios"],
        "summary": "Recomendações práticas para limpeza de dados, visualização clara e validação de modelos.",
        "content_html": r"""
<h2>25. Boas Práticas e Diretrizes Analíticas</h2>
<ul>
    <li><b>Explore antes de modelar:</b> Use Histogramas, Box Plots e Cartas I-MR para entender distribuições, sazonalidade e outliers antes de treinar modelos de ML.</li>
    <li><b>Evite overfitting:</b> Limite a profundidade das árvores (4 a 10) e utilize o <code>✨ Auto-Otimizar</code> com validação cruzada.</li>
    <li><b>Padronize apresentações:</b> Salve um Preset de Estilo corporativo e utilize a Galeria PowerPoint para relatórios consistentes.</li>
</ul>
"""
    },
]
