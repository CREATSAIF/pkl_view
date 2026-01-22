"""
Filter Operations module - Operations for filtering DataFrame data.

This module provides the FilterOperations class for applying,
managing, and evaluating filter conditions on pandas DataFrames.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

import pandas as pd
import numpy as np

from pkl_viewer.models.filter_condition import (
    FilterCondition,
    FilterOperator,
    FilterGroup,
    FilterLogic,
)
from pkl_viewer.core.data_manager import DataManager


class FilterOperations:
    """
    Operations class for filtering DataFrame data.
    
    Provides methods for applying filter conditions, managing filter state,
    and retrieving filtered data.
    
    Attributes:
        data_manager: The data manager instance.
    """
    
    def __init__(self, data_manager: DataManager) -> None:
        """
        Initialize filter operations.
        
        Args:
            data_manager: The data manager instance.
        """
        self._data_manager = data_manager
        self._current_filter: Optional[FilterGroup] = None
        self._filter_mask: Optional[pd.Series] = None
    
    def apply_filter(
        self,
        conditions: Union[FilterGroup, List[FilterCondition]],
        logic: FilterLogic = FilterLogic.AND,
    ) -> pd.DataFrame:
        """
        Apply filter conditions to the data.
        
        Args:
            conditions: FilterGroup or list of FilterCondition objects.
            logic: Logic to combine conditions (if list is provided).
            
        Returns:
            Filtered DataFrame.
            
        Raises:
            ValueError: If no data is loaded.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        # Convert list to FilterGroup if needed
        if isinstance(conditions, list):
            filter_group = FilterGroup(conditions=conditions, logic=logic)
        else:
            filter_group = conditions
        
        # Store current filter
        self._current_filter = filter_group
        
        # Apply filter and get mask
        self._filter_mask = filter_group.apply(df)
        
        # Return filtered data
        return df[self._filter_mask].copy()
    
    def clear_filter(self) -> pd.DataFrame:
        """
        Clear all filter conditions.
        
        Returns:
            Original unfiltered DataFrame.
            
        Raises:
            ValueError: If no data is loaded.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        self._current_filter = None
        self._filter_mask = None
        
        return df.copy()
    
    def get_filtered_data(self) -> pd.DataFrame:
        """
        Get the currently filtered data.
        
        Returns:
            Filtered DataFrame, or original if no filter applied.
            
        Raises:
            ValueError: If no data is loaded.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        if self._filter_mask is not None:
            return df[self._filter_mask].copy()
        
        return df.copy()
    
    def get_filter_mask(self) -> Optional[pd.Series]:
        """
        Get the current filter mask.
        
        Returns:
            Boolean Series indicating which rows match the filter,
            or None if no filter is applied.
        """
        return self._filter_mask
    
    def get_current_filter(self) -> Optional[FilterGroup]:
        """
        Get the current filter group.
        
        Returns:
            Current FilterGroup, or None if no filter is applied.
        """
        return self._current_filter
    
    def is_filtered(self) -> bool:
        """
        Check if a filter is currently applied.
        
        Returns:
            True if a filter is applied, False otherwise.
        """
        return self._current_filter is not None and not self._current_filter.is_empty()
    
    def get_filtered_count(self) -> int:
        """
        Get the count of rows matching the current filter.
        
        Returns:
            Number of matching rows, or total rows if no filter.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return 0
        
        if self._filter_mask is not None:
            return int(self._filter_mask.sum())
        
        return len(df)
    
    def get_total_count(self) -> int:
        """
        Get the total row count.
        
        Returns:
            Total number of rows.
        """
        df = self._data_manager.get_dataframe()
        return len(df) if df is not None else 0
    
    def evaluate_condition(
        self,
        row: pd.Series,
        condition: FilterCondition,
    ) -> bool:
        """
        Evaluate a single filter condition against a row.
        
        Args:
            row: A pandas Series representing a row.
            condition: The filter condition to evaluate.
            
        Returns:
            True if the row matches the condition, False otherwise.
        """
        if not condition.enabled:
            return True
        
        if condition.column not in row.index:
            return False
        
        value = row[condition.column]
        
        # Create a single-element Series for evaluation
        series = pd.Series([value])
        result = condition.apply(series)
        
        return bool(result.iloc[0])
    
    def combine_conditions(
        self,
        conditions: List[FilterCondition],
        logic: FilterLogic,
        df: Optional[pd.DataFrame] = None,
    ) -> pd.Series:
        """
        Combine multiple filter conditions with a logical operator.
        
        Args:
            conditions: List of filter conditions.
            logic: Logic to combine conditions (AND/OR).
            df: DataFrame to evaluate against (uses data manager if None).
            
        Returns:
            Boolean Series indicating which rows match.
            
        Raises:
            ValueError: If no data is available.
        """
        if df is None:
            df = self._data_manager.get_dataframe()
        
        if df is None:
            raise ValueError("No data available")
        
        if not conditions:
            return pd.Series([True] * len(df), index=df.index)
        
        # Evaluate each condition
        masks = []
        for condition in conditions:
            if condition.enabled and condition.column in df.columns:
                mask = condition.apply(df[condition.column])
                masks.append(mask)
        
        if not masks:
            return pd.Series([True] * len(df), index=df.index)
        
        # Combine masks
        if logic == FilterLogic.AND:
            result = masks[0]
            for mask in masks[1:]:
                result = result & mask
        else:  # OR
            result = masks[0]
            for mask in masks[1:]:
                result = result | mask
        
        return result
    
    def preview_filter(
        self,
        conditions: Union[FilterGroup, List[FilterCondition]],
        logic: FilterLogic = FilterLogic.AND,
    ) -> Dict[str, Any]:
        """
        Preview filter results without applying.
        
        Args:
            conditions: FilterGroup or list of FilterCondition objects.
            logic: Logic to combine conditions (if list is provided).
            
        Returns:
            Dictionary with preview information:
            - total_count: Total row count
            - match_count: Number of matching rows
            - percentage: Percentage of matching rows
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return {
                "total_count": 0,
                "match_count": 0,
                "percentage": 0.0,
            }
        
        # Convert list to FilterGroup if needed
        if isinstance(conditions, list):
            filter_group = FilterGroup(conditions=conditions, logic=logic)
        else:
            filter_group = conditions
        
        # Apply filter to get mask
        mask = filter_group.apply(df)
        match_count = int(mask.sum())
        total_count = len(df)
        percentage = (match_count / total_count * 100) if total_count > 0 else 0.0
        
        return {
            "total_count": total_count,
            "match_count": match_count,
            "percentage": percentage,
        }
    
    def get_unique_values(
        self,
        column: str,
        limit: int = 100,
    ) -> List[Any]:
        """
        Get unique values for a column (useful for filter suggestions).
        
        Args:
            column: Column name.
            limit: Maximum number of unique values to return.
            
        Returns:
            List of unique values.
        """
        df = self._data_manager.get_dataframe()
        if df is None or column not in df.columns:
            return []
        
        unique_values = df[column].dropna().unique()
        
        # Sort if possible
        try:
            unique_values = sorted(unique_values)
        except TypeError:
            pass
        
        return list(unique_values[:limit])
    
    def get_column_stats(self, column: str) -> Dict[str, Any]:
        """
        Get statistics for a column (useful for filter range suggestions).
        
        Args:
            column: Column name.
            
        Returns:
            Dictionary with column statistics.
        """
        df = self._data_manager.get_dataframe()
        if df is None or column not in df.columns:
            return {}
        
        series = df[column]
        dtype = str(series.dtype)
        
        stats = {
            "dtype": dtype,
            "count": int(series.count()),
            "null_count": int(series.isna().sum()),
            "unique_count": int(series.nunique()),
        }
        
        # Add numeric stats
        if dtype.startswith(("int", "float")):
            stats.update({
                "min": float(series.min()) if not series.empty else None,
                "max": float(series.max()) if not series.empty else None,
                "mean": float(series.mean()) if not series.empty else None,
                "median": float(series.median()) if not series.empty else None,
            })
        
        # Add datetime stats
        elif dtype.startswith("datetime"):
            stats.update({
                "min": series.min() if not series.empty else None,
                "max": series.max() if not series.empty else None,
            })
        
        return stats
    
    def create_quick_filter(
        self,
        column: str,
        value: Any,
        operator: FilterOperator = FilterOperator.EQUALS,
    ) -> FilterCondition:
        """
        Create a quick filter condition.
        
        Args:
            column: Column name.
            value: Value to filter by.
            operator: Filter operator.
            
        Returns:
            FilterCondition object.
        """
        return FilterCondition(
            column=column,
            operator=operator,
            value=value,
        )
    
    def add_condition_to_current(
        self,
        condition: FilterCondition,
    ) -> pd.DataFrame:
        """
        Add a condition to the current filter.
        
        Args:
            condition: Filter condition to add.
            
        Returns:
            Updated filtered DataFrame.
        """
        if self._current_filter is None:
            self._current_filter = FilterGroup()
        
        self._current_filter.add_condition(condition)
        
        return self.apply_filter(self._current_filter)
    
    def remove_condition_from_current(
        self,
        index: int,
    ) -> pd.DataFrame:
        """
        Remove a condition from the current filter by index.
        
        Args:
            index: Index of condition to remove.
            
        Returns:
            Updated filtered DataFrame.
        """
        if self._current_filter is None:
            return self.get_filtered_data()
        
        self._current_filter.remove_condition(index)
        
        if self._current_filter.is_empty():
            return self.clear_filter()
        
        return self.apply_filter(self._current_filter)