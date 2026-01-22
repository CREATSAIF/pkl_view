"""
Backup Manager module - Handles automatic and manual backups.

This module provides functionality for creating, restoring, and managing
backup files for the PKL viewer application.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import pandas as pd

from pkl_viewer.utils.constants import (
    BACKUP_DIRECTORY_NAME,
    BACKUP_FILE_SUFFIX,
    BACKUP_RETENTION_COUNT,
)


@dataclass
class BackupInfo:
    """
    Information about a backup file.
    
    Attributes:
        path: Full path to the backup file.
        original_path: Path to the original file that was backed up.
        timestamp: When the backup was created.
        size: File size in bytes.
    """
    
    path: str
    original_path: str
    timestamp: datetime
    size: int = 0
    
    @property
    def filename(self) -> str:
        """Get the backup filename."""
        return os.path.basename(self.path)
    
    @property
    def age_formatted(self) -> str:
        """Get human-readable age of the backup."""
        delta = datetime.now() - self.timestamp
        
        if delta.days > 0:
            return f"{delta.days} day(s) ago"
        elif delta.seconds >= 3600:
            hours = delta.seconds // 3600
            return f"{hours} hour(s) ago"
        elif delta.seconds >= 60:
            minutes = delta.seconds // 60
            return f"{minutes} minute(s) ago"
        else:
            return "Just now"
    
    @property
    def size_formatted(self) -> str:
        """Get human-readable file size."""
        size = self.size
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"


class BackupManagerError(Exception):
    """Exception raised for backup manager errors."""
    pass


class BackupManager:
    """
    Manages backup creation, restoration, and cleanup.
    
    This class provides:
    - Automatic backup creation before file modifications
    - Manual backup creation
    - Backup restoration
    - Automatic cleanup of old backups
    - Backup listing and management
    """
    
    def __init__(
        self,
        backup_dir: Optional[str] = None,
        retention_count: int = BACKUP_RETENTION_COUNT,
    ) -> None:
        """
        Initialize the backup manager.
        
        Args:
            backup_dir: Custom backup directory path. If None, uses default.
            retention_count: Number of backups to retain per file.
        """
        self._backup_dir = backup_dir
        self._retention_count = retention_count
        self._last_error: Optional[str] = None
    
    @property
    def last_error(self) -> Optional[str]:
        """Get the last error message."""
        return self._last_error
    
    def get_backup_directory(self, source_path: str) -> str:
        """
        Get the backup directory for a source file.
        
        Args:
            source_path: Path to the source file.
            
        Returns:
            Path to the backup directory.
        """
        if self._backup_dir:
            return self._backup_dir
        
        # Use a hidden directory next to the source file
        source_dir = os.path.dirname(os.path.abspath(source_path))
        return os.path.join(source_dir, BACKUP_DIRECTORY_NAME)
    
    def create_backup(
        self,
        source_path: str,
        df: Optional[pd.DataFrame] = None,
    ) -> Optional[BackupInfo]:
        """
        Create a backup of a file.
        
        Args:
            source_path: Path to the file to backup.
            df: Optional DataFrame to save as backup (if not provided, copies the file).
            
        Returns:
            BackupInfo for the created backup, or None if failed.
            
        Raises:
            BackupManagerError: If backup creation fails.
        """
        self._last_error = None
        
        if not source_path:
            self._last_error = "Source path is empty"
            raise BackupManagerError(self._last_error)
        
        try:
            # Create backup directory if needed
            backup_dir = self.get_backup_directory(source_path)
            os.makedirs(backup_dir, exist_ok=True)
            
            # Generate backup filename with timestamp
            timestamp = datetime.now()
            source_name = os.path.basename(source_path)
            name_without_ext = os.path.splitext(source_name)[0]
            ext = os.path.splitext(source_name)[1]
            
            timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
            backup_name = f"{name_without_ext}{BACKUP_FILE_SUFFIX}_{timestamp_str}{ext}"
            backup_path = os.path.join(backup_dir, backup_name)
            
            # Create the backup
            if df is not None:
                # Save DataFrame directly
                df.to_pickle(backup_path)
            elif os.path.exists(source_path):
                # Copy the existing file
                shutil.copy2(source_path, backup_path)
            else:
                self._last_error = f"Source file does not exist: {source_path}"
                raise BackupManagerError(self._last_error)
            
            # Get backup info
            backup_info = BackupInfo(
                path=backup_path,
                original_path=source_path,
                timestamp=timestamp,
                size=os.path.getsize(backup_path),
            )
            
            # Clean up old backups
            self._cleanup_old_backups(source_path)
            
            return backup_info
            
        except BackupManagerError:
            raise
        except Exception as e:
            self._last_error = f"Failed to create backup: {str(e)}"
            raise BackupManagerError(self._last_error)
    
    def restore_backup(
        self,
        backup_path: str,
        target_path: Optional[str] = None,
    ) -> Optional[pd.DataFrame]:
        """
        Restore a backup file.
        
        Args:
            backup_path: Path to the backup file.
            target_path: Optional path to restore to. If provided, copies the backup there.
            
        Returns:
            The restored DataFrame.
            
        Raises:
            BackupManagerError: If restoration fails.
        """
        self._last_error = None
        
        if not os.path.exists(backup_path):
            self._last_error = f"Backup file does not exist: {backup_path}"
            raise BackupManagerError(self._last_error)
        
        try:
            # Load the backup
            df = pd.read_pickle(backup_path)
            
            # Optionally copy to target path
            if target_path:
                target_dir = os.path.dirname(target_path)
                if target_dir:
                    os.makedirs(target_dir, exist_ok=True)
                shutil.copy2(backup_path, target_path)
            
            return df
            
        except Exception as e:
            self._last_error = f"Failed to restore backup: {str(e)}"
            raise BackupManagerError(self._last_error)
    
    def list_backups(self, source_path: str) -> List[BackupInfo]:
        """
        List all backups for a source file.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            List of BackupInfo objects, sorted by timestamp (newest first).
        """
        backups = []
        
        backup_dir = self.get_backup_directory(source_path)
        if not os.path.exists(backup_dir):
            return backups
        
        source_name = os.path.basename(source_path)
        name_without_ext = os.path.splitext(source_name)[0]
        
        # Find matching backup files
        for filename in os.listdir(backup_dir):
            if filename.startswith(f"{name_without_ext}{BACKUP_FILE_SUFFIX}_"):
                backup_path = os.path.join(backup_dir, filename)
                
                # Parse timestamp from filename
                timestamp = self._parse_backup_timestamp(filename)
                
                backup_info = BackupInfo(
                    path=backup_path,
                    original_path=source_path,
                    timestamp=timestamp or datetime.fromtimestamp(os.path.getmtime(backup_path)),
                    size=os.path.getsize(backup_path),
                )
                backups.append(backup_info)
        
        # Sort by timestamp (newest first)
        backups.sort(key=lambda b: b.timestamp, reverse=True)
        
        return backups
    
    def delete_backup(self, backup_path: str) -> bool:
        """
        Delete a specific backup file.
        
        Args:
            backup_path: Path to the backup file to delete.
            
        Returns:
            True if deletion was successful, False otherwise.
        """
        self._last_error = None
        
        if not os.path.exists(backup_path):
            self._last_error = f"Backup file does not exist: {backup_path}"
            return False
        
        try:
            os.remove(backup_path)
            return True
        except Exception as e:
            self._last_error = f"Failed to delete backup: {str(e)}"
            return False
    
    def delete_all_backups(self, source_path: str) -> int:
        """
        Delete all backups for a source file.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            Number of backups deleted.
        """
        deleted_count = 0
        
        for backup in self.list_backups(source_path):
            if self.delete_backup(backup.path):
                deleted_count += 1
        
        return deleted_count
    
    def get_latest_backup(self, source_path: str) -> Optional[BackupInfo]:
        """
        Get the most recent backup for a source file.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            BackupInfo for the latest backup, or None if no backups exist.
        """
        backups = self.list_backups(source_path)
        return backups[0] if backups else None
    
    def cleanup_all(self, source_path: str) -> int:
        """
        Clean up old backups, keeping only the most recent ones.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            Number of backups deleted.
        """
        return self._cleanup_old_backups(source_path)
    
    def _cleanup_old_backups(self, source_path: str) -> int:
        """
        Remove old backups exceeding the retention count.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            Number of backups deleted.
        """
        backups = self.list_backups(source_path)
        deleted_count = 0
        
        # Keep only the most recent backups
        if len(backups) > self._retention_count:
            for backup in backups[self._retention_count:]:
                if self.delete_backup(backup.path):
                    deleted_count += 1
        
        return deleted_count
    
    def _parse_backup_timestamp(self, filename: str) -> Optional[datetime]:
        """
        Parse the timestamp from a backup filename.
        
        Args:
            filename: The backup filename.
            
        Returns:
            The parsed datetime, or None if parsing fails.
        """
        try:
            # Extract timestamp part (format: YYYYMMDD_HHMMSS)
            # Filename format: name_backup_YYYYMMDD_HHMMSS.ext
            parts = filename.rsplit("_", 2)
            if len(parts) >= 2:
                date_part = parts[-2]
                time_part = parts[-1].split(".")[0]
                timestamp_str = f"{date_part}_{time_part}"
                return datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
        except (ValueError, IndexError):
            pass
        
        return None
    
    def get_total_backup_size(self, source_path: str) -> int:
        """
        Get the total size of all backups for a source file.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            Total size in bytes.
        """
        return sum(backup.size for backup in self.list_backups(source_path))
    
    def get_backup_count(self, source_path: str) -> int:
        """
        Get the number of backups for a source file.
        
        Args:
            source_path: Path to the original source file.
            
        Returns:
            Number of backups.
        """
        return len(self.list_backups(source_path))
    
    @property
    def retention_count(self) -> int:
        """Get the backup retention count."""
        return self._retention_count
    
    @retention_count.setter
    def retention_count(self, value: int) -> None:
        """Set the backup retention count."""
        if value < 1:
            value = 1
        self._retention_count = value