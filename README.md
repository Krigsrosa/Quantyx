# Quantyx

**Quantyx** is a desktop application designed for high-performance Exploratory Data Analysis (EDA), Data Preprocessing, and Machine Learning, built specifically for industrial and scientific environments.

Developed with Python, **PyQt6**, and **PyQtGraph**, Quantyx delivers fast visualization for massive datasets, Databricks integration, and an intuitive interface.

---

## 🚀 Features

### 🔌 Data Ingestion
*   **Local Files:** Native support for .csv, .xlsx, .parquet, and .feather files.
*   **Databricks SQL Connection:** Securely connect to your Data Lakehouse. Write and execute custom SQL queries to pull data directly into the application.
*   **Dynamic Filtering:** Use the interactive *Filters Panel* to instantly slice your dataset using numeric ranges and categorical conditions. All plots and data tables update in real-time.

### 🧹 Data Preprocessing
*   **Missing Value Imputation:** Handle missing data using Mean, Median, Mode, or advanced **KNN Imputation**.
*   **Data Scaling:** Normalize numeric features using MinMaxScaler or StandardScaler.
*   **Outlier Management:** Manually remove noisy data points directly from interactive scatter plots, or use the **Auto Detect Outliers** tool (powered by *Isolation Forest*) to automatically clean anomalies.

### 📊 High-Performance Visualizations & Quality Engineering (PyQtGraph + Matplotlib Export)
*   **Scatter Plots:** Fast rendering for large datasets with bubble sizing (`Size by`), jitter, custom markers/outlines, point labels, continuous colormaps with colorbar, secondary Y axis (`Y2`), trendlines (`linear`, `poly2`, `poly3`, `exp`, `log`, `power`, `moving_avg` — global or per group) with **95% confidence bands**, **95% confidence ellipses**, and click-to-highlight rows in the Data View table.
*   **Boxplots:** Minitab-style multi-variable nesting with hierarchical X-axis data tables, configurable whisker rules (`1.5*IQR`, `min-max`, `p5-p95`, `p10-p90`), jittered point overlays, diamond mean markers and connecting mean lines, `n` counts, sorting, horizontal mode, and Mean/Q1/Q3 annotations.
*   **Bar Plots:** Multiple aggregations (`mean`, `median`, `sum`, `count`, `min`, `max`, `std`), error bars (`SD`, `SEM`, `95% CI`, `min-max`), `grouped` / `stacked` / `100% stacked` layouts, sorting, value labels, and horizontal orientation.
*   **Histograms & Process Capability (Minitab Style):** Flexible binning (`auto`, `sturges`, `fd`, `scott`, `fixed`), Y scales (`count`, `percent`, `density`, `cumulative`), `Normal` and `KDE` fits, `overlay` / `stacked` / `dodged` hue layouts, and full **Process Capability (`Cp`, `Cpk`, `Pp`, `Ppk`, `Cpm`, % in spec, PPM)** with `LSL` / `Target` / `USL` and shaded spec regions.
*   **Line Plots:** Automatic datetime detection with custom `strftime` formats, categorical X support, `line` / `step` / `area` modes, X-aggregation with shaded spread bands (`SD`, `min-max`, `95% CI`), moving averages, Min/Max highlights, and secondary Y axis (`Y2`).
*   **Quality Control Charts:** Dedicated **Control Chart (I-MR)** (synchronized Individuals & Moving Range charts with out-of-control highlights) and **Normal Probability Plot** (probit scale, 95% CI curves, Anderson-Darling `AD` statistic and `P-Value`).
*   **Facets (`Panel by`):** Split Scatter, Histogram, Boxplot, Bar, and Line plots into small-multiple grids with synchronized X/Y axes.
*   **Parallel Coordinates & Correlation Matrix:** Interactive line/box selection for high-dimensional data and Pearson correlation heatmaps.
*   **Professional Customization & Interactivity:** Collapsible *Plot Properties* panel with built-in and local saved **Style Presets** (`Minitab`, `Excel`, `Tableau`, `Publication`, `Dark Presentation`), per-series styling & category ordering, colorblind-safe palettes (`Okabe-Ito`), unlimited **References & Annotations** (lines, shaded bands, text notes), interactive **Crosshair & Hover Readout**, **Double-Click to Format**, and **Undo/Redo** (`Ctrl+Z` / `Ctrl+Y`).

### 🧠 Machine Learning & Optimization Hub
*   **Supervised Learning:** Train classification and regression models using *Random Forest* and *XGBoost* (including multi-output support).
*   **Unsupervised Learning:** Discover hidden clusters and patterns using *K-Means* and *PCA*.
*   **Auto-Tune:** Optimize hyperparameters automatically with *GridSearchCV*.
*   **Model Evaluation:** View interactive Confusion Matrices, Residual Plots, R² scores, and Feature Importance graphs.
*   **Optimization Hub:** Single-objective optimization using Genetic Algorithm (GA) and Particle Swarm Optimization (PSO).
*   **Deployment:** Save your trained models as `.pkl` files and reload them later to run predictions on new data.

### 📸 Gallery & Publication Export
*   **Publication-Quality Export (Matplotlib):** Export standard plots as raster **PNG** (150/300/600 DPI) or vector **SVG** and **PDF** with custom physical dimensions (`cm` / `inches`) and optional transparent background.
*   **Copy to Clipboard (`Ctrl+Shift+C`):** Copy high-resolution charts directly for reports and emails.
*   **PowerPoint Automation:** Take 300 DPI snapshots using the 📸 camera tool, pick a custom `.pptx` template in the *Gallery* dock, and automatically generate a presentation deck.
*   **Export Filtered Data:** Save your cleaned and filtered dataset to Excel (`.xlsx`).

### ⚙️ Settings & Theming
*   **Dark / Light Mode:** Integrated Fusion dark/light UI theming while keeping plot canvases crisp white by default for readability (customizable per plot or via presets).
*   **Local Style Presets & Templates:** Saved securely in `%APPDATA%\Quantyx\styles\` and `%APPDATA%\Quantyx\templates\`.

---

## 🛠️ Installation & Build

### Requirements
*   Python 3.12+
*   Dependencies listed in requirements.txt

### Running from Source
1. Clone the repository.
2. Create a virtual environment and install the requirements

### Building Executables
Quantyx includes two build scripts (\build.bat\) to create a PyInstaller (One-Dir) application and (\create_installer.bat\) to prepare the installer for distribution.

---

## 🔒 Security & Privacy
*   **Credentials:** Databricks SQL tokens and host paths are encrypted and stored safely in the Windows Registry, **never** in local text files.
*   **Preferences:** User settings and custom templates are stored securely in \%APPDATA%\Quantyx\.

---

## 📄 License
This project is licensed under the MIT License. See the \LICENSE\ file for more details.
