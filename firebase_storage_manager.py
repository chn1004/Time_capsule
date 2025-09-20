"""
Firebase Storage Manager for Time Capsule Project
Handles file uploads, storage, and retrieval using Firebase Storage
"""

import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from PIL import Image
import io
from firebase_config import get_storage_bucket

class FirebaseStorageManager:
    def __init__(self):
        self.bucket = get_storage_bucket()
        if not self.bucket:
            raise Exception("Firebase Storage not initialized. Please run initialize_firebase() first.")
        
        # Allowed file types
        self.allowed_extensions = {
            'image': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'],
            'video': ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm'],
            'document': ['.pdf', '.doc', '.docx', '.txt', '.rtf'],
            'audio': ['.mp3', '.wav', '.ogg', '.m4a', '.aac']
        }
        
        # File size limits (in bytes)
        self.max_file_size = 16 * 1024 * 1024  # 16MB
    
    def store_file(self, file, user_id: str = None) -> Tuple[Optional[Dict], Optional[str]]:
        """Store a file in Firebase Storage with processing"""
        try:
            if not file or not file.filename:
                return None, "No file provided"
            
            # Validate file
            if not self._is_allowed_file(file.filename):
                return None, f"File type not allowed: {file.filename}"
            
            # Check file size
            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)
            
            if file_size > self.max_file_size:
                return None, f"File too large. Maximum size is {self.max_file_size // (1024*1024)}MB"
            
            # Generate unique filename
            file_extension = os.path.splitext(file.filename)[1].lower()
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Determine file type
            file_type = self._get_file_type(file_extension)
            
            # Process file based on type
            if file_type == 'image':
                processed_file, thumbnail_data = self._process_image(file)
            else:
                processed_file = file
                thumbnail_data = None
            
            # Upload to Firebase Storage
            blob_name = f"uploads/{user_id or 'anonymous'}/{unique_filename}"
            blob = self.bucket.blob(blob_name)
            
            # Upload the file
            blob.upload_from_file(processed_file, content_type=file.content_type)
            
            # Make the file publicly accessible
            blob.make_public()
            
            # Create file metadata
            file_metadata = {
                'original_filename': file.filename,
                'storage_path': blob_name,
                'file_type': file_type,
                'file_size': file_size,
                'content_type': file.content_type,
                'upload_date': datetime.now().isoformat(),
                'public_url': blob.public_url,
                'storage_bucket': self.bucket.name
            }
            
            # Upload thumbnail if available
            if thumbnail_data and file_type == 'image':
                thumbnail_blob_name = f"thumbnails/{user_id or 'anonymous'}/{unique_filename}"
                thumbnail_blob = self.bucket.blob(thumbnail_blob_name)
                thumbnail_blob.upload_from_string(thumbnail_data, content_type='image/jpeg')
                thumbnail_blob.make_public()
                file_metadata['thumbnail_url'] = thumbnail_blob.public_url
            
            return file_metadata, None
            
        except Exception as e:
            return None, f"Error storing file: {str(e)}"
    
    def get_file_url(self, file_path: str, expiration_hours: int = 24) -> str:
        """Get a signed URL for a file"""
        try:
            blob = self.bucket.blob(file_path)
            
            # Generate signed URL
            expiration = datetime.now() + timedelta(hours=expiration_hours)
            url = blob.generate_signed_url(expiration=expiration)
            
            return url
            
        except Exception as e:
            print(f"Error generating file URL: {e}")
            return ""
    
    def delete_file(self, file_path: str) -> bool:
        """Delete a file from Firebase Storage"""
        try:
            blob = self.bucket.blob(file_path)
            blob.delete()
            return True
            
        except Exception as e:
            print(f"Error deleting file: {e}")
            return False
    
    def get_storage_stats(self) -> Dict:
        """Get storage statistics"""
        try:
            # This is a simplified version - Firebase Storage doesn't provide easy stats
            stats = {
                'total_files': 0,
                'total_size': 0,
                'file_types': {
                    'image': 0,
                    'video': 0,
                    'document': 0,
                    'audio': 0,
                    'other': 0
                }
            }
            
            # Count files in uploads folder
            blobs = list(self.bucket.list_blobs(prefix='uploads/'))
            stats['total_files'] = len(blobs)
            
            for blob in blobs:
                stats['total_size'] += blob.size
                
                # Determine file type
                file_extension = os.path.splitext(blob.name)[1].lower()
                file_type = self._get_file_type(file_extension)
                
                if file_type in stats['file_types']:
                    stats['file_types'][file_type] += 1
                else:
                    stats['file_types']['other'] += 1
            
            return stats
            
        except Exception as e:
            print(f"Error getting storage stats: {e}")
            return {}
    
    def _is_allowed_file(self, filename: str) -> bool:
        """Check if file type is allowed"""
        file_extension = os.path.splitext(filename)[1].lower()
        
        for file_type, extensions in self.allowed_extensions.items():
            if file_extension in extensions:
                return True
        
        return False
    
    def _get_file_type(self, file_extension: str) -> str:
        """Get file type based on extension"""
        for file_type, extensions in self.allowed_extensions.items():
            if file_extension in extensions:
                return file_type
        
        return 'other'
    
    def _process_image(self, file) -> Tuple[io.BytesIO, Optional[bytes]]:
        """Process image file (compress and create thumbnail)"""
        try:
            # Read the image
            file.seek(0)
            image = Image.open(file)
            
            # Convert to RGB if necessary
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            # Compress the image
            compressed_image = io.BytesIO()
            image.save(compressed_image, format='JPEG', quality=85, optimize=True)
            compressed_image.seek(0)
            
            # Create thumbnail
            thumbnail_size = (200, 200)
            thumbnail = image.copy()
            thumbnail.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)
            
            thumbnail_data = io.BytesIO()
            thumbnail.save(thumbnail_data, format='JPEG', quality=80)
            thumbnail_data = thumbnail_data.getvalue()
            
            return compressed_image, thumbnail_data
            
        except Exception as e:
            print(f"Error processing image: {e}")
            # Return original file if processing fails
            file.seek(0)
            return file, None
    
    def cleanup_old_files(self, days_old: int = 30) -> int:
        """Clean up files older than specified days"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_old)
            deleted_count = 0
            
            blobs = list(self.bucket.list_blobs(prefix='uploads/'))
            
            for blob in blobs:
                if blob.time_created < cutoff_date:
                    blob.delete()
                    deleted_count += 1
            
            return deleted_count
            
        except Exception as e:
            print(f"Error cleaning up old files: {e}")
            return 0
