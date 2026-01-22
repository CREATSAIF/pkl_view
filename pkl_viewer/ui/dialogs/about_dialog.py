"""
About Dialog module - Application information dialog.

This module provides the AboutDialog class that displays
information about the PKL Viewer application.
"""

from __future__ import annotations

from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
    QFrame,
)


# Application information
APP_NAME = "PKL Viewer & Editor"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = """
PKL Viewer & Editor 是一个功能强大的桌面应用程序，
用于查看和编辑 Pickle (.pkl) 文件中存储的 pandas DataFrame 数据。

主要功能：
• 查看和编辑 PKL 文件中的 DataFrame 数据
• 支持数据的增删改查操作
• 分页浏览大型数据集
• 多条件过滤和排序
• 撤销/重做操作支持
• 导出为多种格式 (CSV, Excel, JSON)
• SQL 查询接口
• 数据统计和可视化
"""
APP_AUTHOR = "PKL Viewer Team"
APP_YEAR = "2024"


class AboutDialog(QDialog):
    """
    About dialog for the PKL Viewer application.
    
    Displays:
    - Application name and version
    - Application description
    - Author information
    - Technology stack used
    """
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the about dialog.
        
        Args:
            parent: Optional parent widget.
        """
        super().__init__(parent)
        
        self.setWindowTitle(f"关于 {APP_NAME}")
        self.setFixedSize(500, 450)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowContextHelpButtonHint
        )
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Title section
        title_label = QLabel(APP_NAME)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #2c3e50;
            }
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Version
        version_label = QLabel(f"版本 {APP_VERSION}")
        version_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #7f8c8d;
            }
        """)
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # Separator
        separator1 = QFrame()
        separator1.setFrameShape(QFrame.HLine)
        separator1.setFrameShadow(QFrame.Sunken)
        layout.addWidget(separator1)
        
        # Description
        desc_label = QLabel(APP_DESCRIPTION.strip())
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #34495e;
                line-height: 1.5;
            }
        """)
        desc_label.setAlignment(Qt.AlignLeft)
        layout.addWidget(desc_label)
        
        # Separator
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.HLine)
        separator2.setFrameShadow(QFrame.Sunken)
        layout.addWidget(separator2)
        
        # Technology stack
        tech_label = QLabel(self._get_tech_info())
        tech_label.setStyleSheet("""
            QLabel {
                font-size: 11px;
                color: #7f8c8d;
            }
        """)
        tech_label.setAlignment(Qt.AlignLeft)
        layout.addWidget(tech_label)
        
        # Spacer
        layout.addStretch()
        
        # Copyright
        copyright_label = QLabel(f"© {APP_YEAR} {APP_AUTHOR}")
        copyright_label.setStyleSheet("""
            QLabel {
                font-size: 11px;
                color: #95a5a6;
            }
        """)
        copyright_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(copyright_label)
        
        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_button = QPushButton("关闭")
        close_button.setMinimumWidth(80)
        close_button.clicked.connect(self.accept)
        button_layout.addWidget(close_button)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
    
    def _get_tech_info(self) -> str:
        """
        Get technology stack information.
        
        Returns:
            Formatted string with technology information.
        """
        import sys
        
        # Get Python version
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        
        # Get PyQt5 version
        try:
            from PyQt5.QtCore import QT_VERSION_STR, PYQT_VERSION_STR
            qt_version = QT_VERSION_STR
            pyqt_version = PYQT_VERSION_STR
        except ImportError:
            qt_version = "Unknown"
            pyqt_version = "Unknown"
        
        # Get pandas version
        try:
            import pandas as pd
            pandas_version = pd.__version__
        except ImportError:
            pandas_version = "Not installed"
        
        return f"""技术栈:
• Python {python_version}
• PyQt5 {pyqt_version} (Qt {qt_version})
• pandas {pandas_version}"""