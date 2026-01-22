"""
Column Info Widget module - Dockable panel for column information.

This module provides a dockable widget that displays detailed information
about the currently selected column, including statistics and value distribution.
"""

from __future__ import annotations

from typing import Optional, List, Tuple, Any

import pandas as pd
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QDockWidget,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QTextEdit,
    QScrollArea,
    QFrame,
    QProgressBar,
)

from pkl_viewer.core.data_manager import DataManager
from pkl_viewer.services.statistics_service import StatisticsService, ColumnStats


class ColumnInfoWidget(QDockWidget):
    """
    Dockable widget for displaying column information.
    
    This widget provides:
    - Column name and data type
    - Basic statistics (count, null, unique)
    - Type-specific statistics
    - Value distribution (text histogram)
    - Most common values list
    - Null value percentage
    
    Signals:
        column_selected: Emitted when a column is selected (column_name).
    """
    
    column_selected = pyqtSignal(str)
    
    def __init__(
        self,
        data_manager: DataManager,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the column info widget.
        
        Args:
            data_manager: The data manager instance.
            parent: Optional parent widget.
        """
        super().__init__("列信息", parent)
        
        self._data_manager = data_manager
        self._statistics_service = StatisticsService(data_manager)
        self._current_column: Optional[str] = None
        self._column_stats: Optional[ColumnStats] = None
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup the widget UI."""
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.setMinimumWidth(280)
        
        # Create main widget
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)
        
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        # Content widget
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)
        
        # Column header
        header_group = self._create_header_group()
        content_layout.addWidget(header_group)
        
        # Basic statistics
        basic_group = self._create_basic_stats_group()
        content_layout.addWidget(basic_group)
        
        # Type-specific statistics
        self._type_stats_group = self._create_type_stats_group()
        content_layout.addWidget(self._type_stats_group)
        
        # Value distribution
        distribution_group = self._create_distribution_group()
        content_layout.addWidget(distribution_group)
        
        # Most common values
        common_group = self._create_common_values_group()
        content_layout.addWidget(common_group)
        
        content_layout.addStretch()
        
        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)
        
        self.setWidget(main_widget)
        
        # Show placeholder
        self._show_placeholder()
    
    def _create_header_group(self) -> QGroupBox:
        """Create column header group."""
        group = QGroupBox("列信息")
        layout = QFormLayout(group)
        layout.setSpacing(4)
        
        self._column_name_label = QLabel()
        self._column_name_label.setWordWrap(True)
        self._column_name_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        layout.addRow("列名:", self._column_name_label)
        
        self._dtype_label = QLabel()
        layout.addRow("数据类型:", self._dtype_label)
        
        self._display_type_label = QLabel()
        self._display_type_label.setStyleSheet("color: #666;")
        layout.addRow("显示类型:", self._display_type_label)
        
        return group
    
    def _create_basic_stats_group(self) -> QGroupBox:
        """Create basic statistics group."""
        group = QGroupBox("基本统计")
        layout = QFormLayout(group)
        layout.setSpacing(4)
        
        self._count_label = QLabel()
        layout.addRow("非空计数:", self._count_label)
        
        self._null_count_label = QLabel()
        layout.addRow("空值计数:", self._null_count_label)
        
        # Null percentage with progress bar
        null_layout = QHBoxLayout()
        self._null_percentage_label = QLabel()
        null_layout.addWidget(self._null_percentage_label)
        
        self._null_progress = QProgressBar()
        self._null_progress.setRange(0, 100)
        self._null_progress.setMaximumHeight(15)
        self._null_progress.setMaximumWidth(80)
        self._null_progress.setTextVisible(False)
        null_layout.addWidget(self._null_progress)
        null_layout.addStretch()
        
        layout.addRow("空值比例:", null_layout)
        
        self._unique_label = QLabel()
        layout.addRow("唯一值:", self._unique_label)
        
        self._memory_label = QLabel()
        layout.addRow("内存占用:", self._memory_label)
        
        return group
    
    def _create_type_stats_group(self) -> QGroupBox:
        """Create type-specific statistics group."""
        group = QGroupBox("类型统计")
        layout = QFormLayout(group)
        layout.setSpacing(4)
        
        # Numeric stats
        self._min_label = QLabel()
        layout.addRow("最小值:", self._min_label)
        
        self._max_label = QLabel()
        layout.addRow("最大值:", self._max_label)
        
        self._mean_label = QLabel()
        layout.addRow("平均值:", self._mean_label)
        
        self._std_label = QLabel()
        layout.addRow("标准差:", self._std_label)
        
        self._median_label = QLabel()
        layout.addRow("中位数:", self._median_label)
        
        # String stats (reuse labels)
        self._min_length_label = self._min_label
        self._max_length_label = self._max_label
        self._mean_length_label = self._mean_label
        
        return group
    
    def _create_distribution_group(self) -> QGroupBox:
        """Create value distribution group."""
        group = QGroupBox("值分布")
        layout = QVBoxLayout(group)
        
        self._distribution_text = QTextEdit()
        self._distribution_text.setReadOnly(True)
        self._distribution_text.setMaximumHeight(120)
        self._distribution_text.setFont(self._get_monospace_font())
        self._distribution_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self._distribution_text)
        
        return group
    
    def _create_common_values_group(self) -> QGroupBox:
        """Create most common values group."""
        group = QGroupBox("最常见值")
        layout = QVBoxLayout(group)
        
        self._common_table = QTableWidget()
        self._common_table.setColumnCount(2)
        self._common_table.setHorizontalHeaderLabels(["值", "计数"])
        self._common_table.setMaximumHeight(180)
        self._common_table.setAlternatingRowColors(True)
        
        header = self._common_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        
        self._common_table.verticalHeader().setVisible(False)
        
        layout.addWidget(self._common_table)
        
        return group
    
    def _get_monospace_font(self) -> QFont:
        """Get a monospace font."""
        font = QFont("Consolas", 9)
        font.setStyleHint(QFont.Monospace)
        return font
    
    def _connect_signals(self) -> None:
        """Connect signals."""
        self._data_manager.data_changed.connect(self._on_data_changed)
    
    def _on_data_changed(self) -> None:
        """Handle data change."""
        if self._current_column:
            self.set_column(self._current_column)
    
    def set_column(self, column_name: str) -> None:
        """
        Set the column to display information for.
        
        Args:
            column_name: The name of the column to display.
        """
        df = self._data_manager.get_dataframe()
        if df is None or column_name not in df.columns:
            self._show_placeholder()
            return
        
        self._current_column = column_name
        
        # Calculate column statistics
        series = df[column_name]
        self._column_stats = self._statistics_service.get_column_stats(series, column_name)
        
        # Update UI
        self._update_header()
        self._update_basic_stats()
        self._update_type_stats()
        self._update_distribution()
        self._update_common_values()
        
        self.column_selected.emit(column_name)
    
    def clear_column(self) -> None:
        """Clear the column display."""
        self._current_column = None
        self._column_stats = None
        self._show_placeholder()
    
    def _show_placeholder(self) -> None:
        """Show placeholder content."""
        self._column_name_label.setText("未选择列")
        self._dtype_label.setText("-")
        self._display_type_label.setText("-")
        
        self._count_label.setText("-")
        self._null_count_label.setText("-")
        self._null_percentage_label.setText("-")
        self._null_progress.setValue(0)
        self._unique_label.setText("-")
        self._memory_label.setText("-")
        
        self._min_label.setText("-")
        self._max_label.setText("-")
        self._mean_label.setText("-")
        self._std_label.setText("-")
        self._median_label.setText("-")
        
        self._distribution_text.setText("选择一列以查看分布")
        self._common_table.setRowCount(0)
    
    def _update_header(self) -> None:
        """Update header information."""
        if self._column_stats is None:
            return
        
        self._column_name_label.setText(self._column_stats.name)
        self._dtype_label.setText(self._column_stats.dtype)
        
        # Determine display type
        display_type = self._get_display_type(self._column_stats.dtype)
        self._display_type_label.setText(display_type)
    
    def _get_display_type(self, dtype: str) -> str:
        """Get human-readable display type."""
        type_map = {
            "int64": "整数",
            "int32": "整数",
            "float64": "浮点数",
            "float32": "浮点数",
            "bool": "布尔值",
            "object": "文本/对象",
            "string": "文本",
            "datetime64[ns]": "日期时间",
            "category": "分类",
        }
        return type_map.get(dtype, dtype)
    
    def _update_basic_stats(self) -> None:
        """Update basic statistics."""
        if self._column_stats is None:
            return
        
        cs = self._column_stats
        
        self._count_label.setText(f"{cs.count:,}")
        self._null_count_label.setText(f"{cs.null_count:,}")
        self._null_percentage_label.setText(f"{cs.null_percentage:.2f}%")
        
        # Update null progress bar
        self._null_progress.setValue(int(cs.null_percentage))
        self._update_null_progress_style(cs.null_percentage)
        
        self._unique_label.setText(f"{cs.unique_count:,} ({cs.unique_percentage:.1f}%)")
        self._memory_label.setText(self._format_bytes(cs.memory_usage))
    
    def _update_null_progress_style(self, percentage: float) -> None:
        """Update null progress bar style based on percentage."""
        if percentage == 0:
            color = "#28a745"  # Green
        elif percentage < 10:
            color = "#ffc107"  # Yellow
        elif percentage < 50:
            color = "#fd7e14"  # Orange
        else:
            color = "#dc3545"  # Red
        
        self._null_progress.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: #f0f0f0;
            }}
            QProgressBar::chunk {{
                background-color: {color};
            }}
        """)
    
    def _update_type_stats(self) -> None:
        """Update type-specific statistics."""
        if self._column_stats is None:
            return
        
        cs = self._column_stats
        
        # Clear all labels first
        self._min_label.setText("-")
        self._max_label.setText("-")
        self._mean_label.setText("-")
        self._std_label.setText("-")
        self._median_label.setText("-")
        
        if cs.numeric_stats:
            ns = cs.numeric_stats
            self._min_label.setText(self._format_number(ns.min_value))
            self._max_label.setText(self._format_number(ns.max_value))
            self._mean_label.setText(self._format_number(ns.mean))
            self._std_label.setText(self._format_number(ns.std))
            self._median_label.setText(self._format_number(ns.median))
            
            # Update group title
            self._type_stats_group.setTitle("数值统计")
            
        elif cs.string_stats:
            ss = cs.string_stats
            self._min_label.setText(f"{ss.min_length} 字符")
            self._max_label.setText(f"{ss.max_length} 字符")
            self._mean_label.setText(f"{ss.mean_length:.2f} 字符")
            self._std_label.setText("-")
            self._median_label.setText("-")
            
            # Update group title
            self._type_stats_group.setTitle("字符串统计")
            
        elif cs.datetime_stats:
            ds = cs.datetime_stats
            self._min_label.setText(ds.min_date[:19] if ds.min_date else "-")
            self._max_label.setText(ds.max_date[:19] if ds.max_date else "-")
            self._mean_label.setText("-")
            self._std_label.setText("-")
            self._median_label.setText("-")
            
            # Update group title
            self._type_stats_group.setTitle("日期时间统计")
        else:
            self._type_stats_group.setTitle("类型统计")
    
    def _update_distribution(self) -> None:
        """Update value distribution (text histogram)."""
        if self._column_stats is None:
            self._distribution_text.setText("无数据")
            return
        
        cs = self._column_stats
        
        if cs.numeric_stats and cs.numeric_stats.min_value is not None:
            # Create text histogram for numeric data
            histogram = self._create_text_histogram(cs)
            self._distribution_text.setText(histogram)
        elif cs.top_values:
            # Show top values distribution
            lines = []
            max_count = max(count for _, count in cs.top_values) if cs.top_values else 1
            
            for value, count in cs.top_values[:8]:
                bar_length = int((count / max_count) * 20)
                bar = "█" * bar_length
                lines.append(f"{str(value)[:15]:15} {bar} {count:,}")
            
            self._distribution_text.setText("\n".join(lines))
        else:
            self._distribution_text.setText("无分布数据")
    
    def _create_text_histogram(self, cs: ColumnStats) -> str:
        """Create a text-based histogram for numeric data."""
        if cs.numeric_stats is None:
            return "无数据"
        
        ns = cs.numeric_stats
        if ns.min_value is None or ns.max_value is None:
            return "无数据"
        
        # Get the actual data for histogram
        df = self._data_manager.get_dataframe()
        if df is None or self._current_column not in df.columns:
            return "无数据"
        
        series = df[self._current_column].dropna()
        if len(series) == 0:
            return "无数据"
        
        try:
            # Create histogram bins
            num_bins = 8
            counts, bin_edges = pd.cut(series, bins=num_bins, retbins=True)
            value_counts = counts.value_counts().sort_index()
            
            lines = []
            max_count = value_counts.max() if len(value_counts) > 0 else 1
            
            for interval, count in value_counts.items():
                left = interval.left
                right = interval.right
                bar_length = int((count / max_count) * 15)
                bar = "█" * bar_length
                lines.append(f"{left:8.2f}-{right:8.2f} {bar} {count:,}")
            
            return "\n".join(lines)
        except Exception:
            return "无法生成直方图"
    
    def _update_common_values(self) -> None:
        """Update most common values table."""
        if self._column_stats is None:
            self._common_table.setRowCount(0)
            return
        
        top_values = self._column_stats.top_values[:10]
        self._common_table.setRowCount(len(top_values))
        
        for row, (value, count) in enumerate(top_values):
            # Value
            value_str = str(value) if value is not None else "(空)"
            if len(value_str) > 50:
                value_str = value_str[:47] + "..."
            
            value_item = QTableWidgetItem(value_str)
            value_item.setToolTip(str(value))
            self._common_table.setItem(row, 0, value_item)
            
            # Count
            count_item = QTableWidgetItem(f"{count:,}")
            count_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self._common_table.setItem(row, 1, count_item)
    
    def _format_number(self, value) -> str:
        """Format a number for display."""
        if value is None:
            return "-"
        if isinstance(value, float):
            if abs(value) >= 1000000:
                return f"{value:.2e}"
            elif abs(value) >= 1:
                return f"{value:,.4f}"
            else:
                return f"{value:.6f}"
        return str(value)
    
    @staticmethod
    def _format_bytes(size: int) -> str:
        """Format bytes to human-readable string."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"