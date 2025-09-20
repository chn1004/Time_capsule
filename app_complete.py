"""
Complete Time Capsule Flask Application
With user library, folders, and lock/unlock functionality
"""

from flask import Flask, request, render_template, redirect, jsonify, send_from_directory, session
import os
import uuid
from datetime import datetime
from storage_manager import StorageManager
from letter_manager import LetterManager
from user_library import UserLibrary

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Initialize managers
storage_manager = StorageManager()
letter_manager = LetterManager()
user_library = UserLibrary()

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

def get_current_user():
    """Get current user ID from session"""
    if 'user_id' not in session:
        user_id = user_library.create_user()
        session['user_id'] = user_id
        
        # Create a default "My Letters" folder for new users
        user_folders = user_library.get_user_folders(user_id)
        if not user_folders:
            user_library.create_folder(user_id, "My Letters", "Default folder for your letters")
    
    return session['user_id']

@app.route('/')
def index():
    """Home page with user library"""
    user_id = get_current_user()
    user_folders = user_library.get_user_folders(user_id)
    user_stats = user_library.get_user_stats(user_id)
    
    return render_template('index.html', 
                         folders=user_folders, 
                         stats=user_stats,
                         user_id=user_id)

@app.route('/upload', methods=['POST'])
def upload_letter():
    """Upload a new letter with optional file and folder selection"""
    try:
        user_id = get_current_user()
        message = request.form.get('message', '').strip()
        folder_id = request.form.get('folder_id', '')
        is_locked = request.form.get('is_locked') == 'on'
        password = request.form.get('password', '')
        
        # Validate message
        if not message:
            return jsonify({
                'success': False,
                'message': 'Please write a message before submitting.'
            }), 400
        
        if len(message) < 10:
            return jsonify({
                'success': False,
                'message': 'Message must be at least 10 characters long.'
            }), 400
        
        # Validate lock settings
        if is_locked and not password:
            return jsonify({
                'success': False,
                'message': 'Password is required for locked letters.'
            }), 400
        
        # Handle file upload
        file_metadata = None
        file = request.files.get('file')
        
        if file and file.filename:
            file_metadata, error_message = storage_manager.store_file(file, None)
            if not file_metadata:
                return jsonify({
                    'success': False,
                    'message': error_message
                }), 400
        
        # If no folder specified, use the default "My Letters" folder
        if not folder_id:
            user_folders = user_library.get_user_folders(user_id)
            if user_folders:
                folder_id = user_folders[0]['id']  # Use first folder (usually "My Letters")
        
        # Create letter in user library
        letter = user_library.create_letter(
            user_id=user_id,
            message=message,
            folder_id=folder_id,
            file_metadata=file_metadata,
            is_locked=is_locked,
            password=password if is_locked else None
        )
        
        # Also add to public letters for random discovery (only if not locked)
        if not is_locked:
            public_letter = letter_manager.create_letter(message, file_metadata)
        
        return jsonify({
            'success': True,
            'message': 'Letter saved successfully!',
            'letter_id': letter['id']
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error saving letter: {str(e)}'
        }), 500

@app.route('/create_folder', methods=['POST'])
def create_folder():
    """Create a new folder for the user"""
    try:
        user_id = get_current_user()
        folder_name = request.form.get('folder_name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not folder_name:
            return jsonify({
                'success': False,
                'message': 'Folder name is required.'
            }), 400
        
        folder_id = user_library.create_folder(user_id, folder_name, description)
        
        return jsonify({
            'success': True,
            'message': 'Folder created successfully!',
            'folder_id': folder_id
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error creating folder: {str(e)}'
        }), 500

@app.route('/folder/<folder_id>')
def view_folder(folder_id):
    """View letters in a specific folder"""
    try:
        user_id = get_current_user()
        letters = user_library.get_folder_letters(folder_id, user_id)
        folder_info = user_library.library['folders'].get(folder_id, {})
        
        return render_template('folder.html', 
                             letters=letters, 
                             folder_info=folder_info,
                             user_id=user_id)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/letter/<letter_id>')
def view_letter(letter_id):
    """View a specific letter"""
    try:
        user_id = get_current_user()
        letter = user_library.get_letter_by_id(letter_id)
        
        if not letter:
            return jsonify({'error': 'Letter not found'}), 404
        
        # Check if user owns the letter
        if letter['user_id'] != user_id:
            return jsonify({'error': 'Access denied'}), 403
        
        # Increment view count
        letter['views'] = letter.get('views', 0) + 1
        user_library.save_library()
        
        return render_template('letter.html', letter=letter, user_id=user_id)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/unlock_letter', methods=['POST'])
def unlock_letter():
    """Unlock a locked letter"""
    try:
        letter_id = request.json.get('letter_id')
        password = request.json.get('password')
        
        if not letter_id or not password:
            return jsonify({
                'success': False,
                'message': 'Letter ID and password are required.'
            }), 400
        
        result = user_library.unlock_letter(letter_id, password)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error unlocking letter: {str(e)}'
        }), 500

@app.route('/lock_letter', methods=['POST'])
def lock_letter():
    """Lock a letter with password"""
    try:
        user_id = get_current_user()
        letter_id = request.json.get('letter_id')
        password = request.json.get('password')
        
        if not letter_id or not password:
            return jsonify({
                'success': False,
                'message': 'Letter ID and password are required.'
            }), 400
        
        success = user_library.lock_letter(letter_id, password, user_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Letter locked successfully!'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to lock letter.'
            }), 400
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error locking letter: {str(e)}'
        }), 500

@app.route('/unlock_permanently', methods=['POST'])
def unlock_permanently():
    """Permanently unlock a letter"""
    try:
        user_id = get_current_user()
        letter_id = request.json.get('letter_id')
        
        if not letter_id:
            return jsonify({
                'success': False,
                'message': 'Letter ID is required.'
            }), 400
        
        success = user_library.unlock_letter_permanently(letter_id, user_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Letter unlocked permanently!'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to unlock letter.'
            }), 400
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error unlocking letter: {str(e)}'
        }), 500

@app.route('/random')
def get_random_letter():
    """Get a random letter from public letters"""
    try:
        # Get a random letter from the main letter manager (public letters)
        letter = letter_manager.get_random_letter()
        
        if not letter:
            return jsonify({
                'message': 'No letters found in the time capsule yet.',
                'file': None
            })
        
        # Increment view count
        letter_manager.increment_views(letter['id'])
        
        # Prepare response
        response_data = {
            'message': letter['message'],
            'file': None,
            'letter_id': letter['id'],
            'views': letter.get('views', 0),
            'likes': letter.get('likes', 0)
        }
        
        # Add file information if exists
        if letter.get('file_metadata'):
            file_metadata = letter['file_metadata']
            response_data['file'] = storage_manager.get_file_url(file_metadata)
            response_data['file_type'] = file_metadata.get('file_type')
            response_data['thumbnail'] = storage_manager.get_thumbnail_url(file_metadata)
            response_data['original_filename'] = file_metadata.get('original_filename')
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({
            'message': f'Error retrieving letter: {str(e)}',
            'file': None
        }), 500

@app.route('/like/<letter_id>', methods=['POST'])
def like_letter(letter_id):
    """Like a letter"""
    try:
        success = letter_manager.like_letter(letter_id)
        if success:
            letter = letter_manager.get_letter_by_id(letter_id)
            return jsonify({
                'success': True,
                'likes': letter.get('likes', 0)
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Letter not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/my_letters')
def my_letters():
    """Get all letters for current user"""
    try:
        user_id = get_current_user()
        all_letters = []
        
        # Get letters from all folders
        folders = user_library.get_user_folders(user_id)
        for folder in folders:
            folder_letters = user_library.get_folder_letters(folder['id'], user_id)
            for letter in folder_letters:
                letter['folder_name'] = folder['name']
                all_letters.append(letter)
        
        # Sort by creation date (newest first)
        all_letters.sort(key=lambda x: x['created_at'], reverse=True)
        
        return render_template('my_letters.html', letters=all_letters, user_id=user_id)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    try:
        return send_from_directory(storage_manager.upload_folder, filename)
    except Exception as e:
        return f"File not found: {str(e)}", 404

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'letters_count': len(letter_manager.letters),
        'storage_stats': storage_manager.get_storage_stats()
    })

# Error handlers
@app.errorhandler(413)
def too_large(e):
    return jsonify({
        'success': False,
        'message': 'File too large. Maximum size is 16MB.'
    }), 413

@app.errorhandler(404)
def not_found(e):
    return jsonify({
        'success': False,
        'message': 'Page not found'
    }), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({
        'success': False,
        'message': 'Internal server error'
    }), 500

if __name__ == '__main__':
    # Ensure data directories exist
    os.makedirs('data', exist_ok=True)
    os.makedirs('uploads', exist_ok=True)
    
    print("🚀 Starting Complete Time Capsule Server...")
    print("📱 Available at: http://localhost:5000")
    print("📁 User Library: http://localhost:5000 (main page)")
    print("🔒 Lock/Unlock: Available in letter view")
    print("📊 API health: http://localhost:5000/api/health")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
