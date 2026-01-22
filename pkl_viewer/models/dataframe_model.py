"""
DataFrame Model module - Qt table model for pandas DataFrame.

This module provides a QAbstractTableModel implementation that bridges
pandas DataFrame with Qt's model/view architecture, supporting pagination,
inline editing, and sorting.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple, Union

import pandas as pd
import numpy as np
from PyQt5.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    Qt,
    QVariant,
    pyqtSignal,
)

from pkl_viewer.utils.constants import (
    DEFAULT_PAGE_SIZE,
    DEFAULT_PAGE,
    MAX_DISPLAY_STRING_LENGTH,
    DATETIME_DISPLAY_FORMAT,
)
from pkl_viewer.models.column_info import ColumnInfo
from pkl_viewer.models.filter_condition import FilterGroup, FilterCondition, FilterLogic


class DataFrameTableModel(QAbstractTableModel):
    """
    Qt table model for displaying and editing pandas DataFrame data.
    
    This model provides:
    - Pagination support for large datasets
    - Inline cell editing
    - Column sorting
    - Data filtering
    - Data type-aware display formatting
    - Edit tracking for undo/redo support
    
    Signals:
        cell_edited: Emitted when a cell value is changed (row, column, old_value, new_value)
        sort_requested: Emitted when sorting is requested (column, order)
        filter_changed: Emitted when filter is applied or cleared
        sort_changed: Emitted when sort configuration changes
    """
    
    # Custom signals
    cell_edited = pyqtSignal(int, str, object, object)  # row, column, old_value, new_value
    sort_requested = pyqtSignal(int, Qt.SortOrder)  # column index, sort order
    page_changed = pyqtSignal(int, int)  # current_page, total_pages
    page_size_changed = pyqtSignal(int)  # new_page_size
    filter_changed = pyqtSignal(bool)  # is_filtered
    sort_changed = pyqtSignal(list)  # list of (column, direction) tuples
    
    def __init__(
        self,
        dataframe: Optional[pd.DataFrame] = None,
        parent: Optional[Any] = None,
    ) -> None:
        """
        Initialize the DataFrame table model.
        
        Args:
            dataframe: The pandas DataFrame to display.
            parent: The parent QObject.
        """
        super().__init__(parent)
        
        # Data storage
        self._dataframe: pd.DataFrame = dataframe if dataframe is not None else pd.DataFrame()
        self._display_df: pd.DataFrame = self._dataframe  # View after filtering/sorting
        
        # Pagination
        self._page: int = DEFAULT_PAGE
        self._page_size: int = DEFAULT_PAGE_SIZE
        
        # Column information
        self._column_info: Dict[str, ColumnInfo] = {}
        self._editable_columns: Set[str] = set()
        
        # Sorting state
        self._sort_column: Optional[int] = None
        self._sort_order: Qt.SortOrder = Qt.AscendingOrder
        self._multi_sort: List[Tuple[str, str]] = []  # List of (column, direction) tuples
        
        # Filter state
        self._filter_group: Optional[FilterGroup] = None
        self._filter_mask: Optional[pd.Series] = None
        
        # Search highlight state
        self._search_matches: Optional[pd.DataFrame] = None  # Boolean mask for search matches
        
        # Initialize column info if dataframe is provided
        if not self._dataframe.empty:
            self._initialize_column_info()
    
    def _initialize_column_info(self) -> None:
        """Initialize column information from the dataframe."""
        self._column_info.clear()
        self._editable_columns.clear()
        
        for idx, col_name in enumerate(self._dataframe.columns):
            col_info = ColumnInfo(
                name=str(col_name),
                dtype=str(self._dataframe[col_name].dtype),
                index=idx,
            )
            self._column_info[str(col_name)] = col_info
            self._editable_columns.add(str(col_name))
    
    # =========================================================================
    # Qt Model Interface Methods
    # =========================================================================
    
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """
        Return the number of rows in the current page.
        
        Args:
            parent: The parent index (unused for table models).
            
        Returns:
            Number of rows to display.
        """
        if parent.isValid():
            return 0
        return len(self._get_page_data())
    
    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """
        Return the number of columns.
        
        Args:
            parent: The parent index (unused for table models).
            
        Returns:
            Number of columns.
        """
        if parent.isValid():
            return 0
        return len(self._display_df.columns)
    
    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        """
        Return data for the given index and role.
        
        Args:
            index: The model index.
            role: The data role (DisplayRole, EditRole, etc.).
            
        Returns:
            The data for the specified role, or None.
        """
        if not index.isValid():
            return None
        
        row = index.row()
        col = index.column()
        
        page_data = self._get_page_data()
        if row >= len(page_data) or col >= len(page_data.columns):
            return None
        
        # Get the actual value
        value = page_data.iloc[row, col]
        column_name = str(page_data.columns[col])
        
        if role == Qt.DisplayRole:
            return self._format_display_value(value, column_name)
        
        elif role == Qt.EditRole:
            return self._format_edit_value(value)
        
        elif role == Qt.TextAlignmentRole:
            return self._get_alignment(column_name)
        
        elif role == Qt.ToolTipRole:
            return self._format_tooltip(value, column_name)
        
        elif role == Qt.BackgroundRole:
            # Could be used for highlighting null values, etc.
            if pd.isna(value):
                from PyQt5.QtGui import QColor
                return QColor(255, 255, 200)  # Light yellow for null
        
        return None
    
    def setData(
        self,
        index: QModelIndex,
        value: Any,
        role: int = Qt.EditRole,
    ) -> bool:
        """
        Set data at the given index.
        
        Args:
            index: The model index.
            value: The new value.
            role: The data role.
            
        Returns:
            True if the data was set successfully, False otherwise.
        """
        if not index.isValid() or role != Qt.EditRole:
            return False
        
        row = index.row()
        col = index.column()
        
        # Get the actual row index in the full dataframe
        actual_row = self._get_actual_row_index(row)
        if actual_row is None:
            return False
        
        column_name = str(self._display_df.columns[col])
        
        # Check if column is editable
        if column_name not in self._editable_columns:
            return False
        
        # Get old value
        old_value = self._dataframe.iloc[actual_row, col]
        
        # Convert value to appropriate type
        try:
            new_value = self._convert_value(value, column_name)
        except (ValueError, TypeError):
            return False
        
        # Check if value actually changed
        if self._values_equal(old_value, new_value):
            return False
        
        # Update the dataframe
        self._dataframe.iloc[actual_row, col] = new_value
        
        # Update display dataframe if it's a view
        if self._display_df is not self._dataframe:
            display_row = self._get_display_row_for_actual(actual_row)
            if display_row is not None:
                self._display_df.iloc[display_row, col] = new_value
        
        # Emit signals
        self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.EditRole])
        self.cell_edited.emit(actual_row, column_name, old_value, new_value)
        
        return True
    
    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.DisplayRole,
    ) -> Any:
        """
        Return header data for the given section.
        
        Args:
            section: The row or column index.
            orientation: Horizontal (columns) or Vertical (rows).
            role: The data role.
            
        Returns:
            The header data.
        """
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                if section < len(self._display_df.columns):
                    return str(self._display_df.columns[section])
            else:
                # Show actual row numbers (1-based for display)
                actual_row = self._get_actual_row_index(section)
                if actual_row is not None:
                    return actual_row + 1
        
        elif role == Qt.ToolTipRole and orientation == Qt.Horizontal:
            if section < len(self._display_df.columns):
                column_name = str(self._display_df.columns[section])
                col_info = self._column_info.get(column_name)
                if col_info:
                    return f"{column_name}\nType: {col_info.display_type}"
        
        return None
    
    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        """
        Return the item flags for the given index.
        
        Args:
            index: The model index.
            
        Returns:
            The item flags.
        """
        if not index.isValid():
            return Qt.NoItemFlags
        
        flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        
        # Check if column is editable
        col = index.column()
        if col < len(self._display_df.columns):
            column_name = str(self._display_df.columns[col])
            if column_name in self._editable_columns:
                flags |= Qt.ItemIsEditable
        
        return flags
    
    def sort(self, column: int, order: Qt.SortOrder = Qt.AscendingOrder) -> None:
        """
        Sort the model by the given column.
        
        Args:
            column: The column index to sort by.
            order: The sort order (Ascending or Descending).
        """
        if column < 0 or column >= len(self._display_df.columns):
            return
        
        self.layoutAboutToBeChanged.emit()
        
        column_name = str(self._display_df.columns[column])
        ascending = order == Qt.AscendingOrder
        
        try:
            self._display_df = self._display_df.sort_values(
                by=column_name,
                ascending=ascending,
                na_position='last',
            )
        except TypeError:
            # Handle mixed types that can't be sorted
            pass
        
        self._sort_column = column
        self._sort_order = order
        
        self.layoutChanged.emit()
        self.sort_requested.emit(column, order)
    
    # =========================================================================
    # Pagination Methods
    # =========================================================================
    
    def set_page(self, page: int) -> None:
        """
        Set the current page number.
        
        Args:
            page: The page number (1-based).
        """
        if page < 1:
            page = 1
        elif page > self.total_pages:
            page = self.total_pages
        
        if page != self._page:
            self.beginResetModel()
            self._page = page
            self.endResetModel()
            self.page_changed.emit(self._page, self.total_pages)
    
    def set_page_size(self, size: int) -> None:
        """
        Set the page size.
        
        Args:
            size: The number of rows per page.
        """
        if size < 1:
            size = 1
        
        if size != self._page_size:
            self.beginResetModel()
            old_size = self._page_size
            self._page_size = size
            # Adjust current page if necessary
            if self._page > self.total_pages:
                self._page = max(1, self.total_pages)
            self.endResetModel()
            self.page_size_changed.emit(size)
            self.page_changed.emit(self._page, self.total_pages)
    
    @property
    def current_page(self) -> int:
        """Get the current page number (1-based)."""
        return self._page
    
    @property
    def page_size(self) -> int:
        """Get the current page size."""
        return self._page_size
    
    @property
    def total_rows(self) -> int:
        """Get the total number of rows in the display dataframe."""
        return len(self._display_df)
    
    @property
    def total_pages(self) -> int:
        """Get the total number of pages."""
        if self.total_rows == 0:
            return 1
        return (self.total_rows + self._page_size - 1) // self._page_size
    
    def get_page_data(self) -> pd.DataFrame:
        """
        Get the data for the current page (public method).
        
        Returns:
            DataFrame slice for the current page.
        """
        return self._get_page_data()
    
    def get_current_page(self) -> int:
        """
        Get the current page number (1-based).
        
        Returns:
            The current page number.
        """
        return self._page
    
    def get_total_pages(self) -> int:
        """
        Get the total number of pages.
        
        Returns:
            The total number of pages.
        """
        return self.total_pages
    
    def get_page_range(self) -> tuple:
        """
        Get the range of rows displayed on the current page.
        
        Returns:
            Tuple of (start_row, end_row, total_rows) where rows are 1-based.
        """
        if self.total_rows == 0:
            return (0, 0, 0)
        
        start = (self._page - 1) * self._page_size + 1
        end = min(self._page * self._page_size, self.total_rows)
        return (start, end, self.total_rows)
    
    def _get_page_data(self) -> pd.DataFrame:
        """
        Get the data for the current page.
        
        Returns:
            DataFrame slice for the current page.
        """
        start_idx = (self._page - 1) * self._page_size
        end_idx = start_idx + self._page_size
        return self._display_df.iloc[start_idx:end_idx]
    
    def _get_actual_row_index(self, page_row: int) -> Optional[int]:
        """
        Convert a page row index to the actual dataframe row index.
        
        Args:
            page_row: The row index within the current page.
            
        Returns:
            The actual row index in the original dataframe, or None.
        """
        page_data = self._get_page_data()
        if page_row >= len(page_data):
            return None
        
        # Get the index from the display dataframe
        display_idx = page_data.index[page_row]
        
        # If display_df is the same as dataframe, return directly
        if self._display_df is self._dataframe:
            return display_idx
        
        # Otherwise, find the position in the original dataframe
        try:
            return self._dataframe.index.get_loc(display_idx)
        except KeyError:
            return None
    
    def _get_display_row_for_actual(self, actual_row: int) -> Optional[int]:
        """
        Convert an actual dataframe row index to display dataframe row.
        
        Args:
            actual_row: The row index in the original dataframe.
            
        Returns:
            The row index in the display dataframe, or None.
        """
        if self._display_df is self._dataframe:
            return actual_row
        
        try:
            actual_idx = self._dataframe.index[actual_row]
            return self._display_df.index.get_loc(actual_idx)
        except (KeyError, IndexError):
            return None
    
    # =========================================================================
    # Data Management Methods
    # =========================================================================
    
    def set_dataframe(self, dataframe: pd.DataFrame) -> None:
        """
        Set a new dataframe.
        
        Args:
            dataframe: The new pandas DataFrame.
        """
        self.beginResetModel()
        self._dataframe = dataframe
        self._display_df = dataframe
        self._page = 1
        self._sort_column = None
        self._initialize_column_info()
        self.endResetModel()
        self.page_changed.emit(self._page, self.total_pages)
    
    def set_display_dataframe(self, dataframe: pd.DataFrame) -> None:
        """
        Set the display dataframe (filtered/sorted view).
        
        Args:
            dataframe: The filtered/sorted DataFrame view.
        """
        self.beginResetModel()
        self._display_df = dataframe
        self._page = 1
        self.endResetModel()
    
    def reset_display(self) -> None:
        """Reset display to show the original dataframe."""
        self.beginResetModel()
        self._display_df = self._dataframe
        self._page = 1
        self._sort_column = None
        self.endResetModel()
    
    def get_dataframe(self) -> pd.DataFrame:
        """Get the original dataframe."""
        return self._dataframe
    
    def get_display_dataframe(self) -> pd.DataFrame:
        """Get the current display dataframe."""
        return self._display_df
    
    def get_cell_value(self, row: int, column: Union[int, str]) -> Any:
        """
        Get the value at a specific cell.
        
        Args:
            row: The row index in the original dataframe.
            column: The column index or name.
            
        Returns:
            The cell value.
        """
        if isinstance(column, str):
            return self._dataframe.loc[row, column]
        return self._dataframe.iloc[row, column]
    
    def set_cell_value(self, row: int, column: Union[int, str], value: Any) -> bool:
        """
        Set the value at a specific cell.
        
        Args:
            row: The row index in the original dataframe.
            column: The column index or name.
            value: The new value.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            if isinstance(column, str):
                old_value = self._dataframe.loc[row, column]
                self._dataframe.loc[row, column] = value
                col_idx = self._dataframe.columns.get_loc(column)
            else:
                old_value = self._dataframe.iloc[row, column]
                self._dataframe.iloc[row, column] = value
                col_idx = column
                column = str(self._dataframe.columns[column])
            
            # Emit change signal
            self.cell_edited.emit(row, column, old_value, value)
            
            # Update view if necessary
            self.layoutChanged.emit()
            return True
        except (KeyError, IndexError):
            return False
    
    # =========================================================================
    # Column Management Methods
    # =========================================================================
    
    def get_column_info(self, column: Union[int, str]) -> Optional[ColumnInfo]:
        """
        Get column information.
        
        Args:
            column: The column index or name.
            
        Returns:
            ColumnInfo for the column, or None.
        """
        if isinstance(column, int):
            if column < len(self._dataframe.columns):
                column = str(self._dataframe.columns[column])
            else:
                return None
        return self._column_info.get(column)
    
    def set_column_editable(self, column: str, editable: bool) -> None:
        """
        Set whether a column is editable.
        
        Args:
            column: The column name.
            editable: Whether the column should be editable.
        """
        if editable:
            self._editable_columns.add(column)
        else:
            self._editable_columns.discard(column)
    
    def get_column_type(self, column: Union[int, str]) -> str:
        """
        Get the data type of a column.
        
        Args:
            column: The column index or name.
            
        Returns:
            The column data type as a string.
        """
        if isinstance(column, int):
            if column < len(self._dataframe.columns):
                column = self._dataframe.columns[column]
            else:
                return "unknown"
        return str(self._dataframe[column].dtype)
    
    # =========================================================================
    # Helper Methods
    # =========================================================================
    
    def _format_display_value(self, value: Any, column_name: str) -> str:
        """Format a value for display."""
        if pd.isna(value):
            return ""
        
        col_info = self._column_info.get(column_name)
        if col_info:
            formatted = col_info.format_value(value)
        else:
            formatted = str(value)
        
        # Truncate long strings
        if len(formatted) > MAX_DISPLAY_STRING_LENGTH:
            formatted = formatted[:MAX_DISPLAY_STRING_LENGTH - 3] + "..."
        
        return formatted
    
    def _format_edit_value(self, value: Any) -> Any:
        """Format a value for editing."""
        if pd.isna(value):
            return ""
        if isinstance(value, pd.Timestamp):
            return value.strftime(DATETIME_DISPLAY_FORMAT)
        return value
    
    def _format_tooltip(self, value: Any, column_name: str) -> str:
        """Format a tooltip for a cell."""
        if pd.isna(value):
            return "NULL"
        
        col_info = self._column_info.get(column_name)
        dtype = col_info.dtype if col_info else "unknown"
        
        value_str = str(value)
        if len(value_str) > 500:
            value_str = value_str[:500] + "..."
        
        return f"Type: {dtype}\nValue: {value_str}"
    
    def _get_alignment(self, column_name: str) -> int:
        """Get the alignment for a column."""
        col_info = self._column_info.get(column_name)
        if col_info:
            alignment_map = {
                "left": Qt.AlignLeft | Qt.AlignVCenter,
                "center": Qt.AlignCenter,
                "right": Qt.AlignRight | Qt.AlignVCenter,
            }
            return alignment_map.get(col_info.alignment, Qt.AlignLeft | Qt.AlignVCenter)
        return Qt.AlignLeft | Qt.AlignVCenter
    
    def _convert_value(self, value: Any, column_name: str) -> Any:
        """Convert a value to the appropriate type for a column."""
        if value == "" or value is None:
            return np.nan
        
        dtype = self.get_column_type(column_name)
        
        if dtype.startswith("int"):
            return int(value)
        elif dtype.startswith("float"):
            return float(value)
        elif dtype == "bool":
            if isinstance(value, str):
                return value.lower() in ("true", "1", "yes")
            return bool(value)
        elif dtype.startswith("datetime"):
            return pd.to_datetime(value)
        
        return value
    
    def _values_equal(self, val1: Any, val2: Any) -> bool:
        """Check if two values are equal, handling NaN."""
        if pd.isna(val1) and pd.isna(val2):
            return True
        if pd.isna(val1) or pd.isna(val2):
            return False
        return val1 == val2
    
    # =========================================================================
    # Row Operations
    # =========================================================================
    
    def insert_row(self, position: int, row_data: Optional[Dict[str, Any]] = None) -> bool:
        """
        Insert a new row at the specified position.
        
        Args:
            position: The position to insert the row (0-based).
            row_data: Optional dictionary of column values for the new row.
                     If None, creates a row with default/null values.
        
        Returns:
            True if the row was inserted successfully, False otherwise.
        """
        if position < 0:
            position = 0
        if position > len(self._dataframe):
            position = len(self._dataframe)
        
        # Create new row with default values
        if row_data is None:
            row_data = {}
        
        # Fill missing columns with NaN
        new_row = {}
        for col in self._dataframe.columns:
            if col in row_data:
                new_row[col] = row_data[col]
            else:
                new_row[col] = np.nan
        
        # Create a new dataframe with the row
        new_row_df = pd.DataFrame([new_row])
        
        # Split the dataframe and insert the new row
        self.beginInsertRows(QModelIndex(), position, position)
        
        if position == 0:
            self._dataframe = pd.concat([new_row_df, self._dataframe], ignore_index=True)
        elif position >= len(self._dataframe):
            self._dataframe = pd.concat([self._dataframe, new_row_df], ignore_index=True)
        else:
            top = self._dataframe.iloc[:position]
            bottom = self._dataframe.iloc[position:]
            self._dataframe = pd.concat([top, new_row_df, bottom], ignore_index=True)
        
        # Update display dataframe
        self._display_df = self._dataframe
        
        self.endInsertRows()
        return True
    
    def delete_rows(self, rows: List[int]) -> bool:
        """
        Delete the specified rows.
        
        Args:
            rows: List of row indices to delete (0-based).
        
        Returns:
            True if the rows were deleted successfully, False otherwise.
        """
        if not rows:
            return False
        
        # Sort rows in descending order to delete from bottom to top
        rows = sorted(rows, reverse=True)
        
        # Validate all rows exist
        for row in rows:
            if row < 0 or row >= len(self._dataframe):
                return False
        
        # Delete rows
        self.beginResetModel()
        
        self._dataframe = self._dataframe.drop(
            self._dataframe.index[rows]
        ).reset_index(drop=True)
        
        # Update display dataframe
        self._display_df = self._dataframe
        
        self.endResetModel()
        return True
    
    def get_row_data(self, row: int) -> Optional[Dict[str, Any]]:
        """
        Get the data for a specific row as a dictionary.
        
        Args:
            row: The row index (0-based).
        
        Returns:
            Dictionary of column name to value, or None if row doesn't exist.
        """
        if row < 0 or row >= len(self._dataframe):
            return None
        
        return self._dataframe.iloc[row].to_dict()
    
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
        Add a new column to the dataframe.
        
        Args:
            name: The name of the new column.
            dtype: The data type of the column.
            default_value: The default value for all rows.
            position: Optional position to insert the column.
                     If None, appends to the end.
        
        Returns:
            True if the column was added successfully, False otherwise.
        """
        if name in self._dataframe.columns:
            return False
        
        self.beginResetModel()
        
        # Create the new column
        if default_value is None:
            self._dataframe[name] = np.nan
        else:
            self._dataframe[name] = default_value
        
        # Convert to specified dtype if possible
        try:
            self._dataframe[name] = self._dataframe[name].astype(dtype)
        except (ValueError, TypeError):
            pass
        
        # Move column to specified position
        if position is not None and 0 <= position < len(self._dataframe.columns) - 1:
            cols = list(self._dataframe.columns)
            cols.remove(name)
            cols.insert(position, name)
            self._dataframe = self._dataframe[cols]
        
        # Update display dataframe and column info
        self._display_df = self._dataframe
        self._initialize_column_info()
        
        self.endResetModel()
        return True
    
    def delete_column(self, column: Union[int, str]) -> bool:
        """
        Delete a column from the dataframe.
        
        Args:
            column: The column index or name to delete.
        
        Returns:
            True if the column was deleted successfully, False otherwise.
        """
        if isinstance(column, int):
            if column < 0 or column >= len(self._dataframe.columns):
                return False
            column = self._dataframe.columns[column]
        
        if column not in self._dataframe.columns:
            return False
        
        self.beginResetModel()
        
        self._dataframe = self._dataframe.drop(columns=[column])
        
        # Update display dataframe and column info
        self._display_df = self._dataframe
        self._initialize_column_info()
        
        self.endResetModel()
        return True
    
    def rename_column(self, old_name: str, new_name: str) -> bool:
        """
        Rename a column.
        
        Args:
            old_name: The current column name.
            new_name: The new column name.
        
        Returns:
            True if the column was renamed successfully, False otherwise.
        """
        if old_name not in self._dataframe.columns:
            return False
        if new_name in self._dataframe.columns:
            return False
        
        self.beginResetModel()
        
        self._dataframe = self._dataframe.rename(columns={old_name: new_name})
        
        # Update display dataframe and column info
        self._display_df = self._dataframe
        self._initialize_column_info()
        
        self.endResetModel()
        return True
    
    # =========================================================================
    # Pagination Navigation Methods
    # =========================================================================
    
    def first_page(self) -> None:
        """Go to the first page."""
        self.set_page(1)
    
    def last_page(self) -> None:
        """Go to the last page."""
        self.set_page(self.total_pages)
    
    def next_page(self) -> None:
        """Go to the next page."""
        if self._page < self.total_pages:
            self.set_page(self._page + 1)
    
    def previous_page(self) -> None:
        """Go to the previous page."""
        if self._page > 1:
            self.set_page(self._page - 1)
    
    def has_next_page(self) -> bool:
        """Check if there is a next page."""
        return self._page < self.total_pages
    
    def has_previous_page(self) -> bool:
        """Check if there is a previous page."""
        return self._page > 1
    
    def refresh_pagination(self) -> None:
        """Refresh pagination state and emit signals."""
        # Adjust current page if necessary
        if self._page > self.total_pages:
            self._page = max(1, self.total_pages)
        self.page_changed.emit(self._page, self.total_pages)
    
    # =========================================================================
    # Filter Methods
    # =========================================================================
    
    def set_filter(
        self,
        conditions: Union[FilterGroup, List[FilterCondition], None],
        logic: FilterLogic = FilterLogic.AND,
    ) -> None:
        """
        Set filter conditions on the data.
        
        Args:
            conditions: FilterGroup, list of FilterCondition objects, or None to clear.
            logic: Logic to combine conditions (if list is provided).
        """
        if conditions is None:
            self.clear_filter()
            return
        
        # Convert list to FilterGroup if needed
        if isinstance(conditions, list):
            self._filter_group = FilterGroup(conditions=conditions, logic=logic)
        else:
            self._filter_group = conditions
        
        # Apply filter
        self._apply_filter_and_sort()
        self.filter_changed.emit(True)
    
    def clear_filter(self) -> None:
        """Clear all filter conditions."""
        self._filter_group = None
        self._filter_mask = None
        
        # Re-apply sort only
        self._apply_filter_and_sort()
        self.filter_changed.emit(False)
    
    def get_filter_mask(self) -> Optional[pd.Series]:
        """
        Get the current filter mask.
        
        Returns:
            Boolean Series indicating which rows match the filter,
            or None if no filter is applied.
        """
        return self._filter_mask
    
    def get_filter_group(self) -> Optional[FilterGroup]:
        """
        Get the current filter group.
        
        Returns:
            Current FilterGroup, or None if no filter is applied.
        """
        return self._filter_group
    
    def is_filtered(self) -> bool:
        """
        Check if a filter is currently applied.
        
        Returns:
            True if a filter is applied, False otherwise.
        """
        return self._filter_group is not None and not self._filter_group.is_empty()
    
    def get_filtered_count(self) -> int:
        """
        Get the count of rows matching the current filter.
        
        Returns:
            Number of matching rows, or total rows if no filter.
        """
        return len(self._display_df)
    
    # =========================================================================
    # Multi-Column Sort Methods
    # =========================================================================
    
    def set_sort(
        self,
        columns: Union[str, List[str]],
        directions: Union[str, List[str]],
    ) -> None:
        """
        Set multi-column sort configuration.
        
        Args:
            columns: Column name or list of column names.
            directions: Direction ("asc"/"desc") or list of directions.
        """
        # Normalize to lists
        if isinstance(columns, str):
            columns = [columns]
        if isinstance(directions, str):
            directions = [directions] * len(columns)
        
        # Ensure directions list matches columns length
        while len(directions) < len(columns):
            directions.append("asc")
        
        # Store sort configuration
        self._multi_sort = list(zip(columns, directions))
        
        # Apply sort
        self._apply_filter_and_sort()
        self.sort_changed.emit(self._multi_sort)
    
    def set_sort_conditions(self, conditions: List[Tuple[str, str]]) -> None:
        """
        Set sort conditions from a list of tuples.
        
        Args:
            conditions: List of (column, direction) tuples.
        """
        self._multi_sort = conditions.copy()
        self._apply_filter_and_sort()
        self.sort_changed.emit(self._multi_sort)
    
    def clear_sort(self) -> None:
        """Clear all sort conditions."""
        self._multi_sort = []
        self._sort_column = None
        
        # Re-apply filter only
        self._apply_filter_and_sort()
        self.sort_changed.emit([])
    
    def get_sort_conditions(self) -> List[Tuple[str, str]]:
        """
        Get the current sort conditions.
        
        Returns:
            List of (column, direction) tuples.
        """
        return self._multi_sort.copy()
    
    def is_sorted(self) -> bool:
        """
        Check if any sort is currently applied.
        
        Returns:
            True if sorted, False otherwise.
        """
        return len(self._multi_sort) > 0
    
    def toggle_column_sort(self, column: str) -> None:
        """
        Toggle sort for a column (single column sort mode).
        
        Cycles through: ascending -> descending -> no sort
        
        Args:
            column: Column name to toggle.
        """
        if column not in self._dataframe.columns:
            return
        
        # Find existing sort for this column
        existing_direction = None
        for col, direction in self._multi_sort:
            if col == column:
                existing_direction = direction
                break
        
        if existing_direction is None:
            # Add ascending sort
            self._multi_sort = [(column, "asc")]
        elif existing_direction == "asc":
            # Change to descending
            self._multi_sort = [(column, "desc")]
        else:
            # Remove sort
            self._multi_sort = []
        
        self._apply_filter_and_sort()
        self.sort_changed.emit(self._multi_sort)
    
    def get_column_sort_direction(self, column: str) -> Optional[str]:
        """
        Get the sort direction for a column.
        
        Args:
            column: Column name.
            
        Returns:
            "asc", "desc", or None if not sorted.
        """
        for col, direction in self._multi_sort:
            if col == column:
                return direction
        return None
    
    def get_column_sort_priority(self, column: str) -> Optional[int]:
        """
        Get the sort priority for a column (1-based).
        
        Args:
            column: Column name.
            
        Returns:
            Priority number, or None if not sorted.
        """
        for i, (col, _) in enumerate(self._multi_sort):
            if col == column:
                return i + 1
        return None
    
    # =========================================================================
    # Search Highlight Methods
    # =========================================================================
    
    def set_search_matches(self, match_mask: Optional[pd.DataFrame]) -> None:
        """
        Set the search match mask for highlighting.
        
        Args:
            match_mask: DataFrame with True for cells containing matches.
        """
        self._search_matches = match_mask
        # Trigger view update
        self.layoutChanged.emit()
    
    def clear_search_matches(self) -> None:
        """Clear search match highlighting."""
        self._search_matches = None
        self.layoutChanged.emit()
    
    def is_search_match(self, row: int, column: int) -> bool:
        """
        Check if a cell is a search match.
        
        Args:
            row: Row index in display dataframe.
            column: Column index.
            
        Returns:
            True if cell is a search match.
        """
        if self._search_matches is None:
            return False
        
        page_data = self._get_page_data()
        if row >= len(page_data) or column >= len(page_data.columns):
            return False
        
        actual_idx = page_data.index[row]
        col_name = page_data.columns[column]
        
        try:
            return bool(self._search_matches.loc[actual_idx, col_name])
        except (KeyError, IndexError):
            return False
    
    # =========================================================================
    # Internal Filter/Sort Application
    # =========================================================================
    
    def _apply_filter_and_sort(self) -> None:
        """Apply current filter and sort to update display dataframe."""
        self.beginResetModel()
        
        # Start with original dataframe
        df = self._dataframe
        
        # Apply filter
        if self._filter_group is not None and not self._filter_group.is_empty():
            self._filter_mask = self._filter_group.apply(df)
            df = df[self._filter_mask]
        else:
            self._filter_mask = None
        
        # Apply sort
        if self._multi_sort:
            columns = [col for col, _ in self._multi_sort]
            ascending = [d == "asc" for _, d in self._multi_sort]
            
            # Validate columns exist
            valid_cols = [c for c in columns if c in df.columns]
            if valid_cols:
                valid_ascending = [ascending[columns.index(c)] for c in valid_cols]
                try:
                    df = df.sort_values(
                        by=valid_cols,
                        ascending=valid_ascending,
                        na_position='last',
                    )
                except TypeError:
                    # Handle mixed types that can't be sorted
                    pass
        
        self._display_df = df
        
        # Reset to first page
        self._page = 1
        
        self.endResetModel()
        self.page_changed.emit(self._page, self.total_pages)
    
    def refresh_display(self) -> None:
        """Refresh the display dataframe by re-applying filter and sort."""
        self._apply_filter_and_sort()
    
    # =========================================================================
    # Filter/Sort State Info
    # =========================================================================
    
    def get_filter_sort_info(self) -> Dict[str, Any]:
        """
        Get information about current filter and sort state.
        
        Returns:
            Dictionary with filter and sort information.
        """
        return {
            "is_filtered": self.is_filtered(),
            "filtered_count": self.get_filtered_count(),
            "total_count": len(self._dataframe),
            "is_sorted": self.is_sorted(),
            "sort_conditions": self._multi_sort,
        }