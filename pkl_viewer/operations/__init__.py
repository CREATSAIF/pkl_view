"""
Operations module for PKL Viewer application.

This module contains operation classes for data manipulation including:
- CRUDOperations: CRUD operations with undo/redo support
- FilterOperations: Filter operations for data filtering
- SortOperations: Sort operations for data sorting
- BatchOperations: Batch data operations
"""

from pkl_viewer.operations.crud_operations import CRUDOperations
from pkl_viewer.operations.filter_operations import FilterOperations
from pkl_viewer.operations.sort_operations import SortOperations
from pkl_viewer.operations.batch_operations import BatchOperations

__all__ = [
    "CRUDOperations",
    "FilterOperations",
    "SortOperations",
    "BatchOperations",
]