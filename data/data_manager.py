import pandas as pd
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal, QThreadPool
from utils.logger import logger
import os
from utils.threads import Worker

class DataManager(QObject):
    data_loaded = pyqtSignal(object)  # Emits the DataFrame when loaded
    error_occurred = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.df = None
        self.filtered_df = None
        self.file_path = None
        self.calculated_columns: list[dict] = []  # [{"name": str, "formula": str}]
        self._column_originals: dict[str, pd.Series] = {}
        self.column_rounding: dict[str, int] = {}  # {col_name: power_of_10}
        self._original_df = None
        self._original_filtered_df = None
        self.is_pivot_active: bool = False
        self.threadpool = QThreadPool()
        
    def _do_load_data(self, file_path):
        logger.info(f"Loading data from {file_path}")
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == '.csv':
            # Fast CSV reading, low_memory=False to avoid mixed type warnings on large files
            df = pd.read_csv(file_path, sep=',', low_memory=False)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path)
        elif ext == '.parquet':
            df = pd.read_parquet(file_path)
        elif ext == '.feather':
            df = pd.read_feather(file_path)
        else:
            raise ValueError(f"Unsupported file format: {ext}")
        
        # Clean Data
        df = self.clean_dataframe(df)
        df = self._add_index_column(df)
        return df, file_path

    def load_data(self, file_path):
        """Loads data from a file into a Pandas DataFrame."""
        worker = Worker(self._do_load_data, file_path)
        worker.signals.result.connect(self._on_load_success)
        worker.signals.error.connect(self._on_load_error)
        self.threadpool.start(worker)
            
    def _do_load_dataframe(self, df, source_name):
        clean_df = self.clean_dataframe(df.copy())
        clean_df = self._add_index_column(clean_df)
        return clean_df, source_name

    def _add_index_column(self, df):
        if 'index' not in [str(c).lower() for c in df.columns]:
            date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
            if date_cols:
                try:
                    df = df.sort_values(by=date_cols[0]).reset_index(drop=True)
                except Exception:
                    pass
            df['index'] = df.index
        return df

    def load_dataframe(self, df, source_name="SQL Query"):
        """Loads data directly from an existing DataFrame."""
        worker = Worker(self._do_load_dataframe, df, source_name)
        worker.signals.result.connect(self._on_load_success)
        worker.signals.error.connect(self._on_load_error)
        self.threadpool.start(worker)

    def _on_load_success(self, result):
        df, source_name = result
        self.df = df
        self.filtered_df = self.df.copy()
        self.file_path = source_name
        self.calculated_columns = []
        self._column_originals = {}
        self.column_rounding = {}
        self._original_df = None
        self._original_filtered_df = None
        self.is_pivot_active = False
        logger.info(f"Successfully loaded {len(self.df)} rows and {len(self.df.columns)} columns.")
        self.data_loaded.emit(self.df)

    def _on_load_error(self, error_tuple):
        exctype, value, tb = error_tuple
        logger.error(f"Error loading data: {str(value)}")
        self.error_occurred.emit(str(value))
            
    def clean_dataframe(self, df):
        """Replaces commas with dots and converts columns to numeric where applicable."""
        # Deduplicate column names to prevent DataFrame indexing issues
        if df.columns.has_duplicates:
            df = df.loc[:, ~df.columns.duplicated()].copy()
            
        for col in df.columns:
            if df[col].dtype == 'object' or pd.api.types.is_string_dtype(df[col]):
                col_lower = str(col).lower()
                if 'date' in col_lower or 'data' in col_lower:
                    try:
                        df[col] = pd.to_datetime(df[col], errors='coerce')
                        if df[col].notna().sum() > 0:
                            continue
                    except:
                        pass
                
                # Vectorized string replace
                # Only operate on actual string objects/cols safely
                s_str = df[col].astype(str)
                s_str = s_str.str.replace(',', '.', regex=False)
                
                # Replace pure whitespace/empty strings with NaN
                s_clean = s_str.replace(r'^\s*$', np.nan, regex=True)
                
                # We need to map back nan correctly. astype(str) casts nan to 'nan'
                s_clean = s_clean.replace('nan', np.nan)
                
                s_numeric = pd.to_numeric(s_clean, errors='coerce')
                
                # If the number of NaNs didn't increase, it means all non-empty strings were valid numbers
                if s_numeric.isna().sum() == s_clean.isna().sum():
                    df[col] = s_numeric
        return df
            
    def get_column_names(self):
        if self.df is not None:
            return self.df.columns.tolist()
        return []
        
    def get_numeric_columns(self):
        if self.df is not None:
            return self.df.select_dtypes(include=[np.number]).columns.tolist()
        return []

    def get_categorical_columns(self):
        if self.df is not None:
            return self.df.select_dtypes(exclude=[np.number]).columns.tolist()
        return []

    # --- Preprocessing Methods ---
    def impute_missing(self, cols, method):
        """Impute missing values in specified columns."""
        if self.df is None or not cols: return
        
        # We perform imputation on self.df
        for col in cols:
            if method == 'Mean':
                if pd.api.types.is_numeric_dtype(self.df[col]):
                    self.df[col] = self.df[col].fillna(self.df[col].mean())
            elif method == 'Median':
                if pd.api.types.is_numeric_dtype(self.df[col]):
                    self.df[col] = self.df[col].fillna(self.df[col].median())
            elif method == 'Mode':
                if not self.df[col].mode().empty:
                    self.df[col] = self.df[col].fillna(self.df[col].mode()[0])
            elif method == 'KNN':
                if pd.api.types.is_numeric_dtype(self.df[col]):
                    from sklearn.impute import KNNImputer
                    imputer = KNNImputer(n_neighbors=5)
                    # Reshape to 2D array for single column imputation
                    col_data = self.df[col].values.reshape(-1, 1)
                    self.df[col] = imputer.fit_transform(col_data)
                    
        # Update filtered df
        if self.filtered_df is not None:
            for col in cols:
                self.filtered_df[col] = self.df.loc[self.filtered_df.index, col]
            
    def scale_columns(self, cols, method):
        """Scale specified numeric columns."""
        if self.df is None or not cols: return
        
        valid_cols = [c for c in cols if pd.api.types.is_numeric_dtype(self.df[c])]
        if not valid_cols: return
        
        if method == 'MinMax':
            from sklearn.preprocessing import MinMaxScaler
            scaler = MinMaxScaler()
            self.df[valid_cols] = scaler.fit_transform(self.df[valid_cols])
        elif method == 'Standard':
            from sklearn.preprocessing import StandardScaler
            scaler = StandardScaler()
            self.df[valid_cols] = scaler.fit_transform(self.df[valid_cols])
            
        if self.filtered_df is not None:
            for col in valid_cols:
                self.filtered_df[col] = self.df.loc[self.filtered_df.index, col]

    def drop_rows(self, indices):
        """Drop specific row indices from the dataframe."""
        if self.df is None or not indices: return
        
        self.df = self.df.drop(index=indices, errors='ignore')
        if self.filtered_df is not None:
            self.filtered_df = self.filtered_df.drop(index=indices, errors='ignore')

    # --- Calculated Columns ---
    def add_calculated_column(self, name: str, formula: str) -> pd.Series:
        """Evaluates `formula` safely on `self.df`, stores the column, and syncs `filtered_df`."""
        from analysis.formula_engine import evaluate_formula, FormulaError
        col_name = (name or "").strip()
        if not col_name:
            raise FormulaError("Column name cannot be empty.")
        if self.df is None or self.df.empty:
            raise FormulaError("No data loaded.")

        series = evaluate_formula(self.df, formula)
        self.df[col_name] = series
        if self.filtered_df is not None:
            self.filtered_df[col_name] = self.df.loc[self.filtered_df.index, col_name]

        # Upsert metadata preserving order
        for entry in self.calculated_columns:
            if entry["name"] == col_name:
                entry["formula"] = formula
                break
        else:
            self.calculated_columns.append({"name": col_name, "formula": formula})
        return series

    def remove_calculated_column(self, name: str) -> bool:
        """Removes a calculated column from `df`, `filtered_df`, and metadata."""
        if self.df is None or name not in self.df.columns:
            return False
        self.df = self.df.drop(columns=[name], errors="ignore")
        if self.filtered_df is not None:
            self.filtered_df = self.filtered_df.drop(columns=[name], errors="ignore")
        self.calculated_columns = [c for c in self.calculated_columns if c["name"] != name]
        return True

    # --- Pivot Dataset Activation (Reversible) ---
    def activate_pivot_dataframe(self, flat_df: pd.DataFrame):
        """Temporarily replaces active df with pivot result, backing up the original dataset."""
        if flat_df is None or flat_df.empty:
            return
        if not self.is_pivot_active:
            self._original_df = self.df.copy() if self.df is not None else None
            self._original_filtered_df = self.filtered_df.copy() if self.filtered_df is not None else None
        self.df = flat_df.reset_index(drop=True).copy()
        self.filtered_df = self.df.copy()
        self.is_pivot_active = True

    def restore_original_dataframe(self) -> bool:
        """Restores the backed-up original dataset after using a Pivot Table as active data."""
        if not self.is_pivot_active or self._original_df is None:
            return False
        self.df = self._original_df
        self.filtered_df = self._original_filtered_df if self._original_filtered_df is not None else self._original_df.copy()
        self._original_df = None
        self._original_filtered_df = None
        self.is_pivot_active = False
        return True

    # --- Column Rounding (Reversible) ---
    def round_column(self, col: str, power: int, new_col_name: str | None = None) -> str:
        """
        Rounds numeric column `col` to 10**power using Half-Away-From-Zero.
        When `new_col_name` is None, modifies `col` in-place while preserving original values for lossless
        re-rounding or restoration. Returns the target column name.
        """
        from analysis.rounding import round_series_power10

        if self.df is None or col not in self.df.columns:
            raise ValueError(f"Column '{col}' not found.")

        # Always compute from the saved original series when available so re-rounding never compounds error
        base_series = self._column_originals.get(col, self.df[col])
        if not pd.api.types.is_numeric_dtype(base_series):
            raise ValueError(f"Column '{col}' is not numeric.")

        # Align base_series with current df.index (in case rows were dropped via outlier removal)
        base_aligned = base_series.reindex(self.df.index)
        rounded = round_series_power10(base_aligned, int(power))

        if new_col_name:
            target = new_col_name.strip()
            if not target:
                raise ValueError("New column name cannot be empty.")
            self.df[target] = rounded
            if self.filtered_df is not None:
                self.filtered_df[target] = self.df.loc[self.filtered_df.index, target]
            return target

        if col not in self._column_originals:
            self._column_originals[col] = self.df[col].copy()

        self.df[col] = rounded
        if self.filtered_df is not None:
            self.filtered_df[col] = self.df.loc[self.filtered_df.index, col]
        self.column_rounding[col] = int(power)
        return col

    def restore_column_original(self, col: str) -> bool:
        """Restores original unrounded values for `col` if a backup exists."""
        if self.df is None or col not in self._column_originals:
            return False
        orig = self._column_originals.pop(col)
        self.df[col] = orig.reindex(self.df.index)
        if self.filtered_df is not None:
            self.filtered_df[col] = self.df.loc[self.filtered_df.index, col]
        self.column_rounding.pop(col, None)
        return True
