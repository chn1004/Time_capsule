"""
Working Time Capsule Flask Application
This version works without Firebase - uses local storage
"""

from flask import Flask, request, render_template, redirect, jsonify, send_from_directory, session
import os
import uuid
import json
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure directories exist
os.makedirs('data', exist_ok=True)
os.makedirs('uploads', exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('static/js', exist_ok=True)

def get_current_user():
    """Get current user ID from session"""
    if 'user_id' not in session:
        user_id = str(uuid.uuid4())
        session['user_id'] = user_id
    return session['user_id']

def load_letters():
    """Load letters from JSON file"""
    try:
        if os.path.exists('data/letters.json'):
            with open('data/letters.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    except Exception as e:
        print(f"Error loading letters: {e}")
        return {}

def save_letters(letters):
    """Save letters to JSON file"""
    try:
        with open('data/letters.json', 'w', encoding='utf-8') as f:
            json.dump(letters, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving letters: {e}")
        return False

def check_date_lock(lock_date=None, unlock_date=None):
    """Check if a letter should be locked based on current date"""
    if not lock_date and not unlock_date:
        return False
    
    current_date = datetime.now().date()
    
    # If lock_date is set and current date is before lock_date, letter is locked
    if lock_date:
        try:
            lock_dt = datetime.fromisoformat(lock_date).date()
            if current_date < lock_dt:
                return True
        except (ValueError, TypeError):
            pass
    
    # If unlock_date is set and current date is after unlock_date, letter is locked
    if unlock_date:
        try:
            unlock_dt = datetime.fromisoformat(unlock_date).date()
            if current_date > unlock_dt:
                return True
        except (ValueError, TypeError):
            pass
    
    return False

@app.route('/')
def index():
    """Home page"""
    user_id = get_current_user()
    letters = load_letters()
    
    # Count user's letters
    user_letters = [l for l in letters.values() if l.get('user_id') == user_id]
    
    analytics = {
        'total_letters': len(letters),
        'user_letters': len(user_letters),
        'user_id': user_id
    }
    
    return render_template('index.html', 
                         analytics=analytics,
                         user_id=user_id)

@app.route('/upload', methods=['POST'])
def upload_letter():
    """Upload a new letter"""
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
            # Simple file handling
            filename = f"{uuid.uuid4()}_{file.filename}"
            filepath = os.path.join('uploads', filename)
            file.save(filepath)
            
            file_metadata = {
                'original_filename': file.filename,
                'storage_path': filepath,
                'file_type': 'image' if file.filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')) else 'other',
                'file_size': os.path.getsize(filepath),
                'content_type': file.content_type,
                'upload_date': datetime.now().isoformat()
            }
        
        # Check if letter should be locked based on dates
        is_date_locked = check_date_lock(lock_date, unlock_date)
        
        # Create letter
        letter_id = str(uuid.uuid4())
        letter = {
            'id': letter_id,
            'user_id': user_id,
            'title': title,
            'message': message,
            'file_metadata': file_metadata,
            'folder_id': folder_id,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'views': 0,
            'likes': 0,
            'status': 'active',
            'is_locked': is_locked or is_date_locked,
            'password_hash': password if is_locked else None,
            'lock_date': lock_date if use_date_lock and lock_date else None,
            'unlock_date': unlock_date if use_date_lock and unlock_date else None,
            'tags': [tag.strip() for tag in tags.split(',') if tag.strip()],
            'is_public': is_public,
            'access_count': 0,
            'last_accessed': None
        }
        
        # Save letter
        letters = load_letters()
        letters[letter_id] = letter
        save_letters(letters)
        
        return jsonify({
            'success': True,
            'message': 'Letter saved successfully!',
            'letter_id': letter_id
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error saving letter: {str(e)}'
        }), 500

@app.route('/my_letters')
def my_letters():
    """Get all letters for current user"""
    try:
        user_id = get_current_user()
        letters = load_letters()
        
        # Filter user's letters
        user_letters = []
        for letter in letters.values():
            if letter.get('user_id') == user_id:
                # Add file URL if available
                if letter.get('file_metadata'):
                    file_metadata = letter['file_metadata']
                    if 'storage_path' in file_metadata:
                        letter['file_url'] = f"/uploads/{os.path.basename(file_metadata['storage_path'])}"
                user_letters.append(letter)
        
        # Sort by creation date (newest first)
        user_letters.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return render_template('my_letters.html', letters=user_letters, user_id=user_id)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error loading letters: {str(e)}'
        }), 500

@app.route('/random')
def random_letter():
    """Get a random public letter"""
    try:
        user_id = get_current_user()
        letters = load_letters()
        
        # Get public letters
        public_letters = []
        for letter in letters.values():
            if (letter.get('is_public', True) and 
                letter.get('status') == 'active' and
                letter.get('user_id') != user_id):
                public_letters.append(letter)
        
        if not public_letters:
            return jsonify({
                'success': False,
                'message': 'No public letters available'
            }), 404
        
        # Return random letter
        import random
        letter = random.choice(public_letters)
        
        # Add file URL if available
        if letter.get('file_metadata'):
            file_metadata = letter['file_metadata']
            if 'storage_path' in file_metadata:
                letter['file_url'] = f"/uploads/{os.path.basename(file_metadata['storage_path'])}"
        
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
    """Search letters"""
    try:
        user_id = get_current_user()
        query = request.args.get('q', '').strip()
        
        if not query:
            return jsonify({
                'success': False,
                'message': 'Please provide a search query'
            }), 400
        
        letters = load_letters()
        results = []
        
        query_lower = query.lower()
        for letter in letters.values():
            # Check access permissions
            if letter.get('user_id') != user_id and not letter.get('is_public', True):
                continue
            
            # Search in title, message, and tags
            if (query_lower in letter.get('title', '').lower() or
                query_lower in letter.get('message', '').lower() or
                any(query_lower in tag.lower() for tag in letter.get('tags', []))):
                results.append(letter)
        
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
    """Get analytics"""
    try:
        user_id = get_current_user()
        letters = load_letters()
        
        # Count user's letters
        user_letters = [l for l in letters.values() if l.get('user_id') == user_id]
        
        analytics_data = {
            'total_letters': len(letters),
            'total_users': len(set(l.get('user_id') for l in letters.values())),
            'user_stats': {
                'total_letters': len(user_letters),
                'total_views': sum(l.get('views', 0) for l in user_letters),
                'total_likes': sum(l.get('likes', 0) for l in user_letters),
                'locked_letters': len([l for l in user_letters if l.get('is_locked')]),
                'public_letters': len([l for l in user_letters if l.get('is_public', True)])
            }
        }
        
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
        letters = load_letters()
        
        if letter_id not in letters:
            return jsonify({'error': 'Letter not found'}), 404
        
        letter = letters[letter_id]
        
        # Check access permissions
        if letter.get('user_id') != user_id and not letter.get('is_public', True):
            return jsonify({'error': 'Access denied'}), 403
        
        lock_date = letter.get('lock_date')
        unlock_date = letter.get('unlock_date')
        
        current_date = datetime.now().date()
        is_locked = check_date_lock(lock_date, unlock_date)
        
        status = {
            'is_locked': is_locked,
            'lock_date': lock_date,
            'unlock_date': unlock_date,
            'current_date': current_date.isoformat(),
            'lock_reason': None
        }
        
        if lock_date:
            try:
                lock_dt = datetime.fromisoformat(lock_date).date()
                if current_date < lock_dt:
                    days_until_unlock = (lock_dt - current_date).days
                    status['lock_reason'] = f"Letter will unlock in {days_until_unlock} days"
                elif current_date >= lock_dt:
                    status['lock_reason'] = "Letter is unlocked (lock date passed)"
            except (ValueError, TypeError):
                status['lock_reason'] = "Invalid lock date format"
        
        if unlock_date:
            try:
                unlock_dt = datetime.fromisoformat(unlock_date).date()
                if current_date > unlock_dt:
                    days_since_lock = (current_date - unlock_dt).days
                    status['lock_reason'] = f"Letter locked {days_since_lock} days ago"
                elif current_date <= unlock_dt:
                    days_until_lock = (unlock_dt - current_date).days
                    status['lock_reason'] = f"Letter will lock in {days_until_lock} days"
            except (ValueError, TypeError):
                status['lock_reason'] = "Invalid unlock date format"
        
        return jsonify(status)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/letters/check-date-locks')
def check_all_date_locks():
    """Check and update date locks for all letters"""
    try:
        user_id = get_current_user()
        letters = load_letters()
        
        updated_letters = []
        for letter_id, letter in letters.items():
            if letter.get('user_id') == user_id:
                old_locked = letter.get('is_locked', False)
                
                # Check current date lock status
                is_date_locked = check_date_lock(
                    letter.get('lock_date'), 
                    letter.get('unlock_date')
                )
                new_locked = letter.get('is_locked', False) or is_date_locked
                
                if old_locked != new_locked:
                    updated_letters.append({
                        'id': letter_id,
                        'title': letter.get('title', 'Untitled'),
                        'was_locked': old_locked,
                        'is_locked': new_locked,
                        'lock_reason': 'Date lock status changed'
                    })
        
        return jsonify({
            'updated_letters': updated_letters,
            'total_checked': len([l for l in letters.values() if l.get('user_id') == user_id])
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    try:
        return send_from_directory('uploads', filename)
    except Exception as e:
        return f"File not found: {str(e)}", 404

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    try:
        letters = load_letters()
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'letters_count': len(letters),
            'users_count': len(set(l.get('user_id') for l in letters.values())),
            'backend_status': 'operational'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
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
    print("🚀 Starting Working Time Capsule Server...")
    print("📱 Available at: http://localhost:5000")
    print("📁 Local Storage: JSON files")
    print("📊 API health: http://localhost:5000/api/health")
    print("🔒 Features: Date-based locking, File uploads, Search")
    print("⚠️  Note: This version uses local storage (not Firebase)")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
