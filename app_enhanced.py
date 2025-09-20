"""
Enhanced Time Capsule Flask Application
With proper storage management and user feedback
"""

from flask import Flask, request, render_template, redirect, jsonify, send_from_directory, flash
import os
import uuid
from datetime import datetime
from storage_manager import StorageManager
from letter_manager import LetterManager

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Initialize managers
storage_manager = StorageManager()
letter_manager = LetterManager()

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

@app.route('/')
def index():
    """Home page with statistics"""
    stats = letter_manager.get_letter_stats()
    return render_template('index.html', stats=stats)

@app.route('/upload', methods=['POST'])
def upload_letter():
    """Upload a new letter with optional file"""
    try:
        message = request.form.get('message', '').strip()
        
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
        
        # Create letter
        letter = letter_manager.create_letter(message, file_metadata)
        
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

@app.route('/random')
def get_random_letter():
    """Get a random letter"""
    try:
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

@app.route('/admin/letters')
def admin_letters():
    """Get all letters for admin panel"""
    try:
        letters = letter_manager.get_all_letters()
        
        # Add file URLs to each letter
        for letter in letters:
            if letter.get('file_metadata'):
                file_metadata = letter['file_metadata']
                letter['file_url'] = storage_manager.get_file_url(file_metadata)
                letter['thumbnail_url'] = storage_manager.get_thumbnail_url(file_metadata)
        
        return jsonify(letters)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/admin/stats')
def admin_stats():
    """Get comprehensive statistics"""
    try:
        letter_stats = letter_manager.get_letter_stats()
        storage_stats = storage_manager.get_storage_stats()
        
        return jsonify({
            'letters': letter_stats,
            'storage': storage_stats
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/search')
def search_letters():
    """Search letters"""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify([])
    
    try:
        results = letter_manager.search_letters(query)
        return jsonify(results)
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
    
    print("🚀 Starting Enhanced Time Capsule Server...")
    print("📱 Available at: http://localhost:5000")
    print("🔧 Admin panel: http://localhost:5000 (click Admin in footer)")
    print("📊 API health: http://localhost:5000/api/health")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
