"""
Quantyx Documentation System - Repositorio de Contenido (Español)
Documentación técnica completa de los 25 temas de Quantyx en Español.
"""

TOPICS = [
    {
        "id": "intro",
        "title": "1. Introducción y Visión General del Sistema",
        "category": "Visión General",
        "keywords": ["introducción", "quantyx", "visión general", "arquitectura", "eda", "pyqt6", "pyqtgraph", "alto rendimiento"],
        "summary": "Visión general de Quantyx, su arquitectura, objetivos industriales y capacidades de alto rendimiento.",
        "content_html": r"""
<h2>1. Introducción y Visión General del Sistema</h2>
<p><b>Quantyx</b> es una plataforma de escritorio corporativa de alto rendimiento diseñada para <b>Análisis Exploratorio de Datos (EDA)</b>, <b>Preprocesamiento</b>, <b>Gestión de Valores Atípicos</b>, <b>Control Estadístico de Procesos (Minitab)</b>, <b>Machine Learning</b> y <b>Optimización</b> en entornos industriales y científicos.</p>
<div class="note-box">
    <b>Misión Principal:</b> Proporcionar un entorno unificado, ágil e interactivo donde ingenieros de procesos, científicos de datos y analistas puedan cargar grandes volúmenes de datos, filtrar variables dinámicamente, crear gráficos de nivel de publicación (estilo Minitab/Excel/Tableau), entrenar modelos predictivos y generar presentaciones en PowerPoint en segundos — sin escribir código.
</div>
<h3>Aspectos Destacados de la Arquitectura</h3>
<ul>
    <li><b>Gráficos Acelerados por Hardware (PyQtGraph &amp; PyQt6):</b> Renderiza millones de puntos con zoom y desplazamiento fluidos.</li>
    <li><b>Exportación para Publicación (Matplotlib 300/600 DPI):</b> Exportación vectorial (SVG/PDF) y raster de alta resolución (PNG) manteniendo la fidelidad visual.</li>
    <li><b>Integración con Databricks SQL:</b> Conector nativo con credenciales guardadas de forma segura y ejecución en segundo plano.</li>
    <li><b>Centro de Machine Learning y Optimización:</b> PCA, K-Means, KNN, Random Forest, XGBoost (Single y Multi-Output), Auto-Ajuste y Optimización Metaheurística (GA/PSO).</li>
    <li><b>Automatización de PowerPoint (Galería):</b> Captura de gráficos en alta resolución y compilación automática en plantillas corporativas <code>.pptx</code>.</li>
    <li><b>Internacionalización Completa:</b> Cambio dinámico de idioma en tiempo real entre <b>English</b>, <b>Português (BR)</b> y <b>Español</b>.</li>
</ul>
"""
    },
    {
        "id": "requirements",
        "title": "2. Instalación y Requisitos del Sistema",
        "category": "Configuración",
        "keywords": ["requisitos", "instalación", "hardware", "python", "windows", "dependencias"],
        "summary": "Prerrequisitos de hardware, dependencias de software y formatos de instalación de Quantyx.",
        "content_html": r"""
<h2>2. Instalación y Requisitos del Sistema</h2>
<h3>Requisitos de Hardware</h3>
<table class="doc-table">
    <tr><th>Componente</th><th>Mínimo</th><th>Recomendado</th></tr>
    <tr><td>Sistema Operativo</td><td>Windows 10 (64 bits)</td><td>Windows 11 (64 bits)</td></tr>
    <tr><td>Procesador (CPU)</td><td>Intel Core i3 / AMD Ryzen 3</td><td>Intel Core i7 / AMD Ryzen 7 (8+ núcleos)</td></tr>
    <tr><td>Memoria RAM</td><td>8 GB</td><td>16 GB a 32 GB (para grandes bases industriales)</td></tr>
    <tr><td>Espacio en Disco</td><td>1 GB libre</td><td>5 GB libres (SSD recomendado)</td></tr>
    <tr><td>Resolución</td><td>1366 x 768</td><td>1920 x 1080 (Full HD) o superior</td></tr>
</table>
<h3>Dependencias Principales</h3>
<ul>
    <li><code>PyQt6</code>, <code>pyqtgraph</code>, <code>matplotlib</code>, <code>pandas</code>, <code>numpy</code>, <code>scipy</code></li>
    <li><code>scikit-learn</code>, <code>xgboost</code>, <code>pyarrow</code>, <code>openpyxl</code>, <code>python-pptx</code>, <code>python-docx</code>, <code>databricks-sql-connector</code></li>
</ul>
"""
    },
    {
        "id": "interface",
        "title": "3. Arquitectura de la Interfaz y Navegación",
        "category": "Interfaz",
        "keywords": ["interfaz", "navegación", "paneles", "menús", "barra de herramientas", "espacio de trabajo"],
        "summary": "Descripción detallada de los paneles acoplables, menús principales y barra de herramientas.",
        "content_html": r"""
<h2>3. Arquitectura de la Interfaz y Navegación</h2>
<p>Quantyx utiliza paneles modulares (<code>QDockWidget</code>) que pueden redimensionarse, acoplarse, flotar o apilarse en pestañas según la preferencia del usuario.</p>
<ul>
    <li><b>Página de Inicio (Welcome / Home):</b> Al abrir, Quantyx muestra una pantalla inicial limpia con acciones rápidas (<code>Cargar Datos</code>, <code>Databricks SQL</code>, <code>Abrir Proyecto</code>) y 6 tarjetas para acceder a todos los centros (<b>Gráficos y Calidad</b>, <b>Machine Learning</b>, <b>Preprocesamiento</b>, <b>Optimización</b>, <b>Tabla Dinámica</b> y <b>Ayuda</b>). Use el botón <b>🏠 Inicio</b> en la barra de herramientas para volver en cualquier momento.</li>
    <li><b>Barra de Menús:</b> <code>Archivo</code>, <code>Datos SQL</code>, <code>Preprocesamiento</code> (incluye Columnas Calculadas <code>fx</code> y Centro de Tabla Dinámica), <code>Herramientas de IA</code> (Machine Learning y Optimización), <code>Configuración</code> (Tema e Idioma) y <code>Ayuda</code>.</li>
    <li><b>Panel de Variables (Izquierda):</b> Selección de <b>Eje X</b>, <b>Eje Y</b>, <b>Eje Y2 (Secundario)</b>, <b>Colorear por</b>, <b>Regla Booleana de Color</b>, <b>Panel por (Facetas)</b> y el botón <code>Actualizar Gráfico</code>.</li>
    <li><b>Panel de Propiedades del Gráfico (Derecha):</b> Secciones desplegables para Preajustes de Estilo, Opciones del Gráfico, Colores/Series, Escala de Color, Ejes X/Y/Y2, Referencias y Anotaciones, Leyenda y Texto/Figura.</li>
    <li><b>Panel de Filtros, Galería de Informes y Tabla de Datos:</b> Accesibles simultáneamente sin perder el contexto visual.</li>
</ul>
"""
    },
    {
        "id": "ingestion",
        "title": "4. Importación de Datos y Formatos Soportados",
        "category": "Datos",
        "keywords": ["importación", "csv", "excel", "xlsx", "parquet", "feather", "cargar"],
        "summary": "Formatos de archivo admitidos, carga asíncrona y exportación de datos filtrados.",
        "content_html": r"""
<h2>4. Importación de Datos y Formatos Soportados</h2>
<p>Acceda a <b>Archivo → Cargar Datos...</b> para importar conjuntos de datos en segundo plano sin bloquear la interfaz:</p>
<ul>
    <li><b>CSV / TXT (<code>.csv</code>, <code>.txt</code>):</b> Detección automática de delimitador y codificación.</li>
    <li><b>Excel (<code>.xlsx</code>, <code>.xls</code>):</b> Lectura directa de hojas de cálculo corporativas.</li>
    <li><b>Parquet / Feather (<code>.parquet</code>, <code>.feather</code>):</b> Formatos columnares ultrarrápidos para millones de filas.</li>
</ul>
<p>Para guardar el subconjunto filtrado actual, use <b>Archivo → Exportar Datos Filtrados...</b>.</p>
"""
    },
    {
        "id": "databricks",
        "title": "5. Integración con Databricks SQL",
        "category": "Datos",
        "keywords": ["databricks", "sql", "lakehouse", "consulta", "token", "credenciales"],
        "summary": "Conexión nativa con Databricks SQL, almacenamiento de credenciales y consultas guardadas.",
        "content_html": r"""
<h2>5. Integración con Databricks SQL</h2>
<p>Acceda a <b>Datos SQL → Importar desde Databricks SQL...</b> para consultar directamente su Lakehouse:</p>
<ol>
    <li>Ingrese el <b>Nombre del Servidor</b>, <b>Ruta HTTP (HTTP Path)</b> y <b>Token de Acceso</b>.</li>
    <li>Marque <b>Guardar Credenciales</b> para reutilizarlas con seguridad.</li>
    <li>Use el administrador de <b>Consultas Guardadas</b> (<code>Guardar Consulta Como...</code> / <code>Eliminar</code>) para mantener sus consultas frecuentes.</li>
    <li>Haga clic en <b>Ejecutar Consulta</b> para cargar el resultado directamente en Quantyx.</li>
</ol>
"""
    },
    {
        "id": "exploration",
        "title": "6. Exploración de Datos y Tabla de Datos",
        "category": "Exploración",
        "keywords": ["tabla", "datos", "estadísticas", "descriptivas", "exploración", "selección"],
        "summary": "Vista tabular de alto rendimiento, resaltado al hacer clic en el gráfico y estadísticas descriptivas.",
        "content_html": r"""
<h2>6. Exploración de Datos y Tabla de Datos</h2>
<p>El panel <b>Tabla de Datos</b> muestra el conjunto filtrado mediante un modelo virtualizado que soporta grandes volúmenes con bajo uso de memoria.</p>
<ul>
    <li><b>Clic en Gráfico → Fila en la Tabla:</b> Al hacer clic en un punto del gráfico de dispersión, la fila correspondiente se resalta automáticamente en la Tabla de Datos.</li>
    <li><b>Redondeo Rápido de Columnas (10³ a 10⁻³):</b> Haga clic en el encabezado (o clic derecho en cualquier celda) de una columna numérica para redondear todos los valores a la potencia de 10 elegida (<code>10³</code>, <code>10²</code>, <code>10¹</code>, <code>10⁰</code>, <code>10⁻¹</code>, <code>10⁻²</code>, <code>10⁻³</code>) con redondeo clásico (ej.: 80/81/83 → 80, 85 → 90), totalmente reversible mediante <b>↩ Restaurar Valores Originales</b> o como nueva columna.</li>
    <li><b>Pestaña Estadísticas Descriptivas:</b> Muestra recuento, faltantes, media, mediana, desviación estándar, varianza, cuartiles (Q1/Q2/Q3), mínimo, máximo, asimetría, curtosis y las 10 frecuencias principales para variables categóricas.</li>
    <li><b>Centro Dedicado de Tabla Dinámica (Pivot Hub):</b> Acceda desde la tarjeta <b>Tabla Dinámica y Datos</b> en la Página de Inicio (o <b>Preprocesamiento → Abrir Centro de Tabla Dinámica</b>). Construya tablas dinámicas con <b>arrastrar y soltar (drag-and-drop)</b> hacia Filas, Columnas y Valores, doble clic inteligente, etiquetas de tipo (<code>[Abc]</code>/<code>[123]</code>), chips con botón <code>×</code>, guía en 3 pasos con <b>✨ Generar Tabla Dinámica Sugerida</b>, panel de <b>Filtros</b> en vivo a la derecha, 13 agregaciones (incluyendo P10/Q1/Q3/P90), porcentajes, Totales, Mapa de Calor condicional, copia a Excel, exportación <code>.xlsx/.csv</code> y <b>📊 Enviar a los Gráficos</b> (con restauración del dataset original en 1 clic).</li>
</ul>
"""
    },
    {
        "id": "filters",
        "title": "7. Filtros Interactivos en Cascada",
        "category": "Filtrado",
        "keywords": ["filtros", "cascada", "numérico", "categórico", "fecha", "período"],
        "summary": "Filtrado combinado para columnas numéricas, categóricas y de fecha con actualización en cascada.",
        "content_html": r"""
<h2>7. Filtros Interactivos en Cascada</h2>
<p>En el panel <b>Filtros</b>, seleccione cualquier columna para aplicar criterios adaptados automáticamente al tipo de dato:</p>
<ul>
    <li><b>Numérico:</b> Operadores <code>&gt;</code>, <code>&lt;</code>, <code>==</code>, <code>&gt;=</code>, <code>&lt;=</code>, <code>!=</code>.</li>
    <li><b>Categórico:</b> Lista con casillas de verificación y botones <code>Seleccionar Todo</code> / <code>Deseleccionar Todo</code>.</li>
    <li><b>Fecha/Hora:</b> Selector de calendario para Fecha Inicial y Fecha Final.</li>
</ul>
<p>Todos los filtros activos se muestran en la parte inferior y pueden eliminarse individualmente o borrarse por completo.</p>
"""
    },
    {
        "id": "plots",
        "title": "8. Gráficos Estadísticos, Calidad y Visualización",
        "category": "Visualización",
        "keywords": ["dispersión", "histograma", "cajas", "barras", "líneas", "correlación", "imr", "probabilidad", "minitab", "cpk"],
        "summary": "Todos los tipos de gráficos disponibles: Dispersión, Histograma + Capacidad, Diagrama de Cajas, Barras, Líneas, Correlación, Carta I-MR y Gráfico de Probabilidad Normal.",
        "content_html": r"""
<h2>8. Gráficos Estadísticos, Calidad y Visualización</h2>
<ul>
    <li><b>Gráfico de Dispersión (Scatter):</b> Tamaño por variable, etiquetas de datos, línea de tendencia (Lineal, Polinomial 2/3, LOESS) con IC 95%, elipse de confianza 95%, eje Y2 secundario, escala de color continua y facetas.</li>
    <li><b>Histograma + Capacidad (Minitab):</b> Métodos de intervalos (Auto, Sturges, Scott, Freedman-Diaconis, Fijo), escala (Recuento, %, Densidad, Acumulada), ajuste Normal/KDE y cálculo completo de capacidad (<b>LSL, USL, Objetivo, Cp, Cpk, Pp, Ppk, Cpm, % dentro de especificación y PPM</b>).</li>
    <li><b>Diagrama de Cajas (Box Plot):</b> Bigotes configurables (1.5×IQR, P5–P95, Mín–Máx), ordenamiento, marcador de media (◆), conexión de medias, puntos superpuestos (jitter), recuento (n), orientación horizontal y tabla de datos en el eje X.</li>
    <li><b>Gráfico de Barras:</b> Agregaciones (Recuento, Media, Suma, Mediana, Mín, Máx), barras de error (DE, EE, IC 95%), diseños (Agrupado, Apilado, Apilado 100%), etiquetas de valor y modo horizontal.</li>
    <li><b>Gráfico de Líneas:</b> Agregación en X, banda de dispersión (±DE, IC 95%, Mín–Máx), modo escalón/área, media móvil, resaltado de extremos y eje Y2 secundario.</li>
    <li><b>Matriz de Correlación:</b> Mapa de calor interactivo de correlaciones numéricas.</li>
    <li><b>Carta de Control (I-MR):</b> Cartas sincronizadas de Valores Individuales (I) y Rango Móvil (MR) con límites UCL/LCL y resaltado en rojo para puntos fuera de control.</li>
    <li><b>Gráfico de Probabilidad Normal:</b> Escala de probabilidad normal estilo Minitab, bandas de confianza del 95% y prueba de Anderson-Darling (AD y Valor P).</li>
    <li><b>Gráfico de Pastel / Dona (Pie / Donut):</b> Proporciones por categoría (recuento o suma/media/mediana de una variable Y), modo Dona ajustable (0–75%), agrupación automática Top N ("Otros"), resaltado de la mayor porción y exportación en alta resolución.</li>
    <li><b>Gráfico de Radar (Araña):</b> Perfil multivariado comparando 3+ variables numéricas seleccionadas (normalización Mín-Máx 0–100%, Máximo o Bruto), con comparación por grupo mediante <b>Colorear por</b>, relleno translúcido y anillos configurables.</li>
</ul>
"""
    },
    {
        "id": "properties",
        "title": "9. Personalización de Gráficos, Preajustes, Anotaciones e Interactividad",
        "category": "Visualización",
        "keywords": ["personalización", "propiedades", "preajustes", "anotaciones", "mira", "deshacer", "ejes", "leyenda", "matplotlib"],
        "summary": "Guía completa del panel Propiedades del Gráfico, Preajustes locales, Anotaciones ilimitadas, Mira (Crosshair), Deshacer/Rehacer y Exportación para Publicación.",
        "content_html": r"""
<h2>9. Personalización de Gráficos, Preajustes, Anotaciones e Interactividad</h2>
<ul>
    <li><b>Preajustes de Estilo Locales:</b> Guarde, aplique y elimine configuraciones completas de estilo (en <code>%APPDATA%\Quantyx\presets\</code>) o utilice los preajustes integrados (<i>Minitab Classic</i>, <i>Tableau Clean</i>, <i>Publication Grayscale</i>, <i>Executive Dark</i>).</li>
    <li><b>Opciones del Gráfico:</b> Controles dinámicos específicos para cada pestaña (marcadores, tamaño, opacidad, intervalos, LSL/USL, agregación, etc.).</li>
    <li><b>Ejes X, Y e Y2 Avanzados:</b> Escala Lineal/Log, inversión de eje, límites Mín/Máx, formato de marcas (Auto, Fijo, Científico, Porcentaje, Miles), decimales, rotación, fuente y cuadrícula.</li>
    <li><b>Referencias y Anotaciones Ilimitadas:</b> Agregue líneas horizontales/verticales, bandas sombreadas y notas de texto libres con color, estilo y opacidad.</li>
    <li><b>Interactividad:</b> Mira (Crosshair) con lectura precisa, doble clic en cualquier elemento del gráfico (título, eje, leyenda) para abrir directamente la sección correspondiente en Propiedades, menú contextual (clic derecho) y <b>Deshacer/Rehacer (Ctrl+Z / Ctrl+Y)</b>.</li>
    <li><b>Exportación para Publicación:</b> Use <b>Archivo → Exportar Gráfico (Calidad de Publicación)...</b> para generar PNG (150/300/600 DPI), SVG o PDF con Matplotlib, o <b>Ctrl+Shift+C</b> para copiar directamente al portapapeles.</li>
</ul>
"""
    },
    {
        "id": "preprocessing",
        "title": "10. Preprocesamiento y Limpieza de Datos",
        "category": "Preprocesamiento",
        "keywords": ["preprocesamiento", "imputación", "escalado", "normalización", "nan", "knn", "minmax", "estándar"],
        "summary": "Imputación de valores faltantes (Media, Mediana, Moda, KNN) y escalado de variables (MinMax, Estándar).",
        "content_html": r"""
<h2>10. Preprocesamiento y Limpieza de Datos</h2>
<p>Acceda a <b>Preprocesamiento de Datos → Abrir Herramientas de Preprocesamiento</b>:</p>
<ul>
    <li><b>Imputación de Valores Faltantes:</b> Seleccione las columnas numéricas y elija entre <b>Media</b>, <b>Mediana</b>, <b>Moda</b> o <b>KNN</b> (5 vecinos más cercanos).</li>
    <li><b>Escalado y Normalización:</b> Aplique <b>MinMax</b> ([0, 1]) o <b>Estándar (Z-Score)</b> (media 0, desviación estándar 1).</li>
    <li><b>Columnas Calculadas (fx):</b> Haga clic en el botón <code>fx</code> en el panel Variables (o en <b>Preprocesamiento → Columnas Calculadas (fx)...</b>) para crear columnas derivadas con fórmulas seguras estilo Excel/Minitab (ej: <code>([YS]/[TS])*100</code>, <code>if([Temp]&gt;800, "Alto", "Normal")</code>, <code>zscore([X])</code>, <code>rolling_mean([Y], 5)</code>) con vista previa en vivo.</li>
    <li>Haga clic en <b>Volver a los Gráficos</b> para continuar el análisis con el conjunto de datos limpio.</li>
</ul>
"""
    },
    {
        "id": "outliers",
        "title": "11. Gestión de Valores Atípicos (Isolation Forest y Selección Manual)",
        "category": "Preprocesamiento",
        "keywords": ["atípicos", "outliers", "anomalías", "isolation forest", "eliminación", "manual"],
        "summary": "Detección automática con Isolation Forest y selección/eliminación interactiva de puntos anómalos.",
        "content_html": r"""
<h2>11. Gestión de Valores Atípicos (Outliers)</h2>
<ul>
    <li><b>Detección Automática (Isolation Forest):</b> Identifica registros anómalos automáticamente (tasa de contaminación del 5%) resaltándolos en rojo.</li>
    <li><b>Selección Manual:</b> Haga clic directamente en puntos del gráfico en modo de preprocesamiento para marcarlos en naranja.</li>
    <li><b>Eliminación Segura:</b> Haga clic en <code>Eliminar Puntos Seleccionados</code> para descartar los valores atípicos del conjunto activo o <code>Limpiar Selección</code> para cancelar.</li>
</ul>
"""
    },
    {
        "id": "ml_hub",
        "title": "12. Visión General del Centro de Machine Learning",
        "category": "Machine Learning",
        "keywords": ["machine learning", "ml", "centro", "supervisado", "no supervisado"],
        "summary": "Arquitectura del Centro de Machine Learning para modelado no supervisado y supervisado.",
        "content_html": r"""
<h2>12. Visión General del Centro de Machine Learning</h2>
<p>Acceda a <b>Machine Learning → Abrir Centro de Machine Learning</b> para entrenar y evaluar modelos sin código:</p>
<ul>
    <li><b>No Supervisado:</b> PCA (Análisis de Componentes Principales) y K-Means (Agrupamiento).</li>
    <li><b>Supervisado:</b> K-Nearest Neighbors (KNN), Random Forest y XGBoost para <b>Clasificación</b> o <b>Regresión</b>.</li>
</ul>
"""
    },
    {
        "id": "ml_models",
        "title": "13. Referencia de Modelos de Machine Learning",
        "category": "Machine Learning",
        "keywords": ["pca", "kmeans", "knn", "random forest", "xgboost", "modelos", "hiperparámetros"],
        "summary": "Descripción técnica de los algoritmos e hiperparámetros disponibles en el Centro de ML.",
        "content_html": r"""
<h2>13. Referencia de Modelos de Machine Learning</h2>
<ul>
    <li><b>PCA:</b> Reducción de dimensionalidad lineal con varianza explicada y proyección 2D.</li>
    <li><b>K-Means:</b> Agrupamiento particional controlado por el parámetro <code>K</code> (número de clústeres).</li>
    <li><b>KNN:</b> Clasificación o regresión basada en los <code>K</code> vecinos más cercanos.</li>
    <li><b>Random Forest:</b> Conjunto de árboles de decisión controlado por <code>Árboles</code> y <code>Profundidad Máx.</code>, con gráfico de <b>Importancia de Variables</b>.</li>
    <li><b>XGBoost:</b> Gradient Boosting de alto rendimiento controlado por <code>Árboles</code>, <code>Profundidad Máx.</code> y <code>Tasa de Aprendizaje</code>.</li>
</ul>
"""
    },
    {
        "id": "ml_training",
        "title": "14. Entrenamiento de Modelos y Auto-Ajuste",
        "category": "Machine Learning",
        "keywords": ["entrenamiento", "auto-ajustar", "hiperparámetros", "validación cruzada"],
        "summary": "Cómo configurar variables de entrada, objetivo(s), entrenar modelos y usar Auto-Ajustar.",
        "content_html": r"""
<h2>14. Entrenamiento de Modelos y Auto-Ajuste</h2>
<ol>
    <li>Seleccione la pestaña del algoritmo deseado en el Centro de ML.</li>
    <li>Defina la <b>Tarea</b> (Clasificación o Regresión) y seleccione uno o más <b>Objetivos (Y)</b>.</li>
    <li>Ajuste los hiperparámetros manualmente o haga clic en <b>✨ Auto-Ajustar</b> (RandomizedSearchCV con validación cruzada de 3 pliegues).</li>
    <li>Haga clic en <b>Entrenar Modelo</b> para ejecutar en segundo plano.</li>
</ol>
"""
    },
    {
        "id": "ml_eval",
        "title": "15. Evaluación de Modelos y Métricas de Desempeño",
        "category": "Machine Learning",
        "keywords": ["evaluación", "métricas", "r2", "rmse", "exactitud", "matriz de confusión", "importancia"],
        "summary": "Interpretación de métricas de Regresión (R², RMSE), Clasificación (Exactitud, Matriz de Confusión) e Importancia de Variables.",
        "content_html": r"""
<h2>15. Evaluación de Modelos y Métricas de Desempeño</h2>
<ul>
    <li><b>Regresión:</b> Gráfico Real vs. Predicho con línea ideal de 45° y métricas <b>R²</b> y <b>RMSE</b>.</li>
    <li><b>Clasificación:</b> <b>Exactitud</b> global y <b>Matriz de Confusión</b> detallada.</li>
    <li><b>Importancia de Variables:</b> Disponible para Random Forest y XGBoost para validar la relevancia física/operativa de cada variable.</li>
</ul>
"""
    },
    {
        "id": "ml_predict",
        "title": "16. Predicciones y Flujo de Inferencia en Producción",
        "category": "Machine Learning",
        "keywords": ["predicción", "inferencia", "pkl", "guardar modelo", "cargar modelo"],
        "summary": "Cómo guardar modelos entrenados (.pkl), cargarlos posteriormente y generar predicciones en nuevos datos.",
        "content_html": r"""
<h2>16. Predicciones y Flujo de Inferencia en Producción</h2>
<ol>
    <li>Después de entrenar un modelo, haga clic en <b>Guardar Modelo</b> para exportar el archivo <code>.pkl</code> con metadatos y nombres de variables.</li>
    <li>En una nueva sesión, haga clic en <b>Cargar Modelo</b> para restaurar el modelo al instante.</li>
    <li>Haga clic en <b>Predecir</b> para aplicar el modelo a un nuevo archivo de datos y descargar los resultados en Excel (<code>.xlsx</code>).</li>
</ol>
"""
    },
    {
        "id": "ml_multioutput",
        "title": "17. Machine Learning Multi-Output y Exportación Estructurada",
        "category": "Machine Learning",
        "keywords": ["multi-output", "múltiples objetivos", "excel", "exportar resultados"],
        "summary": "Entrenamiento simultáneo de múltiples objetivos (Y) y generación de informes Excel multi-hoja.",
        "content_html": r"""
<h2>17. Machine Learning Multi-Output y Exportación Estructurada</h2>
<p>Mantenga presionado <code>Ctrl</code> o <code>Shift</code> en la lista <b>Objetivo(s) (Y)</b> para seleccionar múltiples variables objetivo simultáneamente.</p>
<p>Al hacer clic en <b>Descargar Resultados</b>, Quantyx genera un libro de Excel (<code>.xlsx</code>) organizado con hojas de Predicciones, Métricas por Objetivo y Configuración del Modelo.</p>
"""
    },
    {
        "id": "projects",
        "title": "18. Gestión de Proyectos y Serialización (.quantyx)",
        "category": "Proyectos",
        "keywords": ["proyecto", "quantyx", "guardar proyecto", "cargar proyecto", "persistencia"],
        "summary": "Guardado completo del estado del análisis (datos, filtros, propiedades de gráficos, galería y modelos) en un único archivo .quantyx.",
        "content_html": r"""
<h2>18. Gestión de Proyectos (.quantyx)</h2>
<p>Use <b>Archivo → Guardar Proyecto (.quantyx)...</b> y <b>Abrir Proyecto (.quantyx)...</b> para archivar o compartir su sesión completa:</p>
<ul>
    <li>Conjunto de datos original y filtrado, además de los filtros activos.</li>
    <li>Personalizaciones completas de gráficos (<code>PlotConfig</code>) de todas las pestañas.</li>
    <li>Imágenes de la Galería de Informes y modelo de Machine Learning entrenado.</li>
</ul>
"""
    },
    {
        "id": "gallery",
        "title": "19. Automatización de Presentaciones Ejecutivas (Galería PowerPoint)",
        "category": "Informes",
        "keywords": ["galería", "powerpoint", "pptx", "plantillas", "presentación", "centro de plantillas"],
        "summary": "Captura de gráficos en alta resolución y generación automática de diapositivas PowerPoint con plantillas corporativas.",
        "content_html": r"""
<h2>19. Automatización de Presentaciones (Galería PowerPoint)</h2>
<ol>
    <li>Haga clic en <b>📸 Agregar Gráfico a la Presentación</b> en la barra de herramientas para enviar el gráfico actual (renderizado a 300 DPI) a la Galería.</li>
    <li>Administre plantillas corporativas en <b>Archivo → Centro de Plantillas...</b>.</li>
    <li>En el panel <b>Galería de Informes</b>, elija la plantilla y haga clic en <b>Generar PowerPoint (PPTX)</b>.</li>
</ol>
"""
    },
    {
        "id": "settings",
        "title": "20. Configuración, Temas, Idioma y Actualizaciones",
        "category": "Configuración",
        "keywords": ["configuración", "tema", "oscuro", "claro", "idioma", "español", "portugués", "inglés", "actualizaciones"],
        "summary": "Cambio entre Modo Claro/Oscuro, selección dinámica de idioma (EN/PT-BR/ES) y verificación de actualizaciones.",
        "content_html": r"""
<h2>20. Configuración, Temas, Idioma y Actualizaciones</h2>
<ul>
    <li><b>Modo Oscuro / Claro:</b> En <b>Configuración → Alternar Modo Oscuro</b>. De forma predeterminada, el área del gráfico permanece blanca incluso en Modo Oscuro para máxima legibilidad técnica y exportación directa.</li>
    <li><b>Menú de Idioma:</b> En <b>Configuración → Idioma</b>, seleccione entre <b>English</b> (predeterminado), <b>Português (BR)</b> y <b>Español</b>. Toda la interfaz, menús, paneles, gráficos y documentación se actualizan en tiempo real y la preferencia se guarda automáticamente.</li>
    <li><b>Actualizaciones:</b> Quantyx comprueba automáticamente si hay nuevas versiones disponibles al iniciar.</li>
</ul>
"""
    },
    {
        "id": "tutorials",
        "title": "21. Tutoriales Paso a Paso",
        "category": "Tutoriales",
        "keywords": ["tutorial", "paso a paso", "ejemplo", "flujo", "caso de estudio"],
        "summary": "Flujos guiados completos para EDA, Análisis de Capacidad Minitab y Modelado Predictivo.",
        "content_html": r"""
<h2>21. Tutoriales Paso a Paso</h2>
<div class="tutorial-box">
    <b>Tutorial 1 — Análisis de Capacidad de Proceso (Estilo Minitab):</b><br/>
    1. Cargue su archivo CSV/Excel en <b>Archivo → Cargar Datos...</b>.<br/>
    2. Abra la pestaña <b>Histograma</b> y seleccione la variable de proceso en el <b>Eje X</b>.<br/>
    3. En <b>Propiedades del Gráfico → Opciones del Gráfico</b>, ingrese <b>LSL</b>, <b>USL</b> y opcionalmente el <b>Objetivo</b>.<br/>
    4. Haga clic en <b>Actualizar Gráfico</b> para visualizar la curva Normal, la región sombreada y los índices <b>Cp, Cpk, Pp, Ppk, Cpm y PPM</b>.<br/>
    5. Exporte a 300 DPI mediante <b>Archivo → Exportar Gráfico (Calidad de Publicación)...</b>.
</div>
"""
    },
    {
        "id": "context_help",
        "title": "22. Referencia de Atajos y Ayuda Contextual",
        "category": "Referencia",
        "keywords": ["atajos", "teclado", "descripciones", "doble clic", "menú contextual"],
        "summary": "Principales atajos de teclado e interacciones rápidas disponibles en Quantyx.",
        "content_html": r"""
<h2>22. Referencia de Atajos y Ayuda Contextual</h2>
<table class="doc-table">
    <tr><th>Atajo / Acción</th><th>Función</th></tr>
    <tr><td><code>Ctrl+Z</code> / <code>Ctrl+Y</code></td><td>Deshacer / Rehacer cambios de estilo en el gráfico</td></tr>
    <tr><td><code>Ctrl+Shift+C</code></td><td>Copiar gráfico de alta resolución al portapapeles</td></tr>
    <tr><td><code>Ctrl+F</code> (en Ayuda)</td><td>Enfocar la búsqueda rápida en la documentación</td></tr>
    <tr><td>Doble clic en título, eje o leyenda</td><td>Abre directamente la sección de formato correspondiente</td></tr>
    <tr><td>Clic derecho en el gráfico</td><td>Menú contextual (Restablecer Vista, Alternar Mira, Formatear...)</td></tr>
</table>
"""
    },
    {
        "id": "troubleshooting",
        "title": "23. Solución de Problemas y Diagnóstico",
        "category": "Soporte",
        "keywords": ["error", "problema", "diagnóstico", "solución", "registro"],
        "summary": "Soluciones rápidas para errores comunes de importación, SQL, gráficos y modelos de ML.",
        "content_html": r"""
<h2>23. Solución de Problemas y Diagnóstico</h2>
<ul>
    <li><b>Gráfico vacío tras seleccionar columnas:</b> Verifique que haya hecho clic en <b>Actualizar Gráfico</b> y que existan valores no nulos en las columnas elegidas.</li>
    <li><b>Escala Log deshabilitada:</b> La escala logarítmica requiere valores estrictamente positivos (&gt; 0).</li>
    <li><b>Error de conexión Databricks SQL:</b> Confirme el Nombre del Servidor (sin <code>https://</code>), la Ruta HTTP del SQL Warehouse y que el Token personal siga vigente.</li>
</ul>
"""
    },
    {
        "id": "faq",
        "title": "24. Preguntas Frecuentes (FAQ)",
        "category": "Soporte",
        "keywords": ["faq", "preguntas", "dudas", "frecuentes"],
        "summary": "Respuestas a las dudas más comunes sobre uso, rendimiento y compatibilidad de Quantyx.",
        "content_html": r"""
<h2>24. Preguntas Frecuentes (FAQ)</h2>
<div class="faq-item">
    <b>P: ¿Mis preajustes y proyectos .quantyx siguen funcionando si cambio el idioma?</b><br/>
    <b>R:</b> ¡Sí! Toda la configuración interna se guarda en claves independientes del idioma, garantizando 100% de compatibilidad entre Inglés, Portugués y Español.
</div>
<div class="faq-item">
    <b>P: ¿Cuál es la diferencia entre Exportar Gráfico (Imagen) y Exportar Gráfico (Calidad de Publicación)?</b><br/>
    <b>R:</b> La exportación estándar captura directamente el lienzo PyQtGraph; la exportación de Calidad de Publicación utiliza Matplotlib para generar PNG a 300/600 DPI o vectores SVG/PDF con dimensiones físicas exactas (cm/pulgadas).
</div>
"""
    },
    {
        "id": "best_practices",
        "title": "25. Buenas Prácticas y Directrices Analíticas",
        "category": "Directrices",
        "keywords": ["buenas prácticas", "directrices", "calidad", "ml", "informes"],
        "summary": "Recomendaciones prácticas para limpieza de datos, visualización clara y validación de modelos.",
        "content_html": r"""
<h2>25. Buenas Prácticas y Directrices Analíticas</h2>
<ul>
    <li><b>Explore antes de modelar:</b> Utilice Histogramas, Diagramas de Cajas y Cartas I-MR para comprender distribuciones, estacionalidad y valores atípicos antes de entrenar modelos de ML.</li>
    <li><b>Evite el sobreajuste (overfitting):</b> Limite la profundidad de los árboles (4 a 10) y utilice <code>✨ Auto-Ajustar</code> con validación cruzada.</li>
    <li><b>Estandarice presentaciones:</b> Guarde un Preajuste de Estilo corporativo y use la Galería PowerPoint para informes consistentes.</li>
</ul>
"""
    },
]
