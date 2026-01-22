"""
Export Dialog module - Dialog for configuring data export.

This module provides a dialog for configuring and executing data export
to various formats including CSV, Excel, JSON, SQL, HTML, and PKL.
"""

from __future__ import annotations

from typing import List, Optional

import pandas as pd
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLabel,
    QComboBox,
    QLineEdit,
    QSpinBox,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QPushButton,
    QFileDialog,
    QTextEdit,
    QListWidget,
    QListWidgetItem,
    QTabWidget,
    QWidget,
    QMessageBox,
    QProgressDialog,
    QSplitter,
    QFrame,
)

from pkl_viewer.core.data_manager import DataManager
from pkl_viewer.core.export_manager import (
    ExportManager,
    ExportConfig,
    ExportFormat,
    JSONOrient,
    CompressionType,
    CSVExportOptions,
    ExcelExportOptions,
    JSONExportOptions,
    SQLExportOptions,
    HTMLExportOptions,
    PKLExportOptions,
)


class ExportDialog(QDialog):
    """
    Dialog for configuring and executing data export.
    
    This dialog provides:
    - Format selection
    - Format-specific options
    - Column selection
    - Data range selection
    - Export preview
    - Progress indication
    
    Signals:
        export_completed: Emitted when export is successful (file_path).
    """
    
    export_completed = pyqtSignal(str)
    
    def __init__(
        self,
        data_manager: DataManager,
        selected_rows: Optional[List[int]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the export dialog.
        
        Args:
            data_manager: The data manager instance.
            selected_rows: Optional list of selected row indices.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._selected_rows = selected_rows or []
        self._export_manager = ExportManager(self)
        
        self._setup_ui()
        self._connect_signals()
        self._update_preview()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("导出数据")
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # Create main splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Configuration
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # Format selection
        format_group = self._create_format_group()
        left_layout.addWidget(format_group)
        
        # Data range selection
        range_group = self._create_range_group()
        left_layout.addWidget(range_group)
        
        # Column selection
        column_group = self._create_column_group()
        left_layout.addWidget(column_group)
        
        # File path
        path_group = self._create_path_group()
        left_layout.addWidget(path_group)
        
        left_layout.addStretch()
        
        splitter.addWidget(left_panel)
        
        # Right panel - Options and Preview
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # Options tabs
        self._options_tabs = self._create_options_tabs()
        right_layout.addWidget(self._options_tabs)
        
        # Preview
        preview_group = self._create_preview_group()
        right_layout.addWidget(preview_group)
        
        splitter.addWidget(right_panel)
        
        # Set splitter sizes
        splitter.setSizes([350, 450])
        
        layout.addWidget(splitter)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self._preview_btn = QPushButton("刷新预览")
        self._preview_btn.clicked.connect(self._update_preview)
        button_layout.addWidget(self._preview_btn)
        
        self._export_btn = QPushButton("导出")
        self._export_btn.setDefault(True)
        self._export_btn.clicked.connect(self._on_export)
        button_layout.addWidget(self._export_btn)
        
        self._cancel_btn = QPushButton("取消")
        self._cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self._cancel_btn)
        
        layout.addLayout(button_layout)
    
    def _create_format_group(self) -> QGroupBox:
        """Create format selection group."""
        group = QGroupBox("导出格式")
        layout = QFormLayout(group)
        
        self._format_combo = QComboBox()
        self._format_combo.addItem("CSV (逗号分隔)", ExportFormat.CSV)
        self._format_combo.addItem("Excel (xlsx)", ExportFormat.EXCEL)
        self._format_combo.addItem("JSON", ExportFormat.JSON)
        self._format_combo.addItem("SQL", ExportFormat.SQL)
        self._format_combo.addItem("HTML", ExportFormat.HTML)
        self._format_combo.addItem("PKL (Pickle)", ExportFormat.PKL)
        
        layout.addRow("格式:", self._format_combo)
        
        return group
    
    def _create_range_group(self) -> QGroupBox:
        """Create data range selection group."""
        group = QGroupBox("数据范围")
        layout = QVBoxLayout(group)
        
        self._range_group = QButtonGroup(self)
        
        df = self._data_manager.get_dataframe()
        total_rows = len(df) if df is not None else 0
        
        self._range_all = QRadioButton(f"全部数据 ({total_rows} 行)")
        self._range_all.setChecked(True)
        self._range_group.addButton(self._range_all, 0)
        layout.addWidget(self._range_all)
        
        # Check if there's filtered data
        filtered_rows = self._data_manager.get_filtered_row_count()
        self._range_filtered = QRadioButton(f"过滤后数据 ({filtered_rows} 行)")
        self._range_filtered.setEnabled(filtered_rows != total_rows)
        self._range_group.addButton(self._range_filtered, 1)
        layout.addWidget(self._range_filtered)
        
        selected_count = len(self._selected_rows)
        self._range_selected = QRadioButton(f"选中行 ({selected_count} 行)")
        self._range_selected.setEnabled(selected_count > 0)
        self._range_group.addButton(self._range_selected, 2)
        layout.addWidget(self._range_selected)
        
        return group
    
    def _create_column_group(self) -> QGroupBox:
        """Create column selection group."""
        group = QGroupBox("列选择")
        layout = QVBoxLayout(group)
        
        # Select all / Deselect all buttons
        btn_layout = QHBoxLayout()
        
        select_all_btn = QPushButton("全选")
        select_all_btn.clicked.connect(self._select_all_columns)
        btn_layout.addWidget(select_all_btn)
        
        deselect_all_btn = QPushButton("取消全选")
        deselect_all_btn.clicked.connect(self._deselect_all_columns)
        btn_layout.addWidget(deselect_all_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Column list
        self._column_list = QListWidget()
        self._column_list.setMaximumHeight(150)
        
        df = self._data_manager.get_dataframe()
        if df is not None:
            for col in df.columns:
                item = QListWidgetItem(str(col))
                item.setCheckState(Qt.Checked)
                item.setData(Qt.UserRole, str(col))
                self._column_list.addItem(item)
        
        layout.addWidget(self._column_list)
        
        return group
    
    def _create_path_group(self) -> QGroupBox:
        """Create file path selection group."""
        group = QGroupBox("保存位置")
        layout = QHBoxLayout(group)
        
        self._path_edit = QLineEdit()
        self._path_edit.setPlaceholderText("选择保存路径...")
        layout.addWidget(self._path_edit)
        
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_path)
        layout.addWidget(browse_btn)
        
        return group
    
    def _create_options_tabs(self) -> QTabWidget:
        """Create format-specific options tabs."""
        tabs = QTabWidget()
        
        # CSV options
        csv_tab = self._create_csv_options()
        tabs.addTab(csv_tab, "CSV")
        
        # Excel options
        excel_tab = self._create_excel_options()
        tabs.addTab(excel_tab, "Excel")
        
        # JSON options
        json_tab = self._create_json_options()
        tabs.addTab(json_tab, "JSON")
        
        # SQL options
        sql_tab = self._create_sql_options()
        tabs.addTab(sql_tab, "SQL")
        
        # HTML options
        html_tab = self._create_html_options()
        tabs.addTab(html_tab, "HTML")
        
        # PKL options
        pkl_tab = self._create_pkl_options()
        tabs.addTab(pkl_tab, "PKL")
        
        return tabs
    
    def _create_csv_options(self) -> QWidget:
        """Create CSV options panel."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Separator
        self._csv_separator = QComboBox()
        self._csv_separator.addItem("逗号 (,)", ",")
        self._csv_separator.addItem("分号 (;)", ";")
        self._csv_separator.addItem("制表符 (Tab)", "\t")
        self._csv_separator.addItem("竖线 (|)", "|")
        layout.addRow("分隔符:", self._csv_separator)
        
        # Encoding
        self._csv_encoding = QComboBox()
        self._csv_encoding.addItem("UTF-8", "utf-8")
        self._csv_encoding.addItem("UTF-8 with BOM", "utf-8-sig")
        self._csv_encoding.addItem("GBK", "gbk")
        self._csv_encoding.addItem("GB2312", "gb2312")
        self._csv_encoding.addItem("Latin-1", "latin-1")
        layout.addRow("编码:", self._csv_encoding)
        
        # Quote character
        self._csv_quote = QComboBox()
        self._csv_quote.addItem('双引号 (")', '"')
        self._csv_quote.addItem("单引号 (')", "'")
        layout.addRow("引号字符:", self._csv_quote)
        
        # Include header
        self._csv_header = QCheckBox("包含表头")
        self._csv_header.setChecked(True)
        layout.addRow("", self._csv_header)
        
        # Include index
        self._csv_index = QCheckBox("包含索引")
        self._csv_index.setChecked(False)
        layout.addRow("", self._csv_index)
        
        return widget
    
    def _create_excel_options(self) -> QWidget:
        """Create Excel options panel."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Sheet name
        self._excel_sheet = QLineEdit("Sheet1")
        layout.addRow("工作表名称:", self._excel_sheet)
        
        # Include index
        self._excel_index = QCheckBox("包含索引")
        self._excel_index.setChecked(False)
        layout.addRow("", self._excel_index)
        
        # Freeze first row
        self._excel_freeze = QCheckBox("冻结首行")
        self._excel_freeze.setChecked(True)
        layout.addRow("", self._excel_freeze)
        
        return widget
    
    def _create_json_options(self) -> QWidget:
        """Create JSON options panel."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Orient
        self._json_orient = QComboBox()
        self._json_orient.addItem("Records [{col: val}, ...]", JSONOrient.RECORDS.value)
        self._json_orient.addItem("Columns {col: {idx: val}}", JSONOrient.COLUMNS.value)
        self._json_orient.addItem("Index {idx: {col: val}}", JSONOrient.INDEX.value)
        self._json_orient.addItem("Values [[val], ...]", JSONOrient.VALUES.value)
        self._json_orient.addItem("Split {index, columns, data}", JSONOrient.SPLIT.value)
        self._json_orient.addItem("Table {schema, data}", JSONOrient.TABLE.value)
        layout.addRow("方向:", self._json_orient)
        
        # Indent
        self._json_indent = QSpinBox()
        self._json_indent.setRange(0, 8)
        self._json_indent.setValue(2)
        layout.addRow("缩进:", self._json_indent)
        
        # Force ASCII
        self._json_ascii = QCheckBox("强制 ASCII")
        self._json_ascii.setChecked(False)
        layout.addRow("", self._json_ascii)
        
        return widget
    
    def _create_sql_options(self) -> QWidget:
        """Create SQL options panel."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Table name
        self._sql_table = QLineEdit("data")
        layout.addRow("表名:", self._sql_table)
        
        # Include CREATE TABLE
        self._sql_create = QCheckBox("包含 CREATE TABLE")
        self._sql_create.setChecked(True)
        layout.addRow("", self._sql_create)
        
        # Include DROP TABLE
        self._sql_drop = QCheckBox("包含 DROP TABLE IF EXISTS")
        self._sql_drop.setChecked(False)
        layout.addRow("", self._sql_drop)
        
        # Dialect
        self._sql_dialect = QComboBox()
        self._sql_dialect.addItem("SQLite", "sqlite")
        self._sql_dialect.addItem("MySQL", "mysql")
        self._sql_dialect.addItem("PostgreSQL", "postgresql")
        layout.addRow("SQL 方言:", self._sql_dialect)
        
        return widget
    
    def _create_html_options(self) -> QWidget:
        """Create HTML options panel."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Include style
        self._html_style = QCheckBox("包含样式")
        self._html_style.setChecked(True)
        layout.addRow("", self._html_style)
        
        # Table class
        self._html_class = QLineEdit("dataframe")
        layout.addRow("表格类名:", self._html_class)
        
        # Table ID
        self._html_id = QLineEdit()
        self._html_id.setPlaceholderText("可选")
        layout.addRow("表格 ID:", self._html_id)
        
        # Include index
        self._html_index = QCheckBox("包含索引")
        self._html_index.setChecked(False)
        layout.addRow("", self._html_index)
        
        return widget
    
    def _create_pkl_options(self) -> QWidget:
        """Create PKL options panel."""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Compression
        self._pkl_compression = QComboBox()
        self._pkl_compression.addItem("无压缩", "none")
        self._pkl_compression.addItem("GZIP", "gzip")
        self._pkl_compression.addItem("BZ2", "bz2")
        self._pkl_compression.addItem("XZ", "xz")
        self._pkl_compression.addItem("ZIP", "zip")
        layout.addRow("压缩:", self._pkl_compression)
        
        # Protocol
        self._pkl_protocol = QSpinBox()
        self._pkl_protocol.setRange(0, 5)
        self._pkl_protocol.setValue(5)
        layout.addRow("协议版本:", self._pkl_protocol)
        
        return widget
    
    def _create_preview_group(self) -> QGroupBox:
        """Create preview group."""
        group = QGroupBox("导出预览")
        layout = QVBoxLayout(group)
        
        self._preview_text = QTextEdit()
        self._preview_text.setReadOnly(True)
        self._preview_text.setFont(self._get_monospace_font())
        layout.addWidget(self._preview_text)
        
        return group
    
    def _get_monospace_font(self):
        """Get a monospace font."""
        from PyQt5.QtGui import QFont
        font = QFont("Consolas", 9)
        font.setStyleHint(QFont.Monospace)
        return font
    
    def _connect_signals(self) -> None:
        """Connect signals."""
        self._format_combo.currentIndexChanged.connect(self._on_format_changed)
        self._export_manager.export_completed.connect(self._on_export_completed)
        self._export_manager.export_failed.connect(self._on_export_failed)
    
    def _on_format_changed(self, index: int) -> None:
        """Handle format selection change."""
        format_type = self._format_combo.currentData()
        
        # Update options tab
        tab_map = {
            ExportFormat.CSV: 0,
            ExportFormat.EXCEL: 1,
            ExportFormat.JSON: 2,
            ExportFormat.SQL: 3,
            ExportFormat.HTML: 4,
            ExportFormat.PKL: 5,
        }
        self._options_tabs.setCurrentIndex(tab_map.get(format_type, 0))
        
        # Update file path extension
        self._update_path_extension()
        
        # Update preview
        self._update_preview()
    
    def _update_path_extension(self) -> None:
        """Update file path extension based on format."""
        current_path = self._path_edit.text()
        if not current_path:
            return
        
        format_type = self._format_combo.currentData()
        new_ext = ExportManager.get_default_extension(format_type)
        
        # Replace extension
        import os
        base, _ = os.path.splitext(current_path)
        self._path_edit.setText(base + new_ext)
    
    def _browse_path(self) -> None:
        """Browse for save path."""
        format_type = self._format_combo.currentData()
        file_filter = ExportManager.get_file_filter(format_type)
        default_ext = ExportManager.get_default_extension(format_type)
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "选择保存位置",
            f"export{default_ext}",
            file_filter,
        )
        
        if file_path:
            self._path_edit.setText(file_path)
    
    def _select_all_columns(self) -> None:
        """Select all columns."""
        for i in range(self._column_list.count()):
            self._column_list.item(i).setCheckState(Qt.Checked)
    
    def _deselect_all_columns(self) -> None:
        """Deselect all columns."""
        for i in range(self._column_list.count()):
            self._column_list.item(i).setCheckState(Qt.Unchecked)
    
    def _get_selected_columns(self) -> List[str]:
        """Get list of selected columns."""
        columns = []
        for i in range(self._column_list.count()):
            item = self._column_list.item(i)
            if item.checkState() == Qt.Checked:
                columns.append(item.data(Qt.UserRole))
        return columns
    
    def _get_export_config(self) -> ExportConfig:
        """Build export configuration from UI."""
        config = ExportConfig()
        
        # Format
        config.format = self._format_combo.currentData()
        
        # File path
        config.file_path = self._path_edit.text()
        
        # Columns
        config.columns = self._get_selected_columns()
        
        # Data range
        if self._range_all.isChecked():
            config.data_range = "all"
        elif self._range_filtered.isChecked():
            config.data_range = "filtered"
        elif self._range_selected.isChecked():
            config.data_range = "selected"
            config.selected_rows = self._selected_rows
        
        # CSV options
        config.csv_options = CSVExportOptions(
            separator=self._csv_separator.currentData(),
            encoding=self._csv_encoding.currentData(),
            include_header=self._csv_header.isChecked(),
            include_index=self._csv_index.isChecked(),
            quote_char=self._csv_quote.currentData(),
        )
        
        # Excel options
        config.excel_options = ExcelExportOptions(
            sheet_name=self._excel_sheet.text() or "Sheet1",
            include_index=self._excel_index.isChecked(),
            freeze_panes=(1, 0) if self._excel_freeze.isChecked() else None,
        )
        
        # JSON options
        config.json_options = JSONExportOptions(
            orient=JSONOrient(self._json_orient.currentData()),
            indent=self._json_indent.value(),
            force_ascii=self._json_ascii.isChecked(),
        )
        
        # SQL options
        config.sql_options = SQLExportOptions(
            table_name=self._sql_table.text() or "data",
            include_create_table=self._sql_create.isChecked(),
            include_drop_table=self._sql_drop.isChecked(),
            dialect=self._sql_dialect.currentData(),
        )
        
        # HTML options
        config.html_options = HTMLExportOptions(
            include_style=self._html_style.isChecked(),
            table_class=self._html_class.text() or "dataframe",
            table_id=self._html_id.text() or None,
            include_index=self._html_index.isChecked(),
        )
        
        # PKL options
        compression_value = self._pkl_compression.currentData()
        compression = CompressionType.NONE
        if compression_value == "gzip":
            compression = CompressionType.GZIP
        elif compression_value == "bz2":
            compression = CompressionType.BZ2
        elif compression_value == "xz":
            compression = CompressionType.XZ
        elif compression_value == "zip":
            compression = CompressionType.ZIP
        
        config.pkl_options = PKLExportOptions(
            compression=compression,
            protocol=self._pkl_protocol.value(),
        )
        
        return config
    
    def _update_preview(self) -> None:
        """Update export preview."""
        df = self._data_manager.get_dataframe()
        if df is None:
            self._preview_text.setText("无数据可预览")
            return
        
        try:
            config = self._get_export_config()
            preview = self._export_manager.get_preview(df, config, max_rows=10)
            self._preview_text.setText(preview)
        except Exception as e:
            self._preview_text.setText(f"预览生成失败: {str(e)}")
    
    def _on_export(self) -> None:
        """Handle export button click."""
        # Validate
        if not self._path_edit.text():
            QMessageBox.warning(self, "警告", "请选择保存路径")
            return
        
        if not self._get_selected_columns():
            QMessageBox.warning(self, "警告", "请至少选择一列")
            return
        
        df = self._data_manager.get_dataframe()
        if df is None:
            QMessageBox.warning(self, "警告", "无数据可导出")
            return
        
        # Get configuration
        config = self._get_export_config()
        
        # Show progress dialog
        progress = QProgressDialog("正在导出...", "取消", 0, 100, self)
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        
        try:
            # Perform export
            self._export_manager.export(df, config)
            progress.setValue(100)
        except Exception as e:
            progress.close()
            QMessageBox.critical(self, "导出失败", f"导出失败: {str(e)}")
    
    def _on_export_completed(self, file_path: str) -> None:
        """Handle export completion."""
        QMessageBox.information(
            self,
            "导出成功",
            f"数据已成功导出到:\n{file_path}",
        )
        self.export_completed.emit(file_path)
        self.accept()
    
    def _on_export_failed(self, error_message: str) -> None:
        """Handle export failure."""
        QMessageBox.critical(
            self,
            "导出失败",
            f"导出失败: {error_message}",
        )