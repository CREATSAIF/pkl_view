"""
Edit Cell Dialog module - Dialog for editing cell values.

This module provides the EditCellDialog class that allows users to edit
cell values with type-appropriate editors, especially for long text
or complex data types.
"""

from __future__ import annotations

from typing import Any, Optional, TYPE_CHECKING

import pandas as pd
import numpy as np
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
    QGroupBox,
    QMessageBox,
    QWidget,
    QSizePolicy,
)
from PyQt5.QtCore import QDateTime

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager


class EditCellDialog(QDialog):
    """
    Dialog for editing cell values.
    
    Features:
    - Type-appropriate editor based on column data type
    - Support for long text editing
    - Option to set value to NULL
    - Current value display
    - Data validation
    
    Signals:
        value_changed: Emitted when the value is changed (row, column, old_value, new_value)
    """
    
    # Signals
    value_changed = pyqtSignal(int, str, object, object)  # row, column, old_value, new_value
    
    def __init__(
        self,
        data_manager: "DataManager",
        row: int,
        column: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the edit cell dialog.
        
        Args:
            data_manager: The data manager instance.
            row: The row index of the cell.
            column: The column name of the cell.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._row = row
        self._column = column
        self._original_value: Any = None
        self._dtype: str = "object"
        
        # Get current value and dtype
        df = self._data_manager.get_dataframe()
        if df is not None and column in df.columns:
            self._original_value = df.iloc[row][column]
            self._dtype = str(df[column].dtype)
        
        self._setup_ui()
        self._load_current_value()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle(f"编辑单元格 [{self._row + 1}, {self._column}]")
        self.setMinimumWidth(450)
        self.setMinimumHeight(300)
        
        layout = QVBoxLayout(self)
        
        # Cell info group
        info_group = self._create_info_group()
        layout.addWidget(info_group)
        
        # Value editor group
        editor_group = self._create_editor_group()
        layout.addWidget(editor_group, 1)  # Stretch
        
        # Dialog buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self._on_accept)
        button_box.rejected.connect(self.reject)
        
        # Add "Set NULL" button
        self._null_btn = QPushButton("设为 NULL")
        self._null_btn.clicked.connect(self._on_set_null)
        button_box.addButton(self._null_btn, QDialogButtonBox.ActionRole)
        
        # Add "Reset" button
        self._reset_btn = QPushButton("重置")
        self._reset_btn.clicked.connect(self._on_reset)
        button_box.addButton(self._reset_btn, QDialogButtonBox.ActionRole)
        
        layout.addWidget(button_box)
    
    def _create_info_group(self) -> QGroupBox:
        """Create the cell information group."""
        group = QGroupBox("单元格信息")
        layout = QFormLayout(group)
        
        # Row info
        layout.addRow("行:", QLabel(str(self._row + 1)))
        
        # Column info
        layout.addRow("列:", QLabel(self._column))
        
        # Data type info
        layout.addRow("数据类型:", QLabel(self._dtype))
        
        # Original value (truncated if too long)
        original_str = self._format_value_for_display(self._original_value)
        original_label = QLabel(original_str)
        original_label.setWordWrap(True)
        original_label.setMaximumHeight(60)
        layout.addRow("原始值:", original_label)
        
        return group
    
    def _create_editor_group(self) -> QGroupBox:
        """Create the value editor group."""
        group = QGroupBox("编辑值")
        layout = QVBoxLayout(group)
        
        # NULL indicator
        self._is_null_check = QCheckBox("值为 NULL")
        self._is_null_check.toggled.connect(self._on_null_check_toggled)
        layout.addWidget(self._is_null_check)
        
        # Editor container
        self._editor_container = QWidget()
        editor_layout = QVBoxLayout(self._editor_container)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create appropriate editor based on dtype
        self._create_editor(editor_layout)
        
        layout.addWidget(self._editor_container)
        
        return group
    
    def _create_editor(self, layout: QVBoxLayout) -> None:
        """
        Create the appropriate editor widget based on data type.
        
        Args:
            layout: The layout to add the editor to.
        """
        # Integer types
        if self._dtype.startswith("int"):
            self._editor_widget = QSpinBox()
            self._editor_widget.setRange(-2147483648, 2147483647)
            layout.addWidget(self._editor_widget)
        
        # Float types
        elif self._dtype.startswith("float"):
            self._editor_widget = QDoubleSpinBox()
            self._editor_widget.setRange(-1e308, 1e308)
            self._editor_widget.setDecimals(10)
            layout.addWidget(self._editor_widget)
        
        # Boolean type
        elif self._dtype == "bool":
            self._editor_widget = QComboBox()
            self._editor_widget.addItem("True", True)
            self._editor_widget.addItem("False", False)
            layout.addWidget(self._editor_widget)
        
        # Datetime types
        elif self._dtype.startswith("datetime"):
            self._editor_widget = QDateTimeEdit()
            self._editor_widget.setCalendarPopup(True)
            self._editor_widget.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
            layout.addWidget(self._editor_widget)
        
        # String/Object types - use text edit for potentially long content
        else:
            self._editor_widget = QTextEdit()
            self._editor_widget.setAcceptRichText(False)
            self._editor_widget.setPlaceholderText("输入值...")
            self._editor_widget.setSizePolicy(
                QSizePolicy.Expanding, QSizePolicy.Expanding
            )
            layout.addWidget(self._editor_widget)
            
            # Add character count label
            self._char_count_label = QLabel("字符数: 0")
            self._editor_widget.textChanged.connect(self._update_char_count)
            layout.addWidget(self._char_count_label)
    
    def _load_current_value(self) -> None:
        """Load the current value into the editor."""
        if pd.isna(self._original_value):
            self._is_null_check.setChecked(True)
            self._editor_container.setEnabled(False)
            return
        
        self._is_null_check.setChecked(False)
        self._set_editor_value(self._original_value)
    
    def _set_editor_value(self, value: Any) -> None:
        """
        Set the editor widget value.
        
        Args:
            value: The value to set.
        """
        if pd.isna(value):
            return
        
        if self._dtype.startswith("int"):
            self._editor_widget.setValue(int(value))
        
        elif self._dtype.startswith("float"):
            self._editor_widget.setValue(float(value))
        
        elif self._dtype == "bool":
            index = 0 if value else 1
            self._editor_widget.setCurrentIndex(index)
        
        elif self._dtype.startswith("datetime"):
            if isinstance(value, (pd.Timestamp, np.datetime64)):
                value = pd.Timestamp(value).to_pydatetime()
            if hasattr(value, 'year'):
                self._editor_widget.setDateTime(
                    QDateTime(
                        value.year, value.month, value.day,
                        value.hour, value.minute, value.second
                    )
                )
        
        else:
            self._editor_widget.setPlainText(str(value))
    
    def _get_editor_value(self) -> Any:
        """
        Get the value from the editor widget.
        
        Returns:
            The edited value.
        """
        if self._is_null_check.isChecked():
            return None
        
        if self._dtype.startswith("int"):
            return self._editor_widget.value()
        
        elif self._dtype.startswith("float"):
            return self._editor_widget.value()
        
        elif self._dtype == "bool":
            return self._editor_widget.currentData()
        
        elif self._dtype.startswith("datetime"):
            return self._editor_widget.dateTime().toPyDateTime()
        
        else:
            text = self._editor_widget.toPlainText()
            return text if text else None
    
    def _format_value_for_display(self, value: Any, max_length: int = 100) -> str:
        """
        Format a value for display, truncating if necessary.
        
        Args:
            value: The value to format.
            max_length: Maximum display length.
            
        Returns:
            Formatted string representation.
        """
        if pd.isna(value):
            return "(NULL)"
        
        str_value = str(value)
        if len(str_value) > max_length:
            return str_value[:max_length] + "..."
        return str_value
    
    def _update_char_count(self) -> None:
        """Update the character count label."""
        if hasattr(self, '_char_count_label') and hasattr(self._editor_widget, 'toPlainText'):
            count = len(self._editor_widget.toPlainText())
            self._char_count_label.setText(f"字符数: {count}")
    
    def _on_null_check_toggled(self, checked: bool) -> None:
        """Handle NULL checkbox toggle."""
        self._editor_container.setEnabled(not checked)
    
    def _on_set_null(self) -> None:
        """Handle set NULL button click."""
        self._is_null_check.setChecked(True)
    
    def _on_reset(self) -> None:
        """Handle reset button click."""
        self._load_current_value()
    
    def _validate_value(self, value: Any) -> bool:
        """
        Validate the new value.
        
        Args:
            value: The value to validate.
            
        Returns:
            True if valid, False otherwise.
        """
        # NULL is always valid
        if pd.isna(value) or value is None:
            return True
        
        # Type-specific validation
        try:
            if self._dtype.startswith("int"):
                int(value)
            elif self._dtype.startswith("float"):
                float(value)
            elif self._dtype == "bool":
                if not isinstance(value, bool):
                    return False
        except (ValueError, TypeError):
            return False
        
        return True
    
    def _on_accept(self) -> None:
        """Handle dialog acceptance."""
        new_value = self._get_editor_value()
        
        # Validate
        if not self._validate_value(new_value):
            QMessageBox.warning(
                self,
                "无效的值",
                f"输入的值与数据类型 '{self._dtype}' 不兼容"
            )
            return
        
        # Check if value actually changed
        if self._values_equal(self._original_value, new_value):
            self.reject()  # No change, just close
            return
        
        # Emit signal
        self.value_changed.emit(
            self._row,
            self._column,
            self._original_value,
            new_value
        )
        
        self.accept()
    
    def _values_equal(self, val1: Any, val2: Any) -> bool:
        """
        Check if two values are equal, handling NULL/NaN cases.
        
        Args:
            val1: First value.
            val2: Second value.
            
        Returns:
            True if values are equal.
        """
        # Both NULL
        if pd.isna(val1) and pd.isna(val2):
            return True
        
        # One NULL
        if pd.isna(val1) or pd.isna(val2):
            return False
        
        # Compare values
        return val1 == val2
    
    def get_result(self) -> Optional[dict]:
        """
        Get the dialog result.
        
        Returns:
            Dictionary with edit info if accepted, None otherwise.
        """
        if self.result() == QDialog.Accepted:
            return {
                "row": self._row,
                "column": self._column,
                "old_value": self._original_value,
                "new_value": self._get_editor_value(),
            }
        return None
    
    @property
    def row(self) -> int:
        """Get the row index."""
        return self._row
    
    @property
    def column(self) -> str:
        """Get the column name."""
        return self._column
    
    @property
    def original_value(self) -> Any:
        """Get the original value."""
        return self._original_value
    
    @property
    def new_value(self) -> Any:
        """Get the new value (after editing)."""
        return self._get_editor_value()