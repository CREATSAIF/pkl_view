"""
Statistics Service module - Provides statistical analysis for DataFrames.

This module provides comprehensive statistical analysis capabilities
for pandas DataFrames, including column-level and DataFrame-level statistics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd
import numpy as np

from pkl_viewer.core.data_manager import DataManager


@dataclass
class NumericStats:
    """
    Statistics for numeric columns.
    
    Attributes:
        min_value: Minimum value.
        max_value: Maximum value.
        mean: Mean (average) value.
        std: Standard deviation.
        median: Median value.
        q25: 25th percentile (first quartile).
        q75: 75th percentile (third quartile).
        sum_value: Sum of all values.
        variance: Variance.
        skewness: Skewness (measure of asymmetry).
        kurtosis: Kurtosis (measure of tailedness).
    """
    
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean: Optional[float] = None
    std: Optional[float] = None
    median: Optional[float] = None
    q25: Optional[float] = None
    q75: Optional[float] = None
    sum_value: Optional[float] = None
    variance: Optional[float] = None
    skewness: Optional[float] = None
    kurtosis: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "min": self.min_value,
            "max": self.max_value,
            "mean": self.mean,
            "std": self.std,
            "median": self.median,
            "q25": self.q25,
            "q75": self.q75,
            "sum": self.sum_value,
            "variance": self.variance,
            "skewness": self.skewness,
            "kurtosis": self.kurtosis,
        }


@dataclass
class StringStats:
    """
    Statistics for string columns.
    
    Attributes:
        min_length: Minimum string length.
        max_length: Maximum string length.
        mean_length: Average string length.
        empty_count: Number of empty strings.
        whitespace_count: Number of whitespace-only strings.
    """
    
    min_length: int = 0
    max_length: int = 0
    mean_length: float = 0.0
    empty_count: int = 0
    whitespace_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "min_length": self.min_length,
            "max_length": self.max_length,
            "mean_length": self.mean_length,
            "empty_count": self.empty_count,
            "whitespace_count": self.whitespace_count,
        }


@dataclass
class DateTimeStats:
    """
    Statistics for datetime columns.
    
    Attributes:
        min_date: Earliest date.
        max_date: Latest date.
        date_range: Range between min and max dates.
        most_common_year: Most frequent year.
        most_common_month: Most frequent month.
        most_common_day_of_week: Most frequent day of week.
    """
    
    min_date: Optional[str] = None
    max_date: Optional[str] = None
    date_range: Optional[str] = None
    most_common_year: Optional[int] = None
    most_common_month: Optional[int] = None
    most_common_day_of_week: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "min_date": self.min_date,
            "max_date": self.max_date,
            "date_range": self.date_range,
            "most_common_year": self.most_common_year,
            "most_common_month": self.most_common_month,
            "most_common_day_of_week": self.most_common_day_of_week,
        }


@dataclass
class ColumnStats:
    """
    Comprehensive statistics for a single column.
    
    Attributes:
        name: Column name.
        dtype: Data type.
        count: Number of non-null values.
        null_count: Number of null values.
        null_percentage: Percentage of null values.
        unique_count: Number of unique values.
        unique_percentage: Percentage of unique values.
        memory_usage: Memory usage in bytes.
        numeric_stats: Statistics for numeric columns.
        string_stats: Statistics for string columns.
        datetime_stats: Statistics for datetime columns.
        top_values: Most common values with counts.
    """
    
    name: str = ""
    dtype: str = ""
    count: int = 0
    null_count: int = 0
    null_percentage: float = 0.0
    unique_count: int = 0
    unique_percentage: float = 0.0
    memory_usage: int = 0
    numeric_stats: Optional[NumericStats] = None
    string_stats: Optional[StringStats] = None
    datetime_stats: Optional[DateTimeStats] = None
    top_values: List[Tuple[Any, int]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "name": self.name,
            "dtype": self.dtype,
            "count": self.count,
            "null_count": self.null_count,
            "null_percentage": self.null_percentage,
            "unique_count": self.unique_count,
            "unique_percentage": self.unique_percentage,
            "memory_usage": self.memory_usage,
            "top_values": [(str(v), c) for v, c in self.top_values],
        }
        
        if self.numeric_stats:
            result["numeric_stats"] = self.numeric_stats.to_dict()
        if self.string_stats:
            result["string_stats"] = self.string_stats.to_dict()
        if self.datetime_stats:
            result["datetime_stats"] = self.datetime_stats.to_dict()
        
        return result


@dataclass
class DataFrameStats:
    """
    Statistics for an entire DataFrame.
    
    Attributes:
        row_count: Total number of rows.
        column_count: Total number of columns.
        memory_usage: Total memory usage in bytes.
        memory_usage_formatted: Human-readable memory usage.
        total_null_count: Total number of null values.
        total_null_percentage: Percentage of null values across all cells.
        dtype_distribution: Distribution of data types.
        column_stats: Statistics for each column.
    """
    
    row_count: int = 0
    column_count: int = 0
    memory_usage: int = 0
    memory_usage_formatted: str = ""
    total_null_count: int = 0
    total_null_percentage: float = 0.0
    dtype_distribution: Dict[str, int] = field(default_factory=dict)
    column_stats: List[ColumnStats] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "row_count": self.row_count,
            "column_count": self.column_count,
            "memory_usage": self.memory_usage,
            "memory_usage_formatted": self.memory_usage_formatted,
            "total_null_count": self.total_null_count,
            "total_null_percentage": self.total_null_percentage,
            "dtype_distribution": self.dtype_distribution,
            "column_stats": [cs.to_dict() for cs in self.column_stats],
        }


class StatisticsService:
    """
    Service for calculating DataFrame statistics.
    
    This service provides methods for calculating various statistics
    at both the DataFrame and column level.
    """
    
    def __init__(self, data_manager: Optional[DataManager] = None) -> None:
        """
        Initialize the statistics service.
        
        Args:
            data_manager: Optional DataManager instance.
        """
        self._data_manager = data_manager or DataManager.instance()
    
    def get_dataframe_stats(self, df: Optional[pd.DataFrame] = None) -> DataFrameStats:
        """
        Get comprehensive statistics for a DataFrame.
        
        Args:
            df: DataFrame to analyze. If None, uses DataManager's current DataFrame.
            
        Returns:
            DataFrameStats instance with all statistics.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None or df.empty:
            return DataFrameStats()
        
        stats = DataFrameStats()
        stats.row_count = len(df)
        stats.column_count = len(df.columns)
        stats.memory_usage = int(df.memory_usage(deep=True).sum())
        stats.memory_usage_formatted = self._format_bytes(stats.memory_usage)
        
        # Calculate null statistics
        stats.total_null_count = int(df.isna().sum().sum())
        total_cells = stats.row_count * stats.column_count
        stats.total_null_percentage = (
            (stats.total_null_count / total_cells * 100) if total_cells > 0 else 0.0
        )
        
        # Get dtype distribution
        stats.dtype_distribution = self.get_dtype_distribution(df)
        
        # Get column statistics
        stats.column_stats = [
            self.get_column_stats(df[col], str(col))
            for col in df.columns
        ]
        
        return stats
    
    def get_column_stats(
        self,
        series: pd.Series,
        column_name: Optional[str] = None,
    ) -> ColumnStats:
        """
        Get comprehensive statistics for a single column.
        
        Args:
            series: The pandas Series to analyze.
            column_name: Optional column name (uses series.name if not provided).
            
        Returns:
            ColumnStats instance with all statistics.
        """
        stats = ColumnStats()
        stats.name = column_name or str(series.name) or ""
        stats.dtype = str(series.dtype)
        stats.count = int(series.count())
        stats.null_count = int(series.isna().sum())
        
        total = len(series)
        stats.null_percentage = (stats.null_count / total * 100) if total > 0 else 0.0
        
        stats.unique_count = int(series.nunique())
        stats.unique_percentage = (stats.unique_count / total * 100) if total > 0 else 0.0
        
        stats.memory_usage = int(series.memory_usage(deep=True))
        
        # Get top values
        stats.top_values = self.get_value_counts(series, top_n=10)
        
        # Get type-specific statistics
        if pd.api.types.is_numeric_dtype(series):
            stats.numeric_stats = self.get_numeric_stats(series)
        elif pd.api.types.is_datetime64_any_dtype(series):
            stats.datetime_stats = self.get_datetime_stats(series)
        elif pd.api.types.is_string_dtype(series) or series.dtype == "object":
            stats.string_stats = self.get_string_stats(series)
        
        return stats
    
    def get_memory_usage(self, df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        """
        Get detailed memory usage information.
        
        Args:
            df: DataFrame to analyze. If None, uses DataManager's current DataFrame.
            
        Returns:
            Dictionary with memory usage details.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None:
            return {"total": 0, "total_formatted": "0 B", "columns": {}}
        
        memory = df.memory_usage(deep=True)
        
        result = {
            "total": int(memory.sum()),
            "total_formatted": self._format_bytes(int(memory.sum())),
            "index": int(memory.get("Index", 0)),
            "index_formatted": self._format_bytes(int(memory.get("Index", 0))),
            "columns": {},
        }
        
        for col in df.columns:
            col_memory = int(memory.get(col, 0))
            result["columns"][str(col)] = {
                "bytes": col_memory,
                "formatted": self._format_bytes(col_memory),
                "percentage": (col_memory / result["total"] * 100) if result["total"] > 0 else 0,
            }
        
        return result
    
    def get_dtype_distribution(self, df: Optional[pd.DataFrame] = None) -> Dict[str, int]:
        """
        Get the distribution of data types in the DataFrame.
        
        Args:
            df: DataFrame to analyze. If None, uses DataManager's current DataFrame.
            
        Returns:
            Dictionary mapping data type names to counts.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None:
            return {}
        
        distribution: Dict[str, int] = {}
        for dtype in df.dtypes:
            dtype_str = str(dtype)
            distribution[dtype_str] = distribution.get(dtype_str, 0) + 1
        
        return distribution
    
    def get_null_summary(self, df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        """
        Get a summary of null values in the DataFrame.
        
        Args:
            df: DataFrame to analyze. If None, uses DataManager's current DataFrame.
            
        Returns:
            Dictionary with null value summary.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None:
            return {"total": 0, "columns": {}}
        
        null_counts = df.isna().sum()
        total_nulls = int(null_counts.sum())
        total_cells = len(df) * len(df.columns)
        
        result = {
            "total": total_nulls,
            "total_percentage": (total_nulls / total_cells * 100) if total_cells > 0 else 0,
            "columns_with_nulls": int((null_counts > 0).sum()),
            "columns": {},
        }
        
        for col in df.columns:
            null_count = int(null_counts[col])
            result["columns"][str(col)] = {
                "count": null_count,
                "percentage": (null_count / len(df) * 100) if len(df) > 0 else 0,
            }
        
        return result
    
    def get_value_counts(
        self,
        column: Union[pd.Series, str],
        top_n: int = 10,
        df: Optional[pd.DataFrame] = None,
    ) -> List[Tuple[Any, int]]:
        """
        Get the most common values in a column.
        
        Args:
            column: Column name or Series to analyze.
            top_n: Number of top values to return.
            df: DataFrame to use if column is a string.
            
        Returns:
            List of (value, count) tuples.
        """
        if isinstance(column, str):
            if df is None:
                df = self._data_manager.get_dataframe()
            if df is None or column not in df.columns:
                return []
            series = df[column]
        else:
            series = column
        
        try:
            value_counts = series.value_counts().head(top_n)
            return [(self._serialize_value(idx), int(count)) for idx, count in value_counts.items()]
        except Exception:
            return []
    
    def get_numeric_stats(self, series: pd.Series) -> NumericStats:
        """
        Get statistics for a numeric column.
        
        Args:
            series: The pandas Series to analyze.
            
        Returns:
            NumericStats instance.
        """
        stats = NumericStats()
        
        try:
            # Drop NA values for calculations
            clean_series = series.dropna()
            
            if len(clean_series) == 0:
                return stats
            
            stats.min_value = self._safe_float(clean_series.min())
            stats.max_value = self._safe_float(clean_series.max())
            stats.mean = self._safe_float(clean_series.mean())
            stats.std = self._safe_float(clean_series.std())
            stats.median = self._safe_float(clean_series.median())
            stats.sum_value = self._safe_float(clean_series.sum())
            stats.variance = self._safe_float(clean_series.var())
            
            # Percentiles
            try:
                quantiles = clean_series.quantile([0.25, 0.75])
                stats.q25 = self._safe_float(quantiles.iloc[0])
                stats.q75 = self._safe_float(quantiles.iloc[1])
            except Exception:
                pass
            
            # Skewness and kurtosis
            try:
                stats.skewness = self._safe_float(clean_series.skew())
                stats.kurtosis = self._safe_float(clean_series.kurtosis())
            except Exception:
                pass
            
        except Exception:
            pass
        
        return stats
    
    def get_string_stats(self, series: pd.Series) -> StringStats:
        """
        Get statistics for a string column.
        
        Args:
            series: The pandas Series to analyze.
            
        Returns:
            StringStats instance.
        """
        stats = StringStats()
        
        try:
            # Convert to string and drop NA
            str_series = series.dropna().astype(str)
            
            if len(str_series) == 0:
                return stats
            
            # Calculate lengths
            lengths = str_series.str.len()
            
            stats.min_length = int(lengths.min())
            stats.max_length = int(lengths.max())
            stats.mean_length = float(lengths.mean())
            
            # Count empty and whitespace-only strings
            stats.empty_count = int((str_series == "").sum())
            stats.whitespace_count = int(str_series.str.strip().eq("").sum())
            
        except Exception:
            pass
        
        return stats
    
    def get_datetime_stats(self, series: pd.Series) -> DateTimeStats:
        """
        Get statistics for a datetime column.
        
        Args:
            series: The pandas Series to analyze.
            
        Returns:
            DateTimeStats instance.
        """
        stats = DateTimeStats()
        
        try:
            # Drop NA values
            clean_series = series.dropna()
            
            if len(clean_series) == 0:
                return stats
            
            # Min and max dates
            min_date = clean_series.min()
            max_date = clean_series.max()
            
            stats.min_date = str(min_date)
            stats.max_date = str(max_date)
            
            # Date range
            if pd.notna(min_date) and pd.notna(max_date):
                date_range = max_date - min_date
                stats.date_range = str(date_range)
            
            # Most common year
            try:
                years = clean_series.dt.year
                if len(years) > 0:
                    stats.most_common_year = int(years.mode().iloc[0])
            except Exception:
                pass
            
            # Most common month
            try:
                months = clean_series.dt.month
                if len(months) > 0:
                    stats.most_common_month = int(months.mode().iloc[0])
            except Exception:
                pass
            
            # Most common day of week
            try:
                day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                days = clean_series.dt.dayofweek
                if len(days) > 0:
                    most_common_day = int(days.mode().iloc[0])
                    stats.most_common_day_of_week = day_names[most_common_day]
            except Exception:
                pass
            
        except Exception:
            pass
        
        return stats
    
    def get_correlation_matrix(
        self,
        df: Optional[pd.DataFrame] = None,
        method: str = "pearson",
    ) -> Optional[pd.DataFrame]:
        """
        Get the correlation matrix for numeric columns.
        
        Args:
            df: DataFrame to analyze. If None, uses DataManager's current DataFrame.
            method: Correlation method ('pearson', 'kendall', 'spearman').
            
        Returns:
            Correlation matrix as DataFrame, or None if not applicable.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None:
            return None
        
        # Select only numeric columns
        numeric_df = df.select_dtypes(include=[np.number])
        
        if numeric_df.empty or len(numeric_df.columns) < 2:
            return None
        
        try:
            return numeric_df.corr(method=method)
        except Exception:
            return None
    
    def generate_statistics_report(
        self,
        df: Optional[pd.DataFrame] = None,
        include_correlation: bool = True,
    ) -> str:
        """
        Generate a text-based statistics report.
        
        Args:
            df: DataFrame to analyze. If None, uses DataManager's current DataFrame.
            include_correlation: Whether to include correlation matrix.
            
        Returns:
            Formatted statistics report as string.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None:
            return "No data available."
        
        stats = self.get_dataframe_stats(df)
        lines = []
        
        # Header
        lines.append("=" * 60)
        lines.append("DataFrame Statistics Report")
        lines.append("=" * 60)
        lines.append("")
        
        # Overview
        lines.append("Overview")
        lines.append("-" * 40)
        lines.append(f"Total Rows: {stats.row_count:,}")
        lines.append(f"Total Columns: {stats.column_count}")
        lines.append(f"Memory Usage: {stats.memory_usage_formatted}")
        lines.append(f"Total Null Values: {stats.total_null_count:,} ({stats.total_null_percentage:.2f}%)")
        lines.append("")
        
        # Data Type Distribution
        lines.append("Data Type Distribution")
        lines.append("-" * 40)
        for dtype, count in sorted(stats.dtype_distribution.items()):
            lines.append(f"  {dtype}: {count}")
        lines.append("")
        
        # Column Statistics
        lines.append("Column Statistics")
        lines.append("-" * 40)
        
        for col_stats in stats.column_stats:
            lines.append(f"\n  {col_stats.name} ({col_stats.dtype})")
            lines.append(f"    Non-null Count: {col_stats.count:,}")
            lines.append(f"    Null Count: {col_stats.null_count:,} ({col_stats.null_percentage:.2f}%)")
            lines.append(f"    Unique Values: {col_stats.unique_count:,} ({col_stats.unique_percentage:.2f}%)")
            lines.append(f"    Memory: {self._format_bytes(col_stats.memory_usage)}")
            
            if col_stats.numeric_stats:
                ns = col_stats.numeric_stats
                lines.append(f"    Min: {ns.min_value}")
                lines.append(f"    Max: {ns.max_value}")
                lines.append(f"    Mean: {ns.mean:.4f}" if ns.mean else "    Mean: N/A")
                lines.append(f"    Std: {ns.std:.4f}" if ns.std else "    Std: N/A")
                lines.append(f"    Median: {ns.median}" if ns.median else "    Median: N/A")
            
            if col_stats.string_stats:
                ss = col_stats.string_stats
                lines.append(f"    Min Length: {ss.min_length}")
                lines.append(f"    Max Length: {ss.max_length}")
                lines.append(f"    Mean Length: {ss.mean_length:.2f}")
            
            if col_stats.datetime_stats:
                ds = col_stats.datetime_stats
                lines.append(f"    Min Date: {ds.min_date}")
                lines.append(f"    Max Date: {ds.max_date}")
                lines.append(f"    Date Range: {ds.date_range}")
            
            if col_stats.top_values:
                lines.append("    Top Values:")
                for value, count in col_stats.top_values[:5]:
                    lines.append(f"      {value}: {count:,}")
        
        # Correlation Matrix
        if include_correlation:
            corr_matrix = self.get_correlation_matrix(df)
            if corr_matrix is not None and len(corr_matrix.columns) > 0:
                lines.append("")
                lines.append("Correlation Matrix (Numeric Columns)")
                lines.append("-" * 40)
                lines.append(corr_matrix.to_string())
        
        lines.append("")
        lines.append("=" * 60)
        lines.append("End of Report")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    @staticmethod
    def _format_bytes(size: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} PB"
    
    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        """Safely convert value to float."""
        if value is None or pd.isna(value):
            return None
        try:
            result = float(value)
            if np.isnan(result) or np.isinf(result):
                return None
            return result
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Serialize a value for JSON compatibility."""
        if value is None or pd.isna(value):
            return None
        if isinstance(value, (np.integer,)):
            return int(value)
        if isinstance(value, (np.floating,)):
            return float(value)
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        if isinstance(value, np.ndarray):
            return value.tolist()
        return str(value)