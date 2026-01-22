"""
Status Bar module - Application status bar.

This module provides the StatusBar class that displays various
information about the current state of the application.
"""

from __future__ import annotations

import os
import sys
from typing import Optional

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QStatusBar,
    QLabel,
    QWidget,
    QHBoxLayout,
    QFrame,
)


class StatusBar(QStatusBar):
    """
    Custom status bar for the PKL Viewer application.
    
    Displays:
    - Current file path
    - Total row/column count
    - Current selection range
    - Modified status indicator
    - Memory usage
    
    Attributes:
        file_label: Label showing current file path.
        row_col_label: Label showing row and column counts.
        selection_label: Label showing current selection.
        modified_label: Label showing modified status.
        memory_label: Label showing memory usage.
    """
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the status bar.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._setup_widgets()
        self._setup_memory_timer()
    
    def _setup_widgets(self) -> None:
        """Create and configure status bar widgets."""
        # File path label (permanent, left side)
        self._file_label = QLabel("无文件")
        self._file_label.setToolTip("当前文件路径")
        self.addWidget(self._file_label, 1)  # stretch factor 1
        
        # Create a container for right-side widgets
        right_container = QWidget()
        right_layout = QHBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        
        # Row/Column count label
        self._row_col_label = QLabel("行: 0 | 列: 0")
        self._row_col_label.setToolTip("总行数和列数")
        self._row_col_label.setFrameStyle(QFrame.StyledPanel | QFrame.Sunken)
        self._row_col_label.setMinimumWidth(100)
        right_layout.addWidget(self._row_col_label)
        
        # Selection label
        self._selection_label = QLabel("未选中")
        self._selection_label.setToolTip("当前选中范围")
        self._selection_label.setFrameStyle(QFrame.StyledPanel | QFrame.Sunken)
        self._selection_label.setMinimumWidth(100)
        right_layout.addWidget(self._selection_label)
        
        # Modified status label
        self._modified_label = QLabel("●")
        self._modified_label.setToolTip("文件修改状态")
        self._modified_label.setStyleSheet("color: green;")
        self._modified_label.setMinimumWidth(20)
        self._modified_label.setAlignment(Qt.AlignCenter)
        right_layout.addWidget(self._modified_label)
        
        # Memory usage label
        self._memory_label = QLabel("内存: -- MB")
        self._memory_label.setToolTip("当前内存使用")
        self._memory_label.setFrameStyle(QFrame.StyledPanel | QFrame.Sunken)
        self._memory_label.setMinimumWidth(100)
        right_layout.addWidget(self._memory_label)
        
        self.addPermanentWidget(right_container)
    
    def _setup_memory_timer(self) -> None:
        """Setup timer for periodic memory usage updates."""
        self._memory_timer = QTimer(self)
        self._memory_timer.timeout.connect(self._update_memory_usage)
        self._memory_timer.start(5000)  # Update every 5 seconds
        
        # Initial update
        self._update_memory_usage()
    
    def _update_memory_usage(self) -> None:
        """Update the memory usage display."""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            memory_mb = process.memory_info().rss / (1024 * 1024)
            self._memory_label.setText(f"内存: {memory_mb:.1f} MB")
        except ImportError:
            # psutil not available, try alternative method
            self._memory_label.setText("内存: -- MB")
        except Exception:
            self._memory_label.setText("内存: -- MB")
    
    # =========================================================================
    # Public Methods
    # =========================================================================
    
    def update_file_info(
        self,
        file_path: str,
        row_count: int,
        col_count: int,
    ) -> None:
        """
        Update file information display.
        
        Args:
            file_path: Path to the current file.
            row_count: Number of rows in the data.
            col_count: Number of columns in the data.
        """
        # Truncate long paths
        display_path = file_path
        if len(display_path) > 60:
            display_path = "..." + display_path[-57:]
        
        self._file_label.setText(display_path)
        self._file_label.setToolTip(file_path)
        self.update_row_col_count(row_count, col_count)
    
    def update_row_col_count(self, row_count: int, col_count: int) -> None:
        """
        Update the row and column count display.
        
        Args:
            row_count: Number of rows.
            col_count: Number of columns.
        """
        self._row_col_label.setText(f"行: {row_count:,} | 列: {col_count}")
    
    def update_selection(
        self,
        start_row: Optional[int] = None,
        end_row: Optional[int] = None,
        start_col: Optional[int] = None,
        end_col: Optional[int] = None,
    ) -> None:
        """
        Update the selection display.
        
        Args:
            start_row: Starting row of selection.
            end_row: Ending row of selection.
            start_col: Starting column of selection.
            end_col: Ending column of selection.
        """
        if start_row is None:
            self._selection_label.setText("未选中")
            return
        
        if start_row == end_row and start_col == end_col:
            # Single cell selected
            self._selection_label.setText(f"单元格 [{start_row}, {start_col}]")
        else:
            # Range selected
            row_count = (end_row - start_row + 1) if end_row is not None else 1
            col_count = (end_col - start_col + 1) if end_col is not None else 1
            self._selection_label.setText(f"选中 {row_count}行 × {col_count}列")
    
    def update_modified_status(self, is_modified: bool) -> None:
        """
        Update the modified status indicator.
        
        Args:
            is_modified: Whether the file has been modified.
        """
        if is_modified:
            self._modified_label.setStyleSheet("color: red;")
            self._modified_label.setToolTip("文件已修改 (未保存)")
        else:
            self._modified_label.setStyleSheet("color: green;")
            self._modified_label.setToolTip("文件未修改")
    
    def clear_file_info(self) -> None:
        """Clear all file information."""
        self._file_label.setText("无文件")
        self._file_label.setToolTip("当前文件路径")
        self._row_col_label.setText("行: 0 | 列: 0")
        self._selection_label.setText("未选中")
        self._modified_label.setStyleSheet("color: green;")
        self._modified_label.setToolTip("文件未修改")
    
    def show_temporary_message(self, message: str, timeout: int = 3000) -> None:
        """
        Show a temporary message in the status bar.
        
        Args:
            message: The message to display.
            timeout: Duration in milliseconds (default 3000ms).
        """
        self.showMessage(message, timeout)
    
    def update_selection_info(self, row_count: int, col_count: int) -> None:
        """
        Update the selection display with row and column counts.
        
        Args:
            row_count: Number of selected rows.
            col_count: Number of selected columns.
        """
        if row_count == 1 and col_count == 1:
            self._selection_label.setText("选中 1 个单元格")
        elif row_count == 1:
            self._selection_label.setText(f"选中 1 行 × {col_count} 列")
        elif col_count == 1:
            self._selection_label.setText(f"选中 {row_count} 行 × 1 列")
        else:
            self._selection_label.setText(f"选中 {row_count} 行 × {col_count} 列")
    
    def clear_selection_info(self) -> None:
        """Clear the selection display."""
        self._selection_label.setText("未选中")