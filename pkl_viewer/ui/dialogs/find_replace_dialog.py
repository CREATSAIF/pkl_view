"""
Find Replace Dialog module - Dialog for finding and replacing data.

This module provides the FindReplaceDialog class that allows users to
search for and replace values in the DataFrame.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any, TYPE_CHECKING

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QFrame,
    QMessageBox,
    QAbstractItemView,
    QSplitter,
    QHeaderView,
)

import pandas as pd

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager
    from pkl_viewer.services.undo_redo_service import UndoRedoService


class FindReplaceDialog(QDialog):
    """
    Dialog for finding and replacing values in DataFrame.
    
    Features:
    - Find text with various options (case sensitive, whole word, regex)
    - Replace single or all matches
    - Search in all columns, specific columns, or selection
    - Preview replacements before applying
    - Match highlighting and navigation
    
    Signals:
        find_requested: Emitted when find is requested (query, options)
        replace_requested: Emitted when replace is requested (find, replace, options)
        navigate_to_match: Emitted when navigating to a match (row, column)
    """
    
    find_requested = pyqtSignal(str, dict)  # query, options
    replace_requested = pyqtSignal(str, str, dict)  # find, replace, options
    navigate_to_match = pyqtSignal(int, str)  # row, column
    
    def __init__(
        self,
        data_manager: "DataManager",
        undo_redo_service: Optional["UndoRedoService"] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the find replace dialog.
        
        Args:
            data_manager: The data manager instance.
            undo_redo_service: Optional undo/redo service.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._undo_redo_service = undo_redo_service
        
        # Search state
        self._matches: List[Dict[str, Any]] = []
        self._current_match_index: int = -1
        self._preview_data: Optional[pd.DataFrame] = None
        
        self._setup_ui()
        self._connect_signals()
        self._load_columns()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("查找和替换")
        self.setMinimumSize(600, 500)
        self.resize(700, 550)
        
        layout = QVBoxLayout(self)
        
        # Find/Replace inputs
        input_group = self._create_input_group()
        layout.addWidget(input_group)
        
        # Options
        options_layout = QHBoxLayout()
        
        # Search options
        search_options = self._create_search_options()
        options_layout.addWidget(search_options)
        
        # Scope options
        scope_options = self._create_scope_options()
        options_layout.addWidget(scope_options)
        
        layout.addLayout(options_layout)
        
        # Results/Preview tabs
        self._tabs = QTabWidget()
        
        # Matches tab
        matches_widget = self._create_matches_tab()
        self._tabs.addTab(matches_widget, "匹配结果")
        
        # Preview tab
        preview_widget = self._create_preview_tab()
        self._tabs.addTab(preview_widget, "替换预览")
        
        layout.addWidget(self._tabs)
        
        # Status bar
        status_layout = QHBoxLayout()
        self._status_label = QLabel("准备就绪")
        status_layout.addWidget(self._status_label)
        status_layout.addStretch()
        self._match_count_label = QLabel("匹配: 0")
        status_layout.addWidget(self._match_count_label)
        layout.addLayout(status_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self._btn_find_next = QPushButton("查找下一个")
        self._btn_find_next.clicked.connect(self._on_find_next)
        button_layout.addWidget(self._btn_find_next)
        
        self._btn_find_all = QPushButton("查找全部")
        self._btn_find_all.clicked.connect(self._on_find_all)
        button_layout.addWidget(self._btn_find_all)
        
        button_layout.addStretch()
        
        self._btn_replace = QPushButton("替换")
        self._btn_replace.clicked.connect(self._on_replace)
        button_layout.addWidget(self._btn_replace)
        
        self._btn_replace_all = QPushButton("全部替换")
        self._btn_replace_all.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        self._btn_replace_all.clicked.connect(self._on_replace_all)
        button_layout.addWidget(self._btn_replace_all)
        
        button_layout.addStretch()
        
        self._btn_close = QPushButton("关闭")
        self._btn_close.clicked.connect(self.accept)
        button_layout.addWidget(self._btn_close)
        
        layout.addLayout(button_layout)
    
    def _create_input_group(self) -> QGroupBox:
        """Create the find/replace input group."""
        group = QGroupBox("查找和替换")
        layout = QGridLayout(group)
        
        # Find input
        layout.addWidget(QLabel("查找:"), 0, 0)
        self._find_input = QLineEdit()
        self._find_input.setPlaceholderText("输入要查找的文本...")
        self._find_input.returnPressed.connect(self._on_find_next)
        layout.addWidget(self._find_input, 0, 1)
        
        # Replace input
        layout.addWidget(QLabel("替换为:"), 1, 0)
        self._replace_input = QLineEdit()
        self._replace_input.setPlaceholderText("输入替换文本...")
        layout.addWidget(self._replace_input, 1, 1)
        
        return group
    
    def _create_search_options(self) -> QGroupBox:
        """Create search options group."""
        group = QGroupBox("搜索选项")
        layout = QVBoxLayout(group)
        
        self._case_sensitive_cb = QCheckBox("区分大小写")
        layout.addWidget(self._case_sensitive_cb)
        
        self._whole_word_cb = QCheckBox("全词匹配")
        layout.addWidget(self._whole_word_cb)
        
        self._regex_cb = QCheckBox("正则表达式")
        self._regex_cb.toggled.connect(self._on_regex_toggled)
        layout.addWidget(self._regex_cb)
        
        layout.addStretch()
        
        return group
    
    def _create_scope_options(self) -> QGroupBox:
        """Create scope options group."""
        group = QGroupBox("搜索范围")
        layout = QVBoxLayout(group)
        
        # Radio buttons for scope
        self._scope_group = QButtonGroup(self)
        
        self._scope_all = QRadioButton("所有列")
        self._scope_all.setChecked(True)
        self._scope_group.addButton(self._scope_all, 0)
        layout.addWidget(self._scope_all)
        
        self._scope_selected = QRadioButton("指定列")
        self._scope_group.addButton(self._scope_selected, 1)
        layout.addWidget(self._scope_selected)
        
        # Column selection list
        self._column_list = QListWidget()
        self._column_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self._column_list.setMaximumHeight(100)
        self._column_list.setEnabled(False)
        layout.addWidget(self._column_list)
        
        self._scope_selection = QRadioButton("当前选中区域")
        self._scope_group.addButton(self._scope_selection, 2)
        layout.addWidget(self._scope_selection)
        
        # Connect scope change
        self._scope_group.buttonClicked.connect(self._on_scope_changed)
        
        return group
    
    def _create_matches_tab(self) -> QWidget:
        """Create the matches display tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Matches table
        self._matches_table = QTableWidget()
        self._matches_table.setColumnCount(4)
        self._matches_table.setHorizontalHeaderLabels(["行", "列", "值", "匹配位置"])
        self._matches_table.setAlternatingRowColors(True)
        self._matches_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._matches_table.horizontalHeader().setStretchLastSection(True)
        self._matches_table.doubleClicked.connect(self._on_match_double_clicked)
        
        layout.addWidget(self._matches_table)
        
        # Navigation buttons
        nav_layout = QHBoxLayout()
        
        self._btn_prev_match = QPushButton("◀ 上一个")
        self._btn_prev_match.clicked.connect(self._on_previous_match)
        nav_layout.addWidget(self._btn_prev_match)
        
        self._match_position_label = QLabel("0 / 0")
        nav_layout.addWidget(self._match_position_label)
        
        self._btn_next_match = QPushButton("下一个 ▶")
        self._btn_next_match.clicked.connect(self._on_next_match)
        nav_layout.addWidget(self._btn_next_match)
        
        nav_layout.addStretch()
        
        layout.addLayout(nav_layout)
        
        return widget
    
    def _create_preview_tab(self) -> QWidget:
        """Create the replacement preview tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Preview info
        info_label = QLabel("预览显示替换后的结果（仅显示受影响的行）")
        info_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(info_label)
        
        # Preview table
        self._preview_table = QTableWidget()
        self._preview_table.setAlternatingRowColors(True)
        self._preview_table.horizontalHeader().setStretchLastSection(True)
        
        layout.addWidget(self._preview_table)
        
        # Preview button
        preview_layout = QHBoxLayout()
        self._btn_preview = QPushButton("生成预览")
        self._btn_preview.clicked.connect(self._on_generate_preview)
        preview_layout.addWidget(self._btn_preview)
        preview_layout.addStretch()
        
        layout.addLayout(preview_layout)
        
        return widget
    
    def _connect_signals(self) -> None:
        """Connect signals."""
        # Text changed - clear matches
        self._find_input.textChanged.connect(self._on_find_text_changed)
    
    def _load_columns(self) -> None:
        """Load column names into the list."""
        self._column_list.clear()
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        for col in df.columns:
            item = QListWidgetItem(str(col))
            self._column_list.addItem(item)
    
    def _on_scope_changed(self, button: QRadioButton) -> None:
        """Handle scope change."""
        self._column_list.setEnabled(button == self._scope_selected)
    
    def _on_regex_toggled(self, checked: bool) -> None:
        """Handle regex checkbox toggle."""
        if checked:
            self._whole_word_cb.setEnabled(False)
            self._whole_word_cb.setChecked(False)
        else:
            self._whole_word_cb.setEnabled(True)
    
    def _on_find_text_changed(self, text: str) -> None:
        """Handle find text change."""
        # Clear matches when text changes
        self._matches.clear()
        self._current_match_index = -1
        self._update_match_display()
    
    def _get_search_options(self) -> Dict[str, Any]:
        """Get current search options."""
        options = {
            "case_sensitive": self._case_sensitive_cb.isChecked(),
            "whole_word": self._whole_word_cb.isChecked(),
            "regex": self._regex_cb.isChecked(),
            "columns": [],
        }
        
        # Get selected columns
        if self._scope_selected.isChecked():
            options["columns"] = [
                item.text() for item in self._column_list.selectedItems()
            ]
        
        return options
    
    def _on_find_next(self) -> None:
        """Find next match."""
        query = self._find_input.text()
        if not query:
            self._status_label.setText("请输入查找内容")
            return
        
        # If no matches yet, find all first
        if not self._matches:
            self._on_find_all()
        
        if self._matches:
            self._current_match_index = (self._current_match_index + 1) % len(self._matches)
            self._navigate_to_current_match()
    
    def _on_find_all(self) -> None:
        """Find all matches."""
        query = self._find_input.text()
        if not query:
            self._status_label.setText("请输入查找内容")
            return
        
        df = self._data_manager.get_dataframe()
        if df is None:
            self._status_label.setText("没有加载数据")
            return
        
        options = self._get_search_options()
        
        # Perform search
        self._matches = self._search_dataframe(df, query, options)
        self._current_match_index = 0 if self._matches else -1
        
        # Update display
        self._update_match_display()
        
        # Update status
        count = len(self._matches)
        self._status_label.setText(f"找到 {count} 个匹配")
        self._match_count_label.setText(f"匹配: {count}")
        
        # Emit signal
        self.find_requested.emit(query, options)
        
        # Navigate to first match
        if self._matches:
            self._navigate_to_current_match()
    
    def _search_dataframe(
        self,
        df: pd.DataFrame,
        query: str,
        options: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """
        Search DataFrame for matches.
        
        Args:
            df: The DataFrame to search.
            query: The search query.
            options: Search options.
            
        Returns:
            List of match dictionaries.
        """
        import re
        
        matches = []
        
        # Determine columns to search
        columns = options.get("columns", [])
        if not columns:
            columns = list(df.columns)
        
        # Build pattern
        pattern_str = query
        if not options.get("regex", False):
            pattern_str = re.escape(query)
        
        if options.get("whole_word", False):
            pattern_str = r'\b' + pattern_str + r'\b'
        
        flags = 0 if options.get("case_sensitive", False) else re.IGNORECASE
        
        try:
            pattern = re.compile(pattern_str, flags)
        except re.error as e:
            self._status_label.setText(f"正则表达式错误: {e}")
            return []
        
        # Search each column
        for col in columns:
            if col not in df.columns:
                continue
            
            for idx, value in df[col].items():
                if pd.isna(value):
                    continue
                
                str_value = str(value)
                for match in pattern.finditer(str_value):
                    matches.append({
                        "row": idx,
                        "column": col,
                        "value": str_value,
                        "start": match.start(),
                        "end": match.end(),
                        "match_text": match.group(),
                    })
        
        # Sort by row, then column
        matches.sort(key=lambda m: (m["row"], list(df.columns).index(m["column"])))
        
        return matches
    
    def _update_match_display(self) -> None:
        """Update the matches table display."""
        self._matches_table.setRowCount(len(self._matches))
        
        for i, match in enumerate(self._matches):
            self._matches_table.setItem(i, 0, QTableWidgetItem(str(match["row"])))
            self._matches_table.setItem(i, 1, QTableWidgetItem(match["column"]))
            self._matches_table.setItem(i, 2, QTableWidgetItem(match["value"][:50]))
            self._matches_table.setItem(i, 3, QTableWidgetItem(
                f"{match['start']}-{match['end']}: '{match['match_text']}'"
            ))
        
        self._update_position_label()
    
    def _update_position_label(self) -> None:
        """Update the match position label."""
        if self._matches:
            self._match_position_label.setText(
                f"{self._current_match_index + 1} / {len(self._matches)}"
            )
        else:
            self._match_position_label.setText("0 / 0")
    
    def _navigate_to_current_match(self) -> None:
        """Navigate to the current match."""
        if not self._matches or self._current_match_index < 0:
            return
        
        match = self._matches[self._current_match_index]
        
        # Select row in table
        self._matches_table.selectRow(self._current_match_index)
        
        # Update position label
        self._update_position_label()
        
        # Emit signal to navigate in main view
        self.navigate_to_match.emit(match["row"], match["column"])
    
    def _on_previous_match(self) -> None:
        """Navigate to previous match."""
        if not self._matches:
            return
        
        self._current_match_index = (self._current_match_index - 1) % len(self._matches)
        self._navigate_to_current_match()
    
    def _on_next_match(self) -> None:
        """Navigate to next match."""
        if not self._matches:
            return
        
        self._current_match_index = (self._current_match_index + 1) % len(self._matches)
        self._navigate_to_current_match()
    
    def _on_match_double_clicked(self, index) -> None:
        """Handle double-click on match."""
        row = index.row()
        if 0 <= row < len(self._matches):
            self._current_match_index = row
            self._navigate_to_current_match()
    
    def _on_replace(self) -> None:
        """Replace current match."""
        if not self._matches or self._current_match_index < 0:
            self._status_label.setText("没有选中的匹配项")
            return
        
        find_text = self._find_input.text()
        replace_text = self._replace_input.text()
        
        match = self._matches[self._current_match_index]
        
        # Perform replacement
        success = self._replace_single(match, find_text, replace_text)
        
        if success:
            # Remove the replaced match
            self._matches.pop(self._current_match_index)
            
            # Adjust index
            if self._current_match_index >= len(self._matches):
                self._current_match_index = len(self._matches) - 1
            
            self._update_match_display()
            self._status_label.setText("已替换 1 处")
            self._match_count_label.setText(f"匹配: {len(self._matches)}")
            
            # Navigate to next match
            if self._matches:
                self._navigate_to_current_match()
    
    def _on_replace_all(self) -> None:
        """Replace all matches."""
        find_text = self._find_input.text()
        replace_text = self._replace_input.text()
        
        if not find_text:
            self._status_label.setText("请输入查找内容")
            return
        
        # Find all matches first if not already done
        if not self._matches:
            self._on_find_all()
        
        if not self._matches:
            self._status_label.setText("没有找到匹配项")
            return
        
        # Confirm replacement
        reply = QMessageBox.question(
            self,
            "确认替换",
            f"确定要替换所有 {len(self._matches)} 处匹配吗？\n\n"
            f"查找: {find_text}\n替换为: {replace_text}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Perform replacement
        options = self._get_search_options()
        count = self._replace_all_matches(find_text, replace_text, options)
        
        # Clear matches
        self._matches.clear()
        self._current_match_index = -1
        self._update_match_display()
        
        self._status_label.setText(f"已替换 {count} 处")
        self._match_count_label.setText("匹配: 0")
        
        # Emit signal
        self.replace_requested.emit(find_text, replace_text, options)
    
    def _replace_single(
        self,
        match: Dict[str, Any],
        find_text: str,
        replace_text: str,
    ) -> bool:
        """
        Replace a single match.
        
        Args:
            match: The match dictionary.
            find_text: The text to find.
            replace_text: The replacement text.
            
        Returns:
            True if replacement was successful.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return False
        
        try:
            row = match["row"]
            col = match["column"]
            old_value = str(df.loc[row, col])
            
            # Build pattern
            options = self._get_search_options()
            import re
            
            pattern_str = find_text
            if not options.get("regex", False):
                pattern_str = re.escape(find_text)
            
            if options.get("whole_word", False):
                pattern_str = r'\b' + pattern_str + r'\b'
            
            flags = 0 if options.get("case_sensitive", False) else re.IGNORECASE
            pattern = re.compile(pattern_str, flags)
            
            # Replace only the specific match
            new_value = pattern.sub(replace_text, old_value, count=1)
            
            # Update DataFrame
            df.loc[row, col] = new_value
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
            
            return True
            
        except Exception as e:
            self._status_label.setText(f"替换失败: {e}")
            return False
    
    def _replace_all_matches(
        self,
        find_text: str,
        replace_text: str,
        options: Dict[str, Any],
    ) -> int:
        """
        Replace all matches.
        
        Args:
            find_text: The text to find.
            replace_text: The replacement text.
            options: Search options.
            
        Returns:
            Number of replacements made.
        """
        df = self._data_manager.get_dataframe()
        if df is None:
            return 0
        
        import re
        
        # Build pattern
        pattern_str = find_text
        if not options.get("regex", False):
            pattern_str = re.escape(find_text)
        
        if options.get("whole_word", False):
            pattern_str = r'\b' + pattern_str + r'\b'
        
        flags = 0 if options.get("case_sensitive", False) else re.IGNORECASE
        pattern = re.compile(pattern_str, flags)
        
        # Determine columns
        columns = options.get("columns", [])
        if not columns:
            columns = list(df.columns)
        
        count = 0
        
        for col in columns:
            if col not in df.columns:
                continue
            
            # Only process string-like columns
            try:
                # Count matches before replacement
                str_col = df[col].astype(str)
                matches_before = str_col.str.count(pattern).sum()
                
                # Perform replacement
                df[col] = df[col].astype(str).str.replace(pattern, replace_text, regex=True)
                
                count += int(matches_before)
            except Exception:
                continue
        
        if count > 0:
            self._data_manager._set_modified(True)
            self._data_manager.data_changed.emit()
        
        return count
    
    def _on_generate_preview(self) -> None:
        """Generate replacement preview."""
        find_text = self._find_input.text()
        replace_text = self._replace_input.text()
        
        if not find_text:
            self._status_label.setText("请输入查找内容")
            return
        
        df = self._data_manager.get_dataframe()
        if df is None:
            return
        
        options = self._get_search_options()
        
        # Find affected rows
        if not self._matches:
            self._matches = self._search_dataframe(df, find_text, options)
        
        if not self._matches:
            self._status_label.setText("没有找到匹配项")
            return
        
        # Get unique rows
        affected_rows = list(set(m["row"] for m in self._matches))
        affected_rows.sort()
        
        # Create preview DataFrame
        import re
        
        pattern_str = find_text
        if not options.get("regex", False):
            pattern_str = re.escape(find_text)
        
        if options.get("whole_word", False):
            pattern_str = r'\b' + pattern_str + r'\b'
        
        flags = 0 if options.get("case_sensitive", False) else re.IGNORECASE
        pattern = re.compile(pattern_str, flags)
        
        # Build preview data
        preview_df = df.loc[affected_rows].copy()
        
        columns = options.get("columns", [])
        if not columns:
            columns = list(df.columns)
        
        for col in columns:
            if col in preview_df.columns:
                preview_df[col] = preview_df[col].astype(str).str.replace(
                    pattern, f"[{replace_text}]", regex=True
                )
        
        # Display preview
        self._display_preview(preview_df)
        self._tabs.setCurrentIndex(1)
    
    def _display_preview(self, df: pd.DataFrame) -> None:
        """Display preview DataFrame."""
        self._preview_table.clear()
        self._preview_table.setRowCount(len(df))
        self._preview_table.setColumnCount(len(df.columns))
        self._preview_table.setHorizontalHeaderLabels([str(c) for c in df.columns])
        
        for row_idx, (idx, row) in enumerate(df.iterrows()):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value) if pd.notna(value) else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self._preview_table.setItem(row_idx, col_idx, item)
        
        self._preview_table.resizeColumnsToContents()
    
    def set_find_text(self, text: str) -> None:
        """
        Set the find text.
        
        Args:
            text: The text to set.
        """
        self._find_input.setText(text)
    
    def set_selected_columns(self, columns: List[str]) -> None:
        """
        Set the selected columns for search.
        
        Args:
            columns: List of column names.
        """
        self._scope_selected.setChecked(True)
        self._column_list.setEnabled(True)
        
        for i in range(self._column_list.count()):
            item = self._column_list.item(i)
            item.setSelected(item.text() in columns)