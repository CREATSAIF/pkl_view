"""
History Record module - Defines operation history models.

This module provides data classes for recording operations performed
on the data, supporting undo/redo functionality.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

import pandas as pd


class OperationType(Enum):
    """
    Enumeration of operation types that can be recorded in history.
    """
    
    # Cell operations
    EDIT_CELL = "edit_cell"
    
    # Row operations
    ADD_ROW = "add_row"
    DELETE_ROW = "delete_row"
    DELETE_ROWS = "delete_rows"
    DUPLICATE_ROW = "duplicate_row"
    
    # Column operations
    ADD_COLUMN = "add_column"
    DELETE_COLUMN = "delete_column"
    RENAME_COLUMN = "rename_column"
    CHANGE_COLUMN_TYPE = "change_column_type"
    
    # Batch operations
    BATCH_EDIT = "batch_edit"
    FIND_REPLACE = "find_replace"
    FILL_VALUES = "fill_values"
    
    # Sort/Filter operations
    SORT = "sort"
    FILTER = "filter"
    
    # File operations
    LOAD_FILE = "load_file"
    SAVE_FILE = "save_file"
    
    # Transform operations
    TRANSFORM = "transform"
    
    @classmethod
    def get_display_name(cls, op_type: "OperationType") -> str:
        """
        Get a human-readable display name for an operation type.
        
        Args:
            op_type: The operation type.
            
        Returns:
            Human-readable name for the operation type.
        """
        display_names = {
            cls.EDIT_CELL: "Edit Cell",
            cls.ADD_ROW: "Add Row",
            cls.DELETE_ROW: "Delete Row",
            cls.DELETE_ROWS: "Delete Rows",
            cls.DUPLICATE_ROW: "Duplicate Row",
            cls.ADD_COLUMN: "Add Column",
            cls.DELETE_COLUMN: "Delete Column",
            cls.RENAME_COLUMN: "Rename Column",
            cls.CHANGE_COLUMN_TYPE: "Change Column Type",
            cls.BATCH_EDIT: "Batch Edit",
            cls.FIND_REPLACE: "Find & Replace",
            cls.FILL_VALUES: "Fill Values",
            cls.SORT: "Sort",
            cls.FILTER: "Filter",
            cls.LOAD_FILE: "Load File",
            cls.SAVE_FILE: "Save File",
            cls.TRANSFORM: "Transform",
        }
        return display_names.get(op_type, op_type.value)
    
    @classmethod
    def is_undoable(cls, op_type: "OperationType") -> bool:
        """
        Check if an operation type can be undone.
        
        Args:
            op_type: The operation type.
            
        Returns:
            True if the operation can be undone, False otherwise.
        """
        # File operations are typically not undoable
        non_undoable = {cls.LOAD_FILE, cls.SAVE_FILE}
        return op_type not in non_undoable


@dataclass
class CellChange:
    """
    Represents a single cell value change.
    
    Attributes:
        row: The row index of the changed cell.
        column: The column name of the changed cell.
        old_value: The original value before the change.
        new_value: The new value after the change.
    """
    
    row: int
    column: str
    old_value: Any
    new_value: Any
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "row": self.row,
            "column": self.column,
            "old_value": self._serialize_value(self.old_value),
            "new_value": self._serialize_value(self.new_value),
        }
    
    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Serialize a value for JSON compatibility."""
        if value is None or pd.isna(value):
            return None
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        return value
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CellChange":
        """Create from dictionary."""
        return cls(
            row=data["row"],
            column=data["column"],
            old_value=data.get("old_value"),
            new_value=data.get("new_value"),
        )


@dataclass
class RowData:
    """
    Represents row data for add/delete operations.
    
    Attributes:
        index: The row index.
        data: Dictionary of column name to value mappings.
    """
    
    index: int
    data: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "index": self.index,
            "data": {k: self._serialize_value(v) for k, v in self.data.items()},
        }
    
    @staticmethod
    def _serialize_value(value: Any) -> Any:
        """Serialize a value for JSON compatibility."""
        if value is None or pd.isna(value):
            return None
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        return value
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RowData":
        """Create from dictionary."""
        return cls(
            index=data["index"],
            data=data.get("data", {}),
        )


@dataclass
class ColumnData:
    """
    Represents column data for add/delete operations.
    
    Attributes:
        name: The column name.
        dtype: The column data type.
        index: The column index position.
        values: List of values in the column (for delete operations).
        default_value: Default value for new columns.
    """
    
    name: str
    dtype: str
    index: int = 0
    values: Optional[List[Any]] = None
    default_value: Any = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "dtype": self.dtype,
            "index": self.index,
            "values": self.values,
            "default_value": self.default_value,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ColumnData":
        """Create from dictionary."""
        return cls(
            name=data["name"],
            dtype=data.get("dtype", "object"),
            index=data.get("index", 0),
            values=data.get("values"),
            default_value=data.get("default_value"),
        )


@dataclass
class HistoryRecord:
    """
    Represents a single operation in the history.
    
    This class stores all information needed to undo and redo
    an operation, including the operation type, affected data,
    and metadata.
    
    Attributes:
        operation_type: The type of operation performed.
        timestamp: When the operation was performed.
        description: Human-readable description of the operation.
        cell_changes: List of cell changes (for edit operations).
        row_data: Row data (for row add/delete operations).
        rows_data: Multiple rows data (for batch row operations).
        column_data: Column data (for column operations).
        metadata: Additional operation-specific metadata.
        can_undo: Whether this operation can be undone.
        is_undone: Whether this operation has been undone.
    """
    
    operation_type: OperationType
    timestamp: datetime = field(default_factory=datetime.now)
    description: str = ""
    cell_changes: List[CellChange] = field(default_factory=list)
    row_data: Optional[RowData] = None
    rows_data: List[RowData] = field(default_factory=list)
    column_data: Optional[ColumnData] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    can_undo: bool = True
    is_undone: bool = False
    
    def __post_init__(self) -> None:
        """Initialize and validate the history record."""
        if not isinstance(self.operation_type, OperationType):
            if isinstance(self.operation_type, str):
                self.operation_type = OperationType(self.operation_type)
            else:
                raise ValueError(f"Invalid operation type: {self.operation_type}")
        
        # Set can_undo based on operation type
        self.can_undo = OperationType.is_undoable(self.operation_type)
        
        # Generate description if not provided
        if not self.description:
            self.description = self._generate_description()
    
    def _generate_description(self) -> str:
        """Generate a human-readable description of the operation."""
        op_name = OperationType.get_display_name(self.operation_type)
        
        if self.operation_type == OperationType.EDIT_CELL and self.cell_changes:
            change = self.cell_changes[0]
            return f"{op_name}: [{change.row}, {change.column}]"
        
        if self.operation_type == OperationType.ADD_ROW and self.row_data:
            return f"{op_name} at index {self.row_data.index}"
        
        if self.operation_type == OperationType.DELETE_ROW and self.row_data:
            return f"{op_name} at index {self.row_data.index}"
        
        if self.operation_type == OperationType.DELETE_ROWS and self.rows_data:
            count = len(self.rows_data)
            return f"{op_name}: {count} row(s)"
        
        if self.operation_type == OperationType.ADD_COLUMN and self.column_data:
            return f"{op_name}: {self.column_data.name}"
        
        if self.operation_type == OperationType.DELETE_COLUMN and self.column_data:
            return f"{op_name}: {self.column_data.name}"
        
        if self.operation_type == OperationType.RENAME_COLUMN:
            old_name = self.metadata.get("old_name", "")
            new_name = self.metadata.get("new_name", "")
            return f"{op_name}: {old_name} → {new_name}"
        
        if self.operation_type == OperationType.BATCH_EDIT:
            count = len(self.cell_changes)
            return f"{op_name}: {count} cell(s)"
        
        if self.operation_type == OperationType.FIND_REPLACE:
            find = self.metadata.get("find", "")
            replace = self.metadata.get("replace", "")
            count = len(self.cell_changes)
            return f"{op_name}: '{find}' → '{replace}' ({count} occurrence(s))"
        
        return op_name
    
    @property
    def affected_rows(self) -> List[int]:
        """Get list of affected row indices."""
        rows = set()
        
        for change in self.cell_changes:
            rows.add(change.row)
        
        if self.row_data:
            rows.add(self.row_data.index)
        
        for row in self.rows_data:
            rows.add(row.index)
        
        return sorted(rows)
    
    @property
    def affected_columns(self) -> List[str]:
        """Get list of affected column names."""
        columns = set()
        
        for change in self.cell_changes:
            columns.add(change.column)
        
        if self.column_data:
            columns.add(self.column_data.name)
        
        return sorted(columns)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the history record to a dictionary.
        
        Returns:
            Dictionary representation of the history record.
        """
        return {
            "operation_type": self.operation_type.value,
            "timestamp": self.timestamp.isoformat(),
            "description": self.description,
            "cell_changes": [c.to_dict() for c in self.cell_changes],
            "row_data": self.row_data.to_dict() if self.row_data else None,
            "rows_data": [r.to_dict() for r in self.rows_data],
            "column_data": self.column_data.to_dict() if self.column_data else None,
            "metadata": self.metadata,
            "can_undo": self.can_undo,
            "is_undone": self.is_undone,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HistoryRecord":
        """
        Create a HistoryRecord from a dictionary.
        
        Args:
            data: Dictionary containing history record data.
            
        Returns:
            A new HistoryRecord instance.
        """
        cell_changes = [
            CellChange.from_dict(c) for c in data.get("cell_changes", [])
        ]
        
        row_data = None
        if data.get("row_data"):
            row_data = RowData.from_dict(data["row_data"])
        
        rows_data = [
            RowData.from_dict(r) for r in data.get("rows_data", [])
        ]
        
        column_data = None
        if data.get("column_data"):
            column_data = ColumnData.from_dict(data["column_data"])
        
        timestamp = datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.now()
        
        return cls(
            operation_type=OperationType(data["operation_type"]),
            timestamp=timestamp,
            description=data.get("description", ""),
            cell_changes=cell_changes,
            row_data=row_data,
            rows_data=rows_data,
            column_data=column_data,
            metadata=data.get("metadata", {}),
            can_undo=data.get("can_undo", True),
            is_undone=data.get("is_undone", False),
        )
    
    @classmethod
    def create_edit_cell(
        cls,
        row: int,
        column: str,
        old_value: Any,
        new_value: Any,
    ) -> "HistoryRecord":
        """
        Create a history record for a cell edit operation.
        
        Args:
            row: The row index.
            column: The column name.
            old_value: The original value.
            new_value: The new value.
            
        Returns:
            A new HistoryRecord for the cell edit.
        """
        return cls(
            operation_type=OperationType.EDIT_CELL,
            cell_changes=[CellChange(row, column, old_value, new_value)],
        )
    
    @classmethod
    def create_add_row(
        cls,
        index: int,
        data: Dict[str, Any],
    ) -> "HistoryRecord":
        """
        Create a history record for a row addition.
        
        Args:
            index: The row index where the row was added.
            data: The row data as a dictionary.
            
        Returns:
            A new HistoryRecord for the row addition.
        """
        return cls(
            operation_type=OperationType.ADD_ROW,
            row_data=RowData(index, data),
        )
    
    @classmethod
    def create_delete_row(
        cls,
        index: int,
        data: Dict[str, Any],
    ) -> "HistoryRecord":
        """
        Create a history record for a row deletion.
        
        Args:
            index: The row index that was deleted.
            data: The deleted row data.
            
        Returns:
            A new HistoryRecord for the row deletion.
        """
        return cls(
            operation_type=OperationType.DELETE_ROW,
            row_data=RowData(index, data),
        )
    
    @classmethod
    def create_delete_rows(
        cls,
        rows: List[Dict[str, Any]],
    ) -> "HistoryRecord":
        """
        Create a history record for multiple row deletions.
        
        Args:
            rows: List of dictionaries with 'index' and 'data' keys.
            
        Returns:
            A new HistoryRecord for the row deletions.
        """
        return cls(
            operation_type=OperationType.DELETE_ROWS,
            rows_data=[RowData(r["index"], r["data"]) for r in rows],
        )
    
    @classmethod
    def create_add_column(
        cls,
        name: str,
        dtype: str,
        index: int,
        default_value: Any = None,
    ) -> "HistoryRecord":
        """
        Create a history record for a column addition.
        
        Args:
            name: The column name.
            dtype: The column data type.
            index: The column index position.
            default_value: The default value for the column.
            
        Returns:
            A new HistoryRecord for the column addition.
        """
        return cls(
            operation_type=OperationType.ADD_COLUMN,
            column_data=ColumnData(name, dtype, index, default_value=default_value),
        )
    
    @classmethod
    def create_delete_column(
        cls,
        name: str,
        dtype: str,
        index: int,
        values: List[Any],
    ) -> "HistoryRecord":
        """
        Create a history record for a column deletion.
        
        Args:
            name: The column name.
            dtype: The column data type.
            index: The column index position.
            values: The column values (for restoration).
            
        Returns:
            A new HistoryRecord for the column deletion.
        """
        return cls(
            operation_type=OperationType.DELETE_COLUMN,
            column_data=ColumnData(name, dtype, index, values=values),
        )
    
    @classmethod
    def create_batch_edit(
        cls,
        changes: List[Dict[str, Any]],
    ) -> "HistoryRecord":
        """
        Create a history record for a batch edit operation.
        
        Args:
            changes: List of change dictionaries with row, column, old_value, new_value.
            
        Returns:
            A new HistoryRecord for the batch edit.
        """
        cell_changes = [
            CellChange(
                row=c["row"],
                column=c["column"],
                old_value=c["old_value"],
                new_value=c["new_value"],
            )
            for c in changes
        ]
        return cls(
            operation_type=OperationType.BATCH_EDIT,
            cell_changes=cell_changes,
        )