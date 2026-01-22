"""
PKL Viewer & Editor - Application Entry Point.

This module provides the main entry point for the PKL Viewer application.
It handles:
- QApplication initialization
- Application styling
- Command line argument processing
- Main window creation and display
- Exception handling
"""

from __future__ import annotations

import sys
import os
import traceback
from typing import Optional, List


def setup_exception_handler() -> None:
    """Setup global exception handler for uncaught exceptions."""
    def exception_hook(exc_type, exc_value, exc_traceback):
        """Handle uncaught exceptions."""
        # Don't handle KeyboardInterrupt
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        # Log the exception
        error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        print(f"Uncaught exception:\n{error_msg}", file=sys.stderr)
        
        # Show error dialog if QApplication exists
        try:
            from PyQt5.QtWidgets import QApplication, QMessageBox
            app = QApplication.instance()
            if app:
                QMessageBox.critical(
                    None,
                    "程序错误",
                    f"发生了一个未处理的错误:\n\n{exc_type.__name__}: {exc_value}\n\n"
                    "详细信息已输出到控制台。"
                )
        except Exception:
            pass
    
    sys.excepthook = exception_hook


def setup_application_style(app) -> None:
    """
    Setup the application style and appearance.
    
    Args:
        app: The QApplication instance.
    """
    from PyQt5.QtWidgets import QApplication
    
    # Use Fusion style for consistent cross-platform appearance
    app.setStyle("Fusion")
    
    # Set application-wide stylesheet
    stylesheet = """
        QMainWindow {
            background-color: #f5f5f5;
        }
        
        QMenuBar {
            background-color: #ffffff;
            border-bottom: 1px solid #e0e0e0;
        }
        
        QMenuBar::item {
            padding: 6px 10px;
        }
        
        QMenuBar::item:selected {
            background-color: #e3f2fd;
        }
        
        QMenu {
            background-color: #ffffff;
            border: 1px solid #e0e0e0;
        }
        
        QMenu::item {
            padding: 6px 30px 6px 20px;
        }
        
        QMenu::item:selected {
            background-color: #e3f2fd;
        }
        
        QToolBar {
            background-color: #ffffff;
            border-bottom: 1px solid #e0e0e0;
            spacing: 5px;
            padding: 3px;
        }
        
        QToolButton {
            padding: 5px;
            border-radius: 3px;
        }
        
        QToolButton:hover {
            background-color: #e3f2fd;
        }
        
        QToolButton:pressed {
            background-color: #bbdefb;
        }
        
        QStatusBar {
            background-color: #ffffff;
            border-top: 1px solid #e0e0e0;
        }
        
        QLineEdit {
            padding: 5px;
            border: 1px solid #e0e0e0;
            border-radius: 3px;
            background-color: #ffffff;
        }
        
        QLineEdit:focus {
            border-color: #2196f3;
        }
        
        QPushButton {
            padding: 6px 16px;
            border: 1px solid #e0e0e0;
            border-radius: 3px;
            background-color: #ffffff;
        }
        
        QPushButton:hover {
            background-color: #f5f5f5;
        }
        
        QPushButton:pressed {
            background-color: #e0e0e0;
        }
        
        QPushButton:default {
            border-color: #2196f3;
            background-color: #e3f2fd;
        }
        
        QTableView {
            gridline-color: #e0e0e0;
            selection-background-color: #e3f2fd;
            selection-color: #000000;
        }
        
        QHeaderView::section {
            background-color: #fafafa;
            padding: 5px;
            border: none;
            border-right: 1px solid #e0e0e0;
            border-bottom: 1px solid #e0e0e0;
        }
        
        QScrollBar:vertical {
            width: 12px;
            background-color: #f5f5f5;
        }
        
        QScrollBar::handle:vertical {
            background-color: #c0c0c0;
            border-radius: 6px;
            min-height: 20px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #a0a0a0;
        }
        
        QScrollBar:horizontal {
            height: 12px;
            background-color: #f5f5f5;
        }
        
        QScrollBar::handle:horizontal {
            background-color: #c0c0c0;
            border-radius: 6px;
            min-width: 20px;
        }
        
        QScrollBar::handle:horizontal:hover {
            background-color: #a0a0a0;
        }
    """
    
    app.setStyleSheet(stylesheet)


def parse_command_line_args(args: List[str]) -> Optional[str]:
    """
    Parse command line arguments.
    
    Args:
        args: Command line arguments (excluding program name).
        
    Returns:
        File path to open, or None if no file specified.
    """
    if not args:
        return None
    
    # Simple argument parsing - first argument is the file to open
    file_path = args[0]
    
    # Check if it's a valid file
    if os.path.isfile(file_path):
        return file_path
    
    # Check with common extensions
    for ext in ['.pkl', '.pickle']:
        if os.path.isfile(file_path + ext):
            return file_path + ext
    
    print(f"Warning: File not found: {file_path}", file=sys.stderr)
    return None


def main() -> int:
    """
    Main entry point for the PKL Viewer application.
    
    Returns:
        Exit code (0 for success, non-zero for error).
    """
    # Setup exception handler
    setup_exception_handler()
    
    # Import PyQt5 components
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt
    
    # Enable high DPI scaling
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("PKL Viewer")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("PKL Viewer Team")
    
    # Setup application style
    setup_application_style(app)
    
    # Import main window (after QApplication is created)
    from pkl_viewer.ui.main_window import MainWindow
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Parse command line arguments and open file if specified
    file_to_open = parse_command_line_args(sys.argv[1:])
    if file_to_open:
        window._open_file(file_to_open)
    
    # Run the application
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())