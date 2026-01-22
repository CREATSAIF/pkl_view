"""
Filter Condition module - Defines filter condition data models.

This module provides data classes for representing filter conditions,
supporting various operators and logical combinations (AND/OR).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, List, Optional, Union

import pandas as pd


class FilterOperator(Enum):
    """
    Enumeration of available filter operators.
    
    Each operator represents a comparison or matching operation
    that can be applied to filter data.
    """
    
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    GREATER_EQUAL = "greater_equal"
    LESS_EQUAL = "less_equal"
    BETWEEN = "between"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"
    REGEX = "regex"
    
    @classmethod
    def get_display_name(cls, operator: "FilterOperator") -> str:
        """
        Get the human-readable display name for an operator.
        
        Args:
            operator: The filter operator.
            
        Returns:
            Human-readable name for the operator.
        """
        display_names = {
            cls.EQUALS: "Equals (=)",
            cls.NOT_EQUALS: "Not Equals (≠)",
            cls.CONTAINS: "Contains",
            cls.NOT_CONTAINS: "Not Contains",
            cls.STARTS_WITH: "Starts With",
            cls.ENDS_WITH: "Ends With",
            cls.GREATER_THAN: "Greater Than (>)",
            cls.LESS_THAN: "Less Than (<)",
            cls.GREATER_EQUAL: "Greater or Equal (≥)",
            cls.LESS_EQUAL: "Less or Equal (≤)",
            cls.BETWEEN: "Between",
            cls.IS_NULL: "Is Null",
            cls.IS_NOT_NULL: "Is Not Null",
            cls.REGEX: "Regex Match",
        }
        return display_names.get(operator, operator.value)
    
    @classmethod
    def requires_value(cls, operator: "FilterOperator") -> bool:
        """
        Check if an operator requires a value.
        
        Args:
            operator: The filter operator.
            
        Returns:
            True if the operator requires a value, False otherwise.
        """
        return operator not in (cls.IS_NULL, cls.IS_NOT_NULL)
    
    @classmethod
    def requires_second_value(cls, operator: "FilterOperator") -> bool:
        """
        Check if an operator requires a second value (e.g., BETWEEN).
        
        Args:
            operator: The filter operator.
            
        Returns:
            True if the operator requires a second value, False otherwise.
        """
        return operator == cls.BETWEEN
    
    @classmethod
    def get_string_operators(cls) -> List["FilterOperator"]:
        """
        Get operators applicable to string columns.
        
        Returns:
            List of operators for string data.
        """
        return [
            cls.EQUALS,
            cls.NOT_EQUALS,
            cls.CONTAINS,
            cls.NOT_CONTAINS,
            cls.STARTS_WITH,
            cls.ENDS_WITH,
            cls.IS_NULL,
            cls.IS_NOT_NULL,
            cls.REGEX,
        ]
    
    @classmethod
    def get_numeric_operators(cls) -> List["FilterOperator"]:
        """
        Get operators applicable to numeric columns.
        
        Returns:
            List of operators for numeric data.
        """
        return [
            cls.EQUALS,
            cls.NOT_EQUALS,
            cls.GREATER_THAN,
            cls.LESS_THAN,
            cls.GREATER_EQUAL,
            cls.LESS_EQUAL,
            cls.BETWEEN,
            cls.IS_NULL,
            cls.IS_NOT_NULL,
        ]
    
    @classmethod
    def get_datetime_operators(cls) -> List["FilterOperator"]:
        """
        Get operators applicable to datetime columns.
        
        Returns:
            List of operators for datetime data.
        """
        return [
            cls.EQUALS,
            cls.NOT_EQUALS,
            cls.GREATER_THAN,
            cls.LESS_THAN,
            cls.GREATER_EQUAL,
            cls.LESS_EQUAL,
            cls.BETWEEN,
            cls.IS_NULL,
            cls.IS_NOT_NULL,
        ]


class FilterLogic(Enum):
    """
    Enumeration of logical operators for combining filter conditions.
    """
    
    AND = "and"
    OR = "or"


@dataclass
class FilterCondition:
    """
    Represents a single filter condition.
    
    A filter condition specifies a column, an operator, and optionally
    one or two values to filter data against.
    
    Attributes:
        column: The name of the column to filter.
        operator: The filter operator to apply.
        value: The primary value for comparison (optional for IS_NULL/IS_NOT_NULL).
        value2: The secondary value for BETWEEN operator.
        case_sensitive: Whether string comparisons are case-sensitive.
        enabled: Whether this filter condition is active.
    """
    
    column: str
    operator: FilterOperator
    value: Optional[Any] = None
    value2: Optional[Any] = None
    case_sensitive: bool = False
    enabled: bool = True
    
    def __post_init__(self) -> None:
        """Validate the filter condition after initialization."""
        if not self.column:
            raise ValueError("Column name cannot be empty")
        
        if not isinstance(self.operator, FilterOperator):
            if isinstance(self.operator, str):
                self.operator = FilterOperator(self.operator)
            else:
                raise ValueError(f"Invalid operator: {self.operator}")
        
        # Validate value requirements
        if FilterOperator.requires_value(self.operator) and self.value is None:
            raise ValueError(
                f"Operator {self.operator.value} requires a value"
            )
        
        if FilterOperator.requires_second_value(self.operator) and self.value2 is None:
            raise ValueError(
                f"Operator {self.operator.value} requires a second value"
            )
    
    def apply(self, series: pd.Series) -> pd.Series:
        """
        Apply this filter condition to a pandas Series.
        
        Args:
            series: The pandas Series to filter.
            
        Returns:
            A boolean Series indicating which rows match the condition.
            
        Raises:
            ValueError: If the operator is not supported.
        """
        if not self.enabled:
            return pd.Series([True] * len(series), index=series.index)
        
        operator_map = {
            FilterOperator.EQUALS: self._apply_equals,
            FilterOperator.NOT_EQUALS: self._apply_not_equals,
            FilterOperator.CONTAINS: self._apply_contains,
            FilterOperator.NOT_CONTAINS: self._apply_not_contains,
            FilterOperator.STARTS_WITH: self._apply_starts_with,
            FilterOperator.ENDS_WITH: self._apply_ends_with,
            FilterOperator.GREATER_THAN: self._apply_greater_than,
            FilterOperator.LESS_THAN: self._apply_less_than,
            FilterOperator.GREATER_EQUAL: self._apply_greater_equal,
            FilterOperator.LESS_EQUAL: self._apply_less_equal,
            FilterOperator.BETWEEN: self._apply_between,
            FilterOperator.IS_NULL: self._apply_is_null,
            FilterOperator.IS_NOT_NULL: self._apply_is_not_null,
            FilterOperator.REGEX: self._apply_regex,
        }
        
        apply_func = operator_map.get(self.operator)
        if apply_func is None:
            raise ValueError(f"Unsupported operator: {self.operator}")
        
        return apply_func(series)
    
    def _apply_equals(self, series: pd.Series) -> pd.Series:
        """Apply equals comparison."""
        if series.dtype == "object" and not self.case_sensitive:
            return series.astype(str).str.lower() == str(self.value).lower()
        return series == self.value
    
    def _apply_not_equals(self, series: pd.Series) -> pd.Series:
        """Apply not equals comparison."""
        if series.dtype == "object" and not self.case_sensitive:
            return series.astype(str).str.lower() != str(self.value).lower()
        return series != self.value
    
    def _apply_contains(self, series: pd.Series) -> pd.Series:
        """Apply contains comparison for strings."""
        return series.astype(str).str.contains(
            str(self.value),
            case=self.case_sensitive,
            na=False,
            regex=False,
        )
    
    def _apply_not_contains(self, series: pd.Series) -> pd.Series:
        """Apply not contains comparison for strings."""
        return ~series.astype(str).str.contains(
            str(self.value),
            case=self.case_sensitive,
            na=False,
            regex=False,
        )
    
    def _apply_starts_with(self, series: pd.Series) -> pd.Series:
        """Apply starts with comparison for strings."""
        if self.case_sensitive:
            return series.astype(str).str.startswith(str(self.value), na=False)
        return series.astype(str).str.lower().str.startswith(
            str(self.value).lower(), na=False
        )
    
    def _apply_ends_with(self, series: pd.Series) -> pd.Series:
        """Apply ends with comparison for strings."""
        if self.case_sensitive:
            return series.astype(str).str.endswith(str(self.value), na=False)
        return series.astype(str).str.lower().str.endswith(
            str(self.value).lower(), na=False
        )
    
    def _apply_greater_than(self, series: pd.Series) -> pd.Series:
        """Apply greater than comparison."""
        return series > self.value
    
    def _apply_less_than(self, series: pd.Series) -> pd.Series:
        """Apply less than comparison."""
        return series < self.value
    
    def _apply_greater_equal(self, series: pd.Series) -> pd.Series:
        """Apply greater than or equal comparison."""
        return series >= self.value
    
    def _apply_less_equal(self, series: pd.Series) -> pd.Series:
        """Apply less than or equal comparison."""
        return series <= self.value
    
    def _apply_between(self, series: pd.Series) -> pd.Series:
        """Apply between comparison (inclusive)."""
        return (series >= self.value) & (series <= self.value2)
    
    def _apply_is_null(self, series: pd.Series) -> pd.Series:
        """Apply is null check."""
        return series.isna()
    
    def _apply_is_not_null(self, series: pd.Series) -> pd.Series:
        """Apply is not null check."""
        return series.notna()
    
    def _apply_regex(self, series: pd.Series) -> pd.Series:
        """Apply regex pattern matching."""
        flags = 0 if self.case_sensitive else re.IGNORECASE
        return series.astype(str).str.contains(
            str(self.value),
            case=self.case_sensitive,
            na=False,
            regex=True,
            flags=flags,
        )
    
    def to_dict(self) -> dict:
        """
        Convert the filter condition to a dictionary.
        
        Returns:
            Dictionary representation of the filter condition.
        """
        return {
            "column": self.column,
            "operator": self.operator.value,
            "value": self.value,
            "value2": self.value2,
            "case_sensitive": self.case_sensitive,
            "enabled": self.enabled,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "FilterCondition":
        """
        Create a FilterCondition from a dictionary.
        
        Args:
            data: Dictionary containing filter condition data.
            
        Returns:
            A new FilterCondition instance.
        """
        return cls(
            column=data["column"],
            operator=FilterOperator(data["operator"]),
            value=data.get("value"),
            value2=data.get("value2"),
            case_sensitive=data.get("case_sensitive", False),
            enabled=data.get("enabled", True),
        )


@dataclass
class FilterGroup:
    """
    Represents a group of filter conditions combined with a logical operator.
    
    Filter groups can contain individual conditions and/or nested groups,
    allowing for complex filter expressions.
    
    Attributes:
        conditions: List of filter conditions in this group.
        logic: The logical operator (AND/OR) to combine conditions.
        groups: Nested filter groups for complex expressions.
        enabled: Whether this filter group is active.
    """
    
    conditions: List[FilterCondition] = field(default_factory=list)
    logic: FilterLogic = FilterLogic.AND
    groups: List["FilterGroup"] = field(default_factory=list)
    enabled: bool = True
    
    def __post_init__(self) -> None:
        """Validate the filter group after initialization."""
        if not isinstance(self.logic, FilterLogic):
            if isinstance(self.logic, str):
                self.logic = FilterLogic(self.logic)
            else:
                raise ValueError(f"Invalid logic operator: {self.logic}")
    
    def add_condition(self, condition: FilterCondition) -> None:
        """
        Add a filter condition to this group.
        
        Args:
            condition: The filter condition to add.
        """
        self.conditions.append(condition)
    
    def remove_condition(self, index: int) -> Optional[FilterCondition]:
        """
        Remove a filter condition by index.
        
        Args:
            index: The index of the condition to remove.
            
        Returns:
            The removed condition, or None if index is invalid.
        """
        if 0 <= index < len(self.conditions):
            return self.conditions.pop(index)
        return None
    
    def add_group(self, group: "FilterGroup") -> None:
        """
        Add a nested filter group.
        
        Args:
            group: The filter group to add.
        """
        self.groups.append(group)
    
    def remove_group(self, index: int) -> Optional["FilterGroup"]:
        """
        Remove a nested filter group by index.
        
        Args:
            index: The index of the group to remove.
            
        Returns:
            The removed group, or None if index is invalid.
        """
        if 0 <= index < len(self.groups):
            return self.groups.pop(index)
        return None
    
    def clear(self) -> None:
        """Remove all conditions and nested groups."""
        self.conditions.clear()
        self.groups.clear()
    
    def is_empty(self) -> bool:
        """
        Check if this group has no conditions or nested groups.
        
        Returns:
            True if the group is empty, False otherwise.
        """
        return len(self.conditions) == 0 and len(self.groups) == 0
    
    def apply(self, df: pd.DataFrame) -> pd.Series:
        """
        Apply this filter group to a DataFrame.
        
        Args:
            df: The pandas DataFrame to filter.
            
        Returns:
            A boolean Series indicating which rows match the filter group.
        """
        if not self.enabled or self.is_empty():
            return pd.Series([True] * len(df), index=df.index)
        
        masks: List[pd.Series] = []
        
        # Apply individual conditions
        for condition in self.conditions:
            if condition.enabled and condition.column in df.columns:
                mask = condition.apply(df[condition.column])
                masks.append(mask)
        
        # Apply nested groups
        for group in self.groups:
            if group.enabled:
                mask = group.apply(df)
                masks.append(mask)
        
        if not masks:
            return pd.Series([True] * len(df), index=df.index)
        
        # Combine masks using the group's logic
        if self.logic == FilterLogic.AND:
            result = masks[0]
            for mask in masks[1:]:
                result = result & mask
        else:  # OR
            result = masks[0]
            for mask in masks[1:]:
                result = result | mask
        
        return result
    
    def to_dict(self) -> dict:
        """
        Convert the filter group to a dictionary.
        
        Returns:
            Dictionary representation of the filter group.
        """
        return {
            "conditions": [c.to_dict() for c in self.conditions],
            "logic": self.logic.value,
            "groups": [g.to_dict() for g in self.groups],
            "enabled": self.enabled,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "FilterGroup":
        """
        Create a FilterGroup from a dictionary.
        
        Args:
            data: Dictionary containing filter group data.
            
        Returns:
            A new FilterGroup instance.
        """
        conditions = [
            FilterCondition.from_dict(c) for c in data.get("conditions", [])
        ]
        groups = [cls.from_dict(g) for g in data.get("groups", [])]
        
        return cls(
            conditions=conditions,
            logic=FilterLogic(data.get("logic", "and")),
            groups=groups,
            enabled=data.get("enabled", True),
        )