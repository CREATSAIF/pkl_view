"""
Validation Service module - Provides data validation functionality.

This module provides services for validating data types, checking
data integrity, and ensuring data quality.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

import pandas as pd
import numpy as np

from pkl_viewer.utils.constants import (
    NUMERIC_TYPES,
    STRING_TYPES,
    DATETIME_TYPES,
    MAX_STRING_LENGTH,
)


class ValidationLevel(Enum):
    """Severity level of validation issues."""
    
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """
    Represents a single validation issue.
    
    Attributes:
        level: Severity level of the issue.
        message: Description of the issue.
        row: Row index where the issue was found (optional).
        column: Column name where the issue was found (optional).
        value: The problematic value (optional).
        suggestion: Suggested fix for the issue (optional).
    """
    
    level: ValidationLevel
    message: str
    row: Optional[int] = None
    column: Optional[str] = None
    value: Optional[Any] = None
    suggestion: Optional[str] = None
    
    def __str__(self) -> str:
        """Get string representation of the issue."""
        location = ""
        if self.row is not None and self.column is not None:
            location = f" at [{self.row}, {self.column}]"
        elif self.row is not None:
            location = f" at row {self.row}"
        elif self.column is not None:
            location = f" in column '{self.column}'"
        
        return f"[{self.level.value.upper()}]{location}: {self.message}"


@dataclass
class ValidationResult:
    """
    Result of a validation operation.
    
    Attributes:
        is_valid: Whether the validation passed.
        issues: List of validation issues found.
        checked_rows: Number of rows checked.
        checked_columns: Number of columns checked.
    """
    
    is_valid: bool = True
    issues: List[ValidationIssue] = field(default_factory=list)
    checked_rows: int = 0
    checked_columns: int = 0
    
    @property
    def error_count(self) -> int:
        """Get the number of errors."""
        return sum(1 for i in self.issues if i.level == ValidationLevel.ERROR)
    
    @property
    def warning_count(self) -> int:
        """Get the number of warnings."""
        return sum(1 for i in self.issues if i.level == ValidationLevel.WARNING)
    
    @property
    def info_count(self) -> int:
        """Get the number of info messages."""
        return sum(1 for i in self.issues if i.level == ValidationLevel.INFO)
    
    def add_issue(self, issue: ValidationIssue) -> None:
        """Add a validation issue."""
        self.issues.append(issue)
        if issue.level == ValidationLevel.ERROR:
            self.is_valid = False
    
    def add_error(
        self,
        message: str,
        row: Optional[int] = None,
        column: Optional[str] = None,
        value: Optional[Any] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        """Add an error issue."""
        self.add_issue(ValidationIssue(
            level=ValidationLevel.ERROR,
            message=message,
            row=row,
            column=column,
            value=value,
            suggestion=suggestion,
        ))
    
    def add_warning(
        self,
        message: str,
        row: Optional[int] = None,
        column: Optional[str] = None,
        value: Optional[Any] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        """Add a warning issue."""
        self.add_issue(ValidationIssue(
            level=ValidationLevel.WARNING,
            message=message,
            row=row,
            column=column,
            value=value,
            suggestion=suggestion,
        ))
    
    def add_info(
        self,
        message: str,
        row: Optional[int] = None,
        column: Optional[str] = None,
    ) -> None:
        """Add an info message."""
        self.add_issue(ValidationIssue(
            level=ValidationLevel.INFO,
            message=message,
            row=row,
            column=column,
        ))
    
    def merge(self, other: "ValidationResult") -> None:
        """Merge another validation result into this one."""
        self.issues.extend(other.issues)
        self.checked_rows += other.checked_rows
        self.checked_columns += other.checked_columns
        if not other.is_valid:
            self.is_valid = False
    
    def get_errors(self) -> List[ValidationIssue]:
        """Get all error issues."""
        return [i for i in self.issues if i.level == ValidationLevel.ERROR]
    
    def get_warnings(self) -> List[ValidationIssue]:
        """Get all warning issues."""
        return [i for i in self.issues if i.level == ValidationLevel.WARNING]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "is_valid": self.is_valid,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "info_count": self.info_count,
            "checked_rows": self.checked_rows,
            "checked_columns": self.checked_columns,
            "issues": [
                {
                    "level": i.level.value,
                    "message": i.message,
                    "row": i.row,
                    "column": i.column,
                    "value": str(i.value) if i.value is not None else None,
                    "suggestion": i.suggestion,
                }
                for i in self.issues
            ],
        }


class ValidationService:
    """
    Service for validating DataFrame data.
    
    Provides methods for:
    - Data type validation
    - Null value checking
    - Data integrity validation
    - Custom validation rules
    """
    
    def __init__(self) -> None:
        """Initialize the validation service."""
        self._custom_validators: Dict[str, Callable] = {}
    
    def validate_dataframe(
        self,
        df: pd.DataFrame,
        check_types: bool = True,
        check_nulls: bool = True,
        check_duplicates: bool = False,
        max_issues: int = 100,
    ) -> ValidationResult:
        """
        Perform comprehensive validation on a DataFrame.
        
        Args:
            df: The DataFrame to validate.
            check_types: Whether to check data types.
            check_nulls: Whether to check for null values.
            check_duplicates: Whether to check for duplicate rows.
            max_issues: Maximum number of issues to report.
            
        Returns:
            ValidationResult with all found issues.
        """
        result = ValidationResult()
        result.checked_rows = len(df)
        result.checked_columns = len(df.columns)
        
        # Check for empty DataFrame
        if df.empty:
            result.add_info("DataFrame is empty")
            return result
        
        # Check column names
        self._validate_column_names(df, result)
        
        # Check data types
        if check_types:
            self._validate_data_types(df, result, max_issues)
        
        # Check null values
        if check_nulls:
            self._validate_null_values(df, result)
        
        # Check duplicates
        if check_duplicates:
            self._validate_duplicates(df, result)
        
        # Limit issues
        if len(result.issues) > max_issues:
            result.issues = result.issues[:max_issues]
            result.add_info(f"Showing first {max_issues} issues only")
        
        return result
    
    def validate_value(
        self,
        value: Any,
        expected_dtype: str,
        column_name: Optional[str] = None,
        allow_null: bool = True,
    ) -> ValidationResult:
        """
        Validate a single value against an expected data type.
        
        Args:
            value: The value to validate.
            expected_dtype: The expected pandas data type.
            column_name: Optional column name for error messages.
            allow_null: Whether null values are allowed.
            
        Returns:
            ValidationResult for the value.
        """
        result = ValidationResult()
        
        # Check for null
        if pd.isna(value):
            if not allow_null:
                result.add_error(
                    "Null value not allowed",
                    column=column_name,
                    value=value,
                )
            return result
        
        # Validate based on expected type
        if expected_dtype in NUMERIC_TYPES or expected_dtype.startswith(("int", "float")):
            if not self._is_numeric(value):
                result.add_error(
                    f"Expected numeric value, got {type(value).__name__}",
                    column=column_name,
                    value=value,
                    suggestion="Convert to number or use null",
                )
        
        elif expected_dtype in STRING_TYPES:
            if not isinstance(value, str):
                result.add_warning(
                    f"Expected string value, got {type(value).__name__}",
                    column=column_name,
                    value=value,
                )
            elif len(str(value)) > MAX_STRING_LENGTH:
                result.add_warning(
                    f"String exceeds maximum length ({MAX_STRING_LENGTH})",
                    column=column_name,
                    value=str(value)[:50] + "...",
                )
        
        elif expected_dtype in DATETIME_TYPES or expected_dtype.startswith("datetime"):
            if not self._is_datetime(value):
                result.add_error(
                    f"Expected datetime value, got {type(value).__name__}",
                    column=column_name,
                    value=value,
                    suggestion="Use ISO format (YYYY-MM-DD HH:MM:SS)",
                )
        
        elif expected_dtype == "bool":
            if not isinstance(value, (bool, np.bool_)):
                result.add_error(
                    f"Expected boolean value, got {type(value).__name__}",
                    column=column_name,
                    value=value,
                )
        
        return result
    
    def validate_column(
        self,
        series: pd.Series,
        column_name: str,
        expected_dtype: Optional[str] = None,
        allow_null: bool = True,
        unique: bool = False,
        min_value: Optional[Any] = None,
        max_value: Optional[Any] = None,
        allowed_values: Optional[Set[Any]] = None,
        pattern: Optional[str] = None,
    ) -> ValidationResult:
        """
        Validate a DataFrame column with various constraints.
        
        Args:
            series: The pandas Series to validate.
            column_name: The column name.
            expected_dtype: Expected data type (optional).
            allow_null: Whether null values are allowed.
            unique: Whether values must be unique.
            min_value: Minimum allowed value (for numeric/datetime).
            max_value: Maximum allowed value (for numeric/datetime).
            allowed_values: Set of allowed values.
            pattern: Regex pattern for string validation.
            
        Returns:
            ValidationResult for the column.
        """
        result = ValidationResult()
        result.checked_rows = len(series)
        result.checked_columns = 1
        
        # Check data type
        if expected_dtype:
            actual_dtype = str(series.dtype)
            if not self._types_compatible(actual_dtype, expected_dtype):
                result.add_warning(
                    f"Column type mismatch: expected {expected_dtype}, got {actual_dtype}",
                    column=column_name,
                )
        
        # Check null values
        null_count = series.isna().sum()
        if not allow_null and null_count > 0:
            result.add_error(
                f"Column contains {null_count} null value(s)",
                column=column_name,
            )
        
        # Check uniqueness
        if unique:
            duplicate_count = series.duplicated().sum()
            if duplicate_count > 0:
                result.add_error(
                    f"Column contains {duplicate_count} duplicate value(s)",
                    column=column_name,
                )
        
        # Check value range
        if min_value is not None or max_value is not None:
            self._validate_range(series, column_name, min_value, max_value, result)
        
        # Check allowed values
        if allowed_values is not None:
            self._validate_allowed_values(series, column_name, allowed_values, result)
        
        # Check pattern
        if pattern is not None:
            self._validate_pattern(series, column_name, pattern, result)
        
        return result
    
    def validate_row(
        self,
        row_data: Dict[str, Any],
        column_types: Dict[str, str],
        row_index: Optional[int] = None,
    ) -> ValidationResult:
        """
        Validate a single row of data.
        
        Args:
            row_data: Dictionary of column name to value.
            column_types: Dictionary of column name to expected type.
            row_index: Optional row index for error messages.
            
        Returns:
            ValidationResult for the row.
        """
        result = ValidationResult()
        result.checked_rows = 1
        result.checked_columns = len(row_data)
        
        for column, value in row_data.items():
            expected_type = column_types.get(column, "object")
            value_result = self.validate_value(value, expected_type, column)
            
            # Update row index in issues
            for issue in value_result.issues:
                issue.row = row_index
            
            result.merge(value_result)
        
        return result
    
    def check_data_integrity(
        self,
        df: pd.DataFrame,
        primary_key: Optional[str] = None,
        foreign_keys: Optional[Dict[str, pd.Series]] = None,
    ) -> ValidationResult:
        """
        Check data integrity constraints.
        
        Args:
            df: The DataFrame to check.
            primary_key: Column name that should be unique and non-null.
            foreign_keys: Dict of column name to reference Series.
            
        Returns:
            ValidationResult with integrity issues.
        """
        result = ValidationResult()
        result.checked_rows = len(df)
        result.checked_columns = len(df.columns)
        
        # Check primary key
        if primary_key:
            if primary_key not in df.columns:
                result.add_error(f"Primary key column '{primary_key}' not found")
            else:
                pk_series = df[primary_key]
                
                # Check for nulls
                null_count = pk_series.isna().sum()
                if null_count > 0:
                    result.add_error(
                        f"Primary key contains {null_count} null value(s)",
                        column=primary_key,
                    )
                
                # Check for duplicates
                duplicate_count = pk_series.duplicated().sum()
                if duplicate_count > 0:
                    result.add_error(
                        f"Primary key contains {duplicate_count} duplicate value(s)",
                        column=primary_key,
                    )
        
        # Check foreign keys
        if foreign_keys:
            for fk_column, reference_series in foreign_keys.items():
                if fk_column not in df.columns:
                    result.add_error(f"Foreign key column '{fk_column}' not found")
                    continue
                
                fk_series = df[fk_column].dropna()
                reference_set = set(reference_series.dropna())
                
                invalid_refs = fk_series[~fk_series.isin(reference_set)]
                if len(invalid_refs) > 0:
                    result.add_error(
                        f"Foreign key column '{fk_column}' contains {len(invalid_refs)} invalid reference(s)",
                        column=fk_column,
                    )
        
        return result
    
    def register_validator(
        self,
        name: str,
        validator: Callable[[pd.Series], ValidationResult],
    ) -> None:
        """
        Register a custom validator function.
        
        Args:
            name: Name for the validator.
            validator: Function that takes a Series and returns ValidationResult.
        """
        self._custom_validators[name] = validator
    
    def run_custom_validator(
        self,
        name: str,
        series: pd.Series,
    ) -> Optional[ValidationResult]:
        """
        Run a registered custom validator.
        
        Args:
            name: Name of the validator.
            series: The Series to validate.
            
        Returns:
            ValidationResult, or None if validator not found.
        """
        validator = self._custom_validators.get(name)
        if validator:
            return validator(series)
        return None
    
    # =========================================================================
    # Private Helper Methods
    # =========================================================================
    
    def _validate_column_names(
        self,
        df: pd.DataFrame,
        result: ValidationResult,
    ) -> None:
        """Validate column names."""
        for col in df.columns:
            if col is None:
                result.add_error("Column has None name")
            elif not isinstance(col, str):
                result.add_warning(
                    f"Column name is not a string: {type(col).__name__}",
                    column=str(col),
                )
            elif col.strip() == "":
                result.add_warning("Column has empty name", column=col)
            elif col.startswith(" ") or col.endswith(" "):
                result.add_warning(
                    "Column name has leading/trailing whitespace",
                    column=col,
                )
    
    def _validate_data_types(
        self,
        df: pd.DataFrame,
        result: ValidationResult,
        max_issues: int,
    ) -> None:
        """Validate data types in the DataFrame."""
        issue_count = 0
        
        for col in df.columns:
            if issue_count >= max_issues:
                break
            
            dtype = str(df[col].dtype)
            
            # Check for mixed types in object columns
            if dtype == "object":
                types_found = df[col].dropna().apply(type).unique()
                if len(types_found) > 1:
                    type_names = [t.__name__ for t in types_found[:5]]
                    result.add_warning(
                        f"Column contains mixed types: {', '.join(type_names)}",
                        column=str(col),
                    )
                    issue_count += 1
    
    def _validate_null_values(
        self,
        df: pd.DataFrame,
        result: ValidationResult,
    ) -> None:
        """Check for null values in the DataFrame."""
        for col in df.columns:
            null_count = df[col].isna().sum()
            if null_count > 0:
                null_pct = (null_count / len(df)) * 100
                if null_pct > 50:
                    result.add_warning(
                        f"Column has {null_count} null values ({null_pct:.1f}%)",
                        column=str(col),
                    )
                else:
                    result.add_info(
                        f"Column has {null_count} null values ({null_pct:.1f}%)",
                        column=str(col),
                    )
    
    def _validate_duplicates(
        self,
        df: pd.DataFrame,
        result: ValidationResult,
    ) -> None:
        """Check for duplicate rows."""
        duplicate_count = df.duplicated().sum()
        if duplicate_count > 0:
            result.add_warning(
                f"DataFrame contains {duplicate_count} duplicate row(s)",
            )
    
    def _validate_range(
        self,
        series: pd.Series,
        column_name: str,
        min_value: Optional[Any],
        max_value: Optional[Any],
        result: ValidationResult,
    ) -> None:
        """Validate value range."""
        non_null = series.dropna()
        
        if min_value is not None:
            below_min = (non_null < min_value).sum()
            if below_min > 0:
                result.add_error(
                    f"{below_min} value(s) below minimum ({min_value})",
                    column=column_name,
                )
        
        if max_value is not None:
            above_max = (non_null > max_value).sum()
            if above_max > 0:
                result.add_error(
                    f"{above_max} value(s) above maximum ({max_value})",
                    column=column_name,
                )
    
    def _validate_allowed_values(
        self,
        series: pd.Series,
        column_name: str,
        allowed_values: Set[Any],
        result: ValidationResult,
    ) -> None:
        """Validate against allowed values."""
        non_null = series.dropna()
        invalid = non_null[~non_null.isin(allowed_values)]
        
        if len(invalid) > 0:
            unique_invalid = invalid.unique()[:5]
            result.add_error(
                f"{len(invalid)} value(s) not in allowed set. Examples: {list(unique_invalid)}",
                column=column_name,
            )
    
    def _validate_pattern(
        self,
        series: pd.Series,
        column_name: str,
        pattern: str,
        result: ValidationResult,
    ) -> None:
        """Validate string pattern."""
        non_null = series.dropna().astype(str)
        matches = non_null.str.match(pattern)
        non_matching = (~matches).sum()
        
        if non_matching > 0:
            result.add_error(
                f"{non_matching} value(s) don't match pattern '{pattern}'",
                column=column_name,
            )
    
    @staticmethod
    def _is_numeric(value: Any) -> bool:
        """Check if a value is numeric."""
        if isinstance(value, (int, float, np.integer, np.floating)):
            return True
        if isinstance(value, str):
            try:
                float(value)
                return True
            except ValueError:
                return False
        return False
    
    @staticmethod
    def _is_datetime(value: Any) -> bool:
        """Check if a value is datetime-like."""
        if isinstance(value, (pd.Timestamp, np.datetime64)):
            return True
        if isinstance(value, str):
            try:
                pd.to_datetime(value)
                return True
            except (ValueError, TypeError):
                return False
        return False
    
    @staticmethod
    def _types_compatible(actual: str, expected: str) -> bool:
        """Check if two data types are compatible."""
        # Exact match
        if actual == expected:
            return True
        
        # Numeric compatibility
        numeric = {"int64", "int32", "int16", "int8", "float64", "float32", "float16"}
        if actual in numeric and expected in numeric:
            return True
        
        # String compatibility
        string = {"object", "string", "str"}
        if actual in string and expected in string:
            return True
        
        return False