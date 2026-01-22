"""
Context Menus module - Context menus for table view components.

This module provides context menus for cells, column headers, and row headers
in the DataFrame table view.
"""

from __future__ import annotations

import json
from typing import Optional, List, Callable, Any

from PyQt5.QtCore import Qt, pyqtSignal, QObject
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QMenu,
    QAction,
    QWidget,
    QApplication,
    QInputDialog,
    QMessageBox,
)


class CellContextMenu(QMenu):
    """
    Context menu for table cells.
    
    Provides actions for:
    - Copy, paste, cut
    - Delete content
    - Edit cell
    - Set to NULL
    - Insert/delete rows
    - Copy as CSV/JSON
    
    Signals:
        copy_requested: Emitted when copy is requested.
        paste_requested: Emitted when paste is requested.
        cut_requested: Emitted when cut is requested.
        delete_requested: Emitted when delete content is requested.
        edit_requested: Emitted when edit cell is requested (row, column).
        set_null_requested: Emitted when set to NULL is requested.
        insert_row_above_requested: Emitted when insert row above is requested.
        insert_row_below_requested: Emitted when insert row below is requested.
        delete_row_requested: Emitted when delete row is requested.
        copy_row_requested: Emitted when copy entire row is requested.
        copy_as_csv_requested: Emitted when copy as CSV is requested.
        copy_as_json_requested: Emitted when copy as JSON is requested.
    """
    
    # Signals
    copy_requested = pyqtSignal()
    paste_requested = pyqtSignal()
    cut_requested = pyqtSignal()
    delete_requested = pyqtSignal()
    edit_requested = pyqtSignal(int, int)  # row, column
    set_null_requested = pyqtSignal()
    insert_row_above_requested = pyqtSignal(int)  # row
    insert_row_below_requested = pyqtSignal(int)  # row
    delete_row_requested = pyqtSignal(list)  # rows
    copy_row_requested = pyqtSignal(list)  # rows
    copy_as_csv_requested = pyqtSignal()
    copy_as_json_requested = pyqtSignal()
    
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        row: int = -1,
        column: int = -1,
        selected_rows: Optional[List[int]] = None,
    ) -> None:
        """
        Initialize the cell context menu.
        
        Args:
            parent: Parent widget.
            row: The row index of the clicked cell.
            column: The column index of the clicked cell.
            selected_rows: List of currently selected row indices.
        """
        super().__init__(parent)
        
        self._row = row
        self._column = column
        self._selected_rows = selected_rows or []
        
        self._setup_menu()
    
    def _setup_menu(self) -> None:
        """Setup the menu actions."""
        # Copy
        copy_action = self.addAction("复制")
        copy_action.setShortcut(QKeySequence.Copy)
        copy_action.triggered.connect(self.copy_requested.emit)
        
        # Paste
        paste_action = self.addAction("粘贴")
        paste_action.setShortcut(QKeySequence.Paste)
        paste_action.triggered.connect(self.paste_requested.emit)
        
        # Cut
        cut_action = self.addAction("剪切")
        cut_action.setShortcut(QKeySequence.Cut)
        cut_action.triggered.connect(self.cut_requested.emit)
        
        # Delete content
        delete_action = self.addAction("删除内容")
        delete_action.setShortcut(QKeySequence.Delete)
        delete_action.triggered.connect(self.delete_requested.emit)
        
        self.addSeparator()
        
        # Edit cell
        edit_action = self.addAction("编辑单元格")
        edit_action.triggered.connect(
            lambda: self.edit_requested.emit(self._row, self._column)
        )
        
        # Set to NULL
        set_null_action = self.addAction("设置为 NULL")
        set_null_action.triggered.connect(self.set_null_requested.emit)
        
        self.addSeparator()
        
        # Insert row submenu
        insert_menu = self.addMenu("插入行")
        
        insert_above_action = insert_menu.addAction("在上方插入")
        insert_above_action.triggered.connect(
            lambda: self.insert_row_above_requested.emit(self._row)
        )
        
        insert_below_action = insert_menu.addAction("在下方插入")
        insert_below_action.triggered.connect(
            lambda: self.insert_row_below_requested.emit(self._row)
        )
        
        # Delete row
        if len(self._selected_rows) > 1:
            delete_row_action = self.addAction(
                f"删除选中的 {len(self._selected_rows)} 行"
            )
            delete_row_action.triggered.connect(
                lambda: self.delete_row_requested.emit(self._selected_rows)
            )
        else:
            delete_row_action = self.addAction("删除行")
            delete_row_action.triggered.connect(
                lambda: self.delete_row_requested.emit([self._row])
            )
        
        self.addSeparator()
        
        # Copy entire row
        if len(self._selected_rows) > 1:
            copy_row_action = self.addAction(
                f"复制选中的 {len(self._selected_rows)} 行"
            )
        else:
            copy_row_action = self.addAction("复制整行")
        copy_row_action.triggered.connect(
            lambda: self.copy_row_requested.emit(
                self._selected_rows if self._selected_rows else [self._row]
            )
        )
        
        # Copy as submenu
        copy_as_menu = self.addMenu("复制为...")
        
        copy_csv_action = copy_as_menu.addAction("CSV 格式")
        copy_csv_action.triggered.connect(self.copy_as_csv_requested.emit)
        
        copy_json_action = copy_as_menu.addAction("JSON 格式")
        copy_json_action.triggered.connect(self.copy_as_json_requested.emit)
    
    @property
    def row(self) -> int:
        """Get the row index."""
        return self._row
    
    @property
    def column(self) -> int:
        """Get the column index."""
        return self._column


class ColumnHeaderContextMenu(QMenu):
    """
    Context menu for column headers.
    
    Provides actions for:
    - Sort ascending/descending
    - Clear sort
    - Hide/show columns
    - Column statistics
    - Rename/delete column
    - Adjust column width
    
    Signals:
        sort_ascending_requested: Emitted when sort ascending is requested.
        sort_descending_requested: Emitted when sort descending is requested.
        clear_sort_requested: Emitted when clear sort is requested.
        hide_column_requested: Emitted when hide column is requested.
        show_all_columns_requested: Emitted when show all columns is requested.
        column_stats_requested: Emitted when column statistics is requested.
        rename_column_requested: Emitted when rename column is requested (old_name, new_name).
        delete_column_requested: Emitted when delete column is requested.
        resize_to_contents_requested: Emitted when resize to contents is requested.
        set_column_width_requested: Emitted when set fixed width is requested (width).
    """
    
    # Signals
    sort_ascending_requested = pyqtSignal(int)  # column
    sort_descending_requested = pyqtSignal(int)  # column
    clear_sort_requested = pyqtSignal()
    hide_column_requested = pyqtSignal(int)  # column
    show_all_columns_requested = pyqtSignal()
    column_stats_requested = pyqtSignal(int)  # column
    rename_column_requested = pyqtSignal(int, str)  # column, new_name
    delete_column_requested = pyqtSignal(int)  # column
    resize_to_contents_requested = pyqtSignal(int)  # column
    set_column_width_requested = pyqtSignal(int, int)  # column, width
    
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        column: int = -1,
        column_name: str = "",
        hidden_columns_count: int = 0,
        is_sorted: bool = False,
    ) -> None:
        """
        Initialize the column header context menu.
        
        Args:
            parent: Parent widget.
            column: The column index.
            column_name: The column name.
            hidden_columns_count: Number of currently hidden columns.
            is_sorted: Whether the table is currently sorted.
        """
        super().__init__(parent)
        
        self._column = column
        self._column_name = column_name
        self._hidden_columns_count = hidden_columns_count
        self._is_sorted = is_sorted
        
        self._setup_menu()
    
    def _setup_menu(self) -> None:
        """Setup the menu actions."""
        # Sort ascending
        sort_asc_action = self.addAction("升序排序 ↑")
        sort_asc_action.triggered.connect(
            lambda: self.sort_ascending_requested.emit(self._column)
        )
        
        # Sort descending
        sort_desc_action = self.addAction("降序排序 ↓")
        sort_desc_action.triggered.connect(
            lambda: self.sort_descending_requested.emit(self._column)
        )
        
        # Clear sort
        clear_sort_action = self.addAction("清除排序")
        clear_sort_action.setEnabled(self._is_sorted)
        clear_sort_action.triggered.connect(self.clear_sort_requested.emit)
        
        self.addSeparator()
        
        # Hide column
        hide_action = self.addAction("隐藏此列")
        hide_action.triggered.connect(
            lambda: self.hide_column_requested.emit(self._column)
        )
        
        # Show all columns
        if self._hidden_columns_count > 0:
            show_all_action = self.addAction(
                f"显示所有列 ({self._hidden_columns_count} 隐藏)"
            )
            show_all_action.triggered.connect(self.show_all_columns_requested.emit)
        else:
            show_all_action = self.addAction("显示所有列")
            show_all_action.setEnabled(False)
        
        self.addSeparator()
        
        # Column statistics
        stats_action = self.addAction("列统计信息")
        stats_action.triggered.connect(
            lambda: self.column_stats_requested.emit(self._column)
        )
        
        # Rename column
        rename_action = self.addAction("重命名列...")
        rename_action.triggered.connect(self._on_rename_column)
        
        # Delete column
        delete_action = self.addAction("删除列")
        delete_action.triggered.connect(
            lambda: self.delete_column_requested.emit(self._column)
        )
        
        self.addSeparator()
        
        # Adjust column width submenu
        width_menu = self.addMenu("调整列宽")
        
        fit_contents_action = width_menu.addAction("适应内容")
        fit_contents_action.triggered.connect(
            lambda: self.resize_to_contents_requested.emit(self._column)
        )
        
        set_width_action = width_menu.addAction("固定宽度...")
        set_width_action.triggered.connect(self._on_set_width)
    
    def _on_rename_column(self) -> None:
        """Handle rename column action."""
        new_name, ok = QInputDialog.getText(
            self,
            "重命名列",
            f"输入新的列名 (当前: {self._column_name}):",
            text=self._column_name,
        )
        
        if ok and new_name and new_name != self._column_name:
            self.rename_column_requested.emit(self._column, new_name)
    
    def _on_set_width(self) -> None:
        """Handle set column width action."""
        width, ok = QInputDialog.getInt(
            self,
            "设置列宽",
            "输入列宽 (像素):",
            value=100,
            min=20,
            max=1000,
        )
        
        if ok:
            self.set_column_width_requested.emit(self._column, width)
    
    @property
    def column(self) -> int:
        """Get the column index."""
        return self._column


class RowHeaderContextMenu(QMenu):
    """
    Context menu for row headers.
    
    Provides actions for:
    - Select entire row
    - Copy row
    - Insert row above/below
    - Delete row
    
    Signals:
        select_row_requested: Emitted when select row is requested.
        copy_row_requested: Emitted when copy row is requested.
        insert_row_above_requested: Emitted when insert row above is requested.
        insert_row_below_requested: Emitted when insert row below is requested.
        delete_row_requested: Emitted when delete row is requested.
    """
    
    # Signals
    select_row_requested = pyqtSignal(int)  # row
    copy_row_requested = pyqtSignal(list)  # rows
    insert_row_above_requested = pyqtSignal(int)  # row
    insert_row_below_requested = pyqtSignal(int)  # row
    delete_row_requested = pyqtSignal(list)  # rows
    
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        row: int = -1,
        selected_rows: Optional[List[int]] = None,
    ) -> None:
        """
        Initialize the row header context menu.
        
        Args:
            parent: Parent widget.
            row: The row index.
            selected_rows: List of currently selected row indices.
        """
        super().__init__(parent)
        
        self._row = row
        self._selected_rows = selected_rows or []
        
        self._setup_menu()
    
    def _setup_menu(self) -> None:
        """Setup the menu actions."""
        # Select entire row
        select_action = self.addAction("选择整行")
        select_action.triggered.connect(
            lambda: self.select_row_requested.emit(self._row)
        )
        
        # Copy row
        if len(self._selected_rows) > 1:
            copy_action = self.addAction(
                f"复制选中的 {len(self._selected_rows)} 行"
            )
            copy_action.triggered.connect(
                lambda: self.copy_row_requested.emit(self._selected_rows)
            )
        else:
            copy_action = self.addAction("复制行")
            copy_action.triggered.connect(
                lambda: self.copy_row_requested.emit([self._row])
            )
        
        self.addSeparator()
        
        # Insert row submenu
        insert_menu = self.addMenu("插入行")
        
        insert_above_action = insert_menu.addAction("在上方插入")
        insert_above_action.triggered.connect(
            lambda: self.insert_row_above_requested.emit(self._row)
        )
        
        insert_below_action = insert_menu.addAction("在下方插入")
        insert_below_action.triggered.connect(
            lambda: self.insert_row_below_requested.emit(self._row)
        )
        
        self.addSeparator()
        
        # Delete row
        if len(self._selected_rows) > 1:
            delete_action = self.addAction(
                f"删除选中的 {len(self._selected_rows)} 行"
            )
            delete_action.triggered.connect(
                lambda: self.delete_row_requested.emit(self._selected_rows)
            )
        else:
            delete_action = self.addAction("删除行")
            delete_action.triggered.connect(
                lambda: self.delete_row_requested.emit([self._row])
            )
    
    @property
    def row(self) -> int:
        """Get the row index."""
        return self._row


class ContextMenuHelper:
    """
    Helper class for context menu operations.
    
    Provides utility methods for copying data in various formats.
    """
    
    @staticmethod
    def copy_as_csv(
        data: List[List[Any]],
        headers: Optional[List[str]] = None,
        delimiter: str = ",",
    ) -> None:
        """
        Copy data to clipboard as CSV format.
        
        Args:
            data: 2D list of data values.
            headers: Optional list of column headers.
            delimiter: The delimiter to use (default: comma).
        """
        lines = []
        
        if headers:
            lines.append(delimiter.join(str(h) for h in headers))
        
        for row in data:
            lines.append(delimiter.join(str(v) if v is not None else "" for v in row))
        
        text = "\n".join(lines)
        
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
    
    @staticmethod
    def copy_as_json(
        data: List[dict],
        indent: int = 2,
    ) -> None:
        """
        Copy data to clipboard as JSON format.
        
        Args:
            data: List of dictionaries representing rows.
            indent: JSON indentation level.
        """
        def json_serializer(obj):
            """Custom JSON serializer for non-serializable types."""
            if hasattr(obj, 'isoformat'):
                return obj.isoformat()
            elif hasattr(obj, '__str__'):
                return str(obj)
            return repr(obj)
        
        try:
            text = json.dumps(data, indent=indent, default=json_serializer, ensure_ascii=False)
        except Exception:
            text = str(data)
        
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
    
    @staticmethod
    def copy_as_tab_separated(
        data: List[List[Any]],
        headers: Optional[List[str]] = None,
    ) -> None:
        """
        Copy data to clipboard as tab-separated format.
        
        Args:
            data: 2D list of data values.
            headers: Optional list of column headers.
        """
        ContextMenuHelper.copy_as_csv(data, headers, delimiter="\t")