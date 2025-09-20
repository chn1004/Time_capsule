"""
Advanced Time Capsule Flask Application
With comprehensive letter backend and enhanced features
"""

from flask import Flask, request, render_template, redirect, jsonify, send_from_directory, session
import os
import uuid
from datetime import datetime, timedelta
from storage_manager import StorageManager
from user_library import UserLibrary
from letter_backend import LetterBackend

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Initialize managers
storage_manager = StorageManager()
user_library = UserLibrary()
letter_backend = LetterBackend()

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

def get_current_user():
    """Get current user ID from session"""
    if 'user_id' not in session:
        user_id = letter_backend.create_user()
        session['user_id'] = user_id
        
        # Create a default "My Letters" folder for new users
        user_folders = user_library.get_user_folders(user_id)
        if not user_folders:
            user_library.create_folder(user_id, "My Letters", "Default folder for your letters")
    
    return session['user_id']

@app.route('/')
def index():
    """Home page with user library and analytics"""
    user_id = get_current_user()
    user_folders = user_library.get_user_folders(user_id)
    user_stats = user_library.get_user_stats(user_id)
    analytics = letter_backend.get_analytics(user_id)
    
    return render_template('index.html', 
                         folders=user_folders, 
                         stats=user_stats,
                         analytics=analytics,
                         user_id=user_id)

@app.route('/upload', methods=['POST'])
def upload_letter():
    """Upload a new letter with enhanced features"""
    try:
        user_id = get_current_user()
        message = request.form.get('message', '').strip()
        title = request.form.get('title', '').strip()
        folder_id = request.form.get('folder_id', '')
        is_locked = request.form.get('is_locked') == 'on'
        password = request.form.get('password', '')
        is_public = request.form.get('is_public') == 'on'
        tags = request.form.get('tags', '').strip()
        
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
        
        # Get date lock settings
        use_date_lock = request.form.get('use_date_lock') == 'on'
        lock_date = request.form.get('lock_date', '').strip()
        unlock_date = request.form.get('unlock_date', '').strip()
        
        # Validate lock settings
        if is_locked and not password:
            return jsonify({
                'success': False,
                'message': 'Password is required for locked letters.'
            }), 400
        
        # Validate date lock settings
        if use_date_lock and not lock_date and not unlock_date:
            return jsonify({
                'success': False,
                'message': 'Please specify at least one date for date-based locking.'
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
                folder_id = user_folders[0]['id']
        
        # Prepare letter data
        letter_data = {
            'title': title,
            'message': message,
            'folder_id': folder_id,
            'file_metadata': file_metadata,
            'is_locked': is_locked,
            'password': password if is_locked else None,
            'is_public': is_public,
            'tags': [tag.strip() for tag in tags.split(',') if tag.strip()],
            'lock_date': lock_date if use_date_lock and lock_date else None,
            'unlock_date': unlock_date if use_date_lock and unlock_date else None
        }
        
        # Create letter using advanced backend
        letter = letter_backend.create_letter(user_id, letter_data)
        
        # Also add to user library for folder organization
        user_library.create_letter(
            user_id=user_id,
            message=message,
            folder_id=folder_id,
            file_metadata=file_metadata,
            is_locked=is_locked,
            password=password if is_locked else None
        )
        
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

@app.route('/my_letters')
def my_letters():
    """Get all letters for current user with advanced features"""
    try:
        user_id = get_current_user()
        letters = letter_backend.get_user_letters(user_id)
        
        # Add folder names to letters
        user_folders = user_library.get_user_folders(user_id)
        folder_map = {folder['id']: folder['name'] for folder in user_folders}
        
        for letter in letters:
            if letter.get('folder_id') in folder_map:
                letter['folder_name'] = folder_map[letter['folder_id']]
        
        return render_template('my_letters.html', letters=letters, user_id=user_id)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/letter/<letter_id>')
def view_letter(letter_id):
    """View a specific letter with enhanced features"""
    try:
        user_id = get_current_user()
        letter = letter_backend.get_letter(letter_id, user_id)
        
        if not letter:
            return jsonify({'error': 'Letter not found'}), 404
        
        # Check if user owns the letter
        if letter['user_id'] != user_id:
            return jsonify({'error': 'Access denied'}), 403
        
        return render_template('letter.html', letter=letter, user_id=user_id)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/search')
def search_letters():
    """Search letters with advanced features"""
    try:
        user_id = get_current_user()
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify([])
        
        results = letter_backend.search_letters(query, user_id)
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/random')
def get_random_letter():
    """Get a random letter from public letters"""
    try:
        user_id = get_current_user()
        public_letters = letter_backend.get_public_letters(limit=1, exclude_user=user_id)
        
        if not public_letters:
            return jsonify({
                'message': 'No letters found in the time capsule yet.',
                'file': None
            })
        
        letter = public_letters[0]
        
        # Prepare response
        response_data = {
            'message': letter['message'],
            'title': letter.get('title', ''),
            'file': None,
            'letter_id': letter['id'],
            'views': letter.get('views', 0),
            'likes': letter.get('likes', 0),
            'tags': letter.get('tags', [])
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
        user_id = get_current_user()
        success = letter_backend.like_letter(letter_id, user_id)
        
        if success:
            letter = letter_backend.get_letter(letter_id, user_id)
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
        
        result = letter_backend.unlock_letter(letter_id, password)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error unlocking letter: {str(e)}'
        }), 500

@app.route('/analytics')
def get_analytics():
    """Get comprehensive analytics"""
    try:
        user_id = get_current_user()
        analytics = letter_backend.get_analytics(user_id)
        return jsonify(analytics)
        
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
    """Health check endpoint with detailed status"""
    try:
        analytics = letter_backend.get_analytics()
        storage_stats = storage_manager.get_storage_stats()
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'letters_count': analytics.get('total_letters', 0),
            'users_count': analytics.get('total_users', 0),
            'storage_stats': storage_stats,
            'backend_status': 'operational'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

@app.route('/api/letter/<letter_id>/date-status')
def get_letter_date_status(letter_id):
    """Get date lock status for a specific letter"""
    user_id = get_current_user()
    
    # Check if user owns the letter or it's public
    letter = letter_backend.get_letter(letter_id, user_id)
    if not letter:
        return jsonify({'error': 'Letter not found or access denied'}), 404
    
    status = letter_backend.get_date_lock_status(letter_id)
    return jsonify(status)

@app.route('/api/letters/check-date-locks')
def check_all_date_locks():
    """Check and update date locks for all letters"""
    user_id = get_current_user()
    user_letters = letter_backend.get_user_letters(user_id)
    
    updated_letters = []
    for letter in user_letters:
        letter_id = letter['id']
        old_locked = letter.get('is_locked', False)
        
        # Get updated letter with current date lock status
        updated_letter = letter_backend.get_letter(letter_id, user_id)
        new_locked = updated_letter.get('is_locked', False)
        
        if old_locked != new_locked:
            updated_letters.append({
                'id': letter_id,
                'title': letter.get('title', 'Untitled'),
                'was_locked': old_locked,
                'is_locked': new_locked,
                'lock_reason': letter_backend.get_date_lock_status(letter_id).get('lock_reason')
            })
    
    return jsonify({
        'updated_letters': updated_letters,
        'total_checked': len(user_letters)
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
    
    print("🚀 Starting Advanced Time Capsule Server...")
    print("📱 Available at: http://localhost:5000")
    print("📁 User Library: http://localhost:5000 (main page)")
    print("📜 All Letters: http://localhost:5000/my_letters")
    print("🔍 Search: http://localhost:5000/search?q=your_query")
    print("📊 Analytics: http://localhost:5000/analytics")
    print("🔒 Lock/Unlock: Available in letter view")
    print("📊 API health: http://localhost:5000/api/health")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
