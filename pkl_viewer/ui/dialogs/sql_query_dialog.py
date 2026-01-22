"""
SQL Query Dialog module - Dialog for executing SQL queries on DataFrame.

This module provides the SQLQueryDialog class that allows users to write
and execute SQL queries on the loaded DataFrame.
"""

from __future__ import annotations

import time
from typing import Optional, List, TYPE_CHECKING

from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import (
    QFont,
    QSyntaxHighlighter,
    QTextCharFormat,
    QColor,
    QTextDocument,
)
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QWidget,
    QLabel,
    QTextEdit,
    QPlainTextEdit,
    QPushButton,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QGroupBox,
    QTreeWidget,
    QTreeWidgetItem,
    QHeaderView,
    QMessageBox,
    QFileDialog,
    QTabWidget,
    QFrame,
    QSizePolicy,
)

import pandas as pd

if TYPE_CHECKING:
    from pkl_viewer.core.query_engine import QueryEngine
    from pkl_viewer.core.data_manager import DataManager


class SQLSyntaxHighlighter(QSyntaxHighlighter):
    """
    Syntax highlighter for SQL queries.
    
    Highlights SQL keywords, strings, numbers, and comments.
    """
    
    # SQL keywords
    KEYWORDS = [
        'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'NOT', 'IN', 'LIKE',
        'BETWEEN', 'IS', 'NULL', 'AS', 'ON', 'JOIN', 'LEFT', 'RIGHT',
        'INNER', 'OUTER', 'FULL', 'CROSS', 'ORDER', 'BY', 'ASC', 'DESC',
        'GROUP', 'HAVING', 'LIMIT', 'OFFSET', 'UNION', 'ALL', 'DISTINCT',
        'TOP', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'CAST', 'COALESCE',
        'NULLIF', 'EXISTS', 'ANY', 'SOME',
    ]
    
    # SQL functions
    FUNCTIONS = [
        'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'ROUND', 'ABS', 'UPPER',
        'LOWER', 'LENGTH', 'SUBSTR', 'TRIM', 'LTRIM', 'RTRIM', 'REPLACE',
        'INSTR', 'DATE', 'TIME', 'DATETIME', 'STRFTIME', 'TYPEOF',
        'IFNULL', 'IIF', 'PRINTF', 'GROUP_CONCAT', 'RANDOM',
    ]
    
    def __init__(self, document: QTextDocument) -> None:
        """Initialize the highlighter."""
        super().__init__(document)
        self._setup_formats()
    
    def _setup_formats(self) -> None:
        """Setup text formats for different token types."""
        # Keyword format (blue, bold)
        self._keyword_format = QTextCharFormat()
        self._keyword_format.setForeground(QColor("#0000FF"))
        self._keyword_format.setFontWeight(QFont.Bold)
        
        # Function format (purple)
        self._function_format = QTextCharFormat()
        self._function_format.setForeground(QColor("#8B008B"))
        self._function_format.setFontWeight(QFont.Bold)
        
        # String format (green)
        self._string_format = QTextCharFormat()
        self._string_format.setForeground(QColor("#008000"))
        
        # Number format (orange)
        self._number_format = QTextCharFormat()
        self._number_format.setForeground(QColor("#FF8C00"))
        
        # Comment format (gray, italic)
        self._comment_format = QTextCharFormat()
        self._comment_format.setForeground(QColor("#808080"))
        self._comment_format.setFontItalic(True)
        
        # Operator format (dark red)
        self._operator_format = QTextCharFormat()
        self._operator_format.setForeground(QColor("#8B0000"))
    
    def highlightBlock(self, text: str) -> None:
        """Highlight a block of text."""
        # Highlight keywords
        for keyword in self.KEYWORDS:
            self._highlight_word(text, keyword, self._keyword_format)
        
        # Highlight functions
        for func in self.FUNCTIONS:
            self._highlight_word(text, func, self._function_format)
        
        # Highlight strings (single quotes)
        self._highlight_strings(text)
        
        # Highlight numbers
        self._highlight_numbers(text)
        
        # Highlight comments
        self._highlight_comments(text)
    
    def _highlight_word(self, text: str, word: str, fmt: QTextCharFormat) -> None:
        """Highlight a specific word."""
        import re
        pattern = re.compile(r'\b' + word + r'\b', re.IGNORECASE)
        for match in pattern.finditer(text):
            self.setFormat(match.start(), match.end() - match.start(), fmt)
    
    def _highlight_strings(self, text: str) -> None:
        """Highlight string literals."""
        in_string = False
        start = 0
        
        for i, char in enumerate(text):
            if char == "'" and (i == 0 or text[i-1] != '\\'):
                if not in_string:
                    in_string = True
                    start = i
                else:
                    in_string = False
                    self.setFormat(start, i - start + 1, self._string_format)
    
    def _highlight_numbers(self, text: str) -> None:
        """Highlight numeric literals."""
        import re
        pattern = re.compile(r'\b\d+\.?\d*\b')
        for match in pattern.finditer(text):
            self.setFormat(match.start(), match.end() - match.start(), self._number_format)
    
    def _highlight_comments(self, text: str) -> None:
        """Highlight comments."""
        # Single line comments starting with --
        idx = text.find('--')
        if idx >= 0:
            self.setFormat(idx, len(text) - idx, self._comment_format)


class SQLQueryDialog(QDialog):
    """
    Dialog for executing SQL queries on DataFrame.
    
    Features:
    - SQL editor with syntax highlighting
    - Table structure display
    - Query history
    - SQL templates
    - Result display with export options
    
    Signals:
        query_executed: Emitted when a query is successfully executed (DataFrame)
        apply_as_filter: Emitted when user wants to apply result as filter (DataFrame)
    """
    
    query_executed = pyqtSignal(object)  # DataFrame
    apply_as_filter = pyqtSignal(object)  # DataFrame
    
    def __init__(
        self,
        query_engine: "QueryEngine",
        data_manager: "DataManager",
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the SQL query dialog.
        
        Args:
            query_engine: The query engine instance.
            data_manager: The data manager instance.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._query_engine = query_engine
        self._data_manager = data_manager
        self._last_result: Optional[pd.DataFrame] = None
        
        self._setup_ui()
        self._connect_signals()
        self._load_initial_data()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("SQL 查询")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)
        
        layout = QVBoxLayout(self)
        
        # Main splitter (horizontal)
        main_splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Table structure
        left_panel = self._create_structure_panel()
        main_splitter.addWidget(left_panel)
        
        # Right panel - Query and results
        right_panel = self._create_query_panel()
        main_splitter.addWidget(right_panel)
        
        # Set splitter sizes
        main_splitter.setSizes([250, 750])
        
        layout.addWidget(main_splitter)
        
        # Bottom buttons
        button_layout = QHBoxLayout()
        
        self._btn_close = QPushButton("关闭")
        self._btn_close.clicked.connect(self.accept)
        
        button_layout.addStretch()
        button_layout.addWidget(self._btn_close)
        
        layout.addLayout(button_layout)
    
    def _create_structure_panel(self) -> QWidget:
        """Create the table structure panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Table structure tree
        group = QGroupBox("表结构")
        group_layout = QVBoxLayout(group)
        
        self._structure_tree = QTreeWidget()
        self._structure_tree.setHeaderLabels(["名称", "类型"])
        self._structure_tree.setAlternatingRowColors(True)
        self._structure_tree.itemDoubleClicked.connect(self._on_structure_item_double_clicked)
        
        group_layout.addWidget(self._structure_tree)
        layout.addWidget(group)
        
        # SQL Functions tree
        func_group = QGroupBox("SQL 函数")
        func_layout = QVBoxLayout(func_group)
        
        self._functions_tree = QTreeWidget()
        self._functions_tree.setHeaderLabels(["函数"])
        self._functions_tree.setAlternatingRowColors(True)
        self._functions_tree.itemDoubleClicked.connect(self._on_function_double_clicked)
        
        func_layout.addWidget(self._functions_tree)
        layout.addWidget(func_group)
        
        return panel
    
    def _create_query_panel(self) -> QWidget:
        """Create the query and results panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Vertical splitter for query and results
        splitter = QSplitter(Qt.Vertical)
        
        # Top - Query editor
        query_widget = self._create_query_editor()
        splitter.addWidget(query_widget)
        
        # Bottom - Results
        results_widget = self._create_results_panel()
        splitter.addWidget(results_widget)
        
        # Set splitter sizes
        splitter.setSizes([300, 400])
        
        layout.addWidget(splitter)
        
        return panel
    
    def _create_query_editor(self) -> QWidget:
        """Create the SQL query editor."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        # History combo
        toolbar.addWidget(QLabel("历史:"))
        self._history_combo = QComboBox()
        self._history_combo.setMinimumWidth(200)
        self._history_combo.currentIndexChanged.connect(self._on_history_selected)
        toolbar.addWidget(self._history_combo)
        
        # Templates combo
        toolbar.addWidget(QLabel("模板:"))
        self._template_combo = QComboBox()
        self._template_combo.setMinimumWidth(150)
        self._template_combo.currentIndexChanged.connect(self._on_template_selected)
        toolbar.addWidget(self._template_combo)
        
        toolbar.addStretch()
        
        # Clear button
        self._btn_clear = QPushButton("清空")
        self._btn_clear.clicked.connect(self._on_clear_query)
        toolbar.addWidget(self._btn_clear)
        
        layout.addLayout(toolbar)
        
        # SQL Editor
        self._sql_editor = QPlainTextEdit()
        self._sql_editor.setPlaceholderText("在此输入SQL查询...\n例如: SELECT * FROM df WHERE column > 10")
        
        # Set monospace font
        font = QFont("Consolas", 11)
        font.setStyleHint(QFont.Monospace)
        self._sql_editor.setFont(font)
        
        # Apply syntax highlighting
        self._highlighter = SQLSyntaxHighlighter(self._sql_editor.document())
        
        layout.addWidget(self._sql_editor)
        
        # Execute buttons
        exec_layout = QHBoxLayout()
        
        self._btn_validate = QPushButton("验证")
        self._btn_validate.clicked.connect(self._on_validate)
        exec_layout.addWidget(self._btn_validate)
        
        self._btn_execute = QPushButton("执行 (Ctrl+Enter)")
        self._btn_execute.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self._btn_execute.clicked.connect(self._on_execute)
        exec_layout.addWidget(self._btn_execute)
        
        exec_layout.addStretch()
        
        # Status label
        self._status_label = QLabel("")
        exec_layout.addWidget(self._status_label)
        
        layout.addLayout(exec_layout)
        
        return widget
    
    def _create_results_panel(self) -> QWidget:
        """Create the results display panel."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Results header
        header_layout = QHBoxLayout()
        
        self._results_label = QLabel("查询结果")
        self._results_label.setStyleSheet("font-weight: bold;")
        header_layout.addWidget(self._results_label)
        
        header_layout.addStretch()
        
        # Export button
        self._btn_export = QPushButton("导出结果")
        self._btn_export.setEnabled(False)
        self._btn_export.clicked.connect(self._on_export_results)
        header_layout.addWidget(self._btn_export)
        
        # Apply as filter button
        self._btn_apply_filter = QPushButton("应用为过滤器")
        self._btn_apply_filter.setEnabled(False)
        self._btn_apply_filter.clicked.connect(self._on_apply_as_filter)
        header_layout.addWidget(self._btn_apply_filter)
        
        layout.addLayout(header_layout)
        
        # Tab widget for results and errors
        self._results_tabs = QTabWidget()
        
        # Results table
        self._results_table = QTableWidget()
        self._results_table.setAlternatingRowColors(True)
        self._results_table.horizontalHeader().setStretchLastSection(True)
        self._results_tabs.addTab(self._results_table, "结果")
        
        # Error/Info text
        self._info_text = QTextEdit()
        self._info_text.setReadOnly(True)
        self._results_tabs.addTab(self._info_text, "信息")
        
        layout.addWidget(self._results_tabs)
        
        # Results info bar
        info_bar = QFrame()
        info_bar.setFrameStyle(QFrame.StyledPanel)
        info_layout = QHBoxLayout(info_bar)
        info_layout.setContentsMargins(8, 4, 8, 4)
        
        self._row_count_label = QLabel("行数: 0")
        info_layout.addWidget(self._row_count_label)
        
        self._exec_time_label = QLabel("执行时间: 0.00s")
        info_layout.addWidget(self._exec_time_label)
        
        info_layout.addStretch()
        
        layout.addWidget(info_bar)
        
        return widget
    
    def _connect_signals(self) -> None:
        """Connect signals."""
        # Keyboard shortcuts
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence
        
        # Ctrl+Enter to execute
        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        shortcut.activated.connect(self._on_execute)
    
    def _load_initial_data(self) -> None:
        """Load initial data into the dialog."""
        self._load_structure()
        self._load_functions()
        self._load_templates()
        self._load_history()
        self._load_sample_queries()
    
    def _load_structure(self) -> None:
        """Load table structure into the tree."""
        self._structure_tree.clear()
        
        # Get table name and columns
        table_name = self._query_engine.get_table_name()
        columns = self._query_engine.get_column_info()
        
        # Add table item
        table_item = QTreeWidgetItem([table_name, "TABLE"])
        table_item.setExpanded(True)
        
        # Add column items
        for col_info in columns:
            col_item = QTreeWidgetItem([col_info["name"], col_info["dtype"]])
            table_item.addChild(col_item)
        
        self._structure_tree.addTopLevelItem(table_item)
        
        # Add any additional registered tables
        for table in self._query_engine.get_registered_tables():
            if table != table_name:
                other_item = QTreeWidgetItem([table, "TABLE"])
                self._structure_tree.addTopLevelItem(other_item)
        
        self._structure_tree.expandAll()
    
    def _load_functions(self) -> None:
        """Load SQL functions into the tree."""
        self._functions_tree.clear()
        
        functions = self._query_engine.get_available_functions()
        
        for category, funcs in functions.items():
            category_item = QTreeWidgetItem([category])
            category_item.setExpanded(False)
            
            for func in funcs:
                func_item = QTreeWidgetItem([func])
                category_item.addChild(func_item)
            
            self._functions_tree.addTopLevelItem(category_item)
    
    def _load_templates(self) -> None:
        """Load SQL templates into the combo box."""
        self._template_combo.clear()
        self._template_combo.addItem("选择模板...")
        
        templates = self._query_engine.get_sql_templates()
        for name, sql in templates:
            self._template_combo.addItem(name, sql)
    
    def _load_history(self) -> None:
        """Load query history into the combo box."""
        self._history_combo.clear()
        self._history_combo.addItem("选择历史查询...")
        
        recent = self._query_engine.get_recent_queries(20)
        for sql in recent:
            # Truncate long queries for display
            display = sql[:50] + "..." if len(sql) > 50 else sql
            self._history_combo.addItem(display, sql)
    
    def _load_sample_queries(self) -> None:
        """Load sample queries if editor is empty."""
        samples = self._query_engine.get_sample_queries()
        if samples and not self._sql_editor.toPlainText():
            self._sql_editor.setPlainText(samples[0])
    
    def _on_structure_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Handle double-click on structure item."""
        # Insert column name at cursor
        text = item.text(0)
        if item.parent() is not None:  # It's a column
            # Quote if contains spaces
            if ' ' in text:
                text = f'"{text}"'
            cursor = self._sql_editor.textCursor()
            cursor.insertText(text)
    
    def _on_function_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Handle double-click on function item."""
        if item.parent() is not None:  # It's a function
            text = item.text(0) + "()"
            cursor = self._sql_editor.textCursor()
            cursor.insertText(text)
            # Move cursor inside parentheses
            cursor.movePosition(cursor.Left)
            self._sql_editor.setTextCursor(cursor)
    
    def _on_history_selected(self, index: int) -> None:
        """Handle history selection."""
        if index > 0:
            sql = self._history_combo.itemData(index)
            if sql:
                self._sql_editor.setPlainText(sql)
            self._history_combo.setCurrentIndex(0)
    
    def _on_template_selected(self, index: int) -> None:
        """Handle template selection."""
        if index > 0:
            sql = self._template_combo.itemData(index)
            if sql:
                self._sql_editor.setPlainText(sql)
            self._template_combo.setCurrentIndex(0)
    
    def _on_clear_query(self) -> None:
        """Clear the query editor."""
        self._sql_editor.clear()
    
    def _on_validate(self) -> None:
        """Validate the current query."""
        sql = self._sql_editor.toPlainText().strip()
        if not sql:
            self._show_info("请输入SQL查询")
            return
        
        is_valid, error = self._query_engine.validate_query(sql)
        
        if is_valid:
            explanation = self._query_engine.explain_query(sql)
            self._show_info(f"✓ 查询语法有效\n\n查询说明: {explanation}")
            self._status_label.setText("✓ 语法有效")
            self._status_label.setStyleSheet("color: green;")
        else:
            self._show_error(f"✗ 查询无效\n\n错误: {error}")
            self._status_label.setText("✗ 语法错误")
            self._status_label.setStyleSheet("color: red;")
    
    def _on_execute(self) -> None:
        """Execute the current query."""
        sql = self._sql_editor.toPlainText().strip()
        if not sql:
            self._show_info("请输入SQL查询")
            return
        
        # Update status
        self._status_label.setText("执行中...")
        self._status_label.setStyleSheet("color: blue;")
        self._btn_execute.setEnabled(False)
        
        # Use QTimer to allow UI update
        QTimer.singleShot(10, lambda: self._execute_query(sql))
    
    def _execute_query(self, sql: str) -> None:
        """Execute the query and display results."""
        try:
            result = self._query_engine.execute_query(sql)
            
            if result.success:
                self._display_results(result.data)
                self._last_result = result.data
                
                # Update info
                self._row_count_label.setText(f"行数: {result.row_count}")
                self._exec_time_label.setText(f"执行时间: {result.execution_time:.3f}s")
                self._status_label.setText("✓ 执行成功")
                self._status_label.setStyleSheet("color: green;")
                
                # Enable export buttons
                self._btn_export.setEnabled(True)
                self._btn_apply_filter.setEnabled(True)
                
                # Update history
                self._load_history()
                
                # Show results tab
                self._results_tabs.setCurrentIndex(0)
                
                # Emit signal
                self.query_executed.emit(result.data)
            else:
                self._show_error(f"查询执行失败:\n\n{result.error_message}")
                self._status_label.setText("✗ 执行失败")
                self._status_label.setStyleSheet("color: red;")
                self._results_tabs.setCurrentIndex(1)
        finally:
            self._btn_execute.setEnabled(True)
    
    def _display_results(self, df: pd.DataFrame) -> None:
        """Display query results in the table."""
        self._results_table.clear()
        
        if df is None or df.empty:
            self._results_table.setRowCount(0)
            self._results_table.setColumnCount(0)
            self._results_label.setText("查询结果 (无数据)")
            return
        
        # Set dimensions
        self._results_table.setRowCount(len(df))
        self._results_table.setColumnCount(len(df.columns))
        
        # Set headers
        self._results_table.setHorizontalHeaderLabels([str(c) for c in df.columns])
        
        # Fill data
        for row_idx in range(len(df)):
            for col_idx in range(len(df.columns)):
                value = df.iloc[row_idx, col_idx]
                item = QTableWidgetItem(str(value) if pd.notna(value) else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self._results_table.setItem(row_idx, col_idx, item)
        
        # Adjust column widths
        self._results_table.resizeColumnsToContents()
        
        self._results_label.setText(f"查询结果 ({len(df)} 行)")
    
    def _show_info(self, message: str) -> None:
        """Show info message."""
        self._info_text.setStyleSheet("color: black;")
        self._info_text.setText(message)
        self._results_tabs.setCurrentIndex(1)
    
    def _show_error(self, message: str) -> None:
        """Show error message."""
        self._info_text.setStyleSheet("color: red;")
        self._info_text.setText(message)
        self._results_tabs.setCurrentIndex(1)
    
    def _on_export_results(self) -> None:
        """Export query results."""
        if self._last_result is None or self._last_result.empty:
            QMessageBox.information(self, "提示", "没有可导出的结果")
            return
        
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "导出查询结果",
            "query_result.csv",
            "CSV文件 (*.csv);;Excel文件 (*.xlsx);;JSON文件 (*.json)"
        )
        
        if not file_path:
            return
        
        try:
            if file_path.endswith('.csv'):
                self._last_result.to_csv(file_path, index=False)
            elif file_path.endswith('.xlsx'):
                self._last_result.to_excel(file_path, index=False)
            elif file_path.endswith('.json'):
                self._last_result.to_json(file_path, orient='records', force_ascii=False, indent=2)
            
            QMessageBox.information(self, "成功", f"结果已导出到:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"导出失败:\n{str(e)}")
    
    def _on_apply_as_filter(self) -> None:
        """Apply query result as filter."""
        if self._last_result is None or self._last_result.empty:
            QMessageBox.information(self, "提示", "没有可应用的结果")
            return
        
        reply = QMessageBox.question(
            self,
            "确认",
            f"是否将查询结果 ({len(self._last_result)} 行) 应用为当前数据的过滤器?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.apply_as_filter.emit(self._last_result)
            self.accept()
    
    def set_query(self, sql: str) -> None:
        """
        Set the SQL query text.
        
        Args:
            sql: The SQL query to set.
        """
        self._sql_editor.setPlainText(sql)
    
    def get_query(self) -> str:
        """
        Get the current SQL query text.
        
        Returns:
            The current SQL query.
        """
        return self._sql_editor.toPlainText()
    
    def get_last_result(self) -> Optional[pd.DataFrame]:
        """
        Get the last query result.
        
        Returns:
            The last query result DataFrame, or None.
        """
        return self._last_result