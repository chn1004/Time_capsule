"""
Firebase Letter Backend System
Handles letter storage, retrieval, and management using Firebase Firestore
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import hashlib
from firebase_config import get_firestore

class FirebaseLetterBackend:
    def __init__(self):
        self.db = get_firestore()
        if not self.db:
            raise Exception("Firebase not initialized. Please run initialize_firebase() first.")
    
    def create_user(self, user_data: dict = None) -> str:
        """Create a new user in Firestore"""
        user_id = str(uuid.uuid4())
        
        user_info = {
            'id': user_id,
            'created_at': datetime.now(),
            'last_active': datetime.now(),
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
        
        # Save to Firestore
        self.db.collection('users').document(user_id).set(user_info)
        
        return user_id
    
    def create_letter(self, user_id: str, letter_data: dict) -> Dict:
        """Create a new letter in Firestore"""
        letter_id = str(uuid.uuid4())
        
        # Check if letter should be locked based on dates
        is_date_locked = self._check_date_lock(
            letter_data.get('lock_date'), 
            letter_data.get('unlock_date')
        )
        
        letter = {
            'id': letter_id,
            'user_id': user_id,
            'title': letter_data.get('title', ''),
            'message': letter_data.get('message', ''),
            'file_metadata': letter_data.get('file_metadata'),
            'folder_id': letter_data.get('folder_id'),
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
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
        
        # Save to Firestore
        self.db.collection('letters').document(letter_id).set(letter)
        
        # Update user stats
        user_ref = self.db.collection('users').document(user_id)
        user_ref.update({
            'total_letters': firestore.Increment(1),
            'last_active': datetime.now()
        })
        
        return letter
    
    def get_letter(self, letter_id: str, user_id: str = None) -> Optional[Dict]:
        """Get a letter by ID with access control"""
        try:
            doc_ref = self.db.collection('letters').document(letter_id)
            doc = doc_ref.get()
            
            if not doc.exists:
                return None
            
            letter = doc.to_dict()
            
            # Check access permissions
            if letter['user_id'] != user_id and not letter.get('is_public', True):
                return None
            
            # Check date-based locking
            is_date_locked = self._check_date_lock(
                letter.get('lock_date'), 
                letter.get('unlock_date')
            )
            letter['is_locked'] = letter.get('is_locked', False) or is_date_locked
            
            # Update access stats
            doc_ref.update({
                'access_count': firestore.Increment(1),
                'last_accessed': datetime.now(),
                'views': firestore.Increment(1)
            })
            
            return letter
            
        except Exception as e:
            print(f"Error getting letter: {e}")
            return None
    
    def get_user_letters(self, user_id: str, folder_id: str = None, 
                        status: str = 'active', limit: int = None) -> List[Dict]:
        """Get all letters for a user with optional filtering"""
        try:
            query = self.db.collection('letters').where('user_id', '==', user_id)
            
            if folder_id:
                query = query.where('folder_id', '==', folder_id)
            
            if status:
                query = query.where('status', '==', status)
            
            # Order by creation date (newest first)
            query = query.order_by('created_at', direction=firestore.Query.DESCENDING)
            
            if limit:
                query = query.limit(limit)
            
            letters = []
            for doc in query.stream():
                letter = doc.to_dict()
                letters.append(letter)
            
            return letters
            
        except Exception as e:
            print(f"Error getting user letters: {e}")
            return []
    
    def get_public_letters(self, limit: int = 10, exclude_user: str = None) -> List[Dict]:
        """Get public letters for random discovery"""
        try:
            query = self.db.collection('letters').where('is_public', '==', True)
            query = query.where('status', '==', 'active')
            
            if exclude_user:
                query = query.where('user_id', '!=', exclude_user)
            
            # Order by popularity (views + likes)
            query = query.order_by('views', direction=firestore.Query.DESCENDING)
            
            if limit:
                query = query.limit(limit)
            
            letters = []
            for doc in query.stream():
                letter = doc.to_dict()
                letters.append(letter)
            
            return letters
            
        except Exception as e:
            print(f"Error getting public letters: {e}")
            return []
    
    def search_letters(self, query: str, user_id: str = None, 
                      search_fields: List[str] = None) -> List[Dict]:
        """Search letters by content (Note: Firestore has limited text search)"""
        if not search_fields:
            search_fields = ['title', 'message', 'tags']
        
        query_lower = query.lower()
        results = []
        
        try:
            # Get all letters (Firestore doesn't support full-text search)
            letters_ref = self.db.collection('letters')
            
            for doc in letters_ref.stream():
                letter = doc.to_dict()
                
                # Check access permissions
                if user_id and letter['user_id'] != user_id and not letter.get('is_public', True):
                    continue
                
                # Search in specified fields
                for field in search_fields:
                    if field in letter and query_lower in str(letter[field]).lower():
                        results.append(letter)
                        break
            
            return results
            
        except Exception as e:
            print(f"Error searching letters: {e}")
            return []
    
    def update_letter(self, letter_id: str, user_id: str, updates: dict) -> bool:
        """Update a letter"""
        try:
            doc_ref = self.db.collection('letters').document(letter_id)
            doc = doc_ref.get()
            
            if not doc.exists:
                return False
            
            letter = doc.to_dict()
            
            # Check ownership
            if letter['user_id'] != user_id:
                return False
            
            # Update allowed fields
            allowed_fields = ['title', 'message', 'tags', 'is_public', 'folder_id']
            update_data = {}
            
            for field in allowed_fields:
                if field in updates:
                    update_data[field] = updates[field]
            
            update_data['updated_at'] = datetime.now()
            
            doc_ref.update(update_data)
            return True
            
        except Exception as e:
            print(f"Error updating letter: {e}")
            return False
    
    def delete_letter(self, letter_id: str, user_id: str) -> bool:
        """Soft delete a letter"""
        try:
            doc_ref = self.db.collection('letters').document(letter_id)
            doc = doc_ref.get()
            
            if not doc.exists:
                return False
            
            letter = doc.to_dict()
            
            # Check ownership
            if letter['user_id'] != user_id:
                return False
            
            # Soft delete
            doc_ref.update({
                'status': 'deleted',
                'deleted_at': datetime.now()
            })
            
            return True
            
        except Exception as e:
            print(f"Error deleting letter: {e}")
            return False
    
    def like_letter(self, letter_id: str, user_id: str = None) -> bool:
        """Like a letter"""
        try:
            doc_ref = self.db.collection('letters').document(letter_id)
            doc_ref.update({'likes': firestore.Increment(1)})
            return True
            
        except Exception as e:
            print(f"Error liking letter: {e}")
            return False
    
    def unlock_letter(self, letter_id: str, password: str) -> Dict:
        """Attempt to unlock a locked letter"""
        try:
            doc_ref = self.db.collection('letters').document(letter_id)
            doc = doc_ref.get()
            
            if not doc.exists:
                return {'success': False, 'message': 'Letter not found'}
            
            letter = doc.to_dict()
            
            if not letter.get('is_locked'):
                return {'success': True, 'message': 'Letter is not locked'}
            
            # Check password
            if letter.get('password_hash') == self._hash_password(password):
                doc_ref.update({
                    'unlock_attempts': 0,
                    'last_unlock_attempt': datetime.now()
                })
                return {'success': True, 'message': 'Letter unlocked successfully'}
            else:
                # Increment failed attempts
                doc_ref.update({
                    'unlock_attempts': firestore.Increment(1),
                    'last_unlock_attempt': datetime.now()
                })
                
                return {'success': False, 'message': 'Incorrect password'}
                
        except Exception as e:
            print(f"Error unlocking letter: {e}")
            return {'success': False, 'message': 'Error unlocking letter'}
    
    def get_analytics(self, user_id: str = None) -> Dict:
        """Get analytics data"""
        try:
            analytics = {
                'total_letters': 0,
                'total_users': 0,
                'daily_stats': {},
                'popular_letters': []
            }
            
            # Count total letters
            letters_count = len(list(self.db.collection('letters').stream()))
            analytics['total_letters'] = letters_count
            
            # Count total users
            users_count = len(list(self.db.collection('users').stream()))
            analytics['total_users'] = users_count
            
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
            
        except Exception as e:
            print(f"Error getting analytics: {e}")
            return {}
    
    def _hash_password(self, password: str) -> str:
        """Hash password for storage"""
        if not password:
            return None
        return hashlib.sha256(password.encode()).hexdigest()
    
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
        try:
            doc_ref = self.db.collection('letters').document(letter_id)
            doc = doc_ref.get()
            
            if not doc.exists:
                return {'error': 'Letter not found'}
            
            letter = doc.to_dict()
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
            
        except Exception as e:
            print(f"Error getting date lock status: {e}")
            return {'error': str(e)}
