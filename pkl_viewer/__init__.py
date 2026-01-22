"""
PKL Viewer - A desktop application for viewing and editing Pickle files.

This package provides a complete solution for managing pandas DataFrame data
stored in Pickle (.pkl) files, including CRUD operations, filtering, sorting,
pagination, and data export capabilities.
"""

__version__ = "0.1.0"
__author__ = "PKL Viewer Team"

from pkl_viewer.core.data_manager import DataManager
from pkl_viewer.core.file_handler import FileHandler
from pkl_viewer.core.backup_manager import BackupManager

__all__ = [
    "DataManager",
    "FileHandler", 
    "BackupManager",
    "__version__",
]