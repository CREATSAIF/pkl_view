"""
Main Window module - Primary application window.

This module provides the MainWindow class that serves as the primary
container for all UI components and coordinates user interactions.
"""

from __future__ import annotations

from typing import Optional, List

from PyQt5.QtCore import Qt, QMimeData
from PyQt5.QtGui import QKeySequence, QDragEnterEvent, QDropEvent
from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QMenuBar,
    QMenu,
    QAction,
    QMessageBox,
    QFileDialog,
    QLabel,
    QSplitter,
    QFrame,
)

from pkl_viewer.core.data_manager import DataManager
from pkl_viewer.core.query_engine import QueryEngine
from pkl_viewer.ui.widgets.toolbar import MainToolBar
from pkl_viewer.ui.widgets.status_bar import StatusBar
from pkl_viewer.ui.widgets.pagination_widget import PaginationWidget
from pkl_viewer.ui.widgets.search_widget import SearchWidget, SearchOptions
from pkl_viewer.ui.dialogs.about_dialog import AboutDialog
from pkl_viewer.ui.dialogs.add_row_dialog import AddRowDialog
from pkl_viewer.ui.dialogs.add_column_dialog import AddColumnDialog
from pkl_viewer.ui.dialogs.edit_cell_dialog import EditCellDialog
from pkl_viewer.ui.dialogs.filter_dialog import FilterDialog
from pkl_viewer.ui.dialogs.sort_dialog import SortDialog
from pkl_viewer.ui.dialogs.export_dialog import ExportDialog
from pkl_viewer.ui.dialogs.statistics_dialog import StatisticsDialog
from pkl_viewer.ui.dialogs.sql_query_dialog import SQLQueryDialog
from pkl_viewer.ui.dialogs.find_replace_dialog import FindReplaceDialog
from pkl_viewer.ui.dialogs.batch_transform_dialog import BatchTransformDialog
from pkl_viewer.ui.dialogs.help_dialog import HelpDialog, ShortcutsDialog
from pkl_viewer.ui.views.table_view import DataFrameTableView
from pkl_viewer.ui.delegates.cell_delegate import CellDelegate
from pkl_viewer.models.dataframe_model import DataFrameTableModel
from pkl_viewer.models.filter_condition import FilterGroup
from pkl_viewer.operations.crud_operations import CRUDOperations
from pkl_viewer.operations.filter_operations import FilterOperations
from pkl_viewer.operations.sort_operations import SortOperations
from pkl_viewer.operations.batch_operations import BatchOperations
from pkl_viewer.services.undo_redo_service import UndoRedoService
from pkl_viewer.services.search_service import SearchService
from pkl_viewer.services.statistics_service import StatisticsService
from pkl_viewer.ui.widgets.column_info_widget import ColumnInfoWidget
from pkl_viewer.utils.shortcuts import ShortcutManager, get_shortcut_manager


class MainWindow(QMainWindow):
    """
    Main application window for PKL Viewer.
    
    This window provides:
    - Menu bar with file, edit, view, data, tools, and help menus
    - Toolbar with common operations
    - Status bar showing file info and statistics
    - Central widget area for data display (placeholder for table view)
    - Drag and drop support for PKL files
    
    Attributes:
        data_manager: The central data manager instance.
    """
    
    # Supported file extensions for drag and drop
    SUPPORTED_EXTENSIONS = ['.pkl', '.pickle']
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the main window.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        # Get data manager instance
        self._data_manager = DataManager.instance()
        
        # Get shortcut manager instance
        self._shortcut_manager = get_shortcut_manager()
        
        # Initialize undo/redo service and CRUD operations
        self._undo_redo_service = UndoRedoService(self._data_manager)
        self._crud_operations = CRUDOperations(
            self._data_manager,
            self._undo_redo_service,
        )
        
        # Initialize filter, sort, and search services
        self._filter_operations = FilterOperations(self._data_manager)
        self._sort_operations = SortOperations(self._data_manager)
        self._search_service = SearchService(self._data_manager)
        self._statistics_service = StatisticsService(self._data_manager)
        
        # Initialize query engine and batch operations
        self._query_engine = QueryEngine(self._data_manager)
        self._batch_operations = BatchOperations(
            self._data_manager,
            self._undo_redo_service,
        )
        
        # Recent files list
        self._recent_files: List[str] = []
        self._max_recent_files = 10
        
        # Search widget visibility
        self._search_widget_visible = False
        
        # Setup UI
        self._setup_window()
        self._setup_menu_bar()
        self._setup_toolbar()
        self._setup_status_bar()
        self._setup_central_widget()
        self._setup_dock_widgets()
        self._connect_signals()
        
        # Enable drag and drop
        self.setAcceptDrops(True)
    
    def _setup_window(self) -> None:
        """Configure the main window properties."""
        self.setWindowTitle("PKL Viewer & Editor")
        self.setMinimumSize(1200, 800)
        
        # Center the window on screen
        self._center_on_screen()
    
    def _center_on_screen(self) -> None:
        """Center the window on the primary screen."""
        from PyQt5.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            window_geometry = self.frameGeometry()
            center_point = screen_geometry.center()
            window_geometry.moveCenter(center_point)
            self.move(window_geometry.topLeft())
    
    # =========================================================================
    # Menu Bar Setup
    # =========================================================================
    
    def _setup_menu_bar(self) -> None:
        """Create and configure the menu bar."""
        menubar = self.menuBar()
        
        self._create_file_menu(menubar)
        self._create_edit_menu(menubar)
        self._create_view_menu(menubar)
        self._create_data_menu(menubar)
        self._create_tools_menu(menubar)
        self._create_help_menu(menubar)
    
    def _create_file_menu(self, menubar: QMenuBar) -> None:
        """Create the File menu."""
        file_menu = menubar.addMenu("文件(&F)")
        
        # New
        self._action_new = QAction("新建(&N)", self)
        self._action_new.setShortcut(QKeySequence.New)
        self._action_new.setStatusTip("创建新的空白数据")
        self._action_new.triggered.connect(self._on_new)
        file_menu.addAction(self._action_new)
        
        # Open
        self._action_open = QAction("打开(&O)...", self)
        self._action_open.setShortcut(QKeySequence.Open)
        self._action_open.setStatusTip("打开PKL文件")
        self._action_open.triggered.connect(self._on_open)
        file_menu.addAction(self._action_open)
        
        # Save
        self._action_save = QAction("保存(&S)", self)
        self._action_save.setShortcut(QKeySequence.Save)
        self._action_save.setStatusTip("保存当前文件")
        self._action_save.triggered.connect(self._on_save)
        file_menu.addAction(self._action_save)
        
        # Save As
        self._action_save_as = QAction("另存为(&A)...", self)
        self._action_save_as.setShortcut(QKeySequence.SaveAs)
        self._action_save_as.setStatusTip("将文件另存为")
        self._action_save_as.triggered.connect(self._on_save_as)
        file_menu.addAction(self._action_save_as)
        
        file_menu.addSeparator()
        
        # Recent Files submenu
        self._recent_menu = file_menu.addMenu("最近打开(&R)")
        self._update_recent_files_menu()
        
        file_menu.addSeparator()
        
        # Export submenu
        export_menu = file_menu.addMenu("导出(&E)")
        
        self._action_export_csv = QAction("导出为 CSV...", self)
        self._action_export_csv.setStatusTip("导出数据为CSV格式")
        self._action_export_csv.triggered.connect(self._on_export_csv)
        export_menu.addAction(self._action_export_csv)
        
        self._action_export_excel = QAction("导出为 Excel...", self)
        self._action_export_excel.setStatusTip("导出数据为Excel格式")
        self._action_export_excel.triggered.connect(self._on_export_excel)
        export_menu.addAction(self._action_export_excel)
        
        self._action_export_json = QAction("导出为 JSON...", self)
        self._action_export_json.setStatusTip("导出数据为JSON格式")
        self._action_export_json.triggered.connect(self._on_export_json)
        export_menu.addAction(self._action_export_json)
        
        export_menu.addSeparator()
        
        self._action_export_dialog = QAction("导出向导...", self)
        self._action_export_dialog.setStatusTip("打开导出向导，支持更多格式和选项")
        self._action_export_dialog.triggered.connect(self._on_export_dialog)
        export_menu.addAction(self._action_export_dialog)
        
        file_menu.addSeparator()
        
        # Exit
        self._action_exit = QAction("退出(&X)", self)
        self._action_exit.setShortcut(QKeySequence.Quit)
        self._action_exit.setStatusTip("退出应用程序")
        self._action_exit.triggered.connect(self.close)
        file_menu.addAction(self._action_exit)
    
    def _create_edit_menu(self, menubar: QMenuBar) -> None:
        """Create the Edit menu."""
        edit_menu = menubar.addMenu("编辑(&E)")
        
        # Undo
        self._action_undo = QAction("撤销(&U)", self)
        self._action_undo.setShortcut(QKeySequence.Undo)
        self._action_undo.setStatusTip("撤销上一步操作")
        self._action_undo.triggered.connect(self._on_undo)
        edit_menu.addAction(self._action_undo)
        
        # Redo
        self._action_redo = QAction("重做(&R)", self)
        self._action_redo.setShortcut(QKeySequence.Redo)
        self._action_redo.setStatusTip("重做上一步撤销的操作")
        self._action_redo.triggered.connect(self._on_redo)
        edit_menu.addAction(self._action_redo)
        
        edit_menu.addSeparator()
        
        # Cut
        self._action_cut = QAction("剪切(&T)", self)
        self._action_cut.setShortcut(QKeySequence.Cut)
        self._action_cut.setStatusTip("剪切选中内容")
        self._action_cut.triggered.connect(self._on_cut)
        edit_menu.addAction(self._action_cut)
        
        # Copy
        self._action_copy = QAction("复制(&C)", self)
        self._action_copy.setShortcut(QKeySequence.Copy)
        self._action_copy.setStatusTip("复制选中内容")
        self._action_copy.triggered.connect(self._on_copy)
        edit_menu.addAction(self._action_copy)
        
        # Paste
        self._action_paste = QAction("粘贴(&P)", self)
        self._action_paste.setShortcut(QKeySequence.Paste)
        self._action_paste.setStatusTip("粘贴剪贴板内容")
        self._action_paste.triggered.connect(self._on_paste)
        edit_menu.addAction(self._action_paste)
        
        # Delete
        self._action_delete = QAction("删除(&D)", self)
        self._action_delete.setShortcut(QKeySequence.Delete)
        self._action_delete.setStatusTip("删除选中内容")
        self._action_delete.triggered.connect(self._on_delete)
        edit_menu.addAction(self._action_delete)
        
        edit_menu.addSeparator()
        
        # Select All
        self._action_select_all = QAction("全选(&A)", self)
        self._action_select_all.setShortcut(QKeySequence.SelectAll)
        self._action_select_all.setStatusTip("选择所有内容")
        self._action_select_all.triggered.connect(self._on_select_all)
        edit_menu.addAction(self._action_select_all)
        
        edit_menu.addSeparator()
        
        # Find & Replace
        self._action_find_replace = QAction("查找替换(&F)...", self)
        self._action_find_replace.setShortcut(QKeySequence("Ctrl+H"))
        self._action_find_replace.setStatusTip("查找和替换数据")
        self._action_find_replace.triggered.connect(self._on_find_replace)
        edit_menu.addAction(self._action_find_replace)
    
    def _create_view_menu(self, menubar: QMenuBar) -> None:
        """Create the View menu."""
        view_menu = menubar.addMenu("视图(&V)")
        
        # Refresh
        self._action_refresh = QAction("刷新(&R)", self)
        self._action_refresh.setShortcut(QKeySequence.Refresh)
        self._action_refresh.setStatusTip("刷新数据显示")
        self._action_refresh.triggered.connect(self._on_refresh)
        view_menu.addAction(self._action_refresh)
        
        view_menu.addSeparator()
        
        # Statistics
        self._action_statistics = QAction("数据统计(&S)...", self)
        self._action_statistics.setStatusTip("显示数据统计信息")
        self._action_statistics.triggered.connect(self._on_statistics)
        view_menu.addAction(self._action_statistics)
        
        # Column Statistics
        self._action_column_stats = QAction("列统计(&C)...", self)
        self._action_column_stats.setStatusTip("显示列统计信息")
        self._action_column_stats.triggered.connect(self._on_column_stats)
        view_menu.addAction(self._action_column_stats)
        
        # Data Type Info
        self._action_dtype_info = QAction("数据类型信息(&D)...", self)
        self._action_dtype_info.setStatusTip("显示数据类型信息")
        self._action_dtype_info.triggered.connect(self._on_dtype_info)
        view_menu.addAction(self._action_dtype_info)
        
        view_menu.addSeparator()
        
        # Column Info Panel
        self._action_column_info_panel = QAction("列信息面板(&I)", self)
        self._action_column_info_panel.setStatusTip("显示/隐藏列信息面板")
        self._action_column_info_panel.setCheckable(True)
        self._action_column_info_panel.setChecked(False)
        self._action_column_info_panel.triggered.connect(self._on_toggle_column_info_panel)
        view_menu.addAction(self._action_column_info_panel)
    
    def _create_data_menu(self, menubar: QMenuBar) -> None:
        """Create the Data menu."""
        data_menu = menubar.addMenu("数据(&D)")
        
        # Add Row
        self._action_add_row = QAction("添加行(&R)...", self)
        self._action_add_row.setShortcut(QKeySequence("Ctrl+Shift+R"))
        self._action_add_row.setStatusTip("添加新行")
        self._action_add_row.triggered.connect(self._on_add_row)
        data_menu.addAction(self._action_add_row)
        
        # Delete Row
        self._action_delete_row = QAction("删除行(&D)", self)
        self._action_delete_row.setStatusTip("删除选中行")
        self._action_delete_row.triggered.connect(self._on_delete_row)
        data_menu.addAction(self._action_delete_row)
        
        data_menu.addSeparator()
        
        # Add Column
        self._action_add_column = QAction("添加列(&C)...", self)
        self._action_add_column.setShortcut(QKeySequence("Ctrl+Shift+C"))
        self._action_add_column.setStatusTip("添加新列")
        self._action_add_column.triggered.connect(self._on_add_column)
        data_menu.addAction(self._action_add_column)
        
        # Delete Column
        self._action_delete_column = QAction("删除列(&L)", self)
        self._action_delete_column.setStatusTip("删除选中列")
        self._action_delete_column.triggered.connect(self._on_delete_column)
        data_menu.addAction(self._action_delete_column)
        
        data_menu.addSeparator()
        
        # Sort
        self._action_sort = QAction("排序(&S)...", self)
        self._action_sort.setStatusTip("对数据进行排序")
        self._action_sort.triggered.connect(self._on_sort)
        data_menu.addAction(self._action_sort)
        
        # Filter
        self._action_filter = QAction("过滤(&F)...", self)
        self._action_filter.setShortcut(QKeySequence("Ctrl+F"))
        self._action_filter.setStatusTip("设置数据过滤条件")
        self._action_filter.triggered.connect(self._on_filter)
        data_menu.addAction(self._action_filter)
        
        # Clear Filter
        self._action_clear_filter = QAction("清除过滤(&E)", self)
        self._action_clear_filter.setStatusTip("清除所有过滤条件")
        self._action_clear_filter.triggered.connect(self._on_clear_filter)
        data_menu.addAction(self._action_clear_filter)
    
    def _create_tools_menu(self, menubar: QMenuBar) -> None:
        """Create the Tools menu."""
        tools_menu = menubar.addMenu("工具(&T)")
        
        # SQL Query
        self._action_sql_query = QAction("SQL 查询(&Q)...", self)
        self._action_sql_query.setShortcut(QKeySequence("Ctrl+Q"))
        self._action_sql_query.setStatusTip("使用SQL查询数据")
        self._action_sql_query.triggered.connect(self._on_sql_query)
        tools_menu.addAction(self._action_sql_query)
        
        tools_menu.addSeparator()
        
        # Batch Operations
        self._action_batch_ops = QAction("批量操作(&B)...", self)
        self._action_batch_ops.setStatusTip("执行批量数据操作")
        self._action_batch_ops.triggered.connect(self._on_batch_operations)
        tools_menu.addAction(self._action_batch_ops)
    
    def _create_help_menu(self, menubar: QMenuBar) -> None:
        """Create the Help menu."""
        help_menu = menubar.addMenu("帮助(&H)")
        
        # Help Documentation
        self._action_help = QAction("帮助文档(&H)", self)
        self._action_help.setShortcut(QKeySequence.HelpContents)
        self._action_help.setStatusTip("查看帮助文档")
        self._action_help.triggered.connect(self._on_help)
        help_menu.addAction(self._action_help)
        
        # Keyboard Shortcuts
        self._action_shortcuts = QAction("快捷键列表(&K)", self)
        self._action_shortcuts.setShortcut(QKeySequence("Ctrl+/"))
        self._action_shortcuts.setStatusTip("查看键盘快捷键")
        self._action_shortcuts.triggered.connect(self._on_shortcuts)
        help_menu.addAction(self._action_shortcuts)
        
        help_menu.addSeparator()
        
        # About
        self._action_about = QAction("关于(&A)...", self)
        self._action_about.setStatusTip("关于PKL Viewer")
        self._action_about.triggered.connect(self._on_about)
        help_menu.addAction(self._action_about)
    
    def _update_recent_files_menu(self) -> None:
        """Update the recent files submenu."""
        self._recent_menu.clear()
        
        if not self._recent_files:
            action = self._recent_menu.addAction("(无最近文件)")
            action.setEnabled(False)
            return
        
        for i, file_path in enumerate(self._recent_files):
            action = self._recent_menu.addAction(f"&{i + 1}. {file_path}")
            action.setData(file_path)
            action.triggered.connect(lambda checked, path=file_path: self._open_file(path))
        
        self._recent_menu.addSeparator()
        clear_action = self._recent_menu.addAction("清除最近文件列表")
        clear_action.triggered.connect(self._clear_recent_files)
    
    def _add_to_recent_files(self, file_path: str) -> None:
        """Add a file to the recent files list."""
        if file_path in self._recent_files:
            self._recent_files.remove(file_path)
        self._recent_files.insert(0, file_path)
        
        # Keep only max recent files
        self._recent_files = self._recent_files[:self._max_recent_files]
        self._update_recent_files_menu()
    
    def _clear_recent_files(self) -> None:
        """Clear the recent files list."""
        self._recent_files.clear()
        self._update_recent_files_menu()
    
    # =========================================================================
    # Toolbar Setup
    # =========================================================================
    
    def _setup_toolbar(self) -> None:
        """Create and configure the toolbar."""
        self._toolbar = MainToolBar(self)
        self.addToolBar(self._toolbar)
        
        # Connect toolbar signals
        self._toolbar.new_requested.connect(self._on_new)
        self._toolbar.open_requested.connect(self._on_open)
        self._toolbar.save_requested.connect(self._on_save)
        self._toolbar.undo_requested.connect(self._on_undo)
        self._toolbar.redo_requested.connect(self._on_redo)
        self._toolbar.add_row_requested.connect(self._on_add_row)
        self._toolbar.delete_row_requested.connect(self._on_delete_row)
        self._toolbar.search_requested.connect(self._on_search)
        self._toolbar.refresh_requested.connect(self._on_refresh)
    
    # =========================================================================
    # Status Bar Setup
    # =========================================================================
    
    def _setup_status_bar(self) -> None:
        """Create and configure the status bar."""
        self._status_bar = StatusBar(self)
        self.setStatusBar(self._status_bar)
    
    # =========================================================================
    # Central Widget Setup
    # =========================================================================
    
    def _setup_central_widget(self) -> None:
        """Setup the central widget area with table view."""
        # Create central widget
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Create search widget (initially hidden)
        self._search_widget = SearchWidget(parent=self)
        self._search_widget.setVisible(False)
        self._connect_search_signals()
        layout.addWidget(self._search_widget)
        
        # Create filter/sort info bar
        self._filter_sort_bar = self._create_filter_sort_bar()
        self._filter_sort_bar.setVisible(False)
        layout.addWidget(self._filter_sort_bar)
        
        # Create the table view
        self._table_view = DataFrameTableView(self)
        
        # Create the table model
        self._table_model = DataFrameTableModel(parent=self)
        
        # Create and set the cell delegate
        self._cell_delegate = CellDelegate(self._table_view)
        self._table_view.setItemDelegate(self._cell_delegate)
        
        # Set the model to the view
        self._table_view.setModel(self._table_model)
        
        # Connect table view signals
        self._connect_table_view_signals()
        
        # Add table view to layout
        layout.addWidget(self._table_view)
        
        # Create and add pagination widget
        self._pagination_widget = PaginationWidget(self)
        self._connect_pagination_signals()
        layout.addWidget(self._pagination_widget)
        
        self.setCentralWidget(central_widget)
    
    def _create_filter_sort_bar(self) -> QFrame:
        """Create the filter/sort info bar."""
        bar = QFrame()
        bar.setFrameStyle(QFrame.StyledPanel)
        bar.setStyleSheet("""
            QFrame {
                background-color: #e7f3ff;
                border: 1px solid #b8daff;
                border-radius: 4px;
                padding: 4px;
            }
        """)
        
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(16)
        
        # Filter info label
        self._filter_info_label = QLabel("过滤: 无")
        self._filter_info_label.setStyleSheet("color: #004085;")
        layout.addWidget(self._filter_info_label)
        
        # Sort info label
        self._sort_info_label = QLabel("排序: 无")
        self._sort_info_label.setStyleSheet("color: #004085;")
        layout.addWidget(self._sort_info_label)
        
        layout.addStretch()
        
        # Clear filter button
        from PyQt5.QtWidgets import QPushButton
        self._clear_filter_btn = QPushButton("清除过滤")
        self._clear_filter_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 4px 12px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        self._clear_filter_btn.clicked.connect(self._on_clear_filter)
        self._clear_filter_btn.setVisible(False)
        layout.addWidget(self._clear_filter_btn)
        
        # Clear sort button
        self._clear_sort_btn = QPushButton("清除排序")
        self._clear_sort_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 4px 12px;
            }
            QPushButton:hover {
                background-color: #1e7e34;
            }
        """)
        self._clear_sort_btn.clicked.connect(self._on_clear_sort)
        self._clear_sort_btn.setVisible(False)
        layout.addWidget(self._clear_sort_btn)
        
        return bar
    
    def _connect_search_signals(self) -> None:
        """Connect search widget signals."""
        self._search_widget.search_requested.connect(self._on_search_requested)
        self._search_widget.next_match.connect(self._on_search_next)
        self._search_widget.previous_match.connect(self._on_search_previous)
        self._search_widget.clear_search.connect(self._on_search_clear)
    
    def _connect_pagination_signals(self) -> None:
        """Connect pagination widget signals."""
        # Pagination widget signals
        self._pagination_widget.page_changed.connect(self._on_pagination_page_changed)
        self._pagination_widget.page_size_changed.connect(self._on_pagination_size_changed)
        
        # Model pagination signals
        self._table_model.page_changed.connect(self._on_model_page_changed)
        self._table_model.page_size_changed.connect(self._on_model_page_size_changed)
    
    def _on_pagination_page_changed(self, page: int) -> None:
        """Handle page change from pagination widget."""
        self._table_model.set_page(page)
        self._data_manager.set_page(page)
    
    def _on_pagination_size_changed(self, size: int) -> None:
        """Handle page size change from pagination widget."""
        self._table_model.set_page_size(size)
        self._data_manager.set_page_size(size)
    
    def _on_model_page_changed(self, current_page: int, total_pages: int) -> None:
        """Handle page change from model."""
        self._pagination_widget.set_page_info(
            current_page,
            total_pages,
            self._table_model.total_rows
        )
    
    def _on_model_page_size_changed(self, size: int) -> None:
        """Handle page size change from model."""
        self._pagination_widget.set_page_size(size)
    
    def _connect_table_view_signals(self) -> None:
        """Connect table view signals to main window slots."""
        # Selection changed
        self._table_view.selection_changed.connect(self._on_table_selection_changed)
        
        # Data modified
        self._table_view.data_modified.connect(self._on_table_data_modified)
        
        # Sort requested
        self._table_view.sort_requested.connect(self._on_table_sort_requested)
        
        # Row operations
        self._table_view.row_insert_requested.connect(self._on_table_row_insert)
        self._table_view.row_delete_requested.connect(self._on_table_row_delete)
    
    def _on_table_selection_changed(self, rows: list, cols: list) -> None:
        """Handle table selection change."""
        # Update status bar with selection info
        if rows and cols:
            self._status_bar.update_selection_info(len(rows), len(cols))
        else:
            self._status_bar.clear_selection_info()
    
    def _on_table_data_modified(self) -> None:
        """Handle table data modification."""
        self._data_manager._set_modified(True)
    
    def _on_table_sort_requested(self, column: int, order: Qt.SortOrder) -> None:
        """Handle table sort request."""
        # Sorting is handled by the model, just log or update UI if needed
        pass
    
    def _on_table_row_insert(self, position: int) -> None:
        """Handle row insertion request."""
        if self._table_model.insert_row(position):
            self._data_manager._set_modified(True)
            self._on_data_changed()
    
    def _on_table_row_delete(self, rows: list) -> None:
        """Handle row deletion request."""
        if self._table_model.delete_rows(rows):
            self._data_manager._set_modified(True)
            self._on_data_changed()
    
    # =========================================================================
    # Signal Connections
    # =========================================================================
    
    def _connect_signals(self) -> None:
        """Connect DataManager signals to UI updates."""
        self._data_manager.file_loaded.connect(self._on_file_loaded)
        self._data_manager.file_saved.connect(self._on_file_saved)
        self._data_manager.modified_changed.connect(self._on_modified_changed)
        self._data_manager.error_occurred.connect(self._on_error)
        self._data_manager.data_changed.connect(self._on_data_changed)
        
        # Connect model signals
        self._table_model.cell_edited.connect(self._on_cell_edited)
    
    def _on_cell_edited(self, row: int, column: str, old_value, new_value) -> None:
        """Handle cell edit from the model."""
        self._data_manager._set_modified(True)
    
    # =========================================================================
    # Drag and Drop Support
    # =========================================================================
    
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        """Handle drag enter events for file drops."""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                if url.isLocalFile():
                    file_path = url.toLocalFile()
                    if any(file_path.lower().endswith(ext) for ext in self.SUPPORTED_EXTENSIONS):
                        event.acceptProposedAction()
                        return
        event.ignore()
    
    def dropEvent(self, event: QDropEvent) -> None:
        """Handle drop events for file drops."""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                if url.isLocalFile():
                    file_path = url.toLocalFile()
                    if any(file_path.lower().endswith(ext) for ext in self.SUPPORTED_EXTENSIONS):
                        self._open_file(file_path)
                        event.acceptProposedAction()
                        return
        event.ignore()
    
    # =========================================================================
    # File Operations Slots
    # =========================================================================
    
    def _on_new(self) -> None:
        """Handle new file action."""
        if self._check_unsaved_changes():
            self._data_manager.close_file()
            self._update_window_title()
    
    def _on_open(self) -> None:
        """Handle open file action."""
        if not self._check_unsaved_changes():
            return
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开PKL文件",
            "",
            "Pickle文件 (*.pkl *.pickle);;所有文件 (*.*)"
        )
        
        if file_path:
            self._open_file(file_path)
    
    def _open_file(self, file_path: str) -> None:
        """Open a specific file."""
        if self._data_manager.load_file(file_path):
            self._add_to_recent_files(file_path)
    
    def _on_save(self) -> None:
        """Handle save file action."""
        if self._data_manager._file_path:
            self._data_manager.save_file()
        else:
            self._on_save_as()
    
    def _on_save_as(self) -> None:
        """Handle save as action."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存PKL文件",
            "",
            "Pickle文件 (*.pkl);;压缩Pickle文件 (*.pkl.gz);;所有文件 (*.*)"
        )
        
        if file_path:
            compression = "gzip" if file_path.endswith('.gz') else "infer"
            self._data_manager.save_file(file_path, compression)
    
    def _on_export_csv(self) -> None:
        """Handle export to CSV action."""
        self._quick_export("csv")
    
    def _on_export_excel(self) -> None:
        """Handle export to Excel action."""
        self._quick_export("excel")
    
    def _on_export_json(self) -> None:
        """Handle export to JSON action."""
        self._quick_export("json")
    
    def _quick_export(self, format_type: str) -> None:
        """Quick export to a specific format."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        from pkl_viewer.core.export_manager import (
            ExportManager, ExportConfig, ExportFormat
        )
        
        format_map = {
            "csv": (ExportFormat.CSV, "CSV文件 (*.csv)", ".csv"),
            "excel": (ExportFormat.EXCEL, "Excel文件 (*.xlsx)", ".xlsx"),
            "json": (ExportFormat.JSON, "JSON文件 (*.json)", ".json"),
        }
        
        if format_type not in format_map:
            return
        
        export_format, file_filter, default_ext = format_map[format_type]
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            f"导出为 {format_type.upper()}",
            f"export{default_ext}",
            file_filter,
        )
        
        if not file_path:
            return
        
        try:
            export_manager = ExportManager()
            config = ExportConfig(
                format=export_format,
                file_path=file_path,
            )
            export_manager.export(df, config)
            QMessageBox.information(
                self,
                "导出成功",
                f"数据已成功导出到:\n{file_path}",
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "导出失败",
                f"导出失败: {str(e)}",
            )
    
    def _on_export_dialog(self) -> None:
        """Handle export dialog action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        # Get selected rows if any
        selected_rows = self._table_view.get_selected_rows()
        
        dialog = ExportDialog(self._data_manager, selected_rows, self)
        dialog.exec_()
    
    # =========================================================================
    # Edit Operations Slots
    # =========================================================================
    
    def _on_undo(self) -> None:
        """Handle undo action."""
        if self._crud_operations.can_undo():
            self._crud_operations.undo()
            self._on_data_changed()
    
    def _on_redo(self) -> None:
        """Handle redo action."""
        if self._crud_operations.can_redo():
            self._crud_operations.redo()
            self._on_data_changed()
    
    def _on_cut(self) -> None:
        """Handle cut action."""
        self._table_view.copy_selection()
        self._table_view.clear_selection()

    def _on_copy(self) -> None:
        """Handle copy action."""
        self._table_view.copy_selection()

    def _on_paste(self) -> None:
        """Handle paste action."""
        self._table_view.paste_to_selection()

    def _on_delete(self) -> None:
        """Handle delete action."""
        self._table_view.delete_selection()
    
    def _on_select_all(self) -> None:
        """Handle select all action."""
        self._table_view.selectAll()
    
    def _on_find_replace(self) -> None:
        """Handle find and replace action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        dialog = FindReplaceDialog(
            self._data_manager,
            self._undo_redo_service,
            self,
        )
        
        # Connect signals
        dialog.navigate_to_match.connect(self._navigate_to_cell)
        dialog.replace_requested.connect(self._on_replace_completed)
        
        dialog.exec_()
    
    def _navigate_to_cell(self, row: int, column: str) -> None:
        """Navigate to a specific cell in the table view."""
        df = self._table_model.get_display_dataframe()
        if df is None:
            return
        
        try:
            # Find the display row index
            if row in df.index:
                display_row = df.index.get_loc(row)
            else:
                return
            
            # Find column index
            col_idx = list(df.columns).index(column)
            
            # Calculate which page the cell is on
            page_size = self._table_model.page_size
            page = (display_row // page_size) + 1
            
            # Navigate to page if needed
            if page != self._table_model.current_page:
                self._table_model.set_page(page)
            
            # Calculate row within page
            row_in_page = display_row % page_size
            
            # Select the cell
            index = self._table_model.index(row_in_page, col_idx)
            self._table_view.setCurrentIndex(index)
            self._table_view.scrollTo(index)
        except (ValueError, KeyError):
            pass
    
    def _on_replace_completed(self, find: str, replace: str, options: dict) -> None:
        """Handle replace completed from find/replace dialog."""
        self._on_data_changed()
    
    # =========================================================================
    # View Operations Slots
    # =========================================================================
    
    def _on_refresh(self) -> None:
        """Handle refresh action."""
        self._data_manager.data_changed.emit()
    
    def _on_statistics(self) -> None:
        """Handle statistics action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        dialog = StatisticsDialog(self._data_manager, self)
        dialog.exec_()
    
    def _on_column_stats(self) -> None:
        """Handle column statistics action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        # Show statistics dialog focused on column stats
        dialog = StatisticsDialog(self._data_manager, self)
        dialog.exec_()
    
    def _on_dtype_info(self) -> None:
        """Handle data type info action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        # Show statistics dialog focused on data types
        dialog = StatisticsDialog(self._data_manager, self)
        dialog.exec_()
    
    def _on_toggle_column_info_panel(self, checked: bool) -> None:
        """Handle toggle column info panel action."""
        if hasattr(self, '_column_info_widget'):
            self._column_info_widget.setVisible(checked)
    
    # =========================================================================
    # Data Operations Slots
    # =========================================================================
    
    def _on_add_row(self) -> None:
        """Handle add row action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        # Get current selection to determine insert position
        current_cell = self._table_view.get_current_cell()
        current_row = current_cell[0] if current_cell else None
        
        # Show add row dialog
        dialog = AddRowDialog(self._data_manager, current_row, self)
        dialog.row_added.connect(self._handle_row_added)
        dialog.rows_added.connect(self._handle_rows_added)
        dialog.exec_()
    
    def _handle_row_added(self, row_data: dict, position: int) -> None:
        """Handle single row addition from dialog."""
        if self._crud_operations.add_row(row_data, position):
            self._on_data_changed()
            self._update_pagination_info()
            # Select the new row
            self._table_view.select_row(position)
    
    def _handle_rows_added(self, rows_data: list, start_position: int) -> None:
        """Handle multiple rows addition from dialog."""
        if self._crud_operations.add_rows(rows_data, start_position):
            self._on_data_changed()
            self._update_pagination_info()

    def _on_delete_row(self) -> None:
        """Handle delete row action."""
        rows = self._table_view.get_selected_rows()
        if not rows:
            QMessageBox.information(self, "提示", "请先选择要删除的行")
            return
        
        # Confirm deletion
        count = len(rows)
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除选中的 {count} 行数据吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self._crud_operations.delete_rows(rows):
                self._on_data_changed()
                self._update_pagination_info()
    
    def _on_add_column(self) -> None:
        """Handle add column action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        # Show add column dialog
        dialog = AddColumnDialog(self._data_manager, self)
        dialog.column_added.connect(self._handle_column_added)
        dialog.exec_()
    
    def _handle_column_added(self, name: str, dtype: str, default_value, position: int) -> None:
        """Handle column addition from dialog."""
        pos = position if position >= 0 else None
        if self._crud_operations.add_column(name, dtype, default_value, pos):
            self._on_data_changed()
    
    def _on_delete_column(self) -> None:
        """Handle delete column action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        # Get selected column
        selected_cols = self._table_view.get_selected_columns()
        if not selected_cols:
            QMessageBox.information(self, "提示", "请先选择要删除的列")
            return
        
        # Get column name
        col_index = selected_cols[0]
        if col_index >= len(df.columns):
            return
        
        column_name = str(df.columns[col_index])
        
        # Confirm deletion
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除列 '{column_name}' 吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self._crud_operations.delete_column(column_name):
                self._on_data_changed()
    
    def _on_sort(self) -> None:
        """Handle sort action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        dialog = SortDialog(self._data_manager, self)
        dialog.sort_applied.connect(self._handle_sort_applied)
        dialog.sort_cleared.connect(self._on_clear_sort)
        
        # Load current sort conditions
        current_conditions = self._table_model.get_sort_conditions()
        if current_conditions:
            from pkl_viewer.ui.dialogs.sort_dialog import SortCondition, SortDirection
            conditions = [
                SortCondition(col, SortDirection(direction))
                for col, direction in current_conditions
            ]
            dialog.set_sort_conditions(conditions)
        
        dialog.exec_()
    
    def _handle_sort_applied(self, sort_list: list) -> None:
        """Handle sort applied from dialog."""
        if sort_list:
            self._table_model.set_sort_conditions(sort_list)
            self._update_filter_sort_bar()
        else:
            self._on_clear_sort()
    
    def _on_clear_sort(self) -> None:
        """Handle clear sort action."""
        self._table_model.clear_sort()
        self._update_filter_sort_bar()
    
    def _on_filter(self) -> None:
        """Handle filter action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        dialog = FilterDialog(self._data_manager, self)
        dialog.filter_applied.connect(self._handle_filter_applied)
        dialog.filter_cleared.connect(self._on_clear_filter)
        
        # Load current filter group
        current_filter = self._table_model.get_filter_group()
        if current_filter:
            dialog.set_filter_group(current_filter)
        
        dialog.exec_()
    
    def _handle_filter_applied(self, filter_group: FilterGroup) -> None:
        """Handle filter applied from dialog."""
        if filter_group and not filter_group.is_empty():
            self._table_model.set_filter(filter_group)
            self._update_filter_sort_bar()
        else:
            self._on_clear_filter()
    
    def _on_clear_filter(self) -> None:
        """Handle clear filter action."""
        self._table_model.clear_filter()
        self._search_service.clear_search()
        self._update_filter_sort_bar()
    
    def _update_filter_sort_bar(self) -> None:
        """Update the filter/sort info bar."""
        is_filtered = self._table_model.is_filtered()
        is_sorted = self._table_model.is_sorted()
        
        # Update filter info
        if is_filtered:
            filtered_count = self._table_model.get_filtered_count()
            total_count = len(self._data_manager.get_dataframe()) if self._data_manager.get_dataframe() is not None else 0
            self._filter_info_label.setText(f"过滤: {filtered_count}/{total_count} 行")
            self._clear_filter_btn.setVisible(True)
        else:
            self._filter_info_label.setText("过滤: 无")
            self._clear_filter_btn.setVisible(False)
        
        # Update sort info
        if is_sorted:
            sort_conditions = self._table_model.get_sort_conditions()
            sort_text = ", ".join([
                f"{col} {'↑' if d == 'asc' else '↓'}"
                for col, d in sort_conditions
            ])
            self._sort_info_label.setText(f"排序: {sort_text}")
            self._clear_sort_btn.setVisible(True)
        else:
            self._sort_info_label.setText("排序: 无")
            self._clear_sort_btn.setVisible(False)
        
        # Show/hide the bar
        self._filter_sort_bar.setVisible(is_filtered or is_sorted)
    
    # =========================================================================
    # Tools Operations Slots
    # =========================================================================
    
    def _on_sql_query(self) -> None:
        """Handle SQL query action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        dialog = SQLQueryDialog(
            self._query_engine,
            self._data_manager,
            self,
        )
        
        # Connect signals
        dialog.query_executed.connect(self._on_query_executed)
        dialog.apply_as_filter.connect(self._on_apply_query_as_filter)
        
        dialog.exec_()
    
    def _on_query_executed(self, result_df) -> None:
        """Handle query executed from SQL dialog."""
        # Query results are displayed in the dialog
        pass
    
    def _on_apply_query_as_filter(self, result_df) -> None:
        """Handle apply query result as filter."""
        if result_df is None or result_df.empty:
            return
        
        # Get the indices from the result
        result_indices = set(result_df.index)
        
        # Create a filter that matches these indices
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        # Create a mask for the filter
        mask = df.index.isin(result_indices)
        
        # Apply the filter through the table model
        self._table_model.set_index_filter(mask)
        self._update_filter_sort_bar()
        
        QMessageBox.information(
            self,
            "过滤已应用",
            f"已将查询结果 ({len(result_df)} 行) 应用为过滤器"
        )
    
    def _on_batch_operations(self) -> None:
        """Handle batch operations action."""
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.information(self, "提示", "请先加载数据文件")
            return
        
        dialog = BatchTransformDialog(
            self._data_manager,
            self._batch_operations,
            self,
        )
        
        # Connect signals
        dialog.transform_applied.connect(self._on_transform_applied)
        
        dialog.exec_()
    
    def _on_transform_applied(self) -> None:
        """Handle transform applied from batch dialog."""
        self._on_data_changed()
        self._update_pagination_info()
    
    # =========================================================================
    # Help Operations Slots
    # =========================================================================
    
    def _on_help(self) -> None:
        """Handle help action."""
        dialog = HelpDialog(self)
        dialog.exec_()
    
    def _on_shortcuts(self) -> None:
        """Handle shortcuts action."""
        dialog = ShortcutsDialog(self)
        dialog.exec_()
    
    def _on_about(self) -> None:
        """Handle about action."""
        dialog = AboutDialog(self)
        dialog.exec_()
    
    # =========================================================================
    # Search Slots
    # =========================================================================
    
    def _on_search(self, text: str) -> None:
        """Handle search action from toolbar - toggle search widget."""
        self._toggle_search_widget()
        if text:
            self._search_widget.set_search_query(text)
    
    def _toggle_search_widget(self) -> None:
        """Toggle search widget visibility."""
        self._search_widget_visible = not self._search_widget_visible
        self._search_widget.setVisible(self._search_widget_visible)
        
        if self._search_widget_visible:
            # Update columns in search widget
            df = self._data_manager.get_dataframe()
            if df is not None:
                self._search_widget.set_columns(list(df.columns.astype(str)))
            self._search_widget.focus_search()
        else:
            self._search_widget.clear()
            self._search_service.clear_search()
            self._table_model.clear_search_matches()
    
    def _on_search_requested(self, query: str, options: SearchOptions) -> None:
        """Handle search request from search widget."""
        if not query:
            self._on_search_clear()
            return
        
        try:
            # Convert SearchOptions from widget to service format
            from pkl_viewer.services.search_service import SearchOptions as ServiceSearchOptions
            service_options = ServiceSearchOptions(
                case_sensitive=options.case_sensitive,
                whole_word=options.whole_word,
                regex=options.regex,
                search_columns=options.search_columns,
            )
            
            # Perform search
            matches = self._search_service.search(query, service_options)
            
            # Update search widget with match info
            match_count = self._search_service.get_match_count()
            current_index = self._search_service.get_current_match_index()
            self._search_widget.set_match_info(current_index, match_count)
            
            # Update table model with match mask for highlighting
            match_mask = self._search_service.get_match_mask()
            self._table_model.set_search_matches(match_mask)
            
            # Navigate to first match
            if matches:
                self._navigate_to_current_match()
        except Exception as e:
            QMessageBox.warning(self, "搜索错误", f"搜索时发生错误: {str(e)}")
    
    def _on_search_next(self) -> None:
        """Handle next match navigation."""
        match = self._search_service.find_next()
        if match:
            self._search_widget.set_match_info(
                self._search_service.get_current_match_index(),
                self._search_service.get_match_count()
            )
            self._navigate_to_current_match()
    
    def _on_search_previous(self) -> None:
        """Handle previous match navigation."""
        match = self._search_service.find_previous()
        if match:
            self._search_widget.set_match_info(
                self._search_service.get_current_match_index(),
                self._search_service.get_match_count()
            )
            self._navigate_to_current_match()
    
    def _on_search_clear(self) -> None:
        """Handle search clear."""
        self._search_service.clear_search()
        self._table_model.clear_search_matches()
        self._search_widget.set_match_info(0, 0)
    
    def _navigate_to_current_match(self) -> None:
        """Navigate table view to current search match."""
        match = self._search_service.get_current_match()
        if match is None:
            return
        
        # Find the row in the display dataframe
        df = self._table_model.get_display_dataframe()
        if df is None:
            return
        
        try:
            # Find the display row index
            if match.row in df.index:
                display_row = df.index.get_loc(match.row)
            else:
                # Row might be filtered out
                return
            
            # Find column index
            col_idx = list(df.columns).index(match.column)
            
            # Calculate which page the match is on
            page_size = self._table_model.page_size
            page = (display_row // page_size) + 1
            
            # Navigate to page if needed
            if page != self._table_model.current_page:
                self._table_model.set_page(page)
            
            # Calculate row within page
            row_in_page = display_row % page_size
            
            # Select the cell
            index = self._table_model.index(row_in_page, col_idx)
            self._table_view.setCurrentIndex(index)
            self._table_view.scrollTo(index)
        except (ValueError, KeyError):
            pass
    
    # =========================================================================
    # DataManager Signal Handlers
    # =========================================================================
    
    def _on_file_loaded(self, path: str, row_count: int, col_count: int) -> None:
        """Handle file loaded signal."""
        self._update_window_title(path)
        self._status_bar.update_file_info(path, row_count, col_count)
        
        # Update table model with loaded data
        df = self._data_manager.get_dataframe()
        if df is not None:
            self._table_model.set_dataframe(df)
            
            # Update search widget columns
            self._search_widget.set_columns(list(df.columns.astype(str)))
        
        # Update pagination
        self._update_pagination_info()
        
        # Clear filter/sort state
        self._update_filter_sort_bar()
        
        # Clear search
        self._search_service.clear_search()
        self._table_model.clear_search_matches()
        
        # Clear undo/redo history for new file
        self._crud_operations.clear_history()
    
    def _on_file_saved(self, path: str) -> None:
        """Handle file saved signal."""
        self._update_window_title(path)
        self.statusBar().showMessage(f"文件已保存: {path}", 3000)
    
    def _on_modified_changed(self, is_modified: bool) -> None:
        """Handle modified state change."""
        self._update_window_title()
        self._status_bar.update_modified_status(is_modified)
    
    def _on_error(self, error_message: str) -> None:
        """Handle error signal."""
        QMessageBox.critical(self, "错误", error_message)
    
    def _on_data_changed(self) -> None:
        """Handle data changed signal."""
        # Update status bar with current data info
        df = self._data_manager.get_dataframe()
        if df is not None:
            self._status_bar.update_row_col_count(len(df), len(df.columns))
            # Sync table model with data manager
            if self._table_model.get_dataframe() is not df:
                self._table_model.set_dataframe(df)
        
        # Update undo/redo action states
        self._update_undo_redo_actions()
    
    def _update_undo_redo_actions(self) -> None:
        """Update the enabled state of undo/redo actions."""
        self._action_undo.setEnabled(self._crud_operations.can_undo())
        self._action_redo.setEnabled(self._crud_operations.can_redo())
        
        # Update tooltips with operation descriptions
        undo_desc = self._crud_operations.get_undo_description()
        redo_desc = self._crud_operations.get_redo_description()
        
        if undo_desc:
            self._action_undo.setStatusTip(f"撤销: {undo_desc}")
        else:
            self._action_undo.setStatusTip("撤销上一步操作")
        
        if redo_desc:
            self._action_redo.setStatusTip(f"重做: {redo_desc}")
        else:
            self._action_redo.setStatusTip("重做上一步撤销的操作")
    
    def _update_pagination_info(self) -> None:
        """Update pagination widget with current data info."""
        df = self._data_manager.get_dataframe()
        if df is not None:
            total_rows = len(df)
            page_size = self._table_model.page_size
            total_pages = (total_rows + page_size - 1) // page_size if total_rows > 0 else 1
            current_page = self._table_model.current_page
            
            self._pagination_widget.set_page_info(
                current_page,
                total_pages,
                total_rows
            )
        else:
            self._pagination_widget.reset()
    # =========================================================================
    # Window Title Management
    # =========================================================================
    
    def _update_window_title(self, file_path: Optional[str] = None) -> None:
        """Update the window title based on current state."""
        base_title = "PKL Viewer & Editor"
        
        if file_path is None:
            file_path = self._data_manager._file_path
        
        if file_path:
            import os
            file_name = os.path.basename(file_path)
            modified_marker = "*" if self._data_manager._is_modified else ""
            self.setWindowTitle(f"{modified_marker}{file_name} - {base_title}")
        else:
            self.setWindowTitle(base_title)
    
    # =========================================================================
    # Unsaved Changes Check
    # =========================================================================
    
    def _check_unsaved_changes(self) -> bool:
        """
        Check for unsaved changes and prompt user.
        
        Returns:
            True if it's safe to proceed, False if the operation should be cancelled.
        """
        if not self._data_manager._is_modified:
            return True
        
        reply = QMessageBox.question(
            self,
            "未保存的更改",
            "当前文件有未保存的更改。是否保存？",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save
        )
        
        if reply == QMessageBox.Save:
            self._on_save()
            return not self._data_manager._is_modified
        elif reply == QMessageBox.Discard:
            return True
        else:
            return False
    
    # =========================================================================
    # Close Event
    # =========================================================================
    
    def closeEvent(self, event) -> None:
        """Handle window close event."""
        if self._check_unsaved_changes():
            event.accept()
        else:
            event.ignore()
    
    # =========================================================================
    # Cell Editing
    # =========================================================================
    
    def open_cell_editor(self, row: int, column: str) -> None:
        """
        Open the cell editor dialog for a specific cell.
        
        Args:
            row: The row index.
            column: The column name.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        dialog = EditCellDialog(self._data_manager, row, column, self)
        dialog.value_changed.connect(self._handle_cell_value_changed)
        dialog.exec_()
    
    def _handle_cell_value_changed(self, row: int, column: str, old_value, new_value) -> None:
        """Handle cell value change from edit dialog."""
        if self._crud_operations.update_cell(row, column, new_value, validate=False):
            self._on_data_changed()
    
    # =========================================================================
    # Public Properties
    # =========================================================================
    
    @property
    def crud_operations(self) -> CRUDOperations:
        """Get the CRUD operations handler."""
        return self._crud_operations
    
    @property
    def undo_redo_service(self) -> UndoRedoService:
        """Get the undo/redo service."""
        return self._undo_redo_service
    
    @property
    def table_model(self) -> DataFrameTableModel:
        """Get the table model."""
        return self._table_model
    
    @property
    def table_view(self) -> DataFrameTableView:
        """Get the table view."""
        return self._table_view
    @property
    def pagination_widget(self) -> PaginationWidget:
        """Get the pagination widget."""
        return self._pagination_widget
    
    # =========================================================================
    # Dock Widgets Setup
    # =========================================================================
    
    def _setup_dock_widgets(self) -> None:
        """Setup dock widgets."""
        # Column info widget
        self._column_info_widget = ColumnInfoWidget(self._data_manager, self)
        self._column_info_widget.setVisible(False)
        self.addDockWidget(Qt.RightDockWidgetArea, self._column_info_widget)
        
        # Connect table view column selection to column info widget
        self._table_view.column_selected.connect(self._on_table_column_selected)
    
    def _on_table_column_selected(self, column_index: int) -> None:
        """Handle column selection in table view."""
        df = self._data_manager.get_dataframe()
        if df is None or column_index < 0 or column_index >= len(df.columns):
            return
        
        column_name = str(df.columns[column_index])
        
        if hasattr(self, '_column_info_widget'):
            self._column_info_widget.set_column(column_name)
            
            # Show the panel if it's hidden
            if not self._column_info_widget.isVisible():
                self._column_info_widget.setVisible(True)
                self._action_column_info_panel.setChecked(True)
    
    