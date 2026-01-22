"""
Add Row Dialog module - Dialog for adding new rows to the DataFrame.

This module provides the AddRowDialog class that allows users to add
one or more rows with customizable values and insertion position.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TYPE_CHECKING

import pandas as pd
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QTextEdit,
    QPushButton,
    QDialogButtonBox,
    QScrollArea,
    QWidget,
    QGroupBox,
    QMessageBox,
    QFrame,
    QSizePolicy,
)
from PyQt5.QtCore import QDateTime

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager


class InsertPosition:
    """Enumeration of row insertion positions."""
    BEGINNING = "beginning"
    END = "end"
    AFTER_CURRENT = "after_current"
    AT_INDEX = "at_index"


class AddRowDialog(QDialog):
    """
    Dialog for adding new rows to the DataFrame.
    
    Features:
    - Dynamic input fields based on column data types
    - Support for inserting at various positions
    - Data validation before insertion
    - Batch row addition support
    
    Signals:
        row_added: Emitted when a row is successfully added (row_data, position)
        rows_added: Emitted when multiple rows are added (rows_data, start_position)
    """
    
    # Signals
    row_added = pyqtSignal(dict, int)  # row_data, position
    rows_added = pyqtSignal(list, int)  # rows_data, start_position
    
    def __init__(
        self,
        data_manager: "DataManager",
        current_row: Optional[int] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the add row dialog.
        
        Args:
            data_manager: The data manager instance.
            current_row: Currently selected row index (for "after current" insertion).
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._current_row = current_row
        self._input_widgets: Dict[str, QWidget] = {}
        self._row_count = 1
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("添加行")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)
        
        layout = QVBoxLayout(self)
        
        # Position selection group
        position_group = self._create_position_group()
        layout.addWidget(position_group)
        
        # Row count selection
        count_layout = QHBoxLayout()
        count_layout.addWidget(QLabel("添加行数:"))
        self._count_spinbox = QSpinBox()
        self._count_spinbox.setRange(1, 100)
        self._count_spinbox.setValue(1)
        count_layout.addWidget(self._count_spinbox)
        count_layout.addStretch()
        layout.addLayout(count_layout)
        
        # Column values group
        values_group = self._create_values_group()
        layout.addWidget(values_group, 1)  # Stretch
        
        # Dialog buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self._on_accept)
        button_box.rejected.connect(self.reject)
        
        # Add "Add & Continue" button
        self._add_continue_btn = QPushButton("添加并继续")
        self._add_continue_btn.clicked.connect(self._on_add_and_continue)
        button_box.addButton(self._add_continue_btn, QDialogButtonBox.ActionRole)
        
        layout.addWidget(button_box)
    
    def _create_position_group(self) -> QGroupBox:
        """Create the position selection group."""
        group = QGroupBox("插入位置")
        layout = QVBoxLayout(group)
        
        # Position radio buttons using combo box
        position_layout = QHBoxLayout()
        position_layout.addWidget(QLabel("位置:"))
        
        self._position_combo = QComboBox()
        self._position_combo.addItem("开头", InsertPosition.BEGINNING)
        self._position_combo.addItem("结尾", InsertPosition.END)
        
        if self._current_row is not None:
            self._position_combo.addItem(
                f"当前行之后 (行 {self._current_row + 1})",
                InsertPosition.AFTER_CURRENT
            )
            self._position_combo.setCurrentIndex(2)  # Default to after current
        
        self._position_combo.addItem("指定位置", InsertPosition.AT_INDEX)
        position_layout.addWidget(self._position_combo)
        
        # Index spinbox for specific position
        self._index_spinbox = QSpinBox()
        df = self._data_manager.get_dataframe()
        max_index = len(df) if df is not None else 0
        self._index_spinbox.setRange(0, max_index)
        self._index_spinbox.setEnabled(False)
        position_layout.addWidget(self._index_spinbox)
        
        position_layout.addStretch()
        layout.addLayout(position_layout)
        
        # Connect position combo to enable/disable index spinbox
        self._position_combo.currentIndexChanged.connect(self._on_position_changed)
        
        return group
    
    def _create_values_group(self) -> QGroupBox:
        """Create the column values input group."""
        group = QGroupBox("列值")
        layout = QVBoxLayout(group)
        
        # Create scroll area for many columns
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        scroll_widget = QWidget()
        self._form_layout = QFormLayout(scroll_widget)
        self._form_layout.setLabelAlignment(Qt.AlignRight)
        
        # Create input widgets for each column
        df = self._data_manager.get_dataframe()
        if df is not None:
            for col_name in df.columns:
                col_dtype = str(df[col_name].dtype)
                widget = self._create_input_widget(col_name, col_dtype)
                self._input_widgets[col_name] = widget
                
                # Create label with type hint
                label = QLabel(f"{col_name}:")
                label.setToolTip(f"类型: {col_dtype}")
                
                self._form_layout.addRow(label, widget)
        
        scroll_area.setWidget(scroll_widget)
        layout.addWidget(scroll_area)
        
        # Clear values button
        clear_btn = QPushButton("清空所有值")
        clear_btn.clicked.connect(self._clear_all_values)
        layout.addWidget(clear_btn)
        
        return group
    
    def _create_input_widget(self, column: str, dtype: str) -> QWidget:
        """
        Create an appropriate input widget based on column data type.
        
        Args:
            column: The column name.
            dtype: The pandas data type string.
            
        Returns:
            The appropriate input widget.
        """
        # Integer types
        if dtype.startswith("int"):
            widget = QSpinBox()
            widget.setRange(-2147483648, 2147483647)
            widget.setValue(0)
            widget.setSpecialValueText("")  # Allow empty
            return widget
        
        # Float types
        elif dtype.startswith("float"):
            widget = QDoubleSpinBox()
            widget.setRange(-1e308, 1e308)
            widget.setDecimals(6)
            widget.setValue(0.0)
            widget.setSpecialValueText("")
            return widget
        
        # Boolean type
        elif dtype == "bool":
            widget = QComboBox()
            widget.addItem("(空)", None)
            widget.addItem("True", True)
            widget.addItem("False", False)
            return widget
        
        # Datetime types
        elif dtype.startswith("datetime"):
            widget = QDateTimeEdit()
            widget.setCalendarPopup(True)
            widget.setDateTime(QDateTime.currentDateTime())
            widget.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
            # Add checkbox to allow null
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            
            null_check = QCheckBox("空值")
            null_check.setChecked(True)
            widget.setEnabled(False)
            null_check.toggled.connect(lambda checked: widget.setEnabled(not checked))
            
            layout.addWidget(widget)
            layout.addWidget(null_check)
            container.datetime_widget = widget
            container.null_check = null_check
            return container
        
        # String/Object types (default)
        else:
            widget = QLineEdit()
            widget.setPlaceholderText("输入值...")
            return widget
    
    def _connect_signals(self) -> None:
        """Connect internal signals."""
        pass
    
    def _on_position_changed(self, index: int) -> None:
        """Handle position combo box change."""
        position = self._position_combo.currentData()
        self._index_spinbox.setEnabled(position == InsertPosition.AT_INDEX)
    
    def _clear_all_values(self) -> None:
        """Clear all input values."""
        for widget in self._input_widgets.values():
            if isinstance(widget, QLineEdit):
                widget.clear()
            elif isinstance(widget, QSpinBox):
                widget.setValue(0)
            elif isinstance(widget, QDoubleSpinBox):
                widget.setValue(0.0)
            elif isinstance(widget, QComboBox):
                widget.setCurrentIndex(0)
            elif hasattr(widget, 'null_check'):
                widget.null_check.setChecked(True)
    
    def _get_row_data(self) -> Dict[str, Any]:
        """
        Get the row data from input widgets.
        
        Returns:
            Dictionary of column name to value.
        """
        data = {}
        df = self._data_manager.get_dataframe()
        
        if df is None:
            return data
        
        for col_name, widget in self._input_widgets.items():
            col_dtype = str(df[col_name].dtype)
            value = self._get_widget_value(widget, col_dtype)
            data[col_name] = value
        
        return data
    
    def _get_widget_value(self, widget: QWidget, dtype: str) -> Any:
        """
        Get value from a widget based on its type.
        
        Args:
            widget: The input widget.
            dtype: The expected data type.
            
        Returns:
            The extracted value.
        """
        if isinstance(widget, QLineEdit):
            text = widget.text().strip()
            return text if text else None
        
        elif isinstance(widget, QSpinBox):
            return widget.value()
        
        elif isinstance(widget, QDoubleSpinBox):
            return widget.value()
        
        elif isinstance(widget, QComboBox):
            return widget.currentData()
        
        elif hasattr(widget, 'null_check'):
            # Datetime widget container
            if widget.null_check.isChecked():
                return None
            return widget.datetime_widget.dateTime().toPyDateTime()
        
        return None
    
    def _get_insert_position(self) -> int:
        """
        Get the insert position based on user selection.
        
        Returns:
            The row index for insertion.
        """
        position = self._position_combo.currentData()
        df = self._data_manager.get_dataframe()
        total_rows = len(df) if df is not None else 0
        
        if position == InsertPosition.BEGINNING:
            return 0
        elif position == InsertPosition.END:
            return total_rows
        elif position == InsertPosition.AFTER_CURRENT:
            return (self._current_row + 1) if self._current_row is not None else total_rows
        elif position == InsertPosition.AT_INDEX:
            return self._index_spinbox.value()
        
        return total_rows
    
    def _validate_data(self, data: Dict[str, Any]) -> bool:
        """
        Validate the row data.
        
        Args:
            data: The row data to validate.
            
        Returns:
            True if valid, False otherwise.
        """
        # Basic validation - can be extended
        return True
    
    def _on_accept(self) -> None:
        """Handle dialog acceptance."""
        row_data = self._get_row_data()
        
        if not self._validate_data(row_data):
            return
        
        position = self._get_insert_position()
        count = self._count_spinbox.value()
        
        if count == 1:
            self.row_added.emit(row_data, position)
        else:
            rows_data = [row_data.copy() for _ in range(count)]
            self.rows_added.emit(rows_data, position)
        
        self.accept()
    
    def _on_add_and_continue(self) -> None:
        """Handle add and continue button."""
        row_data = self._get_row_data()
        
        if not self._validate_data(row_data):
            return
        
        position = self._get_insert_position()
        count = self._count_spinbox.value()
        
        if count == 1:
            self.row_added.emit(row_data, position)
        else:
            rows_data = [row_data.copy() for _ in range(count)]
            self.rows_added.emit(rows_data, position)
        
        # Update position for next insertion
        df = self._data_manager.get_dataframe()
        if df is not None:
            new_total = len(df) + count
            self._index_spinbox.setRange(0, new_total)
            
            # Update current row reference
            if self._current_row is not None:
                self._current_row += count
        
        # Clear values for next entry
        self._clear_all_values()
        
        QMessageBox.information(
            self,
            "添加成功",
            f"已添加 {count} 行数据"
        )
    
    def get_result(self) -> Optional[Dict[str, Any]]:
        """
        Get the dialog result.
        
        Returns:
            Tuple of (row_data, position) if accepted, None otherwise.
        """
        if self.result() == QDialog.Accepted:
            return {
                "data": self._get_row_data(),
                "position": self._get_insert_position(),
                "count": self._count_spinbox.value(),
            }
        return None