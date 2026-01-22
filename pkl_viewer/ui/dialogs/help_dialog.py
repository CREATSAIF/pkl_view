"""
Help Dialog module - Help and documentation dialog.

This module provides the HelpDialog class that displays help information,
keyboard shortcuts, usage instructions, and FAQ.
"""

from __future__ import annotations

from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QPushButton,
    QTextBrowser,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QScrollArea,
    QFrame,
)

from pkl_viewer.utils.shortcuts import ShortcutManager, ShortcutCategory
from pkl_viewer.utils.constants import APP_NAME, APP_VERSION


class HelpDialog(QDialog):
    """
    Help dialog showing shortcuts, usage instructions, and FAQ.
    
    This dialog provides:
    - Keyboard shortcuts list
    - Usage instructions
    - Frequently asked questions
    """
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the help dialog.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        
        self._shortcut_manager = ShortcutManager.instance()
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle(f"{APP_NAME} - 帮助")
        self.setMinimumSize(700, 500)
        self.resize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # Tab widget
        tab_widget = QTabWidget()
        
        # Shortcuts tab
        shortcuts_tab = self._create_shortcuts_tab()
        tab_widget.addTab(shortcuts_tab, "快捷键")
        
        # Usage tab
        usage_tab = self._create_usage_tab()
        tab_widget.addTab(usage_tab, "使用说明")
        
        # FAQ tab
        faq_tab = self._create_faq_tab()
        tab_widget.addTab(faq_tab, "常见问题")
        
        layout.addWidget(tab_widget)
        
        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def _create_shortcuts_tab(self) -> QWidget:
        """Create the shortcuts tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Description
        desc_label = QLabel("以下是应用程序中可用的键盘快捷键：")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Shortcuts table
        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["快捷键", "功能", "分类"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setAlternatingRowColors(True)
        
        # Get shortcuts grouped by category
        shortcuts = self._shortcut_manager.get_all_shortcuts()
        table.setRowCount(len(shortcuts))
        
        # Sort by category then by key
        shortcuts_sorted = sorted(
            shortcuts,
            key=lambda s: (s.category.value, s.sequence)
        )
        
        for row, shortcut in enumerate(shortcuts_sorted):
            # Shortcut sequence
            seq_item = QTableWidgetItem(shortcut.sequence)
            seq_item.setFont(QFont("Consolas", 10))
            table.setItem(row, 0, seq_item)
            
            # Description
            desc_item = QTableWidgetItem(shortcut.description)
            table.setItem(row, 1, desc_item)
            
            # Category
            cat_item = QTableWidgetItem(shortcut.category.value)
            table.setItem(row, 2, cat_item)
        
        layout.addWidget(table)
        
        return widget
    
    def _create_usage_tab(self) -> QWidget:
        """Create the usage instructions tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Create text browser for rich text
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setHtml(self._get_usage_html())
        
        layout.addWidget(browser)
        
        return widget
    
    def _get_usage_html(self) -> str:
        """Get the usage instructions as HTML."""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; padding: 10px; }
                h2 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 5px; }
                h3 { color: #34495e; }
                ul { margin-left: 20px; }
                li { margin: 5px 0; }
                code { background-color: #f4f4f4; padding: 2px 5px; border-radius: 3px; }
                .tip { background-color: #e8f4f8; border-left: 4px solid #3498db; padding: 10px; margin: 10px 0; }
            </style>
        </head>
        <body>
            <h2>📖 使用说明</h2>
            
            <h3>1. 打开文件</h3>
            <ul>
                <li>使用 <code>文件 → 打开</code> 或 <code>Ctrl+O</code> 打开 PKL 文件</li>
                <li>支持拖拽文件到窗口直接打开</li>
                <li>支持 .pkl 和 .pickle 格式</li>
            </ul>
            
            <h3>2. 数据编辑</h3>
            <ul>
                <li><b>编辑单元格</b>：双击单元格或按 F2 进入编辑模式</li>
                <li><b>添加行</b>：使用 <code>数据 → 添加行</code> 或 <code>Ctrl+Shift+N</code></li>
                <li><b>删除行</b>：选中行后使用 <code>数据 → 删除行</code> 或 <code>Ctrl+Shift+D</code></li>
                <li><b>添加列</b>：使用 <code>数据 → 添加列</code> 或 <code>Ctrl+Shift+C</code></li>
            </ul>
            
            <h3>3. 数据筛选和排序</h3>
            <ul>
                <li><b>排序</b>：点击列头进行排序，或使用 <code>数据 → 排序</code></li>
                <li><b>过滤</b>：使用 <code>数据 → 过滤</code> 或 <code>Ctrl+Shift+F</code></li>
                <li><b>搜索</b>：使用 <code>Ctrl+F</code> 打开搜索栏</li>
            </ul>
            
            <h3>4. 数据导出</h3>
            <ul>
                <li>支持导出为 CSV、Excel、JSON 格式</li>
                <li>使用 <code>文件 → 导出</code> 选择导出格式</li>
                <li>导出向导支持更多选项（选择列、设置格式等）</li>
            </ul>
            
            <h3>5. SQL 查询</h3>
            <ul>
                <li>使用 <code>工具 → SQL 查询</code> 或 <code>Ctrl+Shift+Q</code></li>
                <li>支持标准 SQL 语法查询数据</li>
                <li>查询结果可以应用为过滤器</li>
            </ul>
            
            <h3>6. 批量操作</h3>
            <ul>
                <li>使用 <code>工具 → 批量操作</code> 进行批量数据转换</li>
                <li>支持查找替换、数据类型转换等操作</li>
            </ul>
            
            <div class="tip">
                <b>💡 提示：</b>右键点击单元格、列头或行头可以显示上下文菜单，
                提供更多操作选项。
            </div>
            
            <h3>7. 撤销和重做</h3>
            <ul>
                <li><b>撤销</b>：<code>Ctrl+Z</code></li>
                <li><b>重做</b>：<code>Ctrl+Y</code> 或 <code>Ctrl+Shift+Z</code></li>
                <li>支持多步撤销/重做</li>
            </ul>
            
            <h3>8. 数据统计</h3>
            <ul>
                <li>使用 <code>视图 → 数据统计</code> 查看整体统计信息</li>
                <li>右键点击列头选择"列统计信息"查看单列统计</li>
            </ul>
        </body>
        </html>
        """
    
    def _create_faq_tab(self) -> QWidget:
        """Create the FAQ tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Create text browser for rich text
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setHtml(self._get_faq_html())
        
        layout.addWidget(browser)
        
        return widget
    
    def _get_faq_html(self) -> str:
        """Get the FAQ content as HTML."""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; padding: 10px; }
                h2 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 5px; }
                .question { 
                    font-weight: bold; 
                    color: #2980b9; 
                    margin-top: 15px;
                    cursor: pointer;
                }
                .answer { 
                    margin-left: 20px; 
                    margin-bottom: 15px;
                    color: #333;
                }
                code { background-color: #f4f4f4; padding: 2px 5px; border-radius: 3px; }
            </style>
        </head>
        <body>
            <h2>❓ 常见问题</h2>
            
            <p class="question">Q: 支持哪些文件格式？</p>
            <p class="answer">
                A: 目前支持 Python Pickle 格式（.pkl、.pickle）。
                文件内容必须是 pandas DataFrame 对象。
                支持 gzip、bz2、xz 等压缩格式。
            </p>
            
            <p class="question">Q: 如何处理大文件？</p>
            <p class="answer">
                A: 应用程序使用分页显示，可以处理较大的数据集。
                您可以在底部的分页控件中调整每页显示的行数。
                建议对于超大文件（>100万行），使用过滤功能减少显示数据量。
            </p>
            
            <p class="question">Q: 编辑后的数据会自动保存吗？</p>
            <p class="answer">
                A: 不会自动保存。您需要手动使用 <code>Ctrl+S</code> 或 
                <code>文件 → 保存</code> 来保存更改。
                关闭窗口时如果有未保存的更改，会提示您保存。
            </p>
            
            <p class="question">Q: 如何恢复误操作？</p>
            <p class="answer">
                A: 使用 <code>Ctrl+Z</code> 撤销操作，<code>Ctrl+Y</code> 重做操作。
                应用程序支持多步撤销/重做。
            </p>
            
            <p class="question">Q: 过滤后的数据可以导出吗？</p>
            <p class="answer">
                A: 可以。使用导出功能时，可以选择导出全部数据或仅导出过滤后的数据。
                在导出向导中可以进行更详细的设置。
            </p>
            
            <p class="question">Q: SQL 查询支持哪些语法？</p>
            <p class="answer">
                A: 支持标准的 SELECT 语法，包括 WHERE、ORDER BY、GROUP BY、
                LIMIT 等子句。表名固定为 <code>df</code>。
                例如：<code>SELECT * FROM df WHERE column1 > 100</code>
            </p>
            
            <p class="question">Q: 如何复制多个单元格的数据？</p>
            <p class="answer">
                A: 选中多个单元格后按 <code>Ctrl+C</code> 复制。
                数据会以制表符分隔的格式复制到剪贴板，
                可以直接粘贴到 Excel 等应用程序。
            </p>
            
            <p class="question">Q: 如何隐藏不需要的列？</p>
            <p class="answer">
                A: 右键点击列头，选择"隐藏此列"。
                要显示所有隐藏的列，右键点击任意列头，选择"显示所有列"。
            </p>
            
            <p class="question">Q: 数据类型可以修改吗？</p>
            <p class="answer">
                A: 可以。使用 <code>工具 → 批量操作</code> 中的数据类型转换功能，
                可以将列转换为不同的数据类型（如字符串转数字、日期等）。
            </p>
            
            <p class="question">Q: 如何查看列的统计信息？</p>
            <p class="answer">
                A: 右键点击列头，选择"列统计信息"，
                或使用 <code>视图 → 列统计</code>。
                可以查看数值列的均值、标准差、最大最小值等统计信息。
            </p>
        </body>
        </html>
        """


class ShortcutsDialog(QDialog):
    """
    Simple dialog showing only keyboard shortcuts.
    
    This is a lighter version of HelpDialog focused only on shortcuts.
    """
    
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        """
        Initialize the shortcuts dialog.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        
        self._shortcut_manager = ShortcutManager.instance()
        
        self._setup_ui()
    
    def _setup_ui(self) -> None:
        """Setup the dialog UI."""
        self.setWindowTitle("键盘快捷键")
        self.setMinimumSize(500, 400)
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel("键盘快捷键")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title_label)
        
        # Scroll area for shortcuts
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        
        # Group shortcuts by category
        grouped = self._shortcut_manager.get_shortcuts_grouped()
        
        # Define category order
        category_order = [
            ShortcutCategory.FILE,
            ShortcutCategory.EDIT,
            ShortcutCategory.DATA,
            ShortcutCategory.NAVIGATION,
            ShortcutCategory.VIEW,
            ShortcutCategory.TOOLS,
            ShortcutCategory.HELP,
        ]
        
        for category in category_order:
            if category not in grouped:
                continue
            
            shortcuts = grouped[category]
            
            # Category header
            cat_label = QLabel(category.value)
            cat_label.setFont(QFont("Arial", 11, QFont.Bold))
            cat_label.setStyleSheet("color: #2980b9; margin-top: 10px;")
            content_layout.addWidget(cat_label)
            
            # Shortcuts in this category
            for shortcut in shortcuts:
                shortcut_widget = self._create_shortcut_row(
                    shortcut.sequence,
                    shortcut.description
                )
                content_layout.addWidget(shortcut_widget)
        
        content_layout.addStretch()
        scroll_area.setWidget(content_widget)
        layout.addWidget(scroll_area)
        
        # Close button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def _create_shortcut_row(self, sequence: str, description: str) -> QWidget:
        """
        Create a row widget for a shortcut.
        
        Args:
            sequence: The key sequence.
            description: The shortcut description.
            
        Returns:
            A widget containing the shortcut row.
        """
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(10, 2, 10, 2)
        
        # Sequence label
        seq_label = QLabel(sequence)
        seq_label.setFont(QFont("Consolas", 10))
        seq_label.setStyleSheet("""
            background-color: #f0f0f0;
            padding: 3px 8px;
            border-radius: 3px;
            border: 1px solid #ddd;
        """)
        seq_label.setFixedWidth(150)
        layout.addWidget(seq_label)
        
        # Description label
        desc_label = QLabel(description)
        layout.addWidget(desc_label)
        
        layout.addStretch()
        
        return widget