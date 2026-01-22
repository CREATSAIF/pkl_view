"""
Constants module - Defines application-wide constants.

This module contains all constant values used throughout the application,
including page size options, supported data types, filter operators,
and default configuration values.
"""

from typing import List, Dict, Tuple

# =============================================================================
# Pagination Constants
# =============================================================================

PAGE_SIZE_OPTIONS: List[int] = [10, 25, 50, 100, 500]
"""Available page size options for data display."""

DEFAULT_PAGE_SIZE: int = 50
"""Default number of rows per page."""

DEFAULT_PAGE: int = 1
"""Default starting page number (1-based)."""

# =============================================================================
# Data Type Constants
# =============================================================================

SUPPORTED_DATA_TYPES: Dict[str, str] = {
    "int64": "Integer (64-bit)",
    "int32": "Integer (32-bit)",
    "float64": "Float (64-bit)",
    "float32": "Float (32-bit)",
    "bool": "Boolean",
    "object": "String/Object",
    "string": "String",
    "datetime64[ns]": "DateTime",
    "timedelta64[ns]": "TimeDelta",
    "category": "Category",
}
"""Mapping of pandas data types to human-readable names."""

NUMERIC_TYPES: Tuple[str, ...] = (
    "int64",
    "int32",
    "int16",
    "int8",
    "float64",
    "float32",
    "float16",
)
"""Tuple of numeric data type names."""

STRING_TYPES: Tuple[str, ...] = ("object", "string", "str")
"""Tuple of string data type names."""

DATETIME_TYPES: Tuple[str, ...] = ("datetime64[ns]", "datetime64")
"""Tuple of datetime data type names."""

# =============================================================================
# Filter Operator Constants
# =============================================================================

FILTER_OPERATORS: Dict[str, Dict[str, any]] = {
    "equals": {
        "label": "Equals (=)",
        "symbol": "==",
        "requires_value": True,
        "applicable_types": ["all"],
    },
    "not_equals": {
        "label": "Not Equals (≠)",
        "symbol": "!=",
        "requires_value": True,
        "applicable_types": ["all"],
    },
    "contains": {
        "label": "Contains",
        "symbol": "contains",
        "requires_value": True,
        "applicable_types": ["string"],
    },
    "not_contains": {
        "label": "Not Contains",
        "symbol": "not contains",
        "requires_value": True,
        "applicable_types": ["string"],
    },
    "starts_with": {
        "label": "Starts With",
        "symbol": "startswith",
        "requires_value": True,
        "applicable_types": ["string"],
    },
    "ends_with": {
        "label": "Ends With",
        "symbol": "endswith",
        "requires_value": True,
        "applicable_types": ["string"],
    },
    "greater_than": {
        "label": "Greater Than (>)",
        "symbol": ">",
        "requires_value": True,
        "applicable_types": ["numeric", "datetime"],
    },
    "less_than": {
        "label": "Less Than (<)",
        "symbol": "<",
        "requires_value": True,
        "applicable_types": ["numeric", "datetime"],
    },
    "greater_equal": {
        "label": "Greater or Equal (≥)",
        "symbol": ">=",
        "requires_value": True,
        "applicable_types": ["numeric", "datetime"],
    },
    "less_equal": {
        "label": "Less or Equal (≤)",
        "symbol": "<=",
        "requires_value": True,
        "applicable_types": ["numeric", "datetime"],
    },
    "between": {
        "label": "Between",
        "symbol": "between",
        "requires_value": True,
        "requires_second_value": True,
        "applicable_types": ["numeric", "datetime"],
    },
    "is_null": {
        "label": "Is Null",
        "symbol": "isnull",
        "requires_value": False,
        "applicable_types": ["all"],
    },
    "is_not_null": {
        "label": "Is Not Null",
        "symbol": "notnull",
        "requires_value": False,
        "applicable_types": ["all"],
    },
    "regex": {
        "label": "Regex Match",
        "symbol": "regex",
        "requires_value": True,
        "applicable_types": ["string"],
    },
}
"""Filter operators with their properties and applicable data types."""

# =============================================================================
# Undo/Redo Constants
# =============================================================================

MAX_UNDO_HISTORY: int = 100
"""Maximum number of operations to keep in undo history."""

# =============================================================================
# Backup Constants
# =============================================================================

BACKUP_RETENTION_COUNT: int = 10
"""Number of backup files to retain."""

BACKUP_DIRECTORY_NAME: str = ".pkl_viewer_backups"
"""Name of the backup directory."""

BACKUP_FILE_SUFFIX: str = "_backup"
"""Suffix added to backup file names."""

AUTO_BACKUP_INTERVAL_MINUTES: int = 5
"""Interval in minutes for auto-backup."""

# =============================================================================
# File Constants
# =============================================================================

SUPPORTED_COMPRESSION: Dict[str, str] = {
    "infer": "Auto-detect",
    "gzip": "GZIP Compression",
    "bz2": "BZ2 Compression",
    "zip": "ZIP Compression",
    "xz": "XZ/LZMA Compression",
    None: "No Compression",
}
"""Supported compression formats for pickle files."""

DEFAULT_COMPRESSION: str = "infer"
"""Default compression format when saving files."""

PKL_FILE_EXTENSIONS: Tuple[str, ...] = (".pkl", ".pickle", ".pk")
"""Supported pickle file extensions."""

# =============================================================================
# Export Constants
# =============================================================================

EXPORT_FORMATS: Dict[str, Dict[str, str]] = {
    "csv": {
        "label": "CSV (Comma Separated Values)",
        "extension": ".csv",
        "mime_type": "text/csv",
    },
    "excel": {
        "label": "Excel Workbook",
        "extension": ".xlsx",
        "mime_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    },
    "json": {
        "label": "JSON (JavaScript Object Notation)",
        "extension": ".json",
        "mime_type": "application/json",
    },
    "html": {
        "label": "HTML Table",
        "extension": ".html",
        "mime_type": "text/html",
    },
    "pkl": {
        "label": "Pickle (Python Serialization)",
        "extension": ".pkl",
        "mime_type": "application/octet-stream",
    },
}
"""Supported export formats with their properties."""

# =============================================================================
# UI Constants
# =============================================================================

DEFAULT_COLUMN_WIDTH: int = 100
"""Default width for table columns in pixels."""

MIN_COLUMN_WIDTH: int = 50
"""Minimum width for table columns in pixels."""

MAX_COLUMN_WIDTH: int = 500
"""Maximum width for table columns in pixels."""

ROW_HEIGHT: int = 25
"""Default row height in pixels."""

# =============================================================================
# Validation Constants
# =============================================================================

MAX_STRING_LENGTH: int = 10000
"""Maximum allowed string length for cell values."""

MAX_DISPLAY_STRING_LENGTH: int = 100
"""Maximum string length to display in cells (truncated with ...)."""

# =============================================================================
# Application Constants
# =============================================================================

APP_NAME: str = "PKL Viewer"
"""Application name."""

APP_VERSION: str = "0.1.0"
"""Application version."""

APP_ORGANIZATION: str = "PKLViewer"
"""Organization name for settings storage."""

# =============================================================================
# Date/Time Format Constants
# =============================================================================

DATETIME_DISPLAY_FORMAT: str = "%Y-%m-%d %H:%M:%S"
"""Default format for displaying datetime values."""

DATE_DISPLAY_FORMAT: str = "%Y-%m-%d"
"""Default format for displaying date values."""

TIME_DISPLAY_FORMAT: str = "%H:%M:%S"
"""Default format for displaying time values."""