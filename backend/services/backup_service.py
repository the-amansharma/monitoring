"""
Database backup service for automated backups
"""
import os
import subprocess
import shutil
from datetime import datetime
from pathlib import Path
from models import db, SystemSettings
from utils.logger import logger
from config import Config


def create_backup(backup_dir=None, compress=True):
    """
    Create a database backup using mysqldump
    
    Args:
        backup_dir: Directory to store backups (defaults to ./backups)
        compress: Whether to compress the backup file
    
    Returns:
        dict: Backup operation result
    """
    try:
        # Determine backup directory
        if backup_dir is None:
            backup_dir = SystemSettings.get_setting('backup_directory', './backups')
        
        # Create backup directory if it doesn't exist
        backup_path = Path(backup_dir)
        backup_path.mkdir(parents=True, exist_ok=True)
        
        # Generate backup filename with timestamp
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        backup_filename = f'web_monitor_backup_{timestamp}.sql'
        backup_file = backup_path / backup_filename
        
        # Build mysqldump command
        dump_cmd = [
            'mysqldump',
            f'--host={Config.DB_HOST}',
            f'--port={Config.DB_PORT}',
            f'--user={Config.DB_USER}',
            f'--password={Config.DB_PASSWORD}',
            '--single-transaction',
            '--routines',
            '--triggers',
            '--events',
            Config.DB_NAME
        ]
        
        # Execute mysqldump
        logger.info(f"Creating database backup: {backup_file}")
        
        with open(backup_file, 'w', encoding='utf-8') as f:
            result = subprocess.run(
                dump_cmd,
                stdout=f,
                stderr=subprocess.PIPE,
                text=True
            )
        
        if result.returncode != 0:
            error_msg = result.stderr
            logger.error(f"mysqldump failed: {error_msg}")
            if backup_file.exists():
                backup_file.unlink()  # Remove failed backup file
            return {
                'success': False,
                'error': f'mysqldump failed: {error_msg}',
                'message': 'Backup creation failed'
            }
        
        # Compress backup if requested
        compressed_file = None
        if compress:
            compressed_filename = f'{backup_filename}.gz'
            compressed_file = backup_path / compressed_filename
            
            import gzip
            with open(backup_file, 'rb') as f_in:
                with gzip.open(compressed_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            backup_file.unlink()
            backup_file = compressed_file
            logger.info(f"Backup compressed: {compressed_file}")
        
        # Get file size
        file_size = backup_file.stat().st_size
        file_size_mb = file_size / (1024 * 1024)
        
        # Clean up old backups if configured
        cleanup_old_backups(backup_path)
        
        logger.info(f"Database backup created successfully: {backup_file} ({file_size_mb:.2f} MB)")
        
        return {
            'success': True,
            'backup_file': str(backup_file),
            'backup_filename': backup_file.name,
            'file_size': file_size,
            'file_size_mb': round(file_size_mb, 2),
            'created_at': datetime.utcnow().isoformat(),
            'message': 'Backup created successfully'
        }
    
    except FileNotFoundError:
        error_msg = "mysqldump command not found. Please install MySQL client tools."
        logger.error(error_msg)
        return {
            'success': False,
            'error': error_msg,
            'message': 'mysqldump not available'
        }
    except Exception as e:
        logger.error(f"Error creating database backup: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e),
            'message': 'Backup creation failed'
        }


def cleanup_old_backups(backup_dir, max_backups=None):
    """
    Clean up old backup files
    
    Args:
        backup_dir: Directory containing backups
        max_backups: Maximum number of backups to keep (defaults to system setting or 10)
    """
    try:
        if max_backups is None:
            max_backups_str = SystemSettings.get_setting('max_backups', '10')
            try:
                max_backups = int(max_backups_str)
            except (ValueError, TypeError):
                max_backups = 10  # Default to 10 backups
        
        backup_path = Path(backup_dir)
        if not backup_path.exists():
            return
        
        # Get all backup files (both .sql and .sql.gz)
        backup_files = list(backup_path.glob('web_monitor_backup_*.sql*'))
        
        if len(backup_files) <= max_backups:
            return
        
        # Sort by modification time (newest first)
        backup_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        
        # Delete old backups
        files_to_delete = backup_files[max_backups:]
        deleted_count = 0
        total_size_freed = 0
        
        for backup_file in files_to_delete:
            try:
                file_size = backup_file.stat().st_size
                backup_file.unlink()
                deleted_count += 1
                total_size_freed += file_size
                logger.info(f"Deleted old backup: {backup_file.name}")
            except Exception as e:
                logger.warning(f"Failed to delete backup {backup_file.name}: {e}")
        
        if deleted_count > 0:
            size_freed_mb = total_size_freed / (1024 * 1024)
            logger.info(f"Cleaned up {deleted_count} old backups, freed {size_freed_mb:.2f} MB")
    
    except Exception as e:
        logger.error(f"Error cleaning up old backups: {e}", exc_info=True)


def list_backups(backup_dir=None):
    """
    List all available backups
    
    Args:
        backup_dir: Directory containing backups
    
    Returns:
        list: List of backup file information
    """
    try:
        if backup_dir is None:
            backup_dir = SystemSettings.get_setting('backup_directory', './backups')
        
        backup_path = Path(backup_dir)
        if not backup_path.exists():
            return []
        
        backups = []
        backup_files = list(backup_path.glob('web_monitor_backup_*.sql*'))
        
        for backup_file in backup_files:
            stat = backup_file.stat()
            file_size_mb = stat.st_size / (1024 * 1024)
            
            backups.append({
                'filename': backup_file.name,
                'path': str(backup_file),
                'size': stat.st_size,
                'size_mb': round(file_size_mb, 2),
                'created_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'is_compressed': backup_file.suffix == '.gz'
            })
        
        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x['created_at'], reverse=True)
        
        return backups
    
    except Exception as e:
        logger.error(f"Error listing backups: {e}", exc_info=True)
        return []


def restore_backup(backup_file, app):
    """
    Restore database from backup file
    
    Args:
        backup_file: Path to backup file (.sql or .sql.gz)
        app: Flask application instance
    
    Returns:
        dict: Restore operation result
    """
    try:
        backup_path = Path(backup_file)
        if not backup_path.exists():
            return {
                'success': False,
                'error': 'Backup file not found',
                'message': f'Backup file does not exist: {backup_file}'
            }
        
        # Determine if file is compressed
        is_compressed = backup_path.suffix == '.gz'
        
        # Build mysql command
        mysql_cmd = [
            'mysql',
            f'--host={Config.DB_HOST}',
            f'--port={Config.DB_PORT}',
            f'--user={Config.DB_USER}',
            f'--password={Config.DB_PASSWORD}',
            Config.DB_NAME
        ]
        
        logger.warning(f"Restoring database from backup: {backup_file}")
        
        # Read and restore backup
        if is_compressed:
            import gzip
            with gzip.open(backup_path, 'rt', encoding='utf-8') as f:
                result = subprocess.run(
                    mysql_cmd,
                    stdin=f,
                    stderr=subprocess.PIPE,
                    text=True
                )
        else:
            with open(backup_path, 'r', encoding='utf-8') as f:
                result = subprocess.run(
                    mysql_cmd,
                    stdin=f,
                    stderr=subprocess.PIPE,
                    text=True
                )
        
        if result.returncode != 0:
            error_msg = result.stderr
            logger.error(f"Database restore failed: {error_msg}")
            return {
                'success': False,
                'error': f'mysql restore failed: {error_msg}',
                'message': 'Database restore failed'
            }
        
        logger.info(f"Database restored successfully from: {backup_file}")
        
        return {
            'success': True,
            'backup_file': str(backup_path),
            'restored_at': datetime.utcnow().isoformat(),
            'message': 'Database restored successfully'
        }
    
    except FileNotFoundError:
        error_msg = "mysql command not found. Please install MySQL client tools."
        logger.error(error_msg)
        return {
            'success': False,
            'error': error_msg,
            'message': 'mysql not available'
        }
    except Exception as e:
        logger.error(f"Error restoring database backup: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e),
            'message': 'Database restore failed'
        }







