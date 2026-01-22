"""
Add Column Dialog module - Dialog for adding new columns to the DataFrame.

This module provides the AddColumnDialog class that allows users to add
new columns with customizable data types, default values, and positions.
"""

from __future__ import annotations

from typing import Any, List, Optional, TYPE_CHECKING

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
    QPushButton,
    QDialogButtonBox,
    QGroupBox,
    QMessageBox,
    QWidget,
)
from PyQt5.QtCore import QDateTime

if TYPE_CHECKING:
    from pkl_viewer.core.data_manager import DataManager


class DataType:
    """Supported data types for new columns."""
    STRING = "string"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    DATETIME = "datetime"


class AddColumnDialog(QDialog):
    """
    Dialog for adding new columns to the DataFrame.
    
    Features:
    - Column name input with duplicate checking
    - Data type selection
    - Default value configuration
    - Position selection for column insertion
    
    Signals:
        column_added: Emitted when a column is added (name, dtype, default_value, position)
    """
    
    # Signals
    column_added = pyqtSignal(str, str, object, int)  # name, dtype, default_value, position
    
    # Data type options
    DATA_TYPES = [
        (DataType.STRING, "字符串 (String)", "object"),
        (DataType.INT, "整数 (Integer)", "int64"),
        (DataType.FLOAT, "浮点数 (Float)", "float64"),
        (DataType.BOOL, "布尔值 (Boolean)", "bool"),
        (DataType.DATETIME, "日期时间 (DateTime)", "datetime64[ns]"),
    ]
    
    def __init__(
        self,
        data_manager: "DataManager",
        parent: Optional[QWidget] = None,
    ) -> None:
        """
        Initialize the add column dialog.
        
        Args:
            data_manager: The data manager instance.
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self._data_manager = data_manager
        self._existing_columns: List[str] = []
        
        # Get existing column names
        df = self._data_manager.get_dataframe()
        if df is not None:
            self._existing_columns = list(df.columns)
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("添加列")
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        # Column info group
        info_group = self._create_info_group()
        layout.addWidget(info_group)
        
        # Default value group
        value_group = self._create_value_group()
        layout.addWidget(value_group)
        
        # Position group
        position_group = self._create_position_group()
        layout.addWidget(position_group)
        
        # Dialog buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self._on_accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def _create_info_group(self) -> QGroupBox:
        """Create the column information group."""
        group = QGroupBox("列信息")
        layout = QFormLayout(group)
        
        # Column name input
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("输入列名...")
        self._name_edit.textChanged.connect(self._validate_name)
        layout.addRow("列名:", self._name_edit)
        
        # Name validation label
        self._name_status = QLabel()
        self._name_status.setStyleSheet("color: red;")
        layout.addRow("", self._name_status)
        
        # Data type selection
        self._type_combo = QComboBox()
        for type_id, label, _ in self.DATA_TYPES:
            self._type_combo.addItem(label, type_id)
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        layout.addRow("数据类型:", self._type_combo)
        
        return group
    
    def _create_value_group(self) -> QGroupBox:
        """Create the default value group."""
        group = QGroupBox("默认值")
        layout = QVBoxLayout(group)
        
        # Use null checkbox
        self._null_check = QCheckBox("使用空值 (NULL)")
        self._null_check.setChecked(True)
        self._null_check.toggled.connect(self._on_null_toggled)
        layout.addWidget(self._null_check)
        
        # Value input container
        self._value_container = QWidget()
        value_layout = QHBoxLayout(self._value_container)
        value_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create different input widgets for different types
        self._create_value_widgets(value_layout)
        
        layout.addWidget(self._value_container)
        self._value_container.setEnabled(False)
        
        return group
    
    def _create_value_widgets(self, layout: QHBoxLayout) -> None:
        """Create input widgets for different data types."""
        # String input
        self._string_edit = QLineEdit()
        self._string_edit.setPlaceholderText("输入默认字符串...")
        layout.addWidget(self._string_edit)
        
        # Integer input
        self._int_spinbox = QSpinBox()
        self._int_spinbox.setRange(-2147483648, 2147483647)
        self._int_spinbox.setValue(0)
        self._int_spinbox.hide()
        layout.addWidget(self._int_spinbox)
        
        # Float input
        self._float_spinbox = QDoubleSpinBox()
        self._float_spinbox.setRange(-1e308, 1e308)
        self._float_spinbox.setDecimals(6)
        self._float_spinbox.setValue(0.0)
        self._float_spinbox.hide()
        layout.addWidget(self._float_spinbox)
        
        # Boolean input
        self._bool_combo = QComboBox()
        self._bool_combo.addItem("True", True)
        self._bool_combo.addItem("False", False)
        self._bool_combo.hide()
        layout.addWidget(self._bool_combo)
        
        # DateTime input
        self._datetime_edit = QDateTimeEdit()
        self._datetime_edit.setCalendarPopup(True)
        self._datetime_edit.setDateTime(QDateTime.currentDateTime())
        self._datetime_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self._datetime_edit.hide()
        layout.addWidget(self._datetime_edit)
    
    def _create_position_group(self) -> QGroupBox:
        """Create the position selection group."""
        group = QGroupBox("插入位置")
        layout = QHBoxLayout(group)
        
        # Position combo
        self._position_combo = QComboBox()
        self._position_combo.addItem("末尾", -1)
        self._position_combo.addItem("开头", 0)
        self._position_combo.addItem("指定位置", -2)
        self._position_combo.currentIndexChanged.connect(self._on_position_changed)
        layout.addWidget(self._position_combo)
        
        # Position spinbox
        self._position_spinbox = QSpinBox()
        self._position_spinbox.setRange(0, len(self._existing_columns))
        self._position_spinbox.setEnabled(False)
        layout.addWidget(self._position_spinbox)
        
        # Show existing columns for reference
        if self._existing_columns:
            layout.addWidget(QLabel(f"(共 {len(self._existing_columns)} 列)"))
        
        layout.addStretch()
        
        return group
    
    def _connect_signals(self) -> None:
        """Connect internal signals."""
        pass
    
    def _validate_name(self, name: str) -> bool:
        """
        Validate the column name.
        
        Args:
            name: The column name to validate.
            
        Returns:
            True if valid, False otherwise.
        """
        name = name.strip()
        
        if not name:
            self._name_status.setText("列名不能为空")
            return False
        
        if name in self._existing_columns:
            self._name_status.setText(f"列名 '{name}' 已存在")
            return False
        
        # Check for invalid characters
        if any(c in name for c in ['[', ']', '.', ',']):
            self._name_status.setText("列名包含无效字符")
            return False
        
        self._name_status.setText("")
        return True
    
    def _on_type_changed(self, index: int) -> None:
        """Handle data type selection change."""
        type_id = self._type_combo.currentData()
        
        # Hide all value widgets
        self._string_edit.hide()
        self._int_spinbox.hide()
        self._float_spinbox.hide()
        self._bool_combo.hide()
        self._datetime_edit.hide()
        
        # Show appropriate widget
        if type_id == DataType.STRING:
            self._string_edit.show()
        elif type_id == DataType.INT:
            self._int_spinbox.show()
        elif type_id == DataType.FLOAT:
            self._float_spinbox.show()
        elif type_id == DataType.BOOL:
            self._bool_combo.show()
        elif type_id == DataType.DATETIME:
            self._datetime_edit.show()
    
    def _on_null_toggled(self, checked: bool) -> None:
        """Handle null checkbox toggle."""
        self._value_container.setEnabled(not checked)
    
    def _on_position_changed(self, index: int) -> None:
        """Handle position combo change."""
        position = self._position_combo.currentData()
        self._position_spinbox.setEnabled(position == -2)
    
    def _get_default_value(self) -> Any:
        """
        Get the default value based on current settings.
        
        Returns:
            The default value for the new column.
        """
        if self._null_check.isChecked():
            return None
        
        type_id = self._type_combo.currentData()
        
        if type_id == DataType.STRING:
            return self._string_edit.text()
        elif type_id == DataType.INT:
            return self._int_spinbox.value()
        elif type_id == DataType.FLOAT:
            return self._float_spinbox.value()
        elif type_id == DataType.BOOL:
            return self._bool_combo.currentData()
        elif type_id == DataType.DATETIME:
            return self._datetime_edit.dateTime().toPyDateTime()
        
        return None
    
    def _get_position(self) -> Optional[int]:
        """
        Get the insertion position.
        
        Returns:
            The column index for insertion, or None for end.
        """
        position = self._position_combo.currentData()
        
        if position == -1:  # End
            return None
        elif position == 0:  # Beginning
            return 0
        elif position == -2:  # Specific
            return self._position_spinbox.value()
        
        return None
    
    def _get_pandas_dtype(self) -> str:
        """
        Get the pandas dtype string for the selected type.
        
        Returns:
            The pandas dtype string.
        """
        type_id = self._type_combo.currentData()
        
        for tid, _, dtype in self.DATA_TYPES:
            if tid == type_id:
                return dtype
        
        return "object"
    
    def _on_accept(self) -> None:
        """Handle dialog acceptance."""
        name = self._name_edit.text().strip()
        
        # Validate name
        if not self._validate_name(name):
            QMessageBox.warning(
                self,
                "无效的列名",
                self._name_status.text() or "请输入有效的列名"
            )
            self._name_edit.setFocus()
            return
        
        # Get values
        dtype = self._type_combo.currentData()
        default_value = self._get_default_value()
        position = self._get_position()
        
        # Emit signal
        self.column_added.emit(
            name,
            dtype,
            default_value,
            position if position is not None else -1
        )
        
        self.accept()
    
    def get_result(self) -> Optional[dict]:
        """
        Get the dialog result.
        
        Returns:
            Dictionary with column info if accepted, None otherwise.
        """
        if self.result() == QDialog.Accepted:
            return {
                "name": self._name_edit.text().strip(),
                "dtype": self._type_combo.currentData(),
                "pandas_dtype": self._get_pandas_dtype(),
                "default_value": self._get_default_value(),
                "position": self._get_position(),
            }
        return None