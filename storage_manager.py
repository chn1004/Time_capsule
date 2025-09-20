"""
Storage Manager for Time Capsule Project
Handles file storage, organization, and management
"""

import os
import uuid
import shutil
from datetime import datetime
from werkzeug.utils import secure_filename
from PIL import Image
import json

class StorageManager:
    def __init__(self, upload_folder='uploads', max_file_size=16*1024*1024):
        self.upload_folder = upload_folder
        self.max_file_size = max_file_size
        self.allowed_extensions = {
            'images': {'png', 'jpg', 'jpeg', 'gif', 'webp'},
            'videos': {'mp4', 'webm', 'ogg', 'avi'},
            'documents': {'pdf', 'txt', 'doc', 'docx'}
        }
        self.storage_metadata = {}
        self.ensure_directories()
        self.load_metadata()

    def ensure_directories(self):
        """Create necessary directories"""
        directories = [
            self.upload_folder,
            os.path.join(self.upload_folder, 'images'),
            os.path.join(self.upload_folder, 'videos'),
            os.path.join(self.upload_folder, 'documents'),
            os.path.join(self.upload_folder, 'thumbnails'),
            'data'
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)

    def load_metadata(self):
        """Load storage metadata from file"""
        metadata_file = os.path.join('data', 'storage_metadata.json')
        if os.path.exists(metadata_file):
            try:
                with open(metadata_file, 'r') as f:
                    self.storage_metadata = json.load(f)
            except:
                self.storage_metadata = {}
        else:
            self.storage_metadata = {}

    def save_metadata(self):
        """Save storage metadata to file"""
        metadata_file = os.path.join('data', 'storage_metadata.json')
        with open(metadata_file, 'w') as f:
            json.dump(self.storage_metadata, f, indent=2)

    def get_file_type(self, filename):
        """Determine file type based on extension"""
        ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        
        if ext in self.allowed_extensions['images']:
            return 'image'
        elif ext in self.allowed_extensions['videos']:
            return 'video'
        elif ext in self.allowed_extensions['documents']:
            return 'document'
        else:
            return 'other'

    def validate_file(self, file):
        """Validate uploaded file"""
        if not file or not file.filename:
            return False, "No file provided"
        
        # Check file size
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > self.max_file_size:
            return False, f"File too large. Maximum size: {self.max_file_size // (1024*1024)}MB"
        
        # Check file extension
        filename = secure_filename(file.filename)
        file_type = self.get_file_type(filename)
        
        if file_type == 'other':
            return False, "File type not supported"
        
        return True, "File is valid"

    def generate_unique_filename(self, original_filename):
        """Generate unique filename to avoid conflicts"""
        ext = os.path.splitext(original_filename)[1]
        unique_id = str(uuid.uuid4())
        return f"{unique_id}{ext}"

    def compress_image(self, image_path, output_path, quality=85, max_size=(1920, 1080)):
        """Compress image to reduce file size"""
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')
                
                # Resize if too large
                if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Save with compression
                img.save(output_path, 'JPEG', quality=quality, optimize=True)
            return True
        except Exception as e:
            print(f"Error compressing image: {e}")
            return False

    def create_thumbnail(self, image_path, thumbnail_path, size=(200, 200)):
        """Create thumbnail for image"""
        try:
            with Image.open(image_path) as img:
                img.thumbnail(size, Image.Resampling.LANCZOS)
                img.save(thumbnail_path, 'JPEG', quality=85)
            return True
        except Exception as e:
            print(f"Error creating thumbnail: {e}")
            return False

    def store_file(self, file, letter_id):
        """Store file and return metadata"""
        # Validate file
        is_valid, message = self.validate_file(file)
        if not is_valid:
            return None, message
        
        # Generate unique filename
        original_filename = secure_filename(file.filename)
        unique_filename = self.generate_unique_filename(original_filename)
        file_type = self.get_file_type(original_filename)
        
        # Determine storage path
        if file_type == 'image':
            storage_path = os.path.join(self.upload_folder, 'images', unique_filename)
        elif file_type == 'video':
            storage_path = os.path.join(self.upload_folder, 'videos', unique_filename)
        else:
            storage_path = os.path.join(self.upload_folder, 'documents', unique_filename)
        
        # Save file
        try:
            # For images, compress before saving
            if file_type == 'image':
                # Save original temporarily
                temp_path = storage_path + '.temp'
                file.save(temp_path)
                
                # Compress image
                self.compress_image(temp_path, storage_path, quality=85)
                
                # Remove temp file
                os.remove(temp_path)
            else:
                file.save(storage_path)
            
            # Create thumbnail for images
            thumbnail_path = None
            if file_type == 'image':
                thumbnail_filename = f"thumb_{unique_filename}"
                thumbnail_path = os.path.join(self.upload_folder, 'thumbnails', thumbnail_filename)
                self.create_thumbnail(storage_path, thumbnail_path)
            
            # Store metadata
            file_metadata = {
                'id': str(uuid.uuid4()),
                'original_filename': original_filename,
                'stored_filename': unique_filename,
                'file_type': file_type,
                'storage_path': storage_path,
                'thumbnail_path': thumbnail_path,
                'file_size': os.path.getsize(storage_path),
                'upload_date': datetime.now().isoformat(),
                'letter_id': letter_id
            }
            
            # Update storage metadata
            if letter_id not in self.storage_metadata:
                self.storage_metadata[letter_id] = []
            self.storage_metadata[letter_id].append(file_metadata)
            self.save_metadata()
            
            return file_metadata, "File stored successfully"
            
        except Exception as e:
            return None, f"Error storing file: {str(e)}"

    def get_file_url(self, file_metadata):
        """Get URL for accessing stored file"""
        if not file_metadata:
            return None
        
        # Convert storage path to URL path
        relative_path = os.path.relpath(file_metadata['storage_path'], self.upload_folder)
        return f"/uploads/{relative_path.replace(os.sep, '/')}"

    def get_thumbnail_url(self, file_metadata):
        """Get URL for thumbnail"""
        if not file_metadata or not file_metadata.get('thumbnail_path'):
            return None
        
        relative_path = os.path.relpath(file_metadata['thumbnail_path'], self.upload_folder)
        return f"/uploads/{relative_path.replace(os.sep, '/')}"

    def get_storage_stats(self):
        """Get storage statistics"""
        total_files = 0
        total_size = 0
        file_types = {'image': 0, 'video': 0, 'document': 0, 'other': 0}
        
        for letter_id, files in self.storage_metadata.items():
            for file_meta in files:
                total_files += 1
                total_size += file_meta.get('file_size', 0)
                file_type = file_meta.get('file_type', 'other')
                file_types[file_type] += 1
        
        return {
            'total_files': total_files,
            'total_size': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'file_types': file_types
        }

    def cleanup_orphaned_files(self):
        """Remove files that are no longer referenced"""
        # This would be implemented to clean up files not referenced in letters
        pass
