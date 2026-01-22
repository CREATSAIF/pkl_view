"""
Statistics Dialog module - Dialog for displaying DataFrame statistics.

This module provides a dialog for displaying comprehensive statistics
about a DataFrame, including overall statistics and column-level details.
"""

from __future__ import annotations

from typing import Optional

import pandas as pd
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QGroupBox,
    QFormLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton,
    QTextEdit,
    QFileDialog,
    QMessageBox,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QProgressBar,
)

from pkl_viewer.core.data_manager import DataManager
from pkl_viewer.services.statistics_service import (
    StatisticsService,
    DataFrameStats,
    ColumnStats,
)


class StatisticsDialog(QDialog):
    """
    Dialog for displaying DataFrame statistics.
    
    This dialog provides:
    - Overall DataFrame statistics
    - Column-level statistics table
    - Data type distribution
    - Null value summary
    - Export statistics report
    
    Signals:
        report_exported: Emitted when report is exported (file_path).
    """
    
    report_exported = pyqtSignal(str)
    
    def __init__(
        self,
        data_manager: DataManager,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the statistics dialog.
        
        Args:
            data_manager: The data manager instance.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._statistics_service = StatisticsService(data_manager)
        self._stats: Optional[DataFrameStats] = None
        
        self._setup_ui()
        self._load_statistics()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("数据统计")
        self.setMinimumSize(900, 700)
        
        layout = QVBoxLayout(self)
        
        # Create tab widget
        tabs = QTabWidget()
        
        # Overview tab
        overview_tab = self._create_overview_tab()
        tabs.addTab(overview_tab, "概览")
        
        # Column statistics tab
        columns_tab = self._create_columns_tab()
        tabs.addTab(columns_tab, "列统计")
        
        # Data types tab
        dtypes_tab = self._create_dtypes_tab()
        tabs.addTab(dtypes_tab, "数据类型")
        
        # Null values tab
        nulls_tab = self._create_nulls_tab()
        tabs.addTab(nulls_tab, "空值分析")
        
        # Report tab
        report_tab = self._create_report_tab()
        tabs.addTab(report_tab, "统计报告")
        
        layout.addWidget(tabs)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        export_btn = QPushButton("导出报告")
        export_btn.clicked.connect(self._export_report)
        button_layout.addWidget(export_btn)
        
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def _create_overview_tab(self) -> QWidget:
        """Create overview tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Basic info group
        basic_group = QGroupBox("基本信息")
        basic_layout = QFormLayout(basic_group)
        
        self._row_count_label = QLabel()
        basic_layout.addRow("总行数:", self._row_count_label)
        
        self._column_count_label = QLabel()
        basic_layout.addRow("总列数:", self._column_count_label)
        
        self._memory_label = QLabel()
        basic_layout.addRow("内存使用:", self._memory_label)
        
        self._null_count_label = QLabel()
        basic_layout.addRow("空值总数:", self._null_count_label)
        
        layout.addWidget(basic_group)
        
        # Data type distribution group
        dtype_group = QGroupBox("数据类型分布")
        dtype_layout = QVBoxLayout(dtype_group)
        
        self._dtype_table = QTableWidget()
        self._dtype_table.setColumnCount(3)
        self._dtype_table.setHorizontalHeaderLabels(["数据类型", "列数", "占比"])
        self._dtype_table.horizontalHeader().setStretchLastSection(True)
        self._dtype_table.setMaximumHeight(200)
        dtype_layout.addWidget(self._dtype_table)
        
        layout.addWidget(dtype_group)
        
        # Quick summary group
        summary_group = QGroupBox("快速摘要")
        summary_layout = QVBoxLayout(summary_group)
        
        self._summary_text = QTextEdit()
        self._summary_text.setReadOnly(True)
        self._summary_text.setMaximumHeight(150)
        summary_layout.addWidget(self._summary_text)
        
        layout.addWidget(summary_group)
        
        layout.addStretch()
        
        return widget
    
    def _create_columns_tab(self) -> QWidget:
        """Create column statistics tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Column statistics table
        self._columns_table = QTableWidget()
        self._columns_table.setColumnCount(10)
        self._columns_table.setHorizontalHeaderLabels([
            "列名", "数据类型", "非空计数", "空值计数", "空值%",
            "唯一值", "最小值", "最大值", "平均值", "标准差"
        ])
        
        header = self._columns_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 10):
            header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        
        self._columns_table.setSelectionBehavior(QTableWidget.SelectRows)
        self._columns_table.setAlternatingRowColors(True)
        
        layout.addWidget(self._columns_table)
        
        return widget
    
    def _create_dtypes_tab(self) -> QWidget:
        """Create data types tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        splitter = QSplitter(Qt.Horizontal)
        
        # Data type tree
        self._dtype_tree = QTreeWidget()
        self._dtype_tree.setHeaderLabels(["数据类型", "列名"])
        self._dtype_tree.setColumnWidth(0, 200)
        splitter.addWidget(self._dtype_tree)
        
        # Type details
        details_widget = QWidget()
        details_layout = QVBoxLayout(details_widget)
        
        details_group = QGroupBox("类型详情")
        details_form = QFormLayout(details_group)
        
        self._dtype_detail_type = QLabel()
        details_form.addRow("类型:", self._dtype_detail_type)
        
        self._dtype_detail_count = QLabel()
        details_form.addRow("列数:", self._dtype_detail_count)
        
        self._dtype_detail_memory = QLabel()
        details_form.addRow("内存占用:", self._dtype_detail_memory)
        
        details_layout.addWidget(details_group)
        details_layout.addStretch()
        
        splitter.addWidget(details_widget)
        splitter.setSizes([400, 200])
        
        layout.addWidget(splitter)
        
        return widget
    
    def _create_nulls_tab(self) -> QWidget:
        """Create null values tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Null summary
        summary_group = QGroupBox("空值摘要")
        summary_layout = QFormLayout(summary_group)
        
        self._null_total_label = QLabel()
        summary_layout.addRow("空值总数:", self._null_total_label)
        
        self._null_percentage_label = QLabel()
        summary_layout.addRow("空值比例:", self._null_percentage_label)
        
        self._null_columns_label = QLabel()
        summary_layout.addRow("含空值列数:", self._null_columns_label)
        
        layout.addWidget(summary_group)
        
        # Null by column table
        null_group = QGroupBox("各列空值统计")
        null_layout = QVBoxLayout(null_group)
        
        self._null_table = QTableWidget()
        self._null_table.setColumnCount(4)
        self._null_table.setHorizontalHeaderLabels(["列名", "空值数", "空值比例", "进度"])
        
        header = self._null_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        
        self._null_table.setAlternatingRowColors(True)
        null_layout.addWidget(self._null_table)
        
        layout.addWidget(null_group)
        
        return widget
    
    def _create_report_tab(self) -> QWidget:
        """Create report tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Report text
        self._report_text = QTextEdit()
        self._report_text.setReadOnly(True)
        self._report_text.setFont(self._get_monospace_font())
        layout.addWidget(self._report_text)
        
        return widget
    
    def _get_monospace_font(self) -> QFont:
        """Get a monospace font."""
        font = QFont("Consolas", 9)
        font.setStyleHint(QFont.Monospace)
        return font
    
    def _load_statistics(self) -> None:
        """Load and display statistics."""
        df = self._data_manager.get_dataframe()
        if df is None:
            self._show_no_data()
            return
        
        # Calculate statistics
        self._stats = self._statistics_service.get_dataframe_stats(df)
        
        # Update overview tab
        self._update_overview()
        
        # Update columns tab
        self._update_columns_table()
        
        # Update dtypes tab
        self._update_dtype_tree()
        
        # Update nulls tab
        self._update_null_table()
        
        # Update report tab
        self._update_report()
    
    def _show_no_data(self) -> None:
        """Show no data message."""
        self._row_count_label.setText("无数据")
        self._column_count_label.setText("无数据")
        self._memory_label.setText("无数据")
        self._null_count_label.setText("无数据")
        self._summary_text.setText("请先加载数据文件")
        self._report_text.setText("无数据可分析")
    
    def _update_overview(self) -> None:
        """Update overview tab."""
        if self._stats is None:
            return
        
        self._row_count_label.setText(f"{self._stats.row_count:,}")
        self._column_count_label.setText(f"{self._stats.column_count}")
        self._memory_label.setText(self._stats.memory_usage_formatted)
        self._null_count_label.setText(
            f"{self._stats.total_null_count:,} ({self._stats.total_null_percentage:.2f}%)"
        )
        
        # Update dtype distribution table
        self._dtype_table.setRowCount(len(self._stats.dtype_distribution))
        total_cols = self._stats.column_count
        
        for row, (dtype, count) in enumerate(sorted(self._stats.dtype_distribution.items())):
            self._dtype_table.setItem(row, 0, QTableWidgetItem(dtype))
            self._dtype_table.setItem(row, 1, QTableWidgetItem(str(count)))
            percentage = (count / total_cols * 100) if total_cols > 0 else 0
            self._dtype_table.setItem(row, 2, QTableWidgetItem(f"{percentage:.1f}%"))
        
        # Update summary
        summary_lines = [
            f"数据集包含 {self._stats.row_count:,} 行和 {self._stats.column_count} 列。",
            f"总内存使用: {self._stats.memory_usage_formatted}",
            f"空值总数: {self._stats.total_null_count:,} ({self._stats.total_null_percentage:.2f}%)",
            "",
            "数据类型分布:",
        ]
        for dtype, count in sorted(self._stats.dtype_distribution.items()):
            summary_lines.append(f"  - {dtype}: {count} 列")
        
        self._summary_text.setText("\n".join(summary_lines))
    
    def _update_columns_table(self) -> None:
        """Update column statistics table."""
        if self._stats is None:
            return
        
        self._columns_table.setRowCount(len(self._stats.column_stats))
        
        for row, col_stats in enumerate(self._stats.column_stats):
            # Column name
            self._columns_table.setItem(row, 0, QTableWidgetItem(col_stats.name))
            
            # Data type
            self._columns_table.setItem(row, 1, QTableWidgetItem(col_stats.dtype))
            
            # Non-null count
            self._columns_table.setItem(row, 2, QTableWidgetItem(f"{col_stats.count:,}"))
            
            # Null count
            self._columns_table.setItem(row, 3, QTableWidgetItem(f"{col_stats.null_count:,}"))
            
            # Null percentage
            self._columns_table.setItem(row, 4, QTableWidgetItem(f"{col_stats.null_percentage:.2f}%"))
            
            # Unique count
            self._columns_table.setItem(row, 5, QTableWidgetItem(f"{col_stats.unique_count:,}"))
            
            # Min, Max, Mean, Std (for numeric columns)
            if col_stats.numeric_stats:
                ns = col_stats.numeric_stats
                self._columns_table.setItem(row, 6, QTableWidgetItem(
                    self._format_number(ns.min_value)
                ))
                self._columns_table.setItem(row, 7, QTableWidgetItem(
                    self._format_number(ns.max_value)
                ))
                self._columns_table.setItem(row, 8, QTableWidgetItem(
                    self._format_number(ns.mean)
                ))
                self._columns_table.setItem(row, 9, QTableWidgetItem(
                    self._format_number(ns.std)
                ))
            elif col_stats.string_stats:
                ss = col_stats.string_stats
                self._columns_table.setItem(row, 6, QTableWidgetItem(f"{ss.min_length}"))
                self._columns_table.setItem(row, 7, QTableWidgetItem(f"{ss.max_length}"))
                self._columns_table.setItem(row, 8, QTableWidgetItem(f"{ss.mean_length:.2f}"))
                self._columns_table.setItem(row, 9, QTableWidgetItem("-"))
            elif col_stats.datetime_stats:
                ds = col_stats.datetime_stats
                self._columns_table.setItem(row, 6, QTableWidgetItem(
                    ds.min_date[:10] if ds.min_date else "-"
                ))
                self._columns_table.setItem(row, 7, QTableWidgetItem(
                    ds.max_date[:10] if ds.max_date else "-"
                ))
                self._columns_table.setItem(row, 8, QTableWidgetItem("-"))
                self._columns_table.setItem(row, 9, QTableWidgetItem("-"))
            else:
                for col in range(6, 10):
                    self._columns_table.setItem(row, col, QTableWidgetItem("-"))
    
    def _update_dtype_tree(self) -> None:
        """Update data type tree."""
        if self._stats is None:
            return
        
        self._dtype_tree.clear()
        
        # Group columns by dtype
        dtype_columns: dict = {}
        for col_stats in self._stats.column_stats:
            dtype = col_stats.dtype
            if dtype not in dtype_columns:
                dtype_columns[dtype] = []
            dtype_columns[dtype].append(col_stats.name)
        
        # Build tree
        for dtype, columns in sorted(dtype_columns.items()):
            dtype_item = QTreeWidgetItem([dtype, f"{len(columns)} 列"])
            dtype_item.setData(0, Qt.UserRole, dtype)
            
            for col_name in columns:
                col_item = QTreeWidgetItem(["", col_name])
                dtype_item.addChild(col_item)
            
            self._dtype_tree.addTopLevelItem(dtype_item)
        
        self._dtype_tree.expandAll()
    
    def _update_null_table(self) -> None:
        """Update null values table."""
        if self._stats is None:
            return
        
        # Update summary labels
        self._null_total_label.setText(f"{self._stats.total_null_count:,}")
        self._null_percentage_label.setText(f"{self._stats.total_null_percentage:.2f}%")
        
        columns_with_nulls = sum(
            1 for cs in self._stats.column_stats if cs.null_count > 0
        )
        self._null_columns_label.setText(f"{columns_with_nulls}")
        
        # Update table
        self._null_table.setRowCount(len(self._stats.column_stats))
        
        for row, col_stats in enumerate(self._stats.column_stats):
            # Column name
            self._null_table.setItem(row, 0, QTableWidgetItem(col_stats.name))
            
            # Null count
            self._null_table.setItem(row, 1, QTableWidgetItem(f"{col_stats.null_count:,}"))
            
            # Null percentage
            self._null_table.setItem(row, 2, QTableWidgetItem(f"{col_stats.null_percentage:.2f}%"))
            
            # Progress bar
            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(int(col_stats.null_percentage))
            progress.setTextVisible(False)
            progress.setMaximumHeight(20)
            
            # Color based on null percentage
            if col_stats.null_percentage == 0:
                progress.setStyleSheet("""
                    QProgressBar {
                        border: 1px solid #ccc;
                        border-radius: 3px;
                        background-color: #f0f0f0;
                    }
                    QProgressBar::chunk {
                        background-color: #28a745;
                    }
                """)
            elif col_stats.null_percentage < 10:
                progress.setStyleSheet("""
                    QProgressBar {
                        border: 1px solid #ccc;
                        border-radius: 3px;
                        background-color: #f0f0f0;
                    }
                    QProgressBar::chunk {
                        background-color: #ffc107;
                    }
                """)
            else:
                progress.setStyleSheet("""
                    QProgressBar {
                        border: 1px solid #ccc;
                        border-radius: 3px;
                        background-color: #f0f0f0;
                    }
                    QProgressBar::chunk {
                        background-color: #dc3545;
                    }
                """)
            
            self._null_table.setCellWidget(row, 3, progress)
    
    def _update_report(self) -> None:
        """Update report tab."""
        df = self._data_manager.get_dataframe()
        if df is None:
            self._report_text.setText("无数据可分析")
            return
        
        report = self._statistics_service.generate_statistics_report(df)
        self._report_text.setText(report)
    
    def _format_number(self, value) -> str:
        """Format a number for display."""
        if value is None:
            return "-"
        if isinstance(value, float):
            if abs(value) >= 1000000:
                return f"{value:.2e}"
            elif abs(value) >= 1:
                return f"{value:.4f}"
            else:
                return f"{value:.6f}"
        return str(value)
    
    def _export_report(self) -> None:
        """Export statistics report to file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出统计报告",
            "statistics_report.txt",
            "文本文件 (*.txt);;Markdown 文件 (*.md);;所有文件 (*.*)",
        )
        
        if not file_path:
            return
        
        try:
            report = self._report_text.toPlainText()
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(report)
            
            QMessageBox.information(
                self,
                "导出成功",
                f"统计报告已导出到:\n{file_path}",
            )
            self.report_exported.emit(file_path)
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "导出失败",
                f"导出失败: {str(e)}",
            )