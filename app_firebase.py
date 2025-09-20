"""
Firebase-Integrated Time Capsule Flask Application
Uses Firebase Firestore for data storage and Firebase Storage for file uploads
"""

from flask import Flask, request, render_template, redirect, jsonify, send_from_directory, session
import os
import uuid
from datetime import datetime, timedelta
from firebase_config import initialize_firebase, test_firebase
from firebase_letter_backend import FirebaseLetterBackend
from firebase_storage_manager import FirebaseStorageManager

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Initialize Firebase
if not initialize_firebase():
    print("❌ Failed to initialize Firebase. Please check your configuration.")
    exit(1)

# Initialize managers
letter_backend = FirebaseLetterBackend()
storage_manager = FirebaseStorageManager()

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

def get_current_user():
    """Get current user ID from session"""
    if 'user_id' not in session:
        user_id = letter_backend.create_user()
        session['user_id'] = user_id
    
    return session['user_id']

@app.route('/')
def index():
    """Home page with Firebase integration"""
    user_id = get_current_user()
    analytics = letter_backend.get_analytics(user_id)
    
    return render_template('index.html', 
                         analytics=analytics,
                         user_id=user_id)

@app.route('/upload', methods=['POST'])
def upload_letter():
    """Upload a new letter with Firebase Storage"""
    try:
        user_id = get_current_user()
        message = request.form.get('message', '').strip()
        title = request.form.get('title', '').strip()
        folder_id = request.form.get('folder_id', '')
        is_locked = request.form.get('is_locked') == 'on'
        password = request.form.get('password', '')
        is_public = request.form.get('is_public') == 'on'
        tags = request.form.get('tags', '').strip()
        
        # Get date lock settings
        use_date_lock = request.form.get('use_date_lock') == 'on'
        lock_date = request.form.get('lock_date', '').strip()
        unlock_date = request.form.get('unlock_date', '').strip()
        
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
            file_metadata, error_message = storage_manager.store_file(file, user_id)
            if not file_metadata:
                return jsonify({
                    'success': False,
                    'message': error_message
                }), 400
        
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
        
        # Create letter using Firebase backend
        letter = letter_backend.create_letter(user_id, letter_data)
        
        return jsonify({
            'success': True,
            'message': 'Letter saved successfully to Firebase!',
            'letter_id': letter['id']
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error saving letter: {str(e)}'
        }), 500

@app.route('/my_letters')
def my_letters():
    """Get all letters for current user from Firebase"""
    try:
        user_id = get_current_user()
        letters = letter_backend.get_user_letters(user_id)
        
        # Add file URLs for display
        for letter in letters:
            if letter.get('file_metadata'):
                file_metadata = letter['file_metadata']
                if 'public_url' in file_metadata:
                    letter['file_url'] = file_metadata['public_url']
        
        return render_template('my_letters.html', letters=letters, user_id=user_id)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error loading letters: {str(e)}'
        }), 500

@app.route('/random')
def random_letter():
    """Get a random public letter from Firebase"""
    try:
        user_id = get_current_user()
        letters = letter_backend.get_public_letters(limit=1, exclude_user=user_id)
        
        if not letters:
            return jsonify({
                'success': False,
                'message': 'No public letters available'
            }), 404
        
        letter = letters[0]
        
        # Add file URL if available
        if letter.get('file_metadata'):
            file_metadata = letter['file_metadata']
            if 'public_url' in file_metadata:
                letter['file_url'] = file_metadata['public_url']
        
        return jsonify({
            'success': True,
            'letter': letter
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error getting random letter: {str(e)}'
        }), 500

@app.route('/search')
def search_letters():
    """Search letters in Firebase"""
    try:
        user_id = get_current_user()
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({
                'success': False,
                'message': 'Please provide a search query'
            }), 400
        
        results = letter_backend.search_letters(query, user_id)
        
        # Add file URLs for display
        for letter in results:
            if letter.get('file_metadata'):
                file_metadata = letter['file_metadata']
                if 'public_url' in file_metadata:
                    letter['file_url'] = file_metadata['public_url']
        
        return jsonify({
            'success': True,
            'results': results,
            'count': len(results)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error searching letters: {str(e)}'
        }), 500

@app.route('/analytics')
def analytics():
    """Get analytics from Firebase"""
    try:
        user_id = get_current_user()
        analytics_data = letter_backend.get_analytics(user_id)
        storage_stats = storage_manager.get_storage_stats()
        
        analytics_data['storage_stats'] = storage_stats
        
        return render_template('analytics.html', 
                             analytics=analytics_data,
                             user_id=user_id)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error loading analytics: {str(e)}'
        }), 500

@app.route('/api/letter/<letter_id>/date-status')
def get_letter_date_status(letter_id):
    """Get date lock status for a specific letter"""
    try:
        user_id = get_current_user()
        
        # Check if user owns the letter or it's public
        letter = letter_backend.get_letter(letter_id, user_id)
        if not letter:
            return jsonify({'error': 'Letter not found or access denied'}), 404
        
        status = letter_backend.get_date_lock_status(letter_id)
        return jsonify(status)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/letters/check-date-locks')
def check_all_date_locks():
    """Check and update date locks for all letters"""
    try:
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
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint with Firebase status"""
    try:
        analytics = letter_backend.get_analytics()
        storage_stats = storage_manager.get_storage_stats()
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'letters_count': analytics.get('total_letters', 0),
            'users_count': analytics.get('total_users', 0),
            'storage_stats': storage_stats,
            'backend_status': 'firebase_operational',
            'firebase_status': 'connected'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'firebase_status': 'disconnected'
        }), 500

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
    # Test Firebase connection
    if not test_firebase():
        print("❌ Firebase connection test failed!")
        print("Please check your Firebase configuration.")
        exit(1)
    
    print("🔥 Starting Firebase Time Capsule Server...")
    print("📱 Available at: http://localhost:5000")
    print("🗄️ Database: Firebase Firestore")
    print("📁 Storage: Firebase Storage")
    print("📊 API health: http://localhost:5000/api/health")
    print("🔒 Features: Date-based locking, Cloud storage, Real-time sync")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
