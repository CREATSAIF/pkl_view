"""
Export Manager module - Handles data export to various formats.

This module provides functionality for exporting pandas DataFrames
to various file formats including CSV, Excel, JSON, SQL, HTML, and PKL.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Union

import pandas as pd

from PyQt5.QtCore import QObject, pyqtSignal


class ExportFormat(Enum):
    """Supported export formats."""
    
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    SQL = "sql"
    HTML = "html"
    PKL = "pkl"


class JSONOrient(Enum):
    """JSON export orientations."""
    
    RECORDS = "records"  # [{column -> value}, ...]
    COLUMNS = "columns"  # {column -> {index -> value}}
    INDEX = "index"      # {index -> {column -> value}}
    VALUES = "values"    # [[values], ...]
    SPLIT = "split"      # {index -> [...], columns -> [...], data -> [...]}
    TABLE = "table"      # {schema: {...}, data: [...]}


class CompressionType(Enum):
    """Compression types for PKL export."""
    
    NONE = None
    GZIP = "gzip"
    BZ2 = "bz2"
    XZ = "xz"
    ZIP = "zip"


@dataclass
class CSVExportOptions:
    """Options for CSV export."""
    
    separator: str = ","
    encoding: str = "utf-8"
    include_header: bool = True
    include_index: bool = False
    quote_char: str = '"'
    line_terminator: str = "\n"
    na_rep: str = ""
    float_format: Optional[str] = None
    date_format: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to kwargs for pandas to_csv."""
        return {
            "sep": self.separator,
            "encoding": self.encoding,
            "header": self.include_header,
            "index": self.include_index,
            "quotechar": self.quote_char,
            "lineterminator": self.line_terminator,
            "na_rep": self.na_rep,
            "float_format": self.float_format,
            "date_format": self.date_format,
        }


@dataclass
class ExcelExportOptions:
    """Options for Excel export."""
    
    sheet_name: str = "Sheet1"
    include_index: bool = False
    freeze_panes: Optional[tuple] = (1, 0)  # Freeze first row
    engine: str = "openpyxl"
    na_rep: str = ""
    float_format: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to kwargs for pandas to_excel."""
        return {
            "sheet_name": self.sheet_name,
            "index": self.include_index,
            "freeze_panes": self.freeze_panes,
            "engine": self.engine,
            "na_rep": self.na_rep,
            "float_format": self.float_format,
        }


@dataclass
class JSONExportOptions:
    """Options for JSON export."""
    
    orient: JSONOrient = JSONOrient.RECORDS
    indent: int = 2
    force_ascii: bool = False
    date_format: str = "iso"
    double_precision: int = 10
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to kwargs for pandas to_json."""
        return {
            "orient": self.orient.value,
            "indent": self.indent,
            "force_ascii": self.force_ascii,
            "date_format": self.date_format,
            "double_precision": self.double_precision,
        }


@dataclass
class SQLExportOptions:
    """Options for SQL export."""
    
    table_name: str = "data"
    include_create_table: bool = True
    include_drop_table: bool = False
    if_exists: str = "fail"  # 'fail', 'replace', 'append'
    batch_size: int = 1000
    dialect: str = "sqlite"  # 'sqlite', 'mysql', 'postgresql'
    
    def get_sql_type(self, dtype: str) -> str:
        """Get SQL type for a pandas dtype."""
        type_mapping = {
            "int64": "BIGINT",
            "int32": "INTEGER",
            "int16": "SMALLINT",
            "int8": "TINYINT",
            "float64": "DOUBLE",
            "float32": "FLOAT",
            "bool": "BOOLEAN",
            "object": "TEXT",
            "string": "TEXT",
            "datetime64[ns]": "TIMESTAMP",
            "timedelta64[ns]": "INTERVAL",
            "category": "TEXT",
        }
        return type_mapping.get(dtype, "TEXT")


@dataclass
class HTMLExportOptions:
    """Options for HTML export."""
    
    include_style: bool = True
    table_class: str = "dataframe"
    table_id: Optional[str] = None
    border: int = 1
    include_index: bool = False
    na_rep: str = ""
    escape: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to kwargs for pandas to_html."""
        return {
            "classes": self.table_class,
            "table_id": self.table_id,
            "border": self.border,
            "index": self.include_index,
            "na_rep": self.na_rep,
            "escape": self.escape,
        }
    
    def get_style(self) -> str:
        """Get CSS style for the HTML table."""
        return """
<style>
    .dataframe {
        border-collapse: collapse;
        margin: 25px 0;
        font-size: 0.9em;
        font-family: sans-serif;
        min-width: 400px;
        box-shadow: 0 0 20px rgba(0, 0, 0, 0.15);
    }
    .dataframe thead tr {
        background-color: #009879;
        color: #ffffff;
        text-align: left;
    }
    .dataframe th,
    .dataframe td {
        padding: 12px 15px;
        border: 1px solid #dddddd;
    }
    .dataframe tbody tr {
        border-bottom: 1px solid #dddddd;
    }
    .dataframe tbody tr:nth-of-type(even) {
        background-color: #f3f3f3;
    }
    .dataframe tbody tr:last-of-type {
        border-bottom: 2px solid #009879;
    }
    .dataframe tbody tr:hover {
        background-color: #e8f4f8;
    }
</style>
"""


@dataclass
class PKLExportOptions:
    """Options for PKL export."""
    
    compression: CompressionType = CompressionType.NONE
    protocol: int = 5  # Highest protocol
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to kwargs for pandas to_pickle."""
        return {
            "compression": self.compression.value,
            "protocol": self.protocol,
        }


@dataclass
class ExportConfig:
    """Configuration for export operation."""
    
    format: ExportFormat = ExportFormat.CSV
    file_path: str = ""
    columns: Optional[List[str]] = None  # None means all columns
    data_range: str = "all"  # 'all', 'filtered', 'selected'
    selected_rows: Optional[List[int]] = None
    
    # Format-specific options
    csv_options: CSVExportOptions = field(default_factory=CSVExportOptions)
    excel_options: ExcelExportOptions = field(default_factory=ExcelExportOptions)
    json_options: JSONExportOptions = field(default_factory=JSONExportOptions)
    sql_options: SQLExportOptions = field(default_factory=SQLExportOptions)
    html_options: HTMLExportOptions = field(default_factory=HTMLExportOptions)
    pkl_options: PKLExportOptions = field(default_factory=PKLExportOptions)


class ExportError(Exception):
    """Exception raised for export errors."""
    pass


class ExportManager(QObject):
    """
    Manager for exporting DataFrames to various formats.
    
    This class provides methods for exporting DataFrames to CSV, Excel,
    JSON, SQL, HTML, and PKL formats with various configuration options.
    
    Signals:
        export_started: Emitted when export starts (format, path).
        export_progress: Emitted during export (current, total).
        export_completed: Emitted when export completes successfully (path).
        export_failed: Emitted when export fails (error_message).
    """
    
    export_started = pyqtSignal(str, str)  # format, path
    export_progress = pyqtSignal(int, int)  # current, total
    export_completed = pyqtSignal(str)  # path
    export_failed = pyqtSignal(str)  # error_message
    
    def __init__(self, parent: Optional[QObject] = None) -> None:
        """
        Initialize the export manager.
        
        Args:
            parent: Optional parent QObject.
        """
        super().__init__(parent)
        self._last_error: Optional[str] = None
    
    @property
    def last_error(self) -> Optional[str]:
        """Get the last error message."""
        return self._last_error
    
    def export(
        self,
        df: pd.DataFrame,
        config: ExportConfig,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> bool:
        """
        Export a DataFrame using the specified configuration.
        
        Args:
            df: The DataFrame to export.
            config: Export configuration.
            progress_callback: Optional callback for progress updates.
            
        Returns:
            True if export was successful, False otherwise.
            
        Raises:
            ExportError: If export fails.
        """
        self._last_error = None
        
        try:
            # Validate configuration
            self._validate_config(config)
            
            # Prepare data
            export_df = self._prepare_data(df, config)
            
            # Emit start signal
            self.export_started.emit(config.format.value, config.file_path)
            
            # Export based on format
            if config.format == ExportFormat.CSV:
                self._export_csv(export_df, config)
            elif config.format == ExportFormat.EXCEL:
                self._export_excel(export_df, config)
            elif config.format == ExportFormat.JSON:
                self._export_json(export_df, config)
            elif config.format == ExportFormat.SQL:
                self._export_sql(export_df, config)
            elif config.format == ExportFormat.HTML:
                self._export_html(export_df, config)
            elif config.format == ExportFormat.PKL:
                self._export_pkl(export_df, config)
            else:
                raise ExportError(f"Unsupported export format: {config.format}")
            
            # Emit completion signal
            self.export_completed.emit(config.file_path)
            return True
            
        except Exception as e:
            self._last_error = str(e)
            self.export_failed.emit(str(e))
            raise ExportError(str(e))
    
    def _validate_config(self, config: ExportConfig) -> None:
        """Validate export configuration."""
        if not config.file_path:
            raise ExportError("File path is required")
        
        # Ensure directory exists
        directory = os.path.dirname(config.file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
    
    def _prepare_data(
        self,
        df: pd.DataFrame,
        config: ExportConfig,
    ) -> pd.DataFrame:
        """
        Prepare DataFrame for export based on configuration.
        
        Args:
            df: Original DataFrame.
            config: Export configuration.
            
        Returns:
            Prepared DataFrame for export.
        """
        export_df = df.copy()
        
        # Filter rows based on data range
        if config.data_range == "selected" and config.selected_rows:
            export_df = export_df.iloc[config.selected_rows]
        
        # Select columns
        if config.columns:
            available_cols = [c for c in config.columns if c in export_df.columns]
            if available_cols:
                export_df = export_df[available_cols]
        
        return export_df
    
    def _export_csv(self, df: pd.DataFrame, config: ExportConfig) -> None:
        """Export to CSV format."""
        options = config.csv_options.to_dict()
        df.to_csv(config.file_path, **options)
    
    def _export_excel(self, df: pd.DataFrame, config: ExportConfig) -> None:
        """Export to Excel format."""
        options = config.excel_options.to_dict()
        df.to_excel(config.file_path, **options)
    
    def _export_json(self, df: pd.DataFrame, config: ExportConfig) -> None:
        """Export to JSON format."""
        options = config.json_options.to_dict()
        df.to_json(config.file_path, **options)
    
    def _export_sql(self, df: pd.DataFrame, config: ExportConfig) -> None:
        """Export to SQL format (generates SQL statements)."""
        options = config.sql_options
        lines = []
        
        # Generate DROP TABLE statement
        if options.include_drop_table:
            lines.append(f"DROP TABLE IF EXISTS {options.table_name};")
            lines.append("")
        
        # Generate CREATE TABLE statement
        if options.include_create_table:
            create_stmt = self._generate_create_table(df, options)
            lines.append(create_stmt)
            lines.append("")
        
        # Generate INSERT statements
        insert_stmts = self._generate_insert_statements(df, options)
        lines.extend(insert_stmts)
        
        # Write to file
        with open(config.file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    
    def _generate_create_table(
        self,
        df: pd.DataFrame,
        options: SQLExportOptions,
    ) -> str:
        """Generate CREATE TABLE statement."""
        columns = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            sql_type = options.get_sql_type(dtype)
            columns.append(f"    {self._escape_sql_identifier(str(col))} {sql_type}")
        
        columns_str = ",\n".join(columns)
        return f"CREATE TABLE {options.table_name} (\n{columns_str}\n);"
    
    def _generate_insert_statements(
        self,
        df: pd.DataFrame,
        options: SQLExportOptions,
    ) -> List[str]:
        """Generate INSERT statements."""
        statements = []
        columns = [self._escape_sql_identifier(str(c)) for c in df.columns]
        columns_str = ", ".join(columns)
        
        # Process in batches
        for i in range(0, len(df), options.batch_size):
            batch = df.iloc[i:i + options.batch_size]
            
            for _, row in batch.iterrows():
                values = [self._format_sql_value(v) for v in row.values]
                values_str = ", ".join(values)
                stmt = f"INSERT INTO {options.table_name} ({columns_str}) VALUES ({values_str});"
                statements.append(stmt)
            
            # Emit progress
            self.export_progress.emit(min(i + options.batch_size, len(df)), len(df))
        
        return statements
    
    def _escape_sql_identifier(self, identifier: str) -> str:
        """Escape SQL identifier."""
        # Remove or replace problematic characters
        safe_id = identifier.replace('"', '""')
        return f'"{safe_id}"'
    
    def _format_sql_value(self, value: Any) -> str:
        """Format a value for SQL INSERT statement."""
        if pd.isna(value):
            return "NULL"
        elif isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        elif isinstance(value, (int, float)):
            return str(value)
        elif isinstance(value, str):
            escaped = value.replace("'", "''")
            return f"'{escaped}'"
        else:
            escaped = str(value).replace("'", "''")
            return f"'{escaped}'"
    
    def _export_html(self, df: pd.DataFrame, config: ExportConfig) -> None:
        """Export to HTML format."""
        options = config.html_options
        html_options = options.to_dict()
        
        # Generate HTML table
        html_table = df.to_html(**html_options)
        
        # Build complete HTML document
        html_parts = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            '<meta charset="utf-8">',
            "<title>Data Export</title>",
        ]
        
        if options.include_style:
            html_parts.append(options.get_style())
        
        html_parts.extend([
            "</head>",
            "<body>",
            html_table,
            "</body>",
            "</html>",
        ])
        
        # Write to file
        with open(config.file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(html_parts))
    
    def _export_pkl(self, df: pd.DataFrame, config: ExportConfig) -> None:
        """Export to PKL format."""
        options = config.pkl_options.to_dict()
        df.to_pickle(config.file_path, **options)
    
    def get_preview(
        self,
        df: pd.DataFrame,
        config: ExportConfig,
        max_rows: int = 10,
    ) -> str:
        """
        Get a preview of the export output.
        
        Args:
            df: The DataFrame to export.
            config: Export configuration.
            max_rows: Maximum number of rows to preview.
            
        Returns:
            Preview string of the export output.
        """
        # Prepare data with limited rows
        preview_df = self._prepare_data(df, config).head(max_rows)
        
        if config.format == ExportFormat.CSV:
            return self._preview_csv(preview_df, config)
        elif config.format == ExportFormat.JSON:
            return self._preview_json(preview_df, config)
        elif config.format == ExportFormat.SQL:
            return self._preview_sql(preview_df, config)
        elif config.format == ExportFormat.HTML:
            return self._preview_html(preview_df, config)
        elif config.format == ExportFormat.EXCEL:
            return self._preview_excel(preview_df, config)
        elif config.format == ExportFormat.PKL:
            return self._preview_pkl(preview_df, config)
        else:
            return "Preview not available"
    
    def _preview_csv(self, df: pd.DataFrame, config: ExportConfig) -> str:
        """Generate CSV preview."""
        options = config.csv_options.to_dict()
        return df.to_csv(**options)
    
    def _preview_json(self, df: pd.DataFrame, config: ExportConfig) -> str:
        """Generate JSON preview."""
        options = config.json_options.to_dict()
        return df.to_json(**options)
    
    def _preview_sql(self, df: pd.DataFrame, config: ExportConfig) -> str:
        """Generate SQL preview."""
        options = config.sql_options
        lines = []
        
        if options.include_create_table:
            lines.append(self._generate_create_table(df, options))
            lines.append("")
        
        # Only show first few INSERT statements
        insert_stmts = self._generate_insert_statements(df.head(5), options)
        lines.extend(insert_stmts)
        
        if len(df) > 5:
            lines.append(f"-- ... and {len(df) - 5} more rows")
        
        return "\n".join(lines)
    
    def _preview_html(self, df: pd.DataFrame, config: ExportConfig) -> str:
        """Generate HTML preview."""
        options = config.html_options.to_dict()
        return df.to_html(**options)
    
    def _preview_excel(self, df: pd.DataFrame, config: ExportConfig) -> str:
        """Generate Excel preview (shows as formatted table)."""
        return df.to_string()
    
    def _preview_pkl(self, df: pd.DataFrame, config: ExportConfig) -> str:
        """Generate PKL preview (shows DataFrame info)."""
        lines = [
            "Binary pickle format preview:",
            f"Rows: {len(df)}",
            f"Columns: {len(df.columns)}",
            f"Compression: {config.pkl_options.compression.value or 'None'}",
            "",
            "DataFrame structure:",
            str(df.dtypes),
        ]
        return "\n".join(lines)
    
    @staticmethod
    def get_file_filter(format: ExportFormat) -> str:
        """
        Get file dialog filter for a format.
        
        Args:
            format: The export format.
            
        Returns:
            File filter string for QFileDialog.
        """
        filters = {
            ExportFormat.CSV: "CSV Files (*.csv);;All Files (*.*)",
            ExportFormat.EXCEL: "Excel Files (*.xlsx);;All Files (*.*)",
            ExportFormat.JSON: "JSON Files (*.json);;All Files (*.*)",
            ExportFormat.SQL: "SQL Files (*.sql);;All Files (*.*)",
            ExportFormat.HTML: "HTML Files (*.html *.htm);;All Files (*.*)",
            ExportFormat.PKL: "Pickle Files (*.pkl *.pickle);;Compressed Pickle (*.pkl.gz *.pkl.bz2 *.pkl.xz);;All Files (*.*)",
        }
        return filters.get(format, "All Files (*.*)")
    
    @staticmethod
    def get_default_extension(format: ExportFormat) -> str:
        """
        Get default file extension for a format.
        
        Args:
            format: The export format.
            
        Returns:
            Default file extension.
        """
        extensions = {
            ExportFormat.CSV: ".csv",
            ExportFormat.EXCEL: ".xlsx",
            ExportFormat.JSON: ".json",
            ExportFormat.SQL: ".sql",
            ExportFormat.HTML: ".html",
            ExportFormat.PKL: ".pkl",
        }
        return extensions.get(format, "")