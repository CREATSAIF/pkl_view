"""
CRUD Operations module - Encapsulates all CRUD operations with undo/redo support.

This module provides the CRUDOperations class that wraps data manipulation
operations and integrates with the UndoRedoService for reversible changes.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TYPE_CHECKING

from PyQt5.QtCore import QObject, pyqtSignal

from pkl_viewer.services.undo_redo_service import (
    UndoRedoService,
    AddRowCommand,
    DeleteRowsCommand,
    EditCellCommand,
    AddColumnCommand,
    DeleteColumnCommand,
    BatchEditCommand,
)
from pkl_viewer.services.validation_service import ValidationService, ValidationResult

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager


class CRUDOperations(QObject):
    """
    Encapsulates all CRUD operations with undo/redo support.
    
    This class provides a high-level interface for data manipulation
    operations, handling validation and undo/redo integration.
    
    Signals:
        operation_completed: Emitted when an operation completes (operation_name, success)
        validation_error: Emitted when validation fails (error_message)
    """
    
    # Signals
    operation_completed = pyqtSignal(str, bool)  # operation_name, success
    validation_error = pyqtSignal(str)  # error_message
    
    def __init__(
        self,
        data_manager: "DataManager",
        undo_redo_service: Optional[UndoRedoService] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        """
        Initialize the CRUD operations handler.
        
        Args:
            data_manager: The data manager instance.
            undo_redo_service: Optional undo/redo service. If None, creates new one.
            parent: Optional parent QObject.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._undo_redo_service = undo_redo_service or UndoRedoService(data_manager)
        self._validation_service = ValidationService()
    
    @property
    def undo_redo_service(self) -> UndoRedoService:
        """Get the undo/redo service."""
        return self._undo_redo_service
    
    @property
    def validation_service(self) -> ValidationService:
        """Get the validation service."""
        return self._validation_service
    
    # =========================================================================
    # Row Operations
    # =========================================================================
    
    def add_row(
        self,
        data: Optional[Dict[str, Any]] = None,
        position: Optional[int] = None,
        validate: bool = True,
    ) -> bool:
        """
        Add a new row to the DataFrame.
        
        Args:
            data: Dictionary of column values. If None, creates empty row.
            position: Position to insert the row. If None, appends to end.
            validate: Whether to validate the data before insertion.
            
        Returns:
            True if successful, False otherwise.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        # Validate data if provided
        if validate and data:
            column_types = {col: str(df[col].dtype) for col in df.columns}
            result = self._validation_service.validate_row(data, column_types)
            if not result.is_valid:
                errors = result.get_errors()
                if errors:
                    self.validation_error.emit(str(errors[0]))
                return False
        
        # Create and execute command
        command = AddRowCommand(self._data_manager, data, position)
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("add_row", success)
        return success
    
    def add_rows(
        self,
        rows_data: List[Dict[str, Any]],
        start_position: Optional[int] = None,
        validate: bool = True,
    ) -> bool:
        """
        Add multiple rows to the DataFrame.
        
        Args:
            rows_data: List of dictionaries with column values.
            start_position: Starting position for insertion.
            validate: Whether to validate the data before insertion.
            
        Returns:
            True if all rows were added successfully, False otherwise.
        """
        if not rows_data:
            return True
        
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        # Validate all rows first
        if validate:
            column_types = {col: str(df[col].dtype) for col in df.columns}
            for i, row_data in enumerate(rows_data):
                result = self._validation_service.validate_row(row_data, column_types, i)
                if not result.is_valid:
                    errors = result.get_errors()
                    if errors:
                        self.validation_error.emit(f"第 {i + 1} 行: {errors[0]}")
                    return False
        
        # Add rows one by one (for proper undo support)
        success = True
        for i, row_data in enumerate(rows_data):
            pos = start_position + i if start_position is not None else None
            command = AddRowCommand(self._data_manager, row_data, pos)
            if not self._undo_redo_service.execute(command):
                success = False
                break
        
        self.operation_completed.emit("add_rows", success)
        return success
    
    def delete_rows(self, row_indices: List[int]) -> bool:
        """
        Delete rows from the DataFrame.
        
        Args:
            row_indices: List of row indices to delete.
            
        Returns:
            True if successful, False otherwise.
        """
        if not row_indices:
            return True
        
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        # Validate indices
        max_index = len(df) - 1
        invalid_indices = [i for i in row_indices if i < 0 or i > max_index]
        if invalid_indices:
            self.validation_error.emit(f"无效的行索引: {invalid_indices}")
            return False
        
        # Create and execute command
        command = DeleteRowsCommand(self._data_manager, row_indices)
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("delete_rows", success)
        return success
    
    def duplicate_row(self, row_index: int, insert_after: bool = True) -> bool:
        """
        Duplicate a row in the DataFrame.
        
        Args:
            row_index: The index of the row to duplicate.
            insert_after: If True, insert after the original row; otherwise before.
            
        Returns:
            True if successful, False otherwise.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        if row_index < 0 or row_index >= len(df):
            self.validation_error.emit(f"无效的行索引: {row_index}")
            return False
        
        # Get row data
        row_data = df.iloc[row_index].to_dict()
        
        # Determine insert position
        position = row_index + 1 if insert_after else row_index
        
        # Create and execute command
        command = AddRowCommand(self._data_manager, row_data, position)
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("duplicate_row", success)
        return success
    
    # =========================================================================
    # Cell Operations
    # =========================================================================
    
    def update_cell(
        self,
        row: int,
        column: str,
        value: Any,
        validate: bool = True,
    ) -> bool:
        """
        Update a single cell value.
        
        Args:
            row: The row index.
            column: The column name.
            value: The new value.
            validate: Whether to validate the value.
            
        Returns:
            True if successful, False otherwise.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        if column not in df.columns:
            self.validation_error.emit(f"列 '{column}' 不存在")
            return False
        
        if row < 0 or row >= len(df):
            self.validation_error.emit(f"无效的行索引: {row}")
            return False
        
        # Validate value
        if validate:
            dtype = str(df[column].dtype)
            result = self._validation_service.validate_value(value, dtype, column)
            if not result.is_valid:
                errors = result.get_errors()
                if errors:
                    self.validation_error.emit(str(errors[0]))
                return False
        
        # Create and execute command
        command = EditCellCommand(self._data_manager, row, column, value)
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("update_cell", success)
        return success
    
    def batch_update_cells(
        self,
        changes: List[Dict[str, Any]],
        validate: bool = True,
    ) -> bool:
        """
        Update multiple cells in a batch operation.
        
        Args:
            changes: List of dicts with 'row', 'column', 'new_value' keys.
            validate: Whether to validate the values.
            
        Returns:
            True if successful, False otherwise.
        """
        if not changes:
            return True
        
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        # Validate all changes first
        if validate:
            for change in changes:
                row = change.get("row")
                column = change.get("column")
                value = change.get("new_value")
                
                if column not in df.columns:
                    self.validation_error.emit(f"列 '{column}' 不存在")
                    return False
                
                if row < 0 or row >= len(df):
                    self.validation_error.emit(f"无效的行索引: {row}")
                    return False
                
                dtype = str(df[column].dtype)
                result = self._validation_service.validate_value(value, dtype, column)
                if not result.is_valid:
                    errors = result.get_errors()
                    if errors:
                        self.validation_error.emit(f"[{row}, {column}]: {errors[0]}")
                    return False
        
        # Create and execute command
        command = BatchEditCommand(self._data_manager, changes)
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("batch_update_cells", success)
        return success
    
    # =========================================================================
    # Column Operations
    # =========================================================================
    
    def add_column(
        self,
        name: str,
        dtype: str = "object",
        default_value: Any = None,
        position: Optional[int] = None,
    ) -> bool:
        """
        Add a new column to the DataFrame.
        
        Args:
            name: The column name.
            dtype: The data type (string, int, float, bool, datetime).
            default_value: Default value for all rows.
            position: Position to insert the column.
            
        Returns:
            True if successful, False otherwise.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        # Validate column name
        if not name or not name.strip():
            self.validation_error.emit("列名不能为空")
            return False
        
        name = name.strip()
        
        if name in df.columns:
            self.validation_error.emit(f"列 '{name}' 已存在")
            return False
        
        # Map user-friendly type names to pandas dtypes
        dtype_mapping = {
            "string": "object",
            "int": "int64",
            "float": "float64",
            "bool": "bool",
            "datetime": "datetime64[ns]",
        }
        pandas_dtype = dtype_mapping.get(dtype.lower(), dtype)
        
        # Create and execute command
        command = AddColumnCommand(
            self._data_manager,
            name,
            pandas_dtype,
            default_value,
            position,
        )
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("add_column", success)
        return success
    
    def delete_column(self, column_name: str) -> bool:
        """
        Delete a column from the DataFrame.
        
        Args:
            column_name: The name of the column to delete.
            
        Returns:
            True if successful, False otherwise.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            self.validation_error.emit("没有加载数据")
            return False
        
        if column_name not in df.columns:
            self.validation_error.emit(f"列 '{column_name}' 不存在")
            return False
        
        # Create and execute command
        command = DeleteColumnCommand(self._data_manager, column_name)
        success = self._undo_redo_service.execute(command)
        
        self.operation_completed.emit("delete_column", success)
        return success
    
    # =========================================================================
    # Undo/Redo Operations
    # =========================================================================
    
    def undo(self) -> bool:
        """
        Undo the last operation.
        
        Returns:
            True if successful, False otherwise.
        """
        return self._undo_redo_service.undo()
    
    def redo(self) -> bool:
        """
        Redo the last undone operation.
        
        Returns:
            True if successful, False otherwise.
        """
        return self._undo_redo_service.redo()
    
    def can_undo(self) -> bool:
        """Check if undo is available."""
        return self._undo_redo_service.can_undo()
    
    def can_redo(self) -> bool:
        """Check if redo is available."""
        return self._undo_redo_service.can_redo()
    
    def clear_history(self) -> None:
        """Clear the undo/redo history."""
        self._undo_redo_service.clear_history()
    
    def get_undo_description(self) -> Optional[str]:
        """Get description of the operation that would be undone."""
        return self._undo_redo_service.get_undo_description()
    
    def get_redo_description(self) -> Optional[str]:
        """Get description of the operation that would be redone."""
        return self._undo_redo_service.get_redo_description()