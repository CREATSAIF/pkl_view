"""
Data Manager module - Central data management with singleton pattern.

This module provides the core DataManager class that manages DataFrame
lifecycle, coordinates data operations, and maintains application state.
"""

from __future__ import annotations

import threading
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal

from pkl_viewer.core.file_handler import FileHandler, FileInfo
from pkl_viewer.core.backup_manager import BackupManager
from pkl_viewer.models.filter_condition import FilterCondition, FilterGroup
from pkl_viewer.models.column_info import ColumnInfo
from pkl_viewer.utils.constants import (
    DEFAULT_PAGE_SIZE,
    DEFAULT_PAGE,
    DEFAULT_COMPRESSION,
)


class SortColumn:
    """
    Represents a column sort specification.
    
    Attributes:
        column: The column name to sort by.
        ascending: Whether to sort in ascending order.
    """
    
    def __init__(self, column: str, ascending: bool = True) -> None:
        self.column = column
        self.ascending = ascending
    
    def __repr__(self) -> str:
        order = "ASC" if self.ascending else "DESC"
        return f"SortColumn({self.column}, {order})"


class DataManager(QObject):
    """
    Central data manager for the PKL viewer application.
    
    This class implements the singleton pattern and provides:
    - DataFrame lifecycle management (load, save, modify)
    - Pagination support
    - Filtering and sorting
    - Change tracking
    - Signal emission for UI updates
    
    Signals:
        data_changed: Emitted when data is modified
        page_changed: Emitted when the current page changes
        filter_changed: Emitted when filters are applied/removed
        sort_changed: Emitted when sorting changes
        file_loaded: Emitted when a file is loaded (path, row_count, col_count)
        file_saved: Emitted when a file is saved (path)
        modified_changed: Emitted when the modified state changes (is_modified)
        error_occurred: Emitted when an error occurs (error_message)
    """
    
    # Singleton instance
    _instance: Optional["DataManager"] = None
    _lock: threading.Lock = threading.Lock()
    
    # Signals
    data_changed = pyqtSignal()
    page_changed = pyqtSignal(int, int)  # current_page, total_pages
    filter_changed = pyqtSignal()
    sort_changed = pyqtSignal()
    file_loaded = pyqtSignal(str, int, int)  # path, row_count, col_count
    file_saved = pyqtSignal(str)  # path
    modified_changed = pyqtSignal(bool)  # is_modified
    error_occurred = pyqtSignal(str)  # error_message
    
    def __new__(cls, *args, **kwargs) -> "DataManager":
        """Implement singleton pattern."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, parent: Optional[QObject] = None) -> None:
        """
        Initialize the data manager.
        
        Args:
            parent: Optional parent QObject.
        """
        # Prevent re-initialization - check using __dict__ to avoid QObject issues
        if self.__dict__.get("_initialized", False):
            return
        
        super().__init__(parent)
        
        # Data storage
        self._dataframe: Optional[pd.DataFrame] = None
        self._filtered_df: Optional[pd.DataFrame] = None
        self._original_df: Optional[pd.DataFrame] = None  # For reset
        
        # Pagination state
        self._current_page: int = DEFAULT_PAGE
        self._page_size: int = DEFAULT_PAGE_SIZE
        
        # Sorting state
        self._sort_columns: List[SortColumn] = []
        
        # Filtering state
        self._filter_group: Optional[FilterGroup] = None
        
        # File state
        self._file_path: Optional[str] = None
        self._file_info: Optional[FileInfo] = None
        self._is_modified: bool = False
        
        # Column information
        self._column_info: Dict[str, ColumnInfo] = {}
        
        # Handlers
        self._file_handler = FileHandler()
        self._backup_manager = BackupManager()
        
        self._initialized = True
    
    @classmethod
    def instance(cls) -> "DataManager":
        """
        Get the singleton instance.
        
        Returns:
            The DataManager singleton instance.
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance (mainly for testing)."""
        with cls._lock:
            cls._instance = None
    
    # =========================================================================
    # File Operations
    # =========================================================================
    
    def load_file(
        self,
        path: str,
        compression: str = "infer",
        create_backup: bool = True,
    ) -> bool:
        """
        Load a pickle file.
        
        Args:
            path: Path to the pickle file.
            compression: Compression format.
            create_backup: Whether to create a backup of existing data.
            
        Returns:
            True if loading was successful, False otherwise.
        """
        try:
            # Create backup of current data if requested
            if create_backup and self._dataframe is not None and self._file_path:
                self._backup_manager.create_backup(self._file_path, self._dataframe)
            
            # Load the file
            df = self._file_handler.load(path, compression)
            
            if df is None:
                self.error_occurred.emit(self._file_handler.last_error or "Failed to load file")
                return False
            
            # Store the data
            self._dataframe = df
            self._original_df = df.copy()
            self._filtered_df = None
            self._file_path = path
            self._file_info = self._file_handler.file_info
            
            # Reset state
            self._current_page = DEFAULT_PAGE
            self._sort_columns.clear()
            self._filter_group = None
            self._set_modified(False)
            
            # Update column info
            self._update_column_info()
            
            # Emit signals
            self.file_loaded.emit(path, len(df), len(df.columns))
            self.data_changed.emit()
            self._emit_page_changed()
            
            return True
            
        except Exception as e:
            self.error_occurred.emit(str(e))
            return False
    
    def save_file(
        self,
        path: Optional[str] = None,
        compression: str = DEFAULT_COMPRESSION,
        create_backup: bool = True,
    ) -> bool:
        """
        Save the current DataFrame to a pickle file.
        
        Args:
            path: Path to save to. If None, uses the current file path.
            compression: Compression format.
            create_backup: Whether to create a backup before saving.
            
        Returns:
            True if saving was successful, False otherwise.
        """
        if self._dataframe is None:
            self.error_occurred.emit("No data to save")
            return False
        
        save_path = path or self._file_path
        if not save_path:
            self.error_occurred.emit("No file path specified")
            return False
        
        try:
            # Create backup if requested
            if create_backup and self._file_path and self._file_path == save_path:
                self._backup_manager.create_backup(save_path, self._dataframe)
            
            # Save the file
            success = self._file_handler.save(self._dataframe, save_path, compression)
            
            if success:
                self._file_path = save_path
                self._file_info = self._file_handler.file_info
                self._original_df = self._dataframe.copy()
                self._set_modified(False)
                self.file_saved.emit(save_path)
                return True
            else:
                self.error_occurred.emit(self._file_handler.last_error or "Failed to save file")
                return False
                
        except Exception as e:
            self.error_occurred.emit(str(e))
            return False
    
    def close_file(self) -> None:
        """Close the current file and reset state."""
        self._dataframe = None
        self._original_df = None
        self._filtered_df = None
        self._file_path = None
        self._file_info = None
        self._current_page = DEFAULT_PAGE
        self._sort_columns.clear()
        self._filter_group = None
        self._column_info.clear()
        self._set_modified(False)
        self.data_changed.emit()
    
    # =========================================================================
    # Data Access
    # =========================================================================
    
    def get_dataframe(self) -> Optional[pd.DataFrame]:
        """Get the current DataFrame."""
        return self._dataframe
    
    def get_display_dataframe(self) -> Optional[pd.DataFrame]:
        """Get the DataFrame for display (filtered and sorted)."""
        if self._filtered_df is not None:
            return self._filtered_df
        return self._dataframe
    
    def get_page_data(self) -> Optional[pd.DataFrame]:
        """
        Get the data for the current page.
        
        Returns:
            DataFrame slice for the current page.
        """
        df = self.get_display_dataframe()
        if df is None:
            return None
        
        start_idx = (self._current_page - 1) * self._page_size
        end_idx = start_idx + self._page_size
        return df.iloc[start_idx:end_idx]
    
    def get_total_rows(self) -> int:
        """Get the total number of rows in the display DataFrame."""
        df = self.get_display_dataframe()
        return len(df) if df is not None else 0
    
    def get_filtered_row_count(self) -> int:
        """Get the number of rows after filtering."""
        if self._filtered_df is not None:
            return len(self._filtered_df)
        elif self._dataframe is not None:
            return len(self._dataframe)
        return 0
    
    def get_total_pages(self) -> int:
        """Get the total number of pages."""
        total_rows = self.get_total_rows()
        if total_rows == 0:
            return 1
        return (total_rows + self._page_size - 1) // self._page_size
    
    def get_column_names(self) -> List[str]:
        """Get the list of column names."""
        if self._dataframe is None:
            return []
        return list(self._dataframe.columns)
    
    def get_column_info(self, column: str) -> Optional[ColumnInfo]:
        """Get information about a specific column."""
        return self._column_info.get(column)
    
    def get_all_column_info(self) -> Dict[str, ColumnInfo]:
        """Get information about all columns."""
        return self._column_info.copy()
    
    # =========================================================================
    # Pagination
    # =========================================================================
    
    @property
    def current_page(self) -> int:
        """Get the current page number (1-based)."""
        return self._current_page
    
    @property
    def page_size(self) -> int:
        """Get the current page size."""
        return self._page_size
    
    def set_page(self, page: int) -> None:
        """
        Set the current page.
        
        Args:
            page: The page number (1-based).
        """
        total_pages = self.get_total_pages()
        page = max(1, min(page, total_pages))
        
        if page != self._current_page:
            self._current_page = page
            self._emit_page_changed()
    
    def set_page_size(self, size: int) -> None:
        """
        Set the page size.
        
        Args:
            size: The number of rows per page.
        """
        if size < 1:
            size = 1
        
        if size != self._page_size:
            self._page_size = size
            # Adjust current page if necessary
            total_pages = self.get_total_pages()
            if self._current_page > total_pages:
                self._current_page = max(1, total_pages)
            self._emit_page_changed()
    
    def next_page(self) -> None:
        """Go to the next page."""
        self.set_page(self._current_page + 1)
    
    def previous_page(self) -> None:
        """Go to the previous page."""
        self.set_page(self._current_page - 1)
    
    def first_page(self) -> None:
        """Go to the first page."""
        self.set_page(1)
    
    def last_page(self) -> None:
        """Go to the last page."""
        self.set_page(self.get_total_pages())
    
    # =========================================================================
    # Filtering
    # =========================================================================
    
    def apply_filter(self, filter_group: FilterGroup) -> None:
        """
        Apply a filter group to the data.
        
        Args:
            filter_group: The filter group to apply.
        """
        if self._dataframe is None:
            return
        
        self._filter_group = filter_group
        
        if filter_group.is_empty():
            self._filtered_df = None
        else:
            mask = filter_group.apply(self._dataframe)
            self._filtered_df = self._dataframe[mask].copy()
            
            # Re-apply sorting if active
            if self._sort_columns:
                self._apply_current_sort()
        
        # Reset to first page
        self._current_page = 1
        
        self.filter_changed.emit()
        self._emit_page_changed()
    
    def clear_filters(self) -> None:
        """Clear all filters."""
        self._filter_group = None
        self._filtered_df = None
        
        # Re-apply sorting if active
        if self._sort_columns:
            self._apply_current_sort()
        
        self._current_page = 1
        self.filter_changed.emit()
        self._emit_page_changed()
    
    def get_active_filter(self) -> Optional[FilterGroup]:
        """Get the currently active filter group."""
        return self._filter_group
    
    # =========================================================================
    # Sorting
    # =========================================================================
    
    def apply_sort(
        self,
        columns: List[SortColumn],
    ) -> None:
        """
        Apply sorting to the data.
        
        Args:
            columns: List of SortColumn specifications.
        """
        self._sort_columns = columns
        self._apply_current_sort()
        self.sort_changed.emit()
    
    def sort_by_column(self, column: str, ascending: bool = True) -> None:
        """
        Sort by a single column.
        
        Args:
            column: The column name to sort by.
            ascending: Whether to sort in ascending order.
        """
        self.apply_sort([SortColumn(column, ascending)])
    
    def clear_sort(self) -> None:
        """Clear all sorting."""
        self._sort_columns.clear()
        
        # Reset to original order
        if self._filter_group and not self._filter_group.is_empty():
            mask = self._filter_group.apply(self._dataframe)
            self._filtered_df = self._dataframe[mask].copy()
        else:
            self._filtered_df = None
        
        self.sort_changed.emit()
    
    def _apply_current_sort(self) -> None:
        """Apply the current sort columns to the display DataFrame."""
        if not self._sort_columns:
            return
        
        df = self._filtered_df if self._filtered_df is not None else self._dataframe
        if df is None:
            return
        
        sort_cols = [sc.column for sc in self._sort_columns]
        sort_asc = [sc.ascending for sc in self._sort_columns]
        
        try:
            sorted_df = df.sort_values(
                by=sort_cols,
                ascending=sort_asc,
                na_position='last',
            )
            
            if self._filtered_df is not None:
                self._filtered_df = sorted_df
            else:
                self._filtered_df = sorted_df
        except (KeyError, TypeError):
            # Column doesn't exist or can't be sorted
            pass
    
    # =========================================================================
    # Data Modification
    # =========================================================================
    
    def set_cell_value(
        self,
        row: int,
        column: Union[int, str],
        value: Any,
    ) -> Tuple[bool, Any]:
        """
        Set a cell value.
        
        Args:
            row: The row index.
            column: The column index or name.
            value: The new value.
            
        Returns:
            Tuple of (success, old_value).
        """
        if self._dataframe is None:
            return False, None
        
        try:
            if isinstance(column, int):
                column_name = self._dataframe.columns[column]
            else:
                column_name = column
            
            old_value = self._dataframe.loc[row, column_name]
            self._dataframe.loc[row, column_name] = value
            
            # Update filtered view if necessary
            if self._filtered_df is not None and row in self._filtered_df.index:
                self._filtered_df.loc[row, column_name] = value
            
            self._set_modified(True)
            self.data_changed.emit()
            
            return True, old_value
            
        except (KeyError, IndexError) as e:
            self.error_occurred.emit(f"Failed to set cell value: {str(e)}")
            return False, None
    
    def add_row(
        self,
        data: Optional[Dict[str, Any]] = None,
        index: Optional[int] = None,
    ) -> Tuple[bool, int]:
        """
        Add a new row to the DataFrame.
        
        Args:
            data: Dictionary of column values. If None, creates empty row.
            index: Position to insert the row. If None, appends to end.
            
        Returns:
            Tuple of (success, inserted_index).
        """
        if self._dataframe is None:
            return False, -1
        
        try:
            # Create row data
            if data is None:
                data = {col: None for col in self._dataframe.columns}
            
            # Create new row as DataFrame
            new_row = pd.DataFrame([data])
            
            if index is None or index >= len(self._dataframe):
                # Append to end
                self._dataframe = pd.concat([self._dataframe, new_row], ignore_index=True)
                inserted_index = len(self._dataframe) - 1
            else:
                # Insert at position
                top = self._dataframe.iloc[:index]
                bottom = self._dataframe.iloc[index:]
                self._dataframe = pd.concat([top, new_row, bottom], ignore_index=True)
                inserted_index = index
            
            # Clear filtered view (needs to be recomputed)
            if self._filter_group:
                self.apply_filter(self._filter_group)
            
            self._set_modified(True)
            self.data_changed.emit()
            self._emit_page_changed()
            
            return True, inserted_index
            
        except Exception as e:
            self.error_occurred.emit(f"Failed to add row: {str(e)}")
            return False, -1
    
    def delete_rows(self, indices: List[int]) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Delete rows from the DataFrame.
        
        Args:
            indices: List of row indices to delete.
            
        Returns:
            Tuple of (success, deleted_data).
        """
        if self._dataframe is None or not indices:
            return False, []
        
        try:
            # Get data before deletion
            deleted_data = []
            for idx in sorted(indices, reverse=True):
                if 0 <= idx < len(self._dataframe):
                    row_data = self._dataframe.iloc[idx].to_dict()
                    deleted_data.append({"index": idx, "data": row_data})
            
            # Delete rows
            self._dataframe = self._dataframe.drop(indices).reset_index(drop=True)
            
            # Clear filtered view (needs to be recomputed)
            if self._filter_group:
                self.apply_filter(self._filter_group)
            else:
                self._filtered_df = None
            
            self._set_modified(True)
            self.data_changed.emit()
            self._emit_page_changed()
            
            return True, deleted_data
            
        except Exception as e:
            self.error_occurred.emit(f"Failed to delete rows: {str(e)}")
            return False, []
    
    def add_column(
        self,
        name: str,
        dtype: str = "object",
        default_value: Any = None,
        index: Optional[int] = None,
    ) -> bool:
        """
        Add a new column to the DataFrame.
        
        Args:
            name: The column name.
            dtype: The data type.
            default_value: Default value for all rows.
            index: Position to insert the column. If None, appends to end.
            
        Returns:
            True if successful, False otherwise.
        """
        if self._dataframe is None:
            return False
        
        if name in self._dataframe.columns:
            self.error_occurred.emit(f"Column '{name}' already exists")
            return False
        
        try:
            # Create column with default value
            self._dataframe[name] = default_value
            
            # Move column to specified position if needed
            if index is not None and index < len(self._dataframe.columns) - 1:
                cols = list(self._dataframe.columns)
                cols.remove(name)
                cols.insert(index, name)
                self._dataframe = self._dataframe[cols]
            
            # Update column info
            self._update_column_info()
            
            # Update filtered view
            if self._filtered_df is not None:
                self._filtered_df[name] = default_value
                if index is not None:
                    cols = list(self._filtered_df.columns)
                    cols.remove(name)
                    cols.insert(index, name)
                    self._filtered_df = self._filtered_df[cols]
            
            self._set_modified(True)
            self.data_changed.emit()
            
            return True
            
        except Exception as e:
            self.error_occurred.emit(f"Failed to add column: {str(e)}")
            return False
    
    def delete_column(self, name: str) -> Tuple[bool, Optional[List[Any]]]:
        """
        Delete a column from the DataFrame.
        
        Args:
            name: The column name to delete.
            
        Returns:
            Tuple of (success, column_values).
        """
        if self._dataframe is None:
            return False, None
        
        if name not in self._dataframe.columns:
            self.error_occurred.emit(f"Column '{name}' does not exist")
            return False, None
        
        try:
            # Store column values for undo
            column_values = self._dataframe[name].tolist()
            
            # Delete column
            self._dataframe = self._dataframe.drop(columns=[name])
            
            # Update column info
            self._update_column_info()
            
            # Update filtered view
            if self._filtered_df is not None and name in self._filtered_df.columns:
                self._filtered_df = self._filtered_df.drop(columns=[name])
            
            self._set_modified(True)
            self.data_changed.emit()
            
            return True, column_values
            
        except Exception as e:
            self.error_occurred.emit(f"Failed to delete column: {str(e)}")
            return False, None
    
    # =========================================================================
    # State Properties
    # =========================================================================
    
    @property
    def is_modified(self) -> bool:
        """Check if the data has been modified since last save."""
        return self._is_modified
    
    @property
    def file_path(self) -> Optional[str]:
        """Get the current file path."""
        return self._file_path
    
    @property
    def file_info(self) -> Optional[FileInfo]:
        """Get information about the current file."""
        return self._file_info
    
    @property
    def has_data(self) -> bool:
        """Check if data is loaded."""
        return self._dataframe is not None
    
    @property
    def backup_manager(self) -> BackupManager:
        """Get the backup manager."""
        return self._backup_manager
    
    @property
    def file_handler(self) -> FileHandler:
        """Get the file handler."""
        return self._file_handler
    
    # =========================================================================
    # Helper Methods
    # =========================================================================
    
    def _set_modified(self, modified: bool) -> None:
        """Set the modified state and emit signal if changed."""
        if modified != self._is_modified:
            self._is_modified = modified
            self.modified_changed.emit(modified)
    
    def _emit_page_changed(self) -> None:
        """Emit the page changed signal."""
        self.page_changed.emit(self._current_page, self.get_total_pages())
    
    def _update_column_info(self) -> None:
        """Update column information from the current DataFrame."""
        self._column_info.clear()
        
        if self._dataframe is None:
            return
        
        for idx, col_name in enumerate(self._dataframe.columns):
            col_info = ColumnInfo(
                name=str(col_name),
                dtype=str(self._dataframe[col_name].dtype),
                index=idx,
            )
            col_info.update_statistics(self._dataframe[col_name])
            self._column_info[str(col_name)] = col_info
    
    def reset_to_original(self) -> bool:
        """
        Reset the DataFrame to its original state (when loaded).
        
        Returns:
            True if successful, False otherwise.
        """
        if self._original_df is None:
            return False
        
        self._dataframe = self._original_df.copy()
        self._filtered_df = None
        self._sort_columns.clear()
        self._filter_group = None
        self._current_page = 1
        self._set_modified(False)
        
        self._update_column_info()
        self.data_changed.emit()
        self.filter_changed.emit()
        self.sort_changed.emit()
        self._emit_page_changed()
        
        return True