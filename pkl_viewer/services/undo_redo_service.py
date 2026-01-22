"""
Undo/Redo Service module - Implements command pattern for undo/redo.

This module provides the UndoRedoService class that manages operation
history and supports undoing and redoing data modifications.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional, TYPE_CHECKING

import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal

from pkl_viewer.utils.constants import MAX_UNDO_HISTORY
from pkl_viewer.models.history_record import (
    HistoryRecord,
    OperationType,
    CellChange,
    RowData,
    ColumnData,
)

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager


class Command(ABC):
    """
    Abstract base class for undoable commands.
    
    Commands encapsulate operations that can be executed, undone, and redone.
    Each command stores the information needed to reverse its effects.
    """
    
    def __init__(self, data_manager: "DataManager") -> None:
        """
        Initialize the command.
        
        Args:
            data_manager: The data manager to operate on.
        """
        self._data_manager = data_manager
        self._executed = False
    
    @abstractmethod
    def execute(self) -> bool:
        """
        Execute the command.
        
        Returns:
            True if execution was successful, False otherwise.
        """
        pass
    
    @abstractmethod
    def undo(self) -> bool:
        """
        Undo the command.
        
        Returns:
            True if undo was successful, False otherwise.
        """
        pass
    
    def redo(self) -> bool:
        """
        Redo the command (default implementation calls execute).
        
        Returns:
            True if redo was successful, False otherwise.
        """
        return self.execute()
    
    @abstractmethod
    def get_description(self) -> str:
        """
        Get a human-readable description of the command.
        
        Returns:
            Description string.
        """
        pass
    
    @property
    def is_executed(self) -> bool:
        """Check if the command has been executed."""
        return self._executed


class EditCellCommand(Command):
    """Command for editing a single cell value."""
    
    def __init__(
        self,
        data_manager: "DataManager",
        row: int,
        column: str,
        new_value: Any,
    ) -> None:
        """
        Initialize the edit cell command.
        
        Args:
            data_manager: The data manager.
            row: The row index.
            column: The column name.
            new_value: The new value to set.
        """
        super().__init__(data_manager)
        self._row = row
        self._column = column
        self._new_value = new_value
        self._old_value: Any = None
    
    def execute(self) -> bool:
        """Execute the cell edit."""
        df = self._data_manager.get_dataframe()
        if df is None:
            return False
        
        try:
            self._old_value = df.loc[self._row, self._column]
            success, _ = self._data_manager.set_cell_value(
                self._row, self._column, self._new_value
            )
            self._executed = success
            return success
        except (KeyError, IndexError):
            return False
    
    def undo(self) -> bool:
        """Undo the cell edit."""
        if not self._executed:
            return False
        
        success, _ = self._data_manager.set_cell_value(
            self._row, self._column, self._old_value
        )
        if success:
            self._executed = False
        return success
    
    def get_description(self) -> str:
        """Get command description."""
        return f"Edit cell [{self._row}, {self._column}]"


class AddRowCommand(Command):
    """Command for adding a new row."""
    
    def __init__(
        self,
        data_manager: "DataManager",
        row_data: Optional[Dict[str, Any]] = None,
        index: Optional[int] = None,
    ) -> None:
        """
        Initialize the add row command.
        
        Args:
            data_manager: The data manager.
            row_data: Dictionary of column values.
            index: Position to insert the row.
        """
        super().__init__(data_manager)
        self._row_data = row_data
        self._index = index
        self._inserted_index: Optional[int] = None
    
    def execute(self) -> bool:
        """Execute the row addition."""
        success, inserted_index = self._data_manager.add_row(
            self._row_data, self._index
        )
        if success:
            self._inserted_index = inserted_index
            self._executed = True
        return success
    
    def undo(self) -> bool:
        """Undo the row addition."""
        if not self._executed or self._inserted_index is None:
            return False
        
        success, _ = self._data_manager.delete_rows([self._inserted_index])
        if success:
            self._executed = False
        return success
    
    def get_description(self) -> str:
        """Get command description."""
        if self._inserted_index is not None:
            return f"Add row at index {self._inserted_index}"
        return "Add row"


class DeleteRowsCommand(Command):
    """Command for deleting one or more rows."""
    
    def __init__(
        self,
        data_manager: "DataManager",
        indices: List[int],
    ) -> None:
        """
        Initialize the delete rows command.
        
        Args:
            data_manager: The data manager.
            indices: List of row indices to delete.
        """
        super().__init__(data_manager)
        self._indices = sorted(indices)
        self._deleted_data: List[Dict[str, Any]] = []
    
    def execute(self) -> bool:
        """Execute the row deletion."""
        success, deleted_data = self._data_manager.delete_rows(self._indices)
        if success:
            self._deleted_data = deleted_data
            self._executed = True
        return success
    
    def undo(self) -> bool:
        """Undo the row deletion (restore rows)."""
        if not self._executed or not self._deleted_data:
            return False
        
        # Restore rows in reverse order (from bottom to top)
        for row_info in reversed(self._deleted_data):
            index = row_info["index"]
            data = row_info["data"]
            success, _ = self._data_manager.add_row(data, index)
            if not success:
                return False
        
        self._executed = False
        return True
    
    def get_description(self) -> str:
        """Get command description."""
        count = len(self._indices)
        if count == 1:
            return f"Delete row at index {self._indices[0]}"
        return f"Delete {count} rows"


class AddColumnCommand(Command):
    """Command for adding a new column."""
    
    def __init__(
        self,
        data_manager: "DataManager",
        name: str,
        dtype: str = "object",
        default_value: Any = None,
        index: Optional[int] = None,
    ) -> None:
        """
        Initialize the add column command.
        
        Args:
            data_manager: The data manager.
            name: The column name.
            dtype: The data type.
            default_value: Default value for all rows.
            index: Position to insert the column.
        """
        super().__init__(data_manager)
        self._name = name
        self._dtype = dtype
        self._default_value = default_value
        self._index = index
    
    def execute(self) -> bool:
        """Execute the column addition."""
        success = self._data_manager.add_column(
            self._name, self._dtype, self._default_value, self._index
        )
        if success:
            self._executed = True
        return success
    
    def undo(self) -> bool:
        """Undo the column addition."""
        if not self._executed:
            return False
        
        success, _ = self._data_manager.delete_column(self._name)
        if success:
            self._executed = False
        return success
    
    def get_description(self) -> str:
        """Get command description."""
        return f"Add column '{self._name}'"


class DeleteColumnCommand(Command):
    """Command for deleting a column."""
    
    def __init__(
        self,
        data_manager: "DataManager",
        name: str,
    ) -> None:
        """
        Initialize the delete column command.
        
        Args:
            data_manager: The data manager.
            name: The column name to delete.
        """
        super().__init__(data_manager)
        self._name = name
        self._dtype: Optional[str] = None
        self._index: Optional[int] = None
        self._values: Optional[List[Any]] = None
    
    def execute(self) -> bool:
        """Execute the column deletion."""
        df = self._data_manager.get_dataframe()
        if df is None or self._name not in df.columns:
            return False
        
        # Store column info for undo
        self._dtype = str(df[self._name].dtype)
        self._index = df.columns.get_loc(self._name)
        
        success, values = self._data_manager.delete_column(self._name)
        if success:
            self._values = values
            self._executed = True
        return success
    
    def undo(self) -> bool:
        """Undo the column deletion (restore column)."""
        if not self._executed or self._values is None:
            return False
        
        # Add column back
        success = self._data_manager.add_column(
            self._name, self._dtype or "object", None, self._index
        )
        if not success:
            return False
        
        # Restore values
        df = self._data_manager.get_dataframe()
        if df is not None:
            df[self._name] = self._values
        
        self._executed = False
        return True
    
    def get_description(self) -> str:
        """Get command description."""
        return f"Delete column '{self._name}'"


class BatchEditCommand(Command):
    """Command for batch editing multiple cells."""
    
    def __init__(
        self,
        data_manager: "DataManager",
        changes: List[Dict[str, Any]],
    ) -> None:
        """
        Initialize the batch edit command.
        
        Args:
            data_manager: The data manager.
            changes: List of dicts with row, column, new_value keys.
        """
        super().__init__(data_manager)
        self._changes = changes
        self._old_values: List[Dict[str, Any]] = []
    
    def execute(self) -> bool:
        """Execute the batch edit."""
        df = self._data_manager.get_dataframe()
        if df is None:
            return False
        
        self._old_values = []
        
        for change in self._changes:
            row = change["row"]
            column = change["column"]
            new_value = change["new_value"]
            
            try:
                old_value = df.loc[row, column]
                self._old_values.append({
                    "row": row,
                    "column": column,
                    "old_value": old_value,
                })
                self._data_manager.set_cell_value(row, column, new_value)
            except (KeyError, IndexError):
                # Rollback on failure
                self._rollback()
                return False
        
        self._executed = True
        return True
    
    def undo(self) -> bool:
        """Undo the batch edit."""
        if not self._executed:
            return False
        
        return self._rollback()
    
    def _rollback(self) -> bool:
        """Rollback changes using stored old values."""
        for change in reversed(self._old_values):
            self._data_manager.set_cell_value(
                change["row"], change["column"], change["old_value"]
            )
        self._executed = False
        return True
    
    def get_description(self) -> str:
        """Get command description."""
        count = len(self._changes)
        return f"Batch edit {count} cell(s)"


class UndoRedoService(QObject):
    """
    Service for managing undo/redo operations.
    
    This service implements the command pattern to track and reverse
    data modifications. It maintains separate stacks for undo and redo
    operations.
    
    Signals:
        can_undo_changed: Emitted when undo availability changes (bool).
        can_redo_changed: Emitted when redo availability changes (bool).
        history_changed: Emitted when the history is modified.
    """
    
    # Signals
    can_undo_changed = pyqtSignal(bool)
    can_redo_changed = pyqtSignal(bool)
    history_changed = pyqtSignal()
    
    def __init__(
        self,
        data_manager: Optional["DataManager"] = None,
        max_history: int = MAX_UNDO_HISTORY,
        parent: Optional[QObject] = None,
    ) -> None:
        """
        Initialize the undo/redo service.
        
        Args:
            data_manager: The data manager to operate on.
            max_history: Maximum number of commands to keep in history.
            parent: Optional parent QObject.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._max_history = max_history
        
        self._undo_stack: List[Command] = []
        self._redo_stack: List[Command] = []
        
        self._is_undoing = False
        self._is_redoing = False
    
    def set_data_manager(self, data_manager: "DataManager") -> None:
        """
        Set the data manager.
        
        Args:
            data_manager: The data manager to use.
        """
        self._data_manager = data_manager
    
    def execute(self, command: Command) -> bool:
        """
        Execute a command and add it to the undo stack.
        
        Args:
            command: The command to execute.
            
        Returns:
            True if execution was successful, False otherwise.
        """
        if self._is_undoing or self._is_redoing:
            return False
        
        success = command.execute()
        
        if success:
            self._undo_stack.append(command)
            
            # Clear redo stack when new command is executed
            self._redo_stack.clear()
            
            # Limit history size
            while len(self._undo_stack) > self._max_history:
                self._undo_stack.pop(0)
            
            self._emit_state_changed()
        
        return success
    
    def undo(self) -> bool:
        """
        Undo the last command.
        
        Returns:
            True if undo was successful, False otherwise.
        """
        if not self.can_undo():
            return False
        
        self._is_undoing = True
        
        try:
            command = self._undo_stack.pop()
            success = command.undo()
            
            if success:
                self._redo_stack.append(command)
                self._emit_state_changed()
            else:
                # Put command back if undo failed
                self._undo_stack.append(command)
            
            return success
        finally:
            self._is_undoing = False
    
    def redo(self) -> bool:
        """
        Redo the last undone command.
        
        Returns:
            True if redo was successful, False otherwise.
        """
        if not self.can_redo():
            return False
        
        self._is_redoing = True
        
        try:
            command = self._redo_stack.pop()
            success = command.redo()
            
            if success:
                self._undo_stack.append(command)
                self._emit_state_changed()
            else:
                # Put command back if redo failed
                self._redo_stack.append(command)
            
            return success
        finally:
            self._is_redoing = False
    
    def can_undo(self) -> bool:
        """
        Check if undo is available.
        
        Returns:
            True if there are commands to undo.
        """
        return len(self._undo_stack) > 0
    
    def can_redo(self) -> bool:
        """
        Check if redo is available.
        
        Returns:
            True if there are commands to redo.
        """
        return len(self._redo_stack) > 0
    
    def clear_history(self) -> None:
        """Clear all undo/redo history."""
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._emit_state_changed()
    
    def get_undo_description(self) -> Optional[str]:
        """
        Get the description of the next undo command.
        
        Returns:
            Description string, or None if no undo available.
        """
        if self._undo_stack:
            return self._undo_stack[-1].get_description()
        return None
    
    def get_redo_description(self) -> Optional[str]:
        """
        Get the description of the next redo command.
        
        Returns:
            Description string, or None if no redo available.
        """
        if self._redo_stack:
            return self._redo_stack[-1].get_description()
        return None
    
    def get_undo_history(self) -> List[str]:
        """
        Get descriptions of all commands in the undo stack.
        
        Returns:
            List of description strings (most recent first).
        """
        return [cmd.get_description() for cmd in reversed(self._undo_stack)]
    
    def get_redo_history(self) -> List[str]:
        """
        Get descriptions of all commands in the redo stack.
        
        Returns:
            List of description strings (most recent first).
        """
        return [cmd.get_description() for cmd in reversed(self._redo_stack)]
    
    @property
    def undo_count(self) -> int:
        """Get the number of commands in the undo stack."""
        return len(self._undo_stack)
    
    @property
    def redo_count(self) -> int:
        """Get the number of commands in the redo stack."""
        return len(self._redo_stack)
    
    @property
    def max_history(self) -> int:
        """Get the maximum history size."""
        return self._max_history
    
    @max_history.setter
    def max_history(self, value: int) -> None:
        """Set the maximum history size."""
        if value < 1:
            value = 1
        self._max_history = value
        
        # Trim history if needed
        while len(self._undo_stack) > self._max_history:
            self._undo_stack.pop(0)
    
    def _emit_state_changed(self) -> None:
        """Emit signals for state changes."""
        self.can_undo_changed.emit(self.can_undo())
        self.can_redo_changed.emit(self.can_redo())
        self.history_changed.emit()
    
    # =========================================================================
    # Convenience Methods for Creating and Executing Commands
    # =========================================================================
    
    def edit_cell(
        self,
        row: int,
        column: str,
        new_value: Any,
    ) -> bool:
        """
        Edit a cell value with undo support.
        
        Args:
            row: The row index.
            column: The column name.
            new_value: The new value.
            
        Returns:
            True if successful.
        """
        if self._data_manager is None:
            return False
        
        command = EditCellCommand(self._data_manager, row, column, new_value)
        return self.execute(command)
    
    def add_row(
        self,
        row_data: Optional[Dict[str, Any]] = None,
        index: Optional[int] = None,
    ) -> bool:
        """
        Add a row with undo support.
        
        Args:
            row_data: Dictionary of column values.
            index: Position to insert the row.
            
        Returns:
            True if successful.
        """
        if self._data_manager is None:
            return False
        
        command = AddRowCommand(self._data_manager, row_data, index)
        return self.execute(command)
    
    def delete_rows(self, indices: List[int]) -> bool:
        """
        Delete rows with undo support.
        
        Args:
            indices: List of row indices to delete.
            
        Returns:
            True if successful.
        """
        if self._data_manager is None:
            return False
        
        command = DeleteRowsCommand(self._data_manager, indices)
        return self.execute(command)
    
    def add_column(
        self,
        name: str,
        dtype: str = "object",
        default_value: Any = None,
        index: Optional[int] = None,
    ) -> bool:
        """
        Add a column with undo support.
        
        Args:
            name: The column name.
            dtype: The data type.
            default_value: Default value for all rows.
            index: Position to insert the column.
            
        Returns:
            True if successful.
        """
        if self._data_manager is None:
            return False
        
        command = AddColumnCommand(
            self._data_manager, name, dtype, default_value, index
        )
        return self.execute(command)
    
    def delete_column(self, name: str) -> bool:
        """
        Delete a column with undo support.
        
        Args:
            name: The column name to delete.
            
        Returns:
            True if successful.
        """
        if self._data_manager is None:
            return False
        
        command = DeleteColumnCommand(self._data_manager, name)
        return self.execute(command)
    
    def batch_edit(self, changes: List[Dict[str, Any]]) -> bool:
        """
        Perform batch edit with undo support.
        
        Args:
            changes: List of dicts with row, column, new_value keys.
            
        Returns:
            True if successful.
        """
        if self._data_manager is None:
            return False
        
        command = BatchEditCommand(self._data_manager, changes)
        return self.execute(command)