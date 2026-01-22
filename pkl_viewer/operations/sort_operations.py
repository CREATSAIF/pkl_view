"""
Sort Operations module - Operations for sorting DataFrame data.

This module provides the SortOperations class for applying,
managing, and toggling sort configurations on pandas DataFrames.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd
import numpy as np

from pkl_viewer.core.data_manager import DataManager


class SortDirection(Enum):
    """Sort direction enumeration."""
    ASCENDING = "asc"
    DESCENDING = "desc"
    
    def to_bool(self) -> bool:
        """Convert to boolean for pandas (True = ascending)."""
        return self == SortDirection.ASCENDING
    
    @classmethod
    def from_bool(cls, ascending: bool) -> "SortDirection":
        """Create from boolean."""
        return cls.ASCENDING if ascending else cls.DESCENDING
    
    def toggle(self) -> "SortDirection":
        """Toggle direction."""
        return SortDirection.DESCENDING if self == SortDirection.ASCENDING else SortDirection.ASCENDING


@dataclass
class SortCondition:
    """
    Represents a single sort condition.
    
    Attributes:
        column: The column name to sort by.
        direction: The sort direction.
    """
    column: str
    direction: SortDirection
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "column": self.column,
            "direction": self.direction.value,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "SortCondition":
        """Create from dictionary."""
        return cls(
            column=data["column"],
            direction=SortDirection(data["direction"]),
        )
    
    def to_tuple(self) -> Tuple[str, str]:
        """Convert to tuple (column, direction_value)."""
        return (self.column, self.direction.value)


class SortOperations:
    """
    Operations class for sorting DataFrame data.
    
    Provides methods for applying single and multi-column sorts,
    managing sort state, and toggling sort directions.
    
    Attributes:
        data_manager: The data manager instance.
    """
    
    def __init__(self, data_manager: DataManager) -> None:
        """
        Initialize sort operations.
        
        Args:
            data_manager: The data manager instance.
        """
        self._data_manager = data_manager
        self._sort_conditions: List[SortCondition] = []
    
    def apply_sort(
        self,
        columns: Union[str, List[str]],
        directions: Union[SortDirection, List[SortDirection], str, List[str]] = SortDirection.ASCENDING,
        na_position: str = "last",
    ) -> pd.DataFrame:
        """
        Apply sort to the data.
        
        Args:
            columns: Column name or list of column names to sort by.
            directions: Sort direction(s). Can be SortDirection, string ("asc"/"desc"),
                       or list of either.
            na_position: Position of NaN values ("first" or "last").
            
        Returns:
            Sorted DataFrame.
            
        Raises:
            ValueError: If no data is loaded or invalid columns.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        # Normalize columns to list
        if isinstance(columns, str):
            columns = [columns]
        
        # Validate columns
        invalid_cols = [col for col in columns if col not in df.columns]
        if invalid_cols:
            raise ValueError(f"Invalid columns: {invalid_cols}")
        
        # Normalize directions to list
        if not isinstance(directions, list):
            directions = [directions] * len(columns)
        
        # Ensure directions list matches columns length
        if len(directions) < len(columns):
            directions = directions + [SortDirection.ASCENDING] * (len(columns) - len(directions))
        
        # Convert directions to SortDirection enum
        normalized_directions = []
        for d in directions:
            if isinstance(d, str):
                normalized_directions.append(SortDirection(d))
            elif isinstance(d, SortDirection):
                normalized_directions.append(d)
            else:
                normalized_directions.append(SortDirection.ASCENDING)
        
        # Store sort conditions
        self._sort_conditions = [
            SortCondition(column=col, direction=direction)
            for col, direction in zip(columns, normalized_directions)
        ]
        
        # Convert to boolean list for pandas
        ascending = [d.to_bool() for d in normalized_directions]
        
        # Apply sort
        sorted_df = df.sort_values(
            by=columns,
            ascending=ascending,
            na_position=na_position,
            ignore_index=False,
        )
        
        return sorted_df
    
    def apply_sort_conditions(
        self,
        conditions: List[SortCondition],
        na_position: str = "last",
    ) -> pd.DataFrame:
        """
        Apply sort using SortCondition objects.
        
        Args:
            conditions: List of SortCondition objects.
            na_position: Position of NaN values.
            
        Returns:
            Sorted DataFrame.
        """
        if not conditions:
            return self.clear_sort()
        
        columns = [c.column for c in conditions]
        directions = [c.direction for c in conditions]
        
        return self.apply_sort(columns, directions, na_position)
    
    def clear_sort(self) -> pd.DataFrame:
        """
        Clear all sort conditions and return original order.
        
        Returns:
            DataFrame in original order.
            
        Raises:
            ValueError: If no data is loaded.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        self._sort_conditions = []
        
        # Return with original index order
        return df.sort_index()
    
    def get_sorted_data(self) -> pd.DataFrame:
        """
        Get the currently sorted data.
        
        Returns:
            Sorted DataFrame based on current conditions.
            
        Raises:
            ValueError: If no data is loaded.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        if not self._sort_conditions:
            return df.copy()
        
        return self.apply_sort_conditions(self._sort_conditions)
    
    def toggle_sort(self, column: str) -> pd.DataFrame:
        """
        Toggle sort direction for a column.
        
        If the column is not currently sorted, adds ascending sort.
        If sorted ascending, changes to descending.
        If sorted descending, removes the sort.
        
        Args:
            column: Column name to toggle.
            
        Returns:
            Sorted DataFrame.
            
        Raises:
            ValueError: If no data is loaded or invalid column.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        if column not in df.columns:
            raise ValueError(f"Invalid column: {column}")
        
        # Find existing condition for this column
        existing_index = None
        existing_condition = None
        for i, cond in enumerate(self._sort_conditions):
            if cond.column == column:
                existing_index = i
                existing_condition = cond
                break
        
        if existing_condition is None:
            # Add new ascending sort
            self._sort_conditions = [SortCondition(column=column, direction=SortDirection.ASCENDING)]
        elif existing_condition.direction == SortDirection.ASCENDING:
            # Change to descending
            self._sort_conditions[existing_index].direction = SortDirection.DESCENDING
        else:
            # Remove sort
            self._sort_conditions.pop(existing_index)
        
        if not self._sort_conditions:
            return self.clear_sort()
        
        return self.apply_sort_conditions(self._sort_conditions)
    
    def add_sort_column(
        self,
        column: str,
        direction: SortDirection = SortDirection.ASCENDING,
        position: Optional[int] = None,
    ) -> pd.DataFrame:
        """
        Add a column to the sort order.
        
        Args:
            column: Column name to add.
            direction: Sort direction.
            position: Position in sort order (None = append).
            
        Returns:
            Sorted DataFrame.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            raise ValueError("No data loaded")
        
        if column not in df.columns:
            raise ValueError(f"Invalid column: {column}")
        
        # Remove existing condition for this column
        self._sort_conditions = [c for c in self._sort_conditions if c.column != column]
        
        # Add new condition
        new_condition = SortCondition(column=column, direction=direction)
        
        if position is not None and 0 <= position <= len(self._sort_conditions):
            self._sort_conditions.insert(position, new_condition)
        else:
            self._sort_conditions.append(new_condition)
        
        return self.apply_sort_conditions(self._sort_conditions)
    
    def remove_sort_column(self, column: str) -> pd.DataFrame:
        """
        Remove a column from the sort order.
        
        Args:
            column: Column name to remove.
            
        Returns:
            Sorted DataFrame.
        """
        self._sort_conditions = [c for c in self._sort_conditions if c.column != column]
        
        if not self._sort_conditions:
            return self.clear_sort()
        
        return self.apply_sort_conditions(self._sort_conditions)
    
    def move_sort_column(self, column: str, new_position: int) -> pd.DataFrame:
        """
        Move a sort column to a new position.
        
        Args:
            column: Column name to move.
            new_position: New position (0-based).
            
        Returns:
            Sorted DataFrame.
        """
        # Find and remove the condition
        condition = None
        for i, c in enumerate(self._sort_conditions):
            if c.column == column:
                condition = self._sort_conditions.pop(i)
                break
        
        if condition is None:
            return self.get_sorted_data()
        
        # Insert at new position
        new_position = max(0, min(new_position, len(self._sort_conditions)))
        self._sort_conditions.insert(new_position, condition)
        
        return self.apply_sort_conditions(self._sort_conditions)
    
    def get_sort_conditions(self) -> List[SortCondition]:
        """
        Get the current sort conditions.
        
        Returns:
            List of SortCondition objects.
        """
        return self._sort_conditions.copy()
    
    def get_sort_for_column(self, column: str) -> Optional[SortDirection]:
        """
        Get the sort direction for a specific column.
        
        Args:
            column: Column name.
            
        Returns:
            SortDirection if column is sorted, None otherwise.
        """
        for cond in self._sort_conditions:
            if cond.column == column:
                return cond.direction
        return None
    
    def get_sort_priority(self, column: str) -> Optional[int]:
        """
        Get the sort priority for a column (1-based).
        
        Args:
            column: Column name.
            
        Returns:
            Priority number (1 = highest), or None if not sorted.
        """
        for i, cond in enumerate(self._sort_conditions):
            if cond.column == column:
                return i + 1
        return None
    
    def is_sorted(self) -> bool:
        """
        Check if any sort is currently applied.
        
        Returns:
            True if sorted, False otherwise.
        """
        return len(self._sort_conditions) > 0
    
    def is_column_sorted(self, column: str) -> bool:
        """
        Check if a specific column is sorted.
        
        Args:
            column: Column name.
            
        Returns:
            True if column is sorted, False otherwise.
        """
        return any(c.column == column for c in self._sort_conditions)
    
    def set_sort_conditions(self, conditions: List[SortCondition]) -> None:
        """
        Set the sort conditions without applying.
        
        Args:
            conditions: List of SortCondition objects.
        """
        self._sort_conditions = conditions.copy()
    
    def get_sort_info(self) -> Dict[str, Any]:
        """
        Get information about current sort state.
        
        Returns:
            Dictionary with sort information.
        """
        return {
            "is_sorted": self.is_sorted(),
            "sort_count": len(self._sort_conditions),
            "conditions": [c.to_dict() for c in self._sort_conditions],
            "columns": [c.column for c in self._sort_conditions],
            "directions": [c.direction.value for c in self._sort_conditions],
        }
    
    def to_pandas_args(self) -> Tuple[List[str], List[bool]]:
        """
        Convert current sort to pandas sort_values arguments.
        
        Returns:
            Tuple of (columns, ascending) for pandas sort_values.
        """
        columns = [c.column for c in self._sort_conditions]
        ascending = [c.direction.to_bool() for c in self._sort_conditions]
        return columns, ascending