"""
User Library Manager for Time Capsule Project
Handles user folders, letter organization, and privacy settings
"""

import json
import uuid
import os
from datetime import datetime
from typing import List, Dict, Optional

class UserLibrary:
    def __init__(self, data_file='data/user_library.json'):
        self.data_file = data_file
        self.library = {
            'users': {},
            'folders': {},
            'letters': {}
        }
        self.ensure_data_directory()
        self.load_library()

    def ensure_data_directory(self):
        """Ensure data directory exists"""
        os.makedirs('data', exist_ok=True)

    def load_library(self):
        """Load library data from file"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.library = json.load(f)
            else:
                self.library = {
                    'users': {},
                    'folders': {},
                    'letters': {}
                }
        except Exception as e:
            print(f"Error loading library: {e}")
            self.library = {
                'users': {},
                'folders': {},
                'letters': {}
            }

    def save_library(self):
        """Save library data to file"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.library, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving library: {e}")
            return False

    def create_user(self, user_id: str = None) -> str:
        """Create a new user"""
        if not user_id:
            user_id = str(uuid.uuid4())
        
        if user_id not in self.library['users']:
            self.library['users'][user_id] = {
                'id': user_id,
                'created_at': datetime.now().isoformat(),
                'folders': [],
                'total_letters': 0
            }
            self.save_library()
        
        return user_id

    def create_folder(self, user_id: str, folder_name: str, description: str = "") -> str:
        """Create a new folder for a user"""
        folder_id = str(uuid.uuid4())
        
        folder = {
            'id': folder_id,
            'name': folder_name,
            'description': description,
            'user_id': user_id,
            'created_at': datetime.now().isoformat(),
            'letters': [],
            'is_locked': False,
            'password': None
        }
        
        self.library['folders'][folder_id] = folder
        
        # Add folder to user
        if user_id in self.library['users']:
            self.library['users'][user_id]['folders'].append(folder_id)
        
        self.save_library()
        return folder_id

    def add_letter_to_folder(self, letter_id: str, folder_id: str, user_id: str) -> bool:
        """Add a letter to a specific folder"""
        if folder_id in self.library['folders']:
            folder = self.library['folders'][folder_id]
            
            # Check if user owns the folder
            if folder['user_id'] == user_id:
                if letter_id not in folder['letters']:
                    folder['letters'].append(letter_id)
                    
                    # Update letter metadata
                    if letter_id in self.library['letters']:
                        self.library['letters'][letter_id]['folder_id'] = folder_id
                        self.library['letters'][letter_id]['user_id'] = user_id
                    
                    self.save_library()
                    return True
        
        return False

    def create_letter(self, user_id: str, message: str, folder_id: str = None, 
                     file_metadata: Optional[Dict] = None, is_locked: bool = False, 
                     password: str = None) -> Dict:
        """Create a new letter in user library"""
        letter_id = str(uuid.uuid4())
        
        letter = {
            'id': letter_id,
            'user_id': user_id,
            'message': message.strip(),
            'file_metadata': file_metadata,
            'folder_id': folder_id,
            'created_at': datetime.now().isoformat(),
            'views': 0,
            'likes': 0,
            'status': 'active',
            'is_locked': is_locked,
            'password': password,
            'unlock_attempts': 0,
            'last_unlock_attempt': None
        }
        
        self.library['letters'][letter_id] = letter
        
        # Add to folder if specified
        if folder_id and folder_id in self.library['folders']:
            self.library['folders'][folder_id]['letters'].append(letter_id)
        
        # Update user stats
        if user_id in self.library['users']:
            self.library['users'][user_id]['total_letters'] += 1
        
        self.save_library()
        return letter

    def get_user_folders(self, user_id: str) -> List[Dict]:
        """Get all folders for a user"""
        folders = []
        if user_id in self.library['users']:
            for folder_id in self.library['users'][user_id]['folders']:
                if folder_id in self.library['folders']:
                    folder = self.library['folders'][folder_id].copy()
                    folder['letter_count'] = len(folder['letters'])
                    folders.append(folder)
        return folders

    def get_folder_letters(self, folder_id: str, user_id: str) -> List[Dict]:
        """Get all letters in a folder"""
        letters = []
        if folder_id in self.library['folders']:
            folder = self.library['folders'][folder_id]
            if folder['user_id'] == user_id:
                for letter_id in folder['letters']:
                    if letter_id in self.library['letters']:
                        letters.append(self.library['letters'][letter_id])
        return letters

    def unlock_letter(self, letter_id: str, password: str) -> Dict:
        """Attempt to unlock a locked letter"""
        if letter_id in self.library['letters']:
            letter = self.library['letters'][letter_id]
            
            if not letter.get('is_locked'):
                return {'success': True, 'message': 'Letter is not locked'}
            
            # Check password
            if letter.get('password') == password:
                letter['unlock_attempts'] = 0
                letter['last_unlock_attempt'] = datetime.now().isoformat()
                self.save_library()
                return {'success': True, 'message': 'Letter unlocked successfully'}
            else:
                # Increment failed attempts
                letter['unlock_attempts'] = letter.get('unlock_attempts', 0) + 1
                letter['last_unlock_attempt'] = datetime.now().isoformat()
                self.save_library()
                
                if letter['unlock_attempts'] >= 3:
                    return {'success': False, 'message': 'Too many failed attempts. Letter temporarily locked.'}
                else:
                    return {'success': False, 'message': 'Incorrect password'}
        
        return {'success': False, 'message': 'Letter not found'}

    def lock_letter(self, letter_id: str, password: str, user_id: str) -> bool:
        """Lock a letter with password"""
        if letter_id in self.library['letters']:
            letter = self.library['letters'][letter_id]
            if letter['user_id'] == user_id:
                letter['is_locked'] = True
                letter['password'] = password
                letter['unlock_attempts'] = 0
                self.save_library()
                return True
        return False

    def unlock_letter_permanently(self, letter_id: str, user_id: str) -> bool:
        """Permanently unlock a letter (remove password)"""
        if letter_id in self.library['letters']:
            letter = self.library['letters'][letter_id]
            if letter['user_id'] == user_id:
                letter['is_locked'] = False
                letter['password'] = None
                letter['unlock_attempts'] = 0
                self.save_library()
                return True
        return False

    def get_user_stats(self, user_id: str) -> Dict:
        """Get user statistics"""
        if user_id not in self.library['users']:
            return {}
        
        user = self.library['users'][user_id]
        folders = self.get_user_folders(user_id)
        
        total_letters = 0
        locked_letters = 0
        
        for folder in folders:
            letters = self.get_folder_letters(folder['id'], user_id)
            total_letters += len(letters)
            locked_letters += len([l for l in letters if l.get('is_locked')])
        
        return {
            'user_id': user_id,
            'total_folders': len(folders),
            'total_letters': total_letters,
            'locked_letters': locked_letters,
            'unlocked_letters': total_letters - locked_letters,
            'created_at': user['created_at']
        }

    def search_user_letters(self, user_id: str, query: str) -> List[Dict]:
        """Search letters for a specific user"""
        results = []
        query = query.lower()
        
        for letter_id, letter in self.library['letters'].items():
            if letter['user_id'] == user_id and query in letter['message'].lower():
                results.append(letter)
        
        return results

    def delete_letter(self, letter_id: str, user_id: str) -> bool:
        """Delete a letter (soft delete)"""
        if letter_id in self.library['letters']:
            letter = self.library['letters'][letter_id]
            if letter['user_id'] == user_id:
                letter['status'] = 'deleted'
                self.save_library()
                return True
        return False

    def get_letter_by_id(self, letter_id: str) -> Optional[Dict]:
        """Get letter by ID"""
        return self.library['letters'].get(letter_id)
