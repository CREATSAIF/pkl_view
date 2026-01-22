"""
Table View module - DataFrame table view component.

This module provides a QTableView-based widget for displaying and editing
pandas DataFrame data with support for sorting, selection, and context menus.
"""

from __future__ import annotations

from typing import Any, List, Optional, Set

from PyQt5.QtCore import (
    Qt,
    QModelIndex,
    pyqtSignal,
    QItemSelectionModel,
    QPoint,
)
from PyQt5.QtGui import (
    QKeySequence,
    QClipboard,
    QColor,
    QFont,
)
from PyQt5.QtWidgets import (
    QTableView,
    QHeaderView,
    QMenu,
    QAction,
    QAbstractItemView,
    QApplication,
    QMessageBox,
    QWidget,
    QInputDialog,
)

from pkl_viewer.models.dataframe_model import DataFrameTableModel
from pkl_viewer.ui.menus.context_menus import (
    CellContextMenu,
    ColumnHeaderContextMenu,
    RowHeaderContextMenu,
    ContextMenuHelper,
)


class DataFrameTableView(QTableView):
    """
    A QTableView customized for displaying pandas DataFrame data.
    
    This view provides:
    - Adjustable column widths with drag support
    - Column header click sorting
    - Multi-row selection
    - Alternating row colors
    - Grid lines display
    - Column header context menu (sort, hide, show all, resize)
    - Row header with row numbers
    - Cell context menu (copy, paste, insert, delete)
    - Double-click to edit
    - Copy/paste support
    
    Signals:
        selection_changed: Emitted when selection changes (selected_rows, selected_cols)
        data_modified: Emitted when data is modified through the view
        sort_requested: Emitted when sorting is requested (column, order)
        row_insert_requested: Emitted when row insertion is requested (position)
        row_delete_requested: Emitted when row deletion is requested (row_indices)
    """
    
    # Custom signals
    selection_changed = pyqtSignal(list, list)  # selected_rows, selected_cols
    data_modified = pyqtSignal()
    sort_requested = pyqtSignal(int, Qt.SortOrder)  # column, order
    row_insert_requested = pyqtSignal(int)  # position
    row_delete_requested = pyqtSignal(list)  # row_indices
    column_selected = pyqtSignal(int)  # column_index
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the DataFrame table view.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        # Hidden columns tracking
        self._hidden_columns: Set[int] = set()
        
        # Setup the view
        self._setup_view()
        self._setup_headers()
        self._setup_selection()
        self._setup_context_menus()
        self._setup_shortcuts()
    
    def _setup_view(self) -> None:
        """Configure the basic view properties."""
        # Enable alternating row colors
        self.setAlternatingRowColors(True)
        
        # Show grid lines
        self.setShowGrid(True)
        
        # Set grid style
        self.setGridStyle(Qt.SolidLine)
        
        # Enable sorting
        self.setSortingEnabled(True)
        
        # Set edit triggers - double click to edit
        self.setEditTriggers(
            QAbstractItemView.DoubleClicked | 
            QAbstractItemView.EditKeyPressed
        )
        
        # Set selection behavior
        self.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        
        # Enable drag and drop for columns (optional feature)
        # self.setDragEnabled(True)
        # self.setAcceptDrops(True)
        # self.setDragDropMode(QAbstractItemView.InternalMove)
        
        # Set tab key navigation
        self.setTabKeyNavigation(True)
        
        # Apply stylesheet for visual effects
        self._apply_stylesheet()
    
    def _apply_stylesheet(self) -> None:
        """Apply custom stylesheet for visual effects."""
        self.setStyleSheet("""
            QTableView {
                gridline-color: #d0d0d0;
                background-color: white;
                alternate-background-color: #f5f5f5;
                selection-background-color: #0078d4;
                selection-color: white;
            }
            QTableView::item {
                padding: 4px;
                border: none;
            }
            QTableView::item:selected {
                background-color: #0078d4;
                color: white;
            }
            QTableView::item:hover {
                background-color: #e5f3ff;
            }
            QTableView::item:selected:hover {
                background-color: #006cc1;
            }
            QHeaderView::section {
                background-color: #f0f0f0;
                padding: 4px;
                border: 1px solid #d0d0d0;
                font-weight: bold;
            }
            QHeaderView::section:hover {
                background-color: #e0e0e0;
            }
            QHeaderView::section:pressed {
                background-color: #d0d0d0;
            }
        """)
    
    def _setup_headers(self) -> None:
        """Configure the horizontal and vertical headers."""
        # Horizontal header (column headers)
        h_header = self.horizontalHeader()
        h_header.setStretchLastSection(True)
        h_header.setSectionsMovable(True)  # Allow column reordering
        h_header.setSectionsClickable(True)  # Enable click for sorting
        h_header.setHighlightSections(True)
        h_header.setSectionResizeMode(QHeaderView.Interactive)
        h_header.setMinimumSectionSize(50)
        h_header.setDefaultSectionSize(100)
        h_header.setContextMenuPolicy(Qt.CustomContextMenu)
        h_header.customContextMenuRequested.connect(self._show_column_context_menu)
        h_header.sectionClicked.connect(self._on_header_clicked)
        
        # Vertical header (row headers)
        v_header = self.verticalHeader()
        v_header.setVisible(True)
        v_header.setSectionResizeMode(QHeaderView.Fixed)
        v_header.setDefaultSectionSize(25)
        v_header.setMinimumSectionSize(20)
        v_header.setContextMenuPolicy(Qt.CustomContextMenu)
        v_header.customContextMenuRequested.connect(self._show_row_context_menu)
    
    def _setup_selection(self) -> None:
        """Configure selection handling."""
        # Connect selection changed signal
        self.selectionModel()  # Ensure selection model exists
    
    def _setup_context_menus(self) -> None:
        """Setup context menu for cells."""
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_cell_context_menu)
    
    def _setup_shortcuts(self) -> None:
        """Setup keyboard shortcuts."""
        # Copy shortcut (Ctrl+C)
        self._copy_action = QAction("复制", self)
        self._copy_action.setShortcut(QKeySequence.Copy)
        self._copy_action.triggered.connect(self.copy_selection)
        self.addAction(self._copy_action)
        
        # Paste shortcut (Ctrl+V)
        self._paste_action = QAction("粘贴", self)
        self._paste_action.setShortcut(QKeySequence.Paste)
        self._paste_action.triggered.connect(self.paste_to_selection)
        self.addAction(self._paste_action)
        
        # Select all shortcut (Ctrl+A)
        self._select_all_action = QAction("全选", self)
        self._select_all_action.setShortcut(QKeySequence.SelectAll)
        self._select_all_action.triggered.connect(self.selectAll)
        self.addAction(self._select_all_action)
        
        # Delete shortcut (Delete key)
        self._delete_action = QAction("删除", self)
        self._delete_action.setShortcut(QKeySequence.Delete)
        self._delete_action.triggered.connect(self.delete_selection)
        self.addAction(self._delete_action)
    
    # =========================================================================
    # Model Management
    # =========================================================================
    
    def setModel(self, model: DataFrameTableModel) -> None:
        """
        Set the data model for the view.
        
        Args:
            model: The DataFrameTableModel to display.
        """
        super().setModel(model)
        
        # Connect model signals
        if model is not None:
            model.dataChanged.connect(self._on_data_changed)
            model.layoutChanged.connect(self._on_layout_changed)
            
            # Update selection model connection
            selection_model = self.selectionModel()
            if selection_model:
                selection_model.selectionChanged.connect(self._on_selection_changed)
    
    def get_model(self) -> Optional[DataFrameTableModel]:
        """
        Get the current data model.
        
        Returns:
            The current DataFrameTableModel or None.
        """
        model = self.model()
        if isinstance(model, DataFrameTableModel):
            return model
        return None
    
    # =========================================================================
    # Column Operations
    # =========================================================================
    
    def _show_column_context_menu(self, pos: QPoint) -> None:
        """
        Show context menu for column header.
        
        Args:
            pos: The position where the menu should appear.
        """
        column = self.horizontalHeader().logicalIndexAt(pos)
        if column < 0:
            return
        
        # Get column name
        model = self.get_model()
        column_name = ""
        if model:
            df = model.get_dataframe()
            if df is not None and column < len(df.columns):
                column_name = str(df.columns[column])
        
        # Check if sorted
        is_sorted = model.is_sorted() if model else False
        
        # Create context menu
        menu = ColumnHeaderContextMenu(
            parent=self,
            column=column,
            column_name=column_name,
            hidden_columns_count=len(self._hidden_columns),
            is_sorted=is_sorted,
        )
        
        # Connect signals
        menu.sort_ascending_requested.connect(
            lambda col: self._sort_column(col, Qt.AscendingOrder)
        )
        menu.sort_descending_requested.connect(
            lambda col: self._sort_column(col, Qt.DescendingOrder)
        )
        menu.clear_sort_requested.connect(self._clear_sort)
        menu.hide_column_requested.connect(self._hide_column)
        menu.show_all_columns_requested.connect(self._show_all_columns)
        menu.column_stats_requested.connect(self._show_column_stats)
        menu.rename_column_requested.connect(self._rename_column)
        menu.delete_column_requested.connect(self._delete_column)
        menu.resize_to_contents_requested.connect(self._resize_column_to_contents)
        menu.set_column_width_requested.connect(self._set_column_width)
        
        menu.exec_(self.horizontalHeader().mapToGlobal(pos))
    
    def _sort_column(self, column: int, order: Qt.SortOrder) -> None:
        """
        Sort by the specified column.
        
        Args:
            column: The column index to sort by.
            order: The sort order.
        """
        model = self.get_model()
        if model:
            model.sort(column, order)
            self.sort_requested.emit(column, order)
    
    def _hide_column(self, column: int) -> None:
        """
        Hide the specified column.
        
        Args:
            column: The column index to hide.
        """
        self.hideColumn(column)
        self._hidden_columns.add(column)
    
    def _show_all_columns(self) -> None:
        """Show all hidden columns."""
        for column in self._hidden_columns:
            self.showColumn(column)
        self._hidden_columns.clear()
    
    def _resize_column_to_contents(self, column: int) -> None:
        """
        Resize a column to fit its contents.
        
        Args:
            column: The column index to resize.
        """
        self.resizeColumnToContents(column)
    
    def _set_column_width(self, column: int, width: int) -> None:
        """
        Set a fixed width for a column.
        
        Args:
            column: The column index.
            width: The width in pixels.
        """
        self.setColumnWidth(column, width)
    
    def _clear_sort(self) -> None:
        """Clear all sorting."""
        model = self.get_model()
        if model:
            model.clear_sort()
    
    def _show_column_stats(self, column: int) -> None:
        """
        Show statistics for a column.
        
        Args:
            column: The column index.
        """
        # Emit signal for parent to handle
        self.column_selected.emit(column)
    
    def _rename_column(self, column: int, new_name: str) -> None:
        """
        Rename a column.
        
        Args:
            column: The column index.
            new_name: The new column name.
        """
        model = self.get_model()
        if model:
            df = model.get_dataframe()
            if df is not None and column < len(df.columns):
                old_name = str(df.columns[column])
                if old_name != new_name:
                    df.rename(columns={old_name: new_name}, inplace=True)
                    model.layoutChanged.emit()
                    self.data_modified.emit()
    
    def _delete_column(self, column: int) -> None:
        """
        Delete a column.
        
        Args:
            column: The column index.
        """
        model = self.get_model()
        if model:
            df = model.get_dataframe()
            if df is not None and column < len(df.columns):
                column_name = str(df.columns[column])
                
                # Confirm deletion
                reply = QMessageBox.question(
                    self,
                    "确认删除",
                    f"确定要删除列 '{column_name}' 吗？",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    df.drop(columns=[column_name], inplace=True)
                    model.layoutChanged.emit()
                    self.data_modified.emit()
    
    def _on_header_clicked(self, logical_index: int) -> None:
        """
        Handle column header click for sorting.
        
        Args:
            logical_index: The logical column index that was clicked.
        """
        # Toggle sort order
        current_order = self.horizontalHeader().sortIndicatorOrder()
        new_order = (
            Qt.DescendingOrder 
            if current_order == Qt.AscendingOrder 
            else Qt.AscendingOrder
        )
        self._sort_column(logical_index, new_order)
    
    # =========================================================================
    # Row Operations
    # =========================================================================
    
    def _show_row_context_menu(self, pos: QPoint) -> None:
        """
        Show context menu for row header.
        
        Args:
            pos: The position where the menu should appear.
        """
        row = self.verticalHeader().logicalIndexAt(pos)
        if row < 0:
            return
        
        selected_rows = self.get_selected_rows()
        
        # Create context menu
        menu = RowHeaderContextMenu(
            parent=self,
            row=row,
            selected_rows=selected_rows,
        )
        
        # Connect signals
        menu.select_row_requested.connect(self.select_row)
        menu.copy_row_requested.connect(self._copy_rows)
        menu.insert_row_above_requested.connect(self._insert_row)
        menu.insert_row_below_requested.connect(lambda r: self._insert_row(r + 1))
        menu.delete_row_requested.connect(self._delete_rows)
        
        menu.exec_(self.verticalHeader().mapToGlobal(pos))
    
    def _insert_row(self, position: int) -> None:
        """
        Request row insertion at the specified position.
        
        Args:
            position: The position where to insert the new row.
        """
        self.row_insert_requested.emit(position)
    
    def _copy_rows(self, rows: List[int]) -> None:
        """
        Copy the specified rows to clipboard.
        
        Args:
            rows: List of row indices to copy.
        """
        model = self.get_model()
        if not model:
            return
        
        df = model.get_dataframe()
        if df is None:
            return
        
        # Get data for the rows
        data = []
        for row in sorted(rows):
            if 0 <= row < len(df):
                row_data = []
                for col in range(len(df.columns)):
                    value = df.iloc[row, col]
                    row_data.append(value)
                data.append(row_data)
        
        # Copy as tab-separated
        headers = [str(col) for col in df.columns]
        ContextMenuHelper.copy_as_tab_separated(data, headers)
    
    def _delete_rows(self, rows: List[int]) -> None:
        """
        Request deletion of the specified rows.
        
        Args:
            rows: List of row indices to delete.
        """
        if not rows:
            return
        
        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除 {len(rows)} 行数据吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.row_delete_requested.emit(sorted(rows, reverse=True))
    
    # =========================================================================
    # Cell Operations
    # =========================================================================
    
    def _show_cell_context_menu(self, pos: QPoint) -> None:
        """
        Show context menu for cells.
        
        Args:
            pos: The position where the menu should appear.
        """
        index = self.indexAt(pos)
        if not index.isValid():
            return
        
        row = index.row()
        column = index.column()
        selected_rows = self.get_selected_rows()
        
        # Create context menu
        menu = CellContextMenu(
            parent=self,
            row=row,
            column=column,
            selected_rows=selected_rows,
        )
        
        # Connect signals
        menu.copy_requested.connect(self.copy_selection)
        menu.paste_requested.connect(self.paste_to_selection)
        menu.cut_requested.connect(self._cut_selection)
        menu.delete_requested.connect(self.clear_selection)
        menu.edit_requested.connect(self._edit_cell)
        menu.set_null_requested.connect(self._set_selection_null)
        menu.insert_row_above_requested.connect(self._insert_row)
        menu.insert_row_below_requested.connect(lambda r: self._insert_row(r + 1))
        menu.delete_row_requested.connect(self._delete_rows)
        menu.copy_row_requested.connect(self._copy_rows)
        menu.copy_as_csv_requested.connect(self._copy_selection_as_csv)
        menu.copy_as_json_requested.connect(self._copy_selection_as_json)
        
        menu.exec_(self.viewport().mapToGlobal(pos))
    
    def _cut_selection(self) -> None:
        """Cut selected cells (copy and clear)."""
        self.copy_selection()
        self.clear_selection()
    
    def _edit_cell(self, row: int, column: int) -> None:
        """
        Edit a specific cell.
        
        Args:
            row: The row index.
            column: The column index.
        """
        model = self.get_model()
        if model:
            index = model.index(row, column)
            self.edit(index)
    
    def _set_selection_null(self) -> None:
        """Set selected cells to NULL/None."""
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
        
        model = self.get_model()
        if not model:
            return
        
        for index in selection.selectedIndexes():
            model.setData(index, None, Qt.EditRole)
        
        self.data_modified.emit()
    
    def _copy_selection_as_csv(self) -> None:
        """Copy selection as CSV format."""
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
        
        model = self.get_model()
        if not model:
            return
        
        df = model.get_dataframe()
        if df is None:
            return
        
        # Get selected data
        indexes = sorted(selection.selectedIndexes(), key=lambda x: (x.row(), x.column()))
        
        # Build data structure
        rows_data = {}
        for index in indexes:
            row = index.row()
            col = index.column()
            value = model.data(index, Qt.DisplayRole)
            
            if row not in rows_data:
                rows_data[row] = {}
            rows_data[row][col] = value
        
        # Convert to 2D list
        data = []
        for row in sorted(rows_data.keys()):
            cols = rows_data[row]
            min_col = min(cols.keys())
            max_col = max(cols.keys())
            row_values = []
            for col in range(min_col, max_col + 1):
                row_values.append(cols.get(col, ""))
            data.append(row_values)
        
        # Get headers for selected columns
        if rows_data:
            first_row = rows_data[sorted(rows_data.keys())[0]]
            min_col = min(first_row.keys())
            max_col = max(first_row.keys())
            headers = [str(df.columns[col]) for col in range(min_col, max_col + 1)]
        else:
            headers = None
        
        ContextMenuHelper.copy_as_csv(data, headers)
    
    def _copy_selection_as_json(self) -> None:
        """Copy selection as JSON format."""
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
        
        model = self.get_model()
        if not model:
            return
        
        df = model.get_dataframe()
        if df is None:
            return
        
        # Get selected data
        indexes = sorted(selection.selectedIndexes(), key=lambda x: (x.row(), x.column()))
        
        # Build data structure
        rows_data = {}
        for index in indexes:
            row = index.row()
            col = index.column()
            value = model.data(index, Qt.DisplayRole)
            col_name = str(df.columns[col])
            
            if row not in rows_data:
                rows_data[row] = {}
            rows_data[row][col_name] = value
        
        # Convert to list of dicts
        data = [rows_data[row] for row in sorted(rows_data.keys())]
        
        ContextMenuHelper.copy_as_json(data)
    
    # =========================================================================
    # Selection Methods
    # =========================================================================
    
    def get_selected_rows(self) -> List[int]:
        """
        Get list of selected row indices.
        
        Returns:
            List of unique selected row indices.
        """
        selection = self.selectionModel()
        if not selection:
            return []
        
        rows = set()
        for index in selection.selectedIndexes():
            rows.add(index.row())
        return sorted(rows)
    
    def get_selected_columns(self) -> List[int]:
        """
        Get list of selected column indices.
        
        Returns:
            List of unique selected column indices.
        """
        selection = self.selectionModel()
        if not selection:
            return []
        
        columns = set()
        for index in selection.selectedIndexes():
            columns.add(index.column())
        return sorted(columns)
    
    def get_selected_cells(self) -> List[tuple]:
        """
        Get list of selected cell coordinates.
        
        Returns:
            List of (row, column) tuples for selected cells.
        """
        selection = self.selectionModel()
        if not selection:
            return []
        
        cells = []
        for index in selection.selectedIndexes():
            cells.append((index.row(), index.column()))
        return cells
    
    def _on_selection_changed(self, selected, deselected) -> None:
        """Handle selection change."""
        rows = self.get_selected_rows()
        cols = self.get_selected_columns()
        self.selection_changed.emit(rows, cols)
        
        # Emit column_selected signal if a single column is selected
        if len(cols) == 1:
            self.column_selected.emit(cols[0])
    
    # =========================================================================
    # Copy/Paste Operations
    # =========================================================================
    
    def copy_selection(self) -> None:
        """Copy selected cells to clipboard."""
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
        
        model = self.get_model()
        if not model:
            return
        
        # Get selected indexes
        indexes = selection.selectedIndexes()
        if not indexes:
            return
        
        # Sort indexes by row and column
        indexes = sorted(indexes, key=lambda x: (x.row(), x.column()))
        
        # Build text representation
        rows_data = {}
        for index in indexes:
            row = index.row()
            col = index.column()
            value = model.data(index, Qt.DisplayRole)
            
            if row not in rows_data:
                rows_data[row] = {}
            rows_data[row][col] = str(value) if value is not None else ""
        
        # Convert to tab-separated text
        lines = []
        for row in sorted(rows_data.keys()):
            cols = rows_data[row]
            min_col = min(cols.keys())
            max_col = max(cols.keys())
            row_values = []
            for col in range(min_col, max_col + 1):
                row_values.append(cols.get(col, ""))
            lines.append("\t".join(row_values))
        
        text = "\n".join(lines)
        
        # Copy to clipboard
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
    
    def paste_to_selection(self) -> None:
        """Paste clipboard content to selected cells."""
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
        
        model = self.get_model()
        if not model:
            return
        
        # Get clipboard text
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if not text:
            return
        
        # Parse clipboard data
        lines = text.split("\n")
        paste_data = []
        for line in lines:
            if line:
                paste_data.append(line.split("\t"))
        
        if not paste_data:
            return
        
        # Get starting position
        indexes = selection.selectedIndexes()
        if not indexes:
            return
        
        start_row = min(idx.row() for idx in indexes)
        start_col = min(idx.column() for idx in indexes)
        
        # Paste data
        for row_offset, row_data in enumerate(paste_data):
            for col_offset, value in enumerate(row_data):
                row = start_row + row_offset
                col = start_col + col_offset
                
                if row < model.rowCount() and col < model.columnCount():
                    index = model.index(row, col)
                    model.setData(index, value, Qt.EditRole)
        
        self.data_modified.emit()
    
    def clear_selection(self) -> None:
        """Clear the content of selected cells."""
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
        
        model = self.get_model()
        if not model:
            return
        
        for index in selection.selectedIndexes():
            model.setData(index, "", Qt.EditRole)
        
        self.data_modified.emit()
    
    def delete_selection(self) -> None:
        """Delete selected rows."""
        rows = self.get_selected_rows()
        if rows:
            self._delete_rows(rows)
    
    # =========================================================================
    # Signal Handlers
    # =========================================================================
    
    def _on_data_changed(self, top_left: QModelIndex, bottom_right: QModelIndex, roles: List[int]) -> None:
        """Handle model data change."""
        self.data_modified.emit()
    
    def _on_layout_changed(self) -> None:
        """Handle model layout change."""
        pass
    
    # =========================================================================
    # Utility Methods
    # =========================================================================
    
    def scroll_to_row(self, row: int) -> None:
        """
        Scroll the view to show the specified row.
        
        Args:
            row: The row index to scroll to.
        """
        model = self.get_model()
        if model and 0 <= row < model.rowCount():
            index = model.index(row, 0)
            self.scrollTo(index, QAbstractItemView.PositionAtCenter)
    
    def scroll_to_column(self, column: int) -> None:
        """
        Scroll the view to show the specified column.
        
        Args:
            column: The column index to scroll to.
        """
        model = self.get_model()
        if model and 0 <= column < model.columnCount():
            index = model.index(0, column)
            self.scrollTo(index, QAbstractItemView.PositionAtCenter)
    
    def select_row(self, row: int) -> None:
        """
        Select an entire row.
        
        Args:
            row: The row index to select.
        """
        model = self.get_model()
        if model and 0 <= row < model.rowCount():
            selection = self.selectionModel()
            if selection:
                selection.select(
                    model.index(row, 0),
                    QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows
                )
    
    def select_column(self, column: int) -> None:
        """
        Select an entire column.
        
        Args:
            column: The column index to select.
        """
        model = self.get_model()
        if model and 0 <= column < model.columnCount():
            selection = self.selectionModel()
            if selection:
                selection.select(
                    model.index(0, column),
                    QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Columns
                )
    
    def get_current_cell(self) -> Optional[tuple]:
        """
        Get the current cell coordinates.
        
        Returns:
            Tuple of (row, column) or None if no cell is current.
        """
        index = self.currentIndex()
        if index.isValid():
            return (index.row(), index.column())
        return None
    
    def set_current_cell(self, row: int, column: int) -> None:
        """
        Set the current cell.
        
        Args:
            row: The row index.
            column: The column index.
        """
        model = self.get_model()
        if model:
            if 0 <= row < model.rowCount() and 0 <= column < model.columnCount():
                index = model.index(row, column)
                self.setCurrentIndex(index)