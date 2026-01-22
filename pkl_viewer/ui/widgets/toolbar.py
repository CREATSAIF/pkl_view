"""
Toolbar module - Main application toolbar.

This module provides the MainToolBar class that contains common
operation buttons for quick access to frequently used features.
"""

from __future__ import annotations

from typing import Optional

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QToolBar,
    QAction,
    QWidget,
    QLineEdit,
    QStyle,
)


class MainToolBar(QToolBar):
    """
    Main toolbar for the PKL Viewer application.
    
    This toolbar provides quick access to common operations:
    - File operations: New, Open, Save
    - Edit operations: Undo, Redo
    - Data operations: Add Row, Delete Row
    - Search functionality
    - Refresh
    
    Signals:
        new_requested: Emitted when new button is clicked.
        open_requested: Emitted when open button is clicked.
        save_requested: Emitted when save button is clicked.
        undo_requested: Emitted when undo button is clicked.
        redo_requested: Emitted when redo button is clicked.
        add_row_requested: Emitted when add row button is clicked.
        delete_row_requested: Emitted when delete row button is clicked.
        search_requested: Emitted when search is triggered (text).
        refresh_requested: Emitted when refresh button is clicked.
    """
    
    # Signals
    new_requested = pyqtSignal()
    open_requested = pyqtSignal()
    save_requested = pyqtSignal()
    undo_requested = pyqtSignal()
    redo_requested = pyqtSignal()
    add_row_requested = pyqtSignal()
    delete_row_requested = pyqtSignal()
    search_requested = pyqtSignal(str)
    refresh_requested = pyqtSignal()
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the main toolbar.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__("主工具栏", parent)
        
        self.setMovable(False)
        self.setFloatable(False)
        
        self._setup_actions()
        self._setup_search()
    
    def _setup_actions(self) -> None:
        """Create and add toolbar actions."""
        style = self.style()
        
        # =====================================================================
        # File Operations Group
        # =====================================================================
        
        # New
        self._action_new = QAction("新建", self)
        self._action_new.setIcon(style.standardIcon(QStyle.SP_FileIcon))
        self._action_new.setToolTip("新建 (Ctrl+N)")
        self._action_new.triggered.connect(self.new_requested.emit)
        self.addAction(self._action_new)
        
        # Open
        self._action_open = QAction("打开", self)
        self._action_open.setIcon(style.standardIcon(QStyle.SP_DialogOpenButton))
        self._action_open.setToolTip("打开 (Ctrl+O)")
        self._action_open.triggered.connect(self.open_requested.emit)
        self.addAction(self._action_open)
        
        # Save
        self._action_save = QAction("保存", self)
        self._action_save.setIcon(style.standardIcon(QStyle.SP_DialogSaveButton))
        self._action_save.setToolTip("保存 (Ctrl+S)")
        self._action_save.triggered.connect(self.save_requested.emit)
        self.addAction(self._action_save)
        
        self.addSeparator()
        
        # =====================================================================
        # Edit Operations Group
        # =====================================================================
        
        # Undo
        self._action_undo = QAction("撤销", self)
        self._action_undo.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self._action_undo.setToolTip("撤销 (Ctrl+Z)")
        self._action_undo.triggered.connect(self.undo_requested.emit)
        self.addAction(self._action_undo)
        
        # Redo
        self._action_redo = QAction("重做", self)
        self._action_redo.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self._action_redo.setToolTip("重做 (Ctrl+Y)")
        self._action_redo.triggered.connect(self.redo_requested.emit)
        self.addAction(self._action_redo)
        
        self.addSeparator()
        
        # =====================================================================
        # Data Operations Group
        # =====================================================================
        
        # Add Row
        self._action_add_row = QAction("添加行", self)
        self._action_add_row.setIcon(style.standardIcon(QStyle.SP_FileDialogNewFolder))
        self._action_add_row.setToolTip("添加行 (Ctrl+Shift+R)")
        self._action_add_row.triggered.connect(self.add_row_requested.emit)
        self.addAction(self._action_add_row)
        
        # Delete Row
        self._action_delete_row = QAction("删除行", self)
        self._action_delete_row.setIcon(style.standardIcon(QStyle.SP_TrashIcon))
        self._action_delete_row.setToolTip("删除选中行")
        self._action_delete_row.triggered.connect(self.delete_row_requested.emit)
        self.addAction(self._action_delete_row)
        
        self.addSeparator()
        
        # =====================================================================
        # Refresh
        # =====================================================================
        
        self._action_refresh = QAction("刷新", self)
        self._action_refresh.setIcon(style.standardIcon(QStyle.SP_BrowserReload))
        self._action_refresh.setToolTip("刷新 (F5)")
        self._action_refresh.triggered.connect(self.refresh_requested.emit)
        self.addAction(self._action_refresh)
    
    def _setup_search(self) -> None:
        """Create and add the search box."""
        self.addSeparator()
        
        # Search input
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("搜索...")
        self._search_input.setMaximumWidth(200)
        self._search_input.setToolTip("输入搜索内容并按回车")
        self._search_input.returnPressed.connect(self._on_search)
        self._search_input.setClearButtonEnabled(True)
        
        self.addWidget(self._search_input)
    
    def _on_search(self) -> None:
        """Handle search input."""
        text = self._search_input.text().strip()
        self.search_requested.emit(text)
    
    # =========================================================================
    # Public Methods
    # =========================================================================
    
    def set_undo_enabled(self, enabled: bool) -> None:
        """
        Enable or disable the undo action.
        
        Args:
            enabled: Whether undo should be enabled.
        """
        self._action_undo.setEnabled(enabled)
    
    def set_redo_enabled(self, enabled: bool) -> None:
        """
        Enable or disable the redo action.
        
        Args:
            enabled: Whether redo should be enabled.
        """
        self._action_redo.setEnabled(enabled)
    
    def set_save_enabled(self, enabled: bool) -> None:
        """
        Enable or disable the save action.
        
        Args:
            enabled: Whether save should be enabled.
        """
        self._action_save.setEnabled(enabled)
    
    def set_data_actions_enabled(self, enabled: bool) -> None:
        """
        Enable or disable data-related actions.
        
        Args:
            enabled: Whether data actions should be enabled.
        """
        self._action_add_row.setEnabled(enabled)
        self._action_delete_row.setEnabled(enabled)
    
    def clear_search(self) -> None:
        """Clear the search input."""
        self._search_input.clear()
    
    def get_search_text(self) -> str:
        """
        Get the current search text.
        
        Returns:
            The current search input text.
        """
        return self._search_input.text().strip()