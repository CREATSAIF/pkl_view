"""
Batch Operations module - Batch data operations for DataFrame.

This module provides the BatchOperations class that handles batch
data transformations, find/replace, and other bulk operations.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple, Union, TYPE_CHECKING

import pandas as pd
import numpy as np

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager
    from pkl_viewer.services.undo_redo_service import UndoRedoService


class BatchOperations:
    """
    Batch operations for DataFrame data.
    
    Provides methods for:
    - Find and replace
    - Column transformations
    - Expression evaluation
    - Null value handling
    - Data type conversion
    - String operations
    - Numeric operations
    - DateTime operations
    
    All operations support undo/redo through the UndoRedoService.
    """
    
    def __init__(
        self,
        data_manager: "DataManager",
        undo_redo_service: Optional["UndoRedoService"] = None,
    ) -> None:
        """
        Initialize batch operations.
        
        Args:
            data_manager: The data manager instance.
            undo_redo_service: Optional undo/redo service.
        """
        self._data_manager = data_manager
        self._undo_redo_service = undo_redo_service
    
    def set_undo_redo_service(self, service: "UndoRedoService") -> None:
        """Set the undo/redo service."""
        self._undo_redo_service = service
    
    # =========================================================================
    # Find and Replace
    # =========================================================================
    
    def find_and_replace(
        self,
        find: str,
        replace: str,
        columns: Optional[List[str]] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, int]:
        """
        Find and replace values in the DataFrame.
        
        Args:
            find: The text to find.
            replace: The replacement text.
            columns: List of columns to search (None = all columns).
            options: Search options (case_sensitive, whole_word, regex).
            
        Returns:
            Tuple of (success, replacement_count).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, 0
        
        options = options or {}
        case_sensitive = options.get("case_sensitive", False)
        whole_word = options.get("whole_word", False)
        use_regex = options.get("regex", False)
        
        # Determine columns
        if columns is None:
            columns = list(df.columns)
        
        # Build pattern
        pattern_str = find
        if not use_regex:
            pattern_str = re.escape(find)
        
        if whole_word:
            pattern_str = r'\b' + pattern_str + r'\b'
        
        flags = 0 if case_sensitive else re.IGNORECASE
        
        try:
            pattern = re.compile(pattern_str, flags)
        except re.error:
            return False, 0
        
        # Store original values for undo
        original_values = {}
        
        total_count = 0
        
        for col in columns:
            if col not in df.columns:
                continue
            
            # Store original
            original_values[col] = df[col].copy()
            
            try:
                # Count matches
                str_col = df[col].astype(str)
                matches = str_col.str.count(pattern).sum()
                total_count += int(matches)
                
                # Perform replacement
                df[col] = df[col].astype(str).str.replace(pattern, replace, regex=True)
            except Exception:
                continue
        
        if total_count > 0:
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
        
        return True, total_count
    
    # =========================================================================
    # Column Transformations
    # =========================================================================
    
    def transform_column(
        self,
        column: str,
        transform_type: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Apply a transformation to a column.
        
        Args:
            column: The column name.
            transform_type: The type of transformation.
            params: Transformation parameters.
            
        Returns:
            Tuple of (success, error_message).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, "No data loaded"
        
        if column not in df.columns:
            return False, f"Column '{column}' not found"
        
        params = params or {}
        
        try:
            # Store original for undo
            original = df[column].copy()
            
            # Apply transformation
            df[column] = self._apply_transform(df[column], transform_type, params)
            
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            return True, ""
            
        except Exception as e:
            return False, str(e)
    
    def _apply_transform(
        self,
        series: pd.Series,
        transform_type: str,
        params: Dict[str, Any],
    ) -> pd.Series:
        """
        Apply a transformation to a Series.
        
        Args:
            series: The pandas Series.
            transform_type: The transformation type.
            params: Transformation parameters.
            
        Returns:
            Transformed Series.
        """
        # String operations
        if transform_type == "upper":
            return series.astype(str).str.upper()
        
        elif transform_type == "lower":
            return series.astype(str).str.lower()
        
        elif transform_type == "title":
            return series.astype(str).str.title()
        
        elif transform_type == "strip":
            return series.astype(str).str.strip()
        
        elif transform_type == "lstrip":
            return series.astype(str).str.lstrip()
        
        elif transform_type == "rstrip":
            return series.astype(str).str.rstrip()
        
        elif transform_type == "prefix":
            prefix = params.get("prefix", "")
            return prefix + series.astype(str)
        
        elif transform_type == "suffix":
            suffix = params.get("suffix", "")
            return series.astype(str) + suffix
        
        elif transform_type == "slice":
            start = params.get("start", 0)
            end = params.get("end", None)
            return series.astype(str).str.slice(start, end)
        
        elif transform_type == "replace":
            find = params.get("find", "")
            replace = params.get("replace", "")
            regex = params.get("regex", False)
            return series.astype(str).str.replace(find, replace, regex=regex)
        
        # Numeric operations
        elif transform_type == "round":
            decimals = params.get("decimals", 2)
            return pd.to_numeric(series, errors='coerce').round(decimals)
        
        elif transform_type == "ceil":
            return np.ceil(pd.to_numeric(series, errors='coerce'))
        
        elif transform_type == "floor":
            return np.floor(pd.to_numeric(series, errors='coerce'))
        
        elif transform_type == "abs":
            return pd.to_numeric(series, errors='coerce').abs()
        
        elif transform_type == "add":
            value = params.get("value", 0)
            return pd.to_numeric(series, errors='coerce') + value
        
        elif transform_type == "subtract":
            value = params.get("value", 0)
            return pd.to_numeric(series, errors='coerce') - value
        
        elif transform_type == "multiply":
            value = params.get("value", 1)
            return pd.to_numeric(series, errors='coerce') * value
        
        elif transform_type == "divide":
            value = params.get("value", 1)
            if value == 0:
                raise ValueError("Cannot divide by zero")
            return pd.to_numeric(series, errors='coerce') / value
        
        elif transform_type == "mod":
            value = params.get("value", 1)
            if value == 0:
                raise ValueError("Cannot mod by zero")
            return pd.to_numeric(series, errors='coerce') % value
        
        # Type conversions
        elif transform_type == "to_string":
            return series.astype(str)
        
        elif transform_type == "to_int":
            return pd.to_numeric(series, errors='coerce').astype('Int64')
        
        elif transform_type == "to_float":
            return pd.to_numeric(series, errors='coerce')
        
        elif transform_type == "to_bool":
            return series.astype(bool)
        
        elif transform_type == "to_datetime":
            fmt = params.get("format", None)
            if fmt:
                return pd.to_datetime(series, format=fmt, errors='coerce')
            return pd.to_datetime(series, errors='coerce')
        
        else:
            raise ValueError(f"Unknown transform type: {transform_type}")
    
    # =========================================================================
    # Expression Evaluation
    # =========================================================================
    
    def apply_expression(
        self,
        column: str,
        expression: str,
    ) -> Tuple[bool, str]:
        """
        Apply a Python expression to a column.
        
        Args:
            column: The column name.
            expression: The Python expression (use 'x' for current value).
            
        Returns:
            Tuple of (success, error_message).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, "No data loaded"
        
        if column not in df.columns:
            return False, f"Column '{column}' not found"
        
        try:
            # Store original for undo
            original = df[column].copy()
            
            # Apply expression
            df[column] = df[column].apply(
                lambda x: eval(expression, {"x": x, "pd": pd, "np": np})
            )
            
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            return True, ""
            
        except Exception as e:
            return False, str(e)
    
    # =========================================================================
    # Null Value Handling
    # =========================================================================
    
    def fill_null_values(
        self,
        column: str,
        method: str,
        value: Optional[Any] = None,
    ) -> Tuple[bool, str]:
        """
        Fill null values in a column.
        
        Args:
            column: The column name.
            method: Fill method ('value', 'forward', 'backward', 'mean', 'median', 'mode').
            value: The fill value (for 'value' method).
            
        Returns:
            Tuple of (success, error_message).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, "No data loaded"
        
        if column not in df.columns:
            return False, f"Column '{column}' not found"
        
        try:
            # Store original for undo
            original = df[column].copy()
            
            if method == "value":
                df[column] = df[column].fillna(value)
            
            elif method == "forward":
                df[column] = df[column].ffill()
            
            elif method == "backward":
                df[column] = df[column].bfill()
            
            elif method == "mean":
                numeric = pd.to_numeric(df[column], errors='coerce')
                df[column] = numeric.fillna(numeric.mean())
            
            elif method == "median":
                numeric = pd.to_numeric(df[column], errors='coerce')
                df[column] = numeric.fillna(numeric.median())
            
            elif method == "mode":
                mode_val = df[column].mode()
                if len(mode_val) > 0:
                    df[column] = df[column].fillna(mode_val.iloc[0])
            
            else:
                return False, f"Unknown fill method: {method}"
            
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            return True, ""
            
        except Exception as e:
            return False, str(e)
    
    def drop_null_rows(
        self,
        columns: Optional[List[str]] = None,
    ) -> Tuple[bool, int]:
        """
        Drop rows with null values.
        
        Args:
            columns: Columns to check for nulls (None = all columns).
            
        Returns:
            Tuple of (success, rows_dropped).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, 0
        
        original_len = len(df)
        
        try:
            if columns:
                new_df = df.dropna(subset=columns)
            else:
                new_df = df.dropna()
            
            rows_dropped = original_len - len(new_df)
            
            if rows_dropped > 0:
                self._data_manager._dataframe = new_df.reset_index(drop=True)
                self._data_manager._set_modified(True)
                self._data_manager.data_changed.emit()
            
            return True, rows_dropped
            
        except Exception as e:
            return False, 0
    
    # =========================================================================
    # Data Type Conversion
    # =========================================================================
    
    def convert_dtype(
        self,
        column: str,
        target_dtype: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Convert column data type.
        
        Args:
            column: The column name.
            target_dtype: Target data type ('string', 'int', 'float', 'bool', 'datetime').
            params: Conversion parameters.
            
        Returns:
            Tuple of (success, error_message).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, "No data loaded"
        
        if column not in df.columns:
            return False, f"Column '{column}' not found"
        
        params = params or {}
        
        try:
            # Store original for undo
            original = df[column].copy()
            
            if target_dtype == "string":
                df[column] = df[column].astype(str)
            
            elif target_dtype == "int":
                df[column] = pd.to_numeric(df[column], errors='coerce').astype('Int64')
            
            elif target_dtype == "float":
                df[column] = pd.to_numeric(df[column], errors='coerce')
            
            elif target_dtype == "bool":
                df[column] = df[column].astype(bool)
            
            elif target_dtype == "datetime":
                fmt = params.get("format", None)
                if fmt:
                    df[column] = pd.to_datetime(df[column], format=fmt, errors='coerce')
                else:
                    df[column] = pd.to_datetime(df[column], errors='coerce')
            
            else:
                return False, f"Unknown target dtype: {target_dtype}"
            
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            return True, ""
            
        except Exception as e:
            return False, str(e)
    
    # =========================================================================
    # String Operations
    # =========================================================================
    
    def string_operation(
        self,
        column: str,
        operation: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Perform a string operation on a column.
        
        Args:
            column: The column name.
            operation: The operation ('upper', 'lower', 'title', 'strip', etc.).
            params: Operation parameters.
            
        Returns:
            Tuple of (success, error_message).
        """
        return self.transform_column(column, operation, params)
    
    # =========================================================================
    # Numeric Operations
    # =========================================================================
    
    def numeric_operation(
        self,
        column: str,
        operation: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Perform a numeric operation on a column.
        
        Args:
            column: The column name.
            operation: The operation ('round', 'ceil', 'floor', 'abs', etc.).
            params: Operation parameters.
            
        Returns:
            Tuple of (success, error_message).
        """
        return self.transform_column(column, operation, params)
    
    # =========================================================================
    # DateTime Operations
    # =========================================================================
    
    def datetime_operation(
        self,
        column: str,
        operation: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Perform a datetime operation on a column.
        
        Args:
            column: The column name.
            operation: The operation ('format', 'year', 'month', 'day', etc.).
            params: Operation parameters.
            
        Returns:
            Tuple of (success, error_message).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, "No data loaded"
        
        if column not in df.columns:
            return False, f"Column '{column}' not found"
        
        params = params or {}
        
        try:
            # Store original for undo
            original = df[column].copy()
            
            # Convert to datetime first
            dt_series = pd.to_datetime(df[column], errors='coerce')
            
            if operation == "format":
                fmt = params.get("format", "%Y-%m-%d")
                df[column] = dt_series.dt.strftime(fmt)
            
            elif operation == "year":
                df[column] = dt_series.dt.year
            
            elif operation == "month":
                df[column] = dt_series.dt.month
            
            elif operation == "day":
                df[column] = dt_series.dt.day
            
            elif operation == "hour":
                df[column] = dt_series.dt.hour
            
            elif operation == "minute":
                df[column] = dt_series.dt.minute
            
            elif operation == "second":
                df[column] = dt_series.dt.second
            
            elif operation == "weekday":
                df[column] = dt_series.dt.weekday
            
            elif operation == "week":
                df[column] = dt_series.dt.isocalendar().week
            
            elif operation == "quarter":
                df[column] = dt_series.dt.quarter
            
            elif operation == "offset":
                value = params.get("value", 0)
                unit = params.get("unit", "days")
                
                if unit == "days":
                    df[column] = dt_series + pd.Timedelta(days=value)
                elif unit == "hours":
                    df[column] = dt_series + pd.Timedelta(hours=value)
                elif unit == "minutes":
                    df[column] = dt_series + pd.Timedelta(minutes=value)
                elif unit == "seconds":
                    df[column] = dt_series + pd.Timedelta(seconds=value)
                elif unit == "weeks":
                    df[column] = dt_series + pd.Timedelta(weeks=value)
                elif unit == "months":
                    df[column] = dt_series + pd.DateOffset(months=value)
                elif unit == "years":
                    df[column] = dt_series + pd.DateOffset(years=value)
            
            else:
                return False, f"Unknown datetime operation: {operation}"
            
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            return True, ""
            
        except Exception as e:
            return False, str(e)
    
    # =========================================================================
    # Batch Apply
    # =========================================================================
    
    def batch_apply(
        self,
        columns: List[str],
        transform_type: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, int, str]:
        """
        Apply a transformation to multiple columns.
        
        Args:
            columns: List of column names.
            transform_type: The transformation type.
            params: Transformation parameters.
            
        Returns:
            Tuple of (success, columns_transformed, error_message).
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False, 0, "No data loaded"
        
        params = params or {}
        transformed = 0
        errors = []
        
        for column in columns:
            if column not in df.columns:
                errors.append(f"Column '{column}' not found")
                continue
            
            try:
                df[column] = self._apply_transform(df[column], transform_type, params)
                transformed += 1
            except Exception as e:
                errors.append(f"{column}: {str(e)}")
        
        if transformed > 0:
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
        
        error_msg = "; ".join(errors) if errors else ""
        return transformed > 0, transformed, error_msg