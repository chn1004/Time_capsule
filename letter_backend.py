"""
Advanced Letter Backend System
Handles letter storage, retrieval, and management with enhanced features
"""

import json
import uuid
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import hashlib
import base64

class LetterBackend:
    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        self.letters_file = os.path.join(data_dir, 'letters.json')
        self.users_file = os.path.join(data_dir, 'users.json')
        self.sessions_file = os.path.join(data_dir, 'sessions.json')
        self.analytics_file = os.path.join(data_dir, 'analytics.json')
        
        self.ensure_data_directory()
        self.load_data()

    def ensure_data_directory(self):
        """Ensure data directory exists"""
        os.makedirs(self.data_dir, exist_ok=True)

    def load_data(self):
        """Load all data from files"""
        self.letters = self._load_json(self.letters_file, {})
        self.users = self._load_json(self.users_file, {})
        self.sessions = self._load_json(self.sessions_file, {})
        self.analytics = self._load_json(self.analytics_file, {
            'total_letters': 0,
            'total_users': 0,
            'daily_stats': {},
            'popular_letters': []
        })

    def _load_json(self, filepath: str, default: dict) -> dict:
        """Load JSON data from file"""
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return default
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            return default

    def _save_json(self, filepath: str, data: dict) -> bool:
        """Save JSON data to file"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving {filepath}: {e}")
            return False

    def create_user(self, user_data: dict = None) -> str:
        """Create a new user"""
        user_id = str(uuid.uuid4())
        
        user_info = {
            'id': user_id,
            'created_at': datetime.now().isoformat(),
            'last_active': datetime.now().isoformat(),
            'total_letters': 0,
            'folders': [],
            'settings': {
                'theme': 'retro',
                'notifications': True,
                'privacy': 'public'
            }
        }
        
        if user_data:
            user_info.update(user_data)
        
        self.users[user_id] = user_info
        self.analytics['total_users'] = len(self.users)
        self._save_json(self.users_file, self.users)
        self._save_json(self.analytics_file, self.analytics)
        
        return user_id

    def create_letter(self, user_id: str, letter_data: dict) -> Dict:
        """Create a new letter with date-based locking support"""
        letter_id = str(uuid.uuid4())
        
        # Check if letter should be locked based on dates
        is_date_locked = self._check_date_lock(letter_data.get('lock_date'), letter_data.get('unlock_date'))
        
        letter = {
            'id': letter_id,
            'user_id': user_id,
            'title': letter_data.get('title', ''),
            'message': letter_data.get('message', ''),
            'file_metadata': letter_data.get('file_metadata'),
            'folder_id': letter_data.get('folder_id'),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'views': 0,
            'likes': 0,
            'status': 'active',
            'is_locked': letter_data.get('is_locked', False) or is_date_locked,
            'password_hash': self._hash_password(letter_data.get('password', '')) if letter_data.get('is_locked') else None,
            'lock_date': letter_data.get('lock_date'),
            'unlock_date': letter_data.get('unlock_date'),
            'tags': letter_data.get('tags', []),
            'is_public': letter_data.get('is_public', True),
            'expiry_date': letter_data.get('expiry_date'),
            'access_count': 0,
            'last_accessed': None
        }
        
        self.letters[letter_id] = letter
        
        # Update user stats
        if user_id in self.users:
            self.users[user_id]['total_letters'] += 1
            self.users[user_id]['last_active'] = datetime.now().isoformat()
        
        # Update analytics
        self.analytics['total_letters'] = len(self.letters)
        self._update_daily_stats()
        
        self._save_all_data()
        return letter

    def get_letter(self, letter_id: str, user_id: str = None) -> Optional[Dict]:
        """Get a letter by ID with access control and date-based locking"""
        if letter_id not in self.letters:
            return None
        
        letter = self.letters[letter_id].copy()
        
        # Check access permissions
        if letter['user_id'] != user_id and not letter['is_public']:
            return None
        
        # Check date-based locking
        is_date_locked = self._check_date_lock(letter.get('lock_date'), letter.get('unlock_date'))
        letter['is_locked'] = letter.get('is_locked', False) or is_date_locked
        
        # Update access stats
        letter['access_count'] = letter.get('access_count', 0) + 1
        letter['last_accessed'] = datetime.now().isoformat()
        letter['views'] = letter.get('views', 0) + 1
        
        self.letters[letter_id] = letter
        self._save_json(self.letters_file, self.letters)
        
        return letter

    def get_user_letters(self, user_id: str, folder_id: str = None, 
                        status: str = 'active', limit: int = None) -> List[Dict]:
        """Get all letters for a user with optional filtering"""
        user_letters = []
        
        for letter_id, letter in self.letters.items():
            if letter['user_id'] == user_id:
                if folder_id and letter.get('folder_id') != folder_id:
                    continue
                if letter.get('status') != status:
                    continue
                user_letters.append(letter)
        
        # Sort by creation date (newest first)
        user_letters.sort(key=lambda x: x['created_at'], reverse=True)
        
        if limit:
            user_letters = user_letters[:limit]
        
        return user_letters

    def get_public_letters(self, limit: int = 10, exclude_user: str = None) -> List[Dict]:
        """Get public letters for random discovery"""
        public_letters = []
        
        for letter_id, letter in self.letters.items():
            if (letter.get('is_public', True) and 
                letter.get('status') == 'active' and
                letter['user_id'] != exclude_user):
                public_letters.append(letter)
        
        # Sort by popularity (views + likes)
        public_letters.sort(key=lambda x: x.get('views', 0) + x.get('likes', 0), reverse=True)
        
        return public_letters[:limit]

    def search_letters(self, query: str, user_id: str = None, 
                      search_fields: List[str] = None) -> List[Dict]:
        """Search letters by content"""
        if not search_fields:
            search_fields = ['title', 'message', 'tags']
        
        query = query.lower()
        results = []
        
        for letter_id, letter in self.letters.items():
            # Check access permissions
            if user_id and letter['user_id'] != user_id and not letter.get('is_public', True):
                continue
            
            # Search in specified fields
            for field in search_fields:
                if field in letter and query in str(letter[field]).lower():
                    results.append(letter)
                    break
        
        return results

    def update_letter(self, letter_id: str, user_id: str, updates: dict) -> bool:
        """Update a letter"""
        if letter_id not in self.letters:
            return False
        
        letter = self.letters[letter_id]
        
        # Check ownership
        if letter['user_id'] != user_id:
            return False
        
        # Update allowed fields
        allowed_fields = ['title', 'message', 'tags', 'is_public', 'folder_id']
        for field in allowed_fields:
            if field in updates:
                letter[field] = updates[field]
        
        letter['updated_at'] = datetime.now().isoformat()
        
        self.letters[letter_id] = letter
        self._save_json(self.letters_file, self.letters)
        
        return True

    def delete_letter(self, letter_id: str, user_id: str) -> bool:
        """Soft delete a letter"""
        if letter_id not in self.letters:
            return False
        
        letter = self.letters[letter_id]
        
        # Check ownership
        if letter['user_id'] != user_id:
            return False
        
        # Soft delete
        letter['status'] = 'deleted'
        letter['deleted_at'] = datetime.now().isoformat()
        
        self.letters[letter_id] = letter
        self._save_json(self.letters_file, self.letters)
        
        return True

    def like_letter(self, letter_id: str, user_id: str = None) -> bool:
        """Like a letter"""
        if letter_id not in self.letters:
            return False
        
        letter = self.letters[letter_id]
        letter['likes'] = letter.get('likes', 0) + 1
        
        self.letters[letter_id] = letter
        self._save_json(self.letters_file, self.letters)
        
        return True

    def unlock_letter(self, letter_id: str, password: str) -> Dict:
        """Attempt to unlock a locked letter"""
        if letter_id not in self.letters:
            return {'success': False, 'message': 'Letter not found'}
        
        letter = self.letters[letter_id]
        
        if not letter.get('is_locked'):
            return {'success': True, 'message': 'Letter is not locked'}
        
        # Check password
        if letter.get('password_hash') == self._hash_password(password):
            letter['unlock_attempts'] = 0
            letter['last_unlock_attempt'] = datetime.now().isoformat()
            self.letters[letter_id] = letter
            self._save_json(self.letters_file, self.letters)
            return {'success': True, 'message': 'Letter unlocked successfully'}
        else:
            # Increment failed attempts
            letter['unlock_attempts'] = letter.get('unlock_attempts', 0) + 1
            letter['last_unlock_attempt'] = datetime.now().isoformat()
            self.letters[letter_id] = letter
            self._save_json(self.letters_file, self.letters)
            
            if letter['unlock_attempts'] >= 3:
                return {'success': False, 'message': 'Too many failed attempts. Letter temporarily locked.'}
            else:
                return {'success': False, 'message': 'Incorrect password'}

    def get_analytics(self, user_id: str = None) -> Dict:
        """Get analytics data"""
        analytics = self.analytics.copy()
        
        if user_id:
            user_letters = self.get_user_letters(user_id)
            analytics['user_stats'] = {
                'total_letters': len(user_letters),
                'total_views': sum(letter.get('views', 0) for letter in user_letters),
                'total_likes': sum(letter.get('likes', 0) for letter in user_letters),
                'locked_letters': len([l for l in user_letters if l.get('is_locked')]),
                'public_letters': len([l for l in user_letters if l.get('is_public', True)])
            }
        
        return analytics

    def _hash_password(self, password: str) -> str:
        """Hash password for storage"""
        if not password:
            return None
        return hashlib.sha256(password.encode()).hexdigest()

    def _update_daily_stats(self):
        """Update daily statistics"""
        today = datetime.now().strftime('%Y-%m-%d')
        if today not in self.analytics['daily_stats']:
            self.analytics['daily_stats'][today] = {
                'letters_created': 0,
                'letters_viewed': 0,
                'users_active': set()
            }
        
        self.analytics['daily_stats'][today]['letters_created'] += 1

    def _save_all_data(self):
        """Save all data to files"""
        self._save_json(self.letters_file, self.letters)
        self._save_json(self.users_file, self.users)
        self._save_json(self.sessions_file, self.sessions)
        self._save_json(self.analytics_file, self.analytics)

    def cleanup_expired_letters(self):
        """Remove expired letters"""
        current_time = datetime.now()
        expired_letters = []
        
        for letter_id, letter in self.letters.items():
            if letter.get('expiry_date'):
                expiry = datetime.fromisoformat(letter['expiry_date'])
                if current_time > expiry:
                    expired_letters.append(letter_id)
        
        for letter_id in expired_letters:
            del self.letters[letter_id]
        
        if expired_letters:
            self._save_json(self.letters_file, self.letters)
        
        return len(expired_letters)

    def _check_date_lock(self, lock_date: str = None, unlock_date: str = None) -> bool:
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

    def get_date_lock_status(self, letter_id: str) -> Dict:
        """Get detailed date lock status for a letter"""
        if letter_id not in self.letters:
            return {'error': 'Letter not found'}
        
        letter = self.letters[letter_id]
        lock_date = letter.get('lock_date')
        unlock_date = letter.get('unlock_date')
        
        current_date = datetime.now().date()
        is_locked = self._check_date_lock(lock_date, unlock_date)
        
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
        
        return status
