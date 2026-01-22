"""
Column Info module - Defines column metadata model.

This module provides a data class for representing column information,
including data type, display properties, and statistics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

import pandas as pd
import numpy as np

from pkl_viewer.utils.constants import (
    DEFAULT_COLUMN_WIDTH,
    MIN_COLUMN_WIDTH,
    MAX_COLUMN_WIDTH,
    NUMERIC_TYPES,
    STRING_TYPES,
    DATETIME_TYPES,
)


@dataclass
class ColumnStatistics:
    """
    Statistics for a DataFrame column.
    
    Attributes:
        count: Number of non-null values.
        null_count: Number of null values.
        unique_count: Number of unique values.
        min_value: Minimum value (for numeric/datetime columns).
        max_value: Maximum value (for numeric/datetime columns).
        mean: Mean value (for numeric columns).
        std: Standard deviation (for numeric columns).
        median: Median value (for numeric columns).
        mode: Most frequent value.
        memory_usage: Memory usage in bytes.
    """
    
    count: int = 0
    null_count: int = 0
    unique_count: int = 0
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    mean: Optional[float] = None
    std: Optional[float] = None
    median: Optional[float] = None
    mode: Optional[Any] = None
    memory_usage: int = 0
    
    @classmethod
    def from_series(cls, series: pd.Series) -> "ColumnStatistics":
        """
        Calculate statistics from a pandas Series.
        
        Args:
            series: The pandas Series to analyze.
            
        Returns:
            A ColumnStatistics instance with calculated values.
        """
        stats = cls()
        
        stats.count = int(series.count())
        stats.null_count = int(series.isna().sum())
        stats.unique_count = int(series.nunique())
        stats.memory_usage = int(series.memory_usage(deep=True))
        
        # Get mode (most frequent value)
        mode_result = series.mode()
        if len(mode_result) > 0:
            stats.mode = mode_result.iloc[0]
        
        # Calculate numeric statistics if applicable
        if pd.api.types.is_numeric_dtype(series):
            try:
                stats.min_value = series.min()
                stats.max_value = series.max()
                stats.mean = float(series.mean()) if not pd.isna(series.mean()) else None
                stats.std = float(series.std()) if not pd.isna(series.std()) else None
                stats.median = float(series.median()) if not pd.isna(series.median()) else None
            except (TypeError, ValueError):
                pass
        elif pd.api.types.is_datetime64_any_dtype(series):
            try:
                stats.min_value = series.min()
                stats.max_value = series.max()
            except (TypeError, ValueError):
                pass
        
        return stats
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert statistics to a dictionary.
        
        Returns:
            Dictionary representation of the statistics.
        """
        return {
            "count": self.count,
            "null_count": self.null_count,
            "unique_count": self.unique_count,
            "min_value": self._serialize_value(self.min_value),
            "max_value": self._serialize_value(self.max_value),
            "mean": self.mean,
            "std": self.std,
            "median": self.median,
            "mode": self._serialize_value(self.mode),
            "memory_usage": self.memory_usage,
        }
    
    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Serialize a value for JSON compatibility."""
        if value is None or pd.isna(value):
            return None
        if isinstance(value, (np.integer, np.floating)):
            return float(value)
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        return str(value)


@dataclass
class ColumnInfo:
    """
    Metadata and display information for a DataFrame column.
    
    Attributes:
        name: The column name.
        dtype: The pandas data type of the column.
        index: The column index in the DataFrame.
        width: Display width in pixels.
        visible: Whether the column is visible in the table view.
        editable: Whether the column can be edited.
        sortable: Whether the column can be sorted.
        filterable: Whether the column can be filtered.
        alignment: Text alignment ('left', 'center', 'right').
        format_string: Format string for displaying values.
        statistics: Calculated statistics for the column.
        sample_values: Sample values from the column.
    """
    
    name: str
    dtype: str
    index: int = 0
    width: int = DEFAULT_COLUMN_WIDTH
    visible: bool = True
    editable: bool = True
    sortable: bool = True
    filterable: bool = True
    alignment: str = "left"
    format_string: Optional[str] = None
    statistics: Optional[ColumnStatistics] = None
    sample_values: List[Any] = field(default_factory=list)
    
    def __post_init__(self) -> None:
        """Validate and adjust column info after initialization."""
        # Ensure width is within bounds
        self.width = max(MIN_COLUMN_WIDTH, min(MAX_COLUMN_WIDTH, self.width))
        
        # Set default alignment based on data type
        if self.alignment == "left" and self.is_numeric:
            self.alignment = "right"
        elif self.alignment == "left" and self.dtype == "bool":
            self.alignment = "center"
    
    @property
    def is_numeric(self) -> bool:
        """Check if the column is numeric."""
        return self.dtype in NUMERIC_TYPES or self.dtype.startswith(("int", "float"))
    
    @property
    def is_string(self) -> bool:
        """Check if the column is string/object type."""
        return self.dtype in STRING_TYPES
    
    @property
    def is_datetime(self) -> bool:
        """Check if the column is datetime type."""
        return self.dtype in DATETIME_TYPES or self.dtype.startswith("datetime")
    
    @property
    def is_boolean(self) -> bool:
        """Check if the column is boolean type."""
        return self.dtype == "bool"
    
    @property
    def is_categorical(self) -> bool:
        """Check if the column is categorical type."""
        return self.dtype == "category"
    
    @property
    def display_type(self) -> str:
        """Get a human-readable display name for the data type."""
        type_display = {
            "int64": "Integer",
            "int32": "Integer",
            "int16": "Integer",
            "int8": "Integer",
            "float64": "Float",
            "float32": "Float",
            "float16": "Float",
            "bool": "Boolean",
            "object": "Text",
            "string": "Text",
            "category": "Category",
            "datetime64[ns]": "DateTime",
            "timedelta64[ns]": "TimeDelta",
        }
        return type_display.get(self.dtype, self.dtype)
    
    @property
    def null_percentage(self) -> float:
        """Get the percentage of null values."""
        if self.statistics is None:
            return 0.0
        total = self.statistics.count + self.statistics.null_count
        if total == 0:
            return 0.0
        return (self.statistics.null_count / total) * 100
    
    def format_value(self, value: Any) -> str:
        """
        Format a value for display.
        
        Args:
            value: The value to format.
            
        Returns:
            Formatted string representation of the value.
        """
        if pd.isna(value):
            return ""
        
        if self.format_string:
            try:
                return self.format_string.format(value)
            except (ValueError, TypeError):
                pass
        
        if self.is_numeric:
            if isinstance(value, float):
                return f"{value:.6g}"
            return str(value)
        
        if self.is_datetime:
            if isinstance(value, pd.Timestamp):
                return value.strftime("%Y-%m-%d %H:%M:%S")
            return str(value)
        
        if self.is_boolean:
            return "True" if value else "False"
        
        return str(value)
    
    def update_statistics(self, series: pd.Series) -> None:
        """
        Update statistics from a pandas Series.
        
        Args:
            series: The pandas Series to analyze.
        """
        self.statistics = ColumnStatistics.from_series(series)
        
        # Get sample values (up to 5 unique non-null values)
        non_null = series.dropna()
        if len(non_null) > 0:
            unique_values = non_null.unique()[:5]
            self.sample_values = [
                self._serialize_value(v) for v in unique_values
            ]
    
    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Serialize a value for storage."""
        if pd.isna(value):
            return None
        if isinstance(value, (np.integer, np.floating)):
            return float(value) if isinstance(value, np.floating) else int(value)
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        return str(value)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert column info to a dictionary.
        
        Returns:
            Dictionary representation of the column info.
        """
        return {
            "name": self.name,
            "dtype": self.dtype,
            "index": self.index,
            "width": self.width,
            "visible": self.visible,
            "editable": self.editable,
            "sortable": self.sortable,
            "filterable": self.filterable,
            "alignment": self.alignment,
            "format_string": self.format_string,
            "statistics": self.statistics.to_dict() if self.statistics else None,
            "sample_values": self.sample_values,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ColumnInfo":
        """
        Create a ColumnInfo from a dictionary.
        
        Args:
            data: Dictionary containing column info data.
            
        Returns:
            A new ColumnInfo instance.
        """
        stats_data = data.get("statistics")
        statistics = None
        if stats_data:
            statistics = ColumnStatistics(
                count=stats_data.get("count", 0),
                null_count=stats_data.get("null_count", 0),
                unique_count=stats_data.get("unique_count", 0),
                min_value=stats_data.get("min_value"),
                max_value=stats_data.get("max_value"),
                mean=stats_data.get("mean"),
                std=stats_data.get("std"),
                median=stats_data.get("median"),
                mode=stats_data.get("mode"),
                memory_usage=stats_data.get("memory_usage", 0),
            )
        
        return cls(
            name=data["name"],
            dtype=data["dtype"],
            index=data.get("index", 0),
            width=data.get("width", DEFAULT_COLUMN_WIDTH),
            visible=data.get("visible", True),
            editable=data.get("editable", True),
            sortable=data.get("sortable", True),
            filterable=data.get("filterable", True),
            alignment=data.get("alignment", "left"),
            format_string=data.get("format_string"),
            statistics=statistics,
            sample_values=data.get("sample_values", []),
        )
    
    @classmethod
    def from_dataframe(cls, df: pd.DataFrame) -> List["ColumnInfo"]:
        """
        Create ColumnInfo instances for all columns in a DataFrame.
        
        Args:
            df: The pandas DataFrame to analyze.
            
        Returns:
            List of ColumnInfo instances for each column.
        """
        columns = []
        for idx, col_name in enumerate(df.columns):
            col_info = cls(
                name=str(col_name),
                dtype=str(df[col_name].dtype),
                index=idx,
            )
            col_info.update_statistics(df[col_name])
            columns.append(col_info)
        return columns