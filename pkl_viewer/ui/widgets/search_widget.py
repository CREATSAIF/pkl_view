"""
Search Widget module - Search control widget for data searching.

This module provides a search widget with various search options
including case sensitivity, whole word matching, and regex support.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set

from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLineEdit,
    QComboBox,
    QPushButton,
    QCheckBox,
    QLabel,
    QToolButton,
    QMenu,
    QAction,
    QFrame,
    QSizePolicy,
)
from PyQt5.QtGui import QIcon, QKeySequence


@dataclass
class SearchOptions:
    """
    Search options configuration.
    
    Attributes:
        case_sensitive: Whether search is case-sensitive.
        whole_word: Whether to match whole words only.
        regex: Whether to use regex pattern matching.
        search_columns: List of columns to search in (empty = all columns).
    """
    case_sensitive: bool = False
    whole_word: bool = False
    regex: bool = False
    search_columns: List[str] = None
    
    def __post_init__(self):
        if self.search_columns is None:
            self.search_columns = []
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "case_sensitive": self.case_sensitive,
            "whole_word": self.whole_word,
            "regex": self.regex,
            "search_columns": self.search_columns,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "SearchOptions":
        """Create from dictionary."""
        return cls(
            case_sensitive=data.get("case_sensitive", False),
            whole_word=data.get("whole_word", False),
            regex=data.get("regex", False),
            search_columns=data.get("search_columns", []),
        )


class SearchWidget(QWidget):
    """
    Search widget with comprehensive search functionality.
    
    Features:
    - Search input with live search
    - Search scope selection (all columns / specific columns)
    - Search options (case sensitive, whole word, regex)
    - Search result navigation (next/previous)
    - Match count display
    
    Signals:
        search_requested: Emitted when search is requested (query, options).
        next_match: Emitted when next match navigation is requested.
        previous_match: Emitted when previous match navigation is requested.
        clear_search: Emitted when search is cleared.
        search_options_changed: Emitted when search options change.
    """
    
    search_requested = pyqtSignal(str, object)  # query, SearchOptions
    next_match = pyqtSignal()
    previous_match = pyqtSignal()
    clear_search = pyqtSignal()
    search_options_changed = pyqtSignal(object)  # SearchOptions
    
    def __init__(
        self,
        columns: Optional[List[str]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the search widget.
        
        Args:
            columns: List of available column names for search scope.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        self._columns = columns or []
        self._options = SearchOptions()
        self._match_count = 0
        self._current_match = 0
        
        # Debounce timer for live search
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)  # 300ms debounce
        self._search_timer.timeout.connect(self._perform_search)
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup the UI components."""
        self.setStyleSheet("""
            SearchWidget {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
        """)
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(4)
        
        # Search icon/label
        search_label = QLabel("🔍")
        search_label.setStyleSheet("border: none; padding: 0 4px;")
        main_layout.addWidget(search_label)
        
        # Search input
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("搜索...")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.setMinimumWidth(200)
        self._search_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 4px 8px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #80bdff;
                outline: none;
            }
        """)
        main_layout.addWidget(self._search_input, 1)
        
        # Search scope selector
        self._scope_combo = QComboBox()
        self._scope_combo.setMinimumWidth(120)
        self._scope_combo.addItem("所有列", "all")
        self._scope_combo.insertSeparator(1)
        for col in self._columns:
            self._scope_combo.addItem(col, col)
        self._scope_combo.setToolTip("选择搜索范围")
        self._scope_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 4px 8px;
                background-color: white;
            }
        """)
        main_layout.addWidget(self._scope_combo)
        
        # Options button with menu
        self._options_btn = QToolButton()
        self._options_btn.setText("⚙")
        self._options_btn.setToolTip("搜索选项")
        self._options_btn.setPopupMode(QToolButton.InstantPopup)
        self._options_btn.setStyleSheet("""
            QToolButton {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 4px 8px;
                background-color: white;
            }
            QToolButton:hover {
                background-color: #e9ecef;
            }
            QToolButton::menu-indicator {
                image: none;
            }
        """)
        
        # Options menu
        options_menu = QMenu(self)
        
        self._case_action = QAction("区分大小写 (Aa)", self)
        self._case_action.setCheckable(True)
        self._case_action.setShortcut(QKeySequence("Alt+C"))
        options_menu.addAction(self._case_action)
        
        self._word_action = QAction("全词匹配 (W)", self)
        self._word_action.setCheckable(True)
        self._word_action.setShortcut(QKeySequence("Alt+W"))
        options_menu.addAction(self._word_action)
        
        self._regex_action = QAction("正则表达式 (.*)", self)
        self._regex_action.setCheckable(True)
        self._regex_action.setShortcut(QKeySequence("Alt+R"))
        options_menu.addAction(self._regex_action)
        
        self._options_btn.setMenu(options_menu)
        main_layout.addWidget(self._options_btn)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("color: #dee2e6;")
        main_layout.addWidget(separator)
        
        # Match count label
        self._match_label = QLabel("0/0")
        self._match_label.setMinimumWidth(60)
        self._match_label.setAlignment(Qt.AlignCenter)
        self._match_label.setStyleSheet("""
            QLabel {
                color: #6c757d;
                font-size: 12px;
                border: none;
            }
        """)
        self._match_label.setToolTip("当前匹配 / 总匹配数")
        main_layout.addWidget(self._match_label)
        
        # Navigation buttons
        self._prev_btn = QToolButton()
        self._prev_btn.setText("◀")
        self._prev_btn.setToolTip("上一个匹配 (Shift+Enter)")
        self._prev_btn.setEnabled(False)
        self._prev_btn.setStyleSheet("""
            QToolButton {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 4px 8px;
                background-color: white;
            }
            QToolButton:hover:enabled {
                background-color: #e9ecef;
            }
            QToolButton:disabled {
                color: #adb5bd;
            }
        """)
        main_layout.addWidget(self._prev_btn)
        
        self._next_btn = QToolButton()
        self._next_btn.setText("▶")
        self._next_btn.setToolTip("下一个匹配 (Enter)")
        self._next_btn.setEnabled(False)
        self._next_btn.setStyleSheet("""
            QToolButton {
                border: 1px solid #ced4da;
                border-radius: 4px;
                padding: 4px 8px;
                background-color: white;
            }
            QToolButton:hover:enabled {
                background-color: #e9ecef;
            }
            QToolButton:disabled {
                color: #adb5bd;
            }
        """)
        main_layout.addWidget(self._next_btn)
        
        # Close/Clear button
        self._close_btn = QToolButton()
        self._close_btn.setText("×")
        self._close_btn.setToolTip("清除搜索 (Esc)")
        self._close_btn.setStyleSheet("""
            QToolButton {
                border: none;
                border-radius: 4px;
                padding: 4px 8px;
                color: #6c757d;
            }
            QToolButton:hover {
                background-color: #dc3545;
                color: white;
            }
        """)
        main_layout.addWidget(self._close_btn)
    
    def _connect_signals(self) -> None:
        """Connect widget signals."""
        # Search input
        self._search_input.textChanged.connect(self._on_text_changed)
        self._search_input.returnPressed.connect(self._on_return_pressed)
        
        # Scope selector
        self._scope_combo.currentIndexChanged.connect(self._on_scope_changed)
        
        # Options
        self._case_action.triggered.connect(self._on_options_changed)
        self._word_action.triggered.connect(self._on_options_changed)
        self._regex_action.triggered.connect(self._on_options_changed)
        
        # Navigation
        self._prev_btn.clicked.connect(self._on_previous)
        self._next_btn.clicked.connect(self._on_next)
        
        # Close
        self._close_btn.clicked.connect(self._on_clear)
    
    def _on_text_changed(self, text: str) -> None:
        """Handle search text change."""
        # Reset timer for debounced search
        self._search_timer.stop()
        
        if text:
            self._search_timer.start()
        else:
            self._on_clear()
    
    def _on_return_pressed(self) -> None:
        """Handle return key press."""
        # Immediate search on Enter
        self._search_timer.stop()
        self._perform_search()
        
        # Navigate to next match
        if self._match_count > 0:
            self.next_match.emit()
    
    def _on_scope_changed(self) -> None:
        """Handle search scope change."""
        scope_data = self._scope_combo.currentData()
        
        if scope_data == "all":
            self._options.search_columns = []
        else:
            self._options.search_columns = [scope_data]
        
        self._on_options_changed()
    
    def _on_options_changed(self) -> None:
        """Handle search options change."""
        self._options.case_sensitive = self._case_action.isChecked()
        self._options.whole_word = self._word_action.isChecked()
        self._options.regex = self._regex_action.isChecked()
        
        # Update options button appearance
        has_options = any([
            self._options.case_sensitive,
            self._options.whole_word,
            self._options.regex,
        ])
        
        if has_options:
            self._options_btn.setStyleSheet("""
                QToolButton {
                    border: 1px solid #007bff;
                    border-radius: 4px;
                    padding: 4px 8px;
                    background-color: #e7f1ff;
                    color: #007bff;
                }
                QToolButton:hover {
                    background-color: #cce5ff;
                }
                QToolButton::menu-indicator {
                    image: none;
                }
            """)
        else:
            self._options_btn.setStyleSheet("""
                QToolButton {
                    border: 1px solid #ced4da;
                    border-radius: 4px;
                    padding: 4px 8px;
                    background-color: white;
                }
                QToolButton:hover {
                    background-color: #e9ecef;
                }
                QToolButton::menu-indicator {
                    image: none;
                }
            """)
        
        self.search_options_changed.emit(self._options)
        
        # Re-run search with new options
        if self._search_input.text():
            self._perform_search()
    
    def _perform_search(self) -> None:
        """Perform the search."""
        query = self._search_input.text()
        
        if not query:
            self._on_clear()
            return
        
        self.search_requested.emit(query, self._options)
    
    def _on_previous(self) -> None:
        """Navigate to previous match."""
        if self._match_count > 0:
            self.previous_match.emit()
    
    def _on_next(self) -> None:
        """Navigate to next match."""
        if self._match_count > 0:
            self.next_match.emit()
    
    def _on_clear(self) -> None:
        """Clear the search."""
        self._search_input.clear()
        self._match_count = 0
        self._current_match = 0
        self._update_match_display()
        self.clear_search.emit()
    
    def _update_match_display(self) -> None:
        """Update the match count display."""
        if self._match_count == 0:
            self._match_label.setText("0/0")
            self._match_label.setStyleSheet("""
                QLabel {
                    color: #6c757d;
                    font-size: 12px;
                    border: none;
                }
            """)
        else:
            self._match_label.setText(f"{self._current_match}/{self._match_count}")
            self._match_label.setStyleSheet("""
                QLabel {
                    color: #28a745;
                    font-size: 12px;
                    font-weight: bold;
                    border: none;
                }
            """)
        
        # Update navigation buttons
        self._prev_btn.setEnabled(self._match_count > 0)
        self._next_btn.setEnabled(self._match_count > 0)
    
    # =========================================================================
    # Public Methods
    # =========================================================================
    
    def set_columns(self, columns: List[str]) -> None:
        """
        Set the available columns for search scope.
        
        Args:
            columns: List of column names.
        """
        self._columns = columns
        
        # Update scope combo
        current_data = self._scope_combo.currentData()
        
        self._scope_combo.clear()
        self._scope_combo.addItem("所有列", "all")
        self._scope_combo.insertSeparator(1)
        for col in columns:
            self._scope_combo.addItem(col, col)
        
        # Restore selection if possible
        if current_data and current_data != "all":
            index = self._scope_combo.findData(current_data)
            if index >= 0:
                self._scope_combo.setCurrentIndex(index)
    
    def set_match_info(self, current: int, total: int) -> None:
        """
        Set the match count information.
        
        Args:
            current: Current match index (1-based).
            total: Total number of matches.
        """
        self._current_match = current
        self._match_count = total
        self._update_match_display()
    
    def get_search_query(self) -> str:
        """
        Get the current search query.
        
        Returns:
            The search query string.
        """
        return self._search_input.text()
    
    def get_search_options(self) -> SearchOptions:
        """
        Get the current search options.
        
        Returns:
            SearchOptions object.
        """
        return self._options
    
    def set_search_query(self, query: str) -> None:
        """
        Set the search query.
        
        Args:
            query: The search query string.
        """
        self._search_input.setText(query)
    
    def set_search_options(self, options: SearchOptions) -> None:
        """
        Set the search options.
        
        Args:
            options: SearchOptions object.
        """
        self._options = options
        
        # Update UI
        self._case_action.setChecked(options.case_sensitive)
        self._word_action.setChecked(options.whole_word)
        self._regex_action.setChecked(options.regex)
        
        # Update scope
        if options.search_columns:
            index = self._scope_combo.findData(options.search_columns[0])
            if index >= 0:
                self._scope_combo.setCurrentIndex(index)
        else:
            self._scope_combo.setCurrentIndex(0)
        
        self._on_options_changed()
    
    def focus_search(self) -> None:
        """Set focus to the search input."""
        self._search_input.setFocus()
        self._search_input.selectAll()
    
    def clear(self) -> None:
        """Clear the search widget."""
        self._on_clear()
    
    def keyPressEvent(self, event) -> None:
        """Handle key press events."""
        if event.key() == Qt.Key_Escape:
            self._on_clear()
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if event.modifiers() & Qt.ShiftModifier:
                self._on_previous()
            else:
                self._on_next()
        elif event.key() == Qt.Key_F3:
            if event.modifiers() & Qt.ShiftModifier:
                self._on_previous()
            else:
                self._on_next()
        else:
            super().keyPressEvent(event)