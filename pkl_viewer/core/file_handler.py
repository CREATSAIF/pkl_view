"""
File Handler module - Handles PKL file loading and saving.

This module provides functionality for reading and writing pickle files,
supporting various compression formats and file validation.
"""

from __future__ import annotations

import os
import pickle
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import pandas as pd

from pkl_viewer.utils.constants import (
    PKL_FILE_EXTENSIONS,
    SUPPORTED_COMPRESSION,
    DEFAULT_COMPRESSION,
)


@dataclass
class FileInfo:
    """
    Information about a loaded file.
    
    Attributes:
        path: The file path.
        size: File size in bytes.
        modified_time: Last modification time.
        compression: Detected or used compression format.
        row_count: Number of rows in the DataFrame.
        column_count: Number of columns in the DataFrame.
        memory_usage: Memory usage of the DataFrame in bytes.
    """
    
    path: str
    size: int = 0
    modified_time: Optional[datetime] = None
    compression: Optional[str] = None
    row_count: int = 0
    column_count: int = 0
    memory_usage: int = 0
    
    @classmethod
    def from_path(cls, path: str, df: Optional[pd.DataFrame] = None) -> "FileInfo":
        """
        Create FileInfo from a file path.
        
        Args:
            path: The file path.
            df: Optional DataFrame to get statistics from.
            
        Returns:
            A FileInfo instance.
        """
        info = cls(path=path)
        
        if os.path.exists(path):
            stat = os.stat(path)
            info.size = stat.st_size
            info.modified_time = datetime.fromtimestamp(stat.st_mtime)
        
        if df is not None:
            info.row_count = len(df)
            info.column_count = len(df.columns)
            info.memory_usage = df.memory_usage(deep=True).sum()
        
        return info
    
    @property
    def size_formatted(self) -> str:
        """Get human-readable file size."""
        size = self.size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"
    
    @property
    def memory_usage_formatted(self) -> str:
        """Get human-readable memory usage."""
        size = self.memory_usage
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"


class FileHandlerError(Exception):
    """Exception raised for file handling errors."""
    pass


class FileHandler:
    """
    Handles loading and saving of pickle files.
    
    This class provides methods for:
    - Loading pickle files with various compression formats
    - Saving DataFrames to pickle files
    - File validation
    - Compression detection
    """
    
    def __init__(self) -> None:
        """Initialize the file handler."""
        self._last_error: Optional[str] = None
        self._file_info: Optional[FileInfo] = None
    
    @property
    def last_error(self) -> Optional[str]:
        """Get the last error message."""
        return self._last_error
    
    @property
    def file_info(self) -> Optional[FileInfo]:
        """Get information about the last loaded file."""
        return self._file_info
    
    def load(
        self,
        path: str,
        compression: str = "infer",
    ) -> Optional[pd.DataFrame]:
        """
        Load a pickle file into a DataFrame.
        
        Args:
            path: The path to the pickle file.
            compression: Compression format ('infer', 'gzip', 'bz2', 'zip', 'xz', or None).
            
        Returns:
            The loaded DataFrame, or None if loading failed.
            
        Raises:
            FileHandlerError: If the file cannot be loaded.
        """
        self._last_error = None
        self._file_info = None
        
        # Validate path
        if not self.validate_path(path):
            raise FileHandlerError(self._last_error or "Invalid file path")
        
        try:
            # Try to load with pandas read_pickle
            df = pd.read_pickle(path, compression=compression)
            
            # Validate that we got a DataFrame
            if not isinstance(df, pd.DataFrame):
                # Try to convert if it's a Series
                if isinstance(df, pd.Series):
                    df = df.to_frame()
                else:
                    self._last_error = f"File does not contain a DataFrame (got {type(df).__name__})"
                    raise FileHandlerError(self._last_error)
            
            # Store file info
            self._file_info = FileInfo.from_path(path, df)
            self._file_info.compression = compression if compression != "infer" else self._detect_compression(path)
            
            return df
            
        except FileHandlerError:
            raise
        except pickle.UnpicklingError as e:
            self._last_error = f"Invalid pickle file: {str(e)}"
            raise FileHandlerError(self._last_error)
        except Exception as e:
            self._last_error = f"Failed to load file: {str(e)}"
            raise FileHandlerError(self._last_error)
    
    def save(
        self,
        df: pd.DataFrame,
        path: str,
        compression: str = DEFAULT_COMPRESSION,
        protocol: int = pickle.HIGHEST_PROTOCOL,
    ) -> bool:
        """
        Save a DataFrame to a pickle file.
        
        Args:
            df: The DataFrame to save.
            path: The path to save to.
            compression: Compression format ('infer', 'gzip', 'bz2', 'zip', 'xz', or None).
            protocol: Pickle protocol version.
            
        Returns:
            True if saving was successful, False otherwise.
            
        Raises:
            FileHandlerError: If the file cannot be saved.
        """
        self._last_error = None
        
        if df is None:
            self._last_error = "Cannot save None DataFrame"
            raise FileHandlerError(self._last_error)
        
        try:
            # Ensure directory exists
            directory = os.path.dirname(path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
            
            # Determine compression from extension if 'infer'
            actual_compression = compression
            if compression == "infer":
                actual_compression = self._infer_compression_from_extension(path)
            
            # Save the DataFrame
            df.to_pickle(path, compression=actual_compression, protocol=protocol)
            
            # Update file info
            self._file_info = FileInfo.from_path(path, df)
            self._file_info.compression = actual_compression
            
            return True
            
        except Exception as e:
            self._last_error = f"Failed to save file: {str(e)}"
            raise FileHandlerError(self._last_error)
    
    def validate_path(self, path: str) -> bool:
        """
        Validate a file path for loading.
        
        Args:
            path: The file path to validate.
            
        Returns:
            True if the path is valid, False otherwise.
        """
        if not path:
            self._last_error = "File path is empty"
            return False
        
        if not os.path.exists(path):
            self._last_error = f"File does not exist: {path}"
            return False
        
        if not os.path.isfile(path):
            self._last_error = f"Path is not a file: {path}"
            return False
        
        # Check file extension
        ext = os.path.splitext(path)[1].lower()
        # Allow common pickle extensions and compressed variants
        valid_extensions = list(PKL_FILE_EXTENSIONS) + [
            ".pkl.gz", ".pkl.bz2", ".pkl.xz", ".pkl.zip",
            ".pickle.gz", ".pickle.bz2", ".pickle.xz", ".pickle.zip",
        ]
        
        if ext not in valid_extensions and not any(path.lower().endswith(e) for e in valid_extensions):
            # Still allow loading, but warn
            pass
        
        return True
    
    def validate_dataframe(self, df: pd.DataFrame) -> Tuple[bool, Optional[str]]:
        """
        Validate a DataFrame for saving.
        
        Args:
            df: The DataFrame to validate.
            
        Returns:
            Tuple of (is_valid, error_message).
        """
        if df is None:
            return False, "DataFrame is None"
        
        if not isinstance(df, pd.DataFrame):
            return False, f"Expected DataFrame, got {type(df).__name__}"
        
        if df.empty:
            # Empty DataFrames are valid but worth noting
            pass
        
        # Check for problematic column names
        for col in df.columns:
            if col is None:
                return False, "DataFrame has None column name"
        
        return True, None
    
    def get_file_info(self, path: str) -> Optional[FileInfo]:
        """
        Get information about a file without loading it.
        
        Args:
            path: The file path.
            
        Returns:
            FileInfo instance, or None if file doesn't exist.
        """
        if not os.path.exists(path):
            return None
        
        return FileInfo.from_path(path)
    
    def _detect_compression(self, path: str) -> Optional[str]:
        """
        Detect the compression format of a file.
        
        Args:
            path: The file path.
            
        Returns:
            The detected compression format, or None.
        """
        # Check by extension first
        lower_path = path.lower()
        if lower_path.endswith(".gz"):
            return "gzip"
        elif lower_path.endswith(".bz2"):
            return "bz2"
        elif lower_path.endswith(".xz"):
            return "xz"
        elif lower_path.endswith(".zip"):
            return "zip"
        
        # Try to detect by magic bytes
        try:
            with open(path, "rb") as f:
                header = f.read(4)
                
                # GZIP magic bytes
                if header[:2] == b"\x1f\x8b":
                    return "gzip"
                # BZ2 magic bytes
                elif header[:2] == b"BZ":
                    return "bz2"
                # XZ magic bytes
                elif header[:6] == b"\xfd7zXZ\x00":
                    return "xz"
                # ZIP magic bytes
                elif header[:4] == b"PK\x03\x04":
                    return "zip"
        except Exception:
            pass
        
        return None
    
    def _infer_compression_from_extension(self, path: str) -> Optional[str]:
        """
        Infer compression format from file extension.
        
        Args:
            path: The file path.
            
        Returns:
            The inferred compression format, or None.
        """
        lower_path = path.lower()
        if lower_path.endswith(".gz"):
            return "gzip"
        elif lower_path.endswith(".bz2"):
            return "bz2"
        elif lower_path.endswith(".xz"):
            return "xz"
        elif lower_path.endswith(".zip"):
            return "zip"
        return None
    
    @staticmethod
    def get_supported_extensions() -> Tuple[str, ...]:
        """
        Get supported file extensions for the file dialog.
        
        Returns:
            Tuple of supported extensions.
        """
        return PKL_FILE_EXTENSIONS
    
    @staticmethod
    def get_file_filter() -> str:
        """
        Get the file filter string for file dialogs.
        
        Returns:
            File filter string.
        """
        pkl_exts = " ".join(f"*{ext}" for ext in PKL_FILE_EXTENSIONS)
        return (
            f"Pickle Files ({pkl_exts});;"
            f"Compressed Pickle (*.pkl.gz *.pkl.bz2 *.pkl.xz);;"
            f"All Files (*.*)"
        )