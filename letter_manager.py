"""
Letter Manager for Time Capsule Project
Handles letter storage, retrieval, and management
"""

import json
import uuid
import os
from datetime import datetime
from typing import List, Dict, Optional

class LetterManager:
    def __init__(self, data_file='data/letters.json'):
        self.data_file = data_file
        self.letters = []
        self.ensure_data_directory()
        self.load_letters()

    def ensure_data_directory(self):
        """Ensure data directory exists"""
        import os
        os.makedirs('data', exist_ok=True)

    def load_letters(self):
        """Load letters from file"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.letters = json.load(f)
            else:
                self.letters = []
        except Exception as e:
            print(f"Error loading letters: {e}")
            self.letters = []

    def save_letters(self):
        """Save letters to file"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.letters, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving letters: {e}")
            return False

    def create_letter(self, message: str, file_metadata: Optional[Dict] = None) -> Dict:
        """Create a new letter"""
        letter = {
            'id': str(uuid.uuid4()),
            'message': message.strip(),
            'file_metadata': file_metadata,
            'created_at': datetime.now().isoformat(),
            'views': 0,
            'likes': 0,
            'status': 'active'
        }
        
        self.letters.append(letter)
        self.save_letters()
        return letter

    def get_letter_by_id(self, letter_id: str) -> Optional[Dict]:
        """Get letter by ID"""
        for letter in self.letters:
            if letter['id'] == letter_id:
                return letter
        return None

    def get_random_letter(self) -> Optional[Dict]:
        """Get a random active letter"""
        import random
        active_letters = [letter for letter in self.letters if letter.get('status') == 'active']
        if active_letters:
            return random.choice(active_letters)
        return None

    def get_all_letters(self, limit: Optional[int] = None, offset: int = 0) -> List[Dict]:
        """Get all letters with optional pagination"""
        letters = self.letters[offset:]
        if limit:
            letters = letters[:limit]
        return letters

    def get_letters_by_date_range(self, start_date: str, end_date: str) -> List[Dict]:
        """Get letters within date range"""
        filtered_letters = []
        for letter in self.letters:
            letter_date = letter['created_at'][:10]  # Get date part
            if start_date <= letter_date <= end_date:
                filtered_letters.append(letter)
        return filtered_letters

    def increment_views(self, letter_id: str) -> bool:
        """Increment view count for a letter"""
        letter = self.get_letter_by_id(letter_id)
        if letter:
            letter['views'] = letter.get('views', 0) + 1
            self.save_letters()
            return True
        return False

    def like_letter(self, letter_id: str) -> bool:
        """Like a letter"""
        letter = self.get_letter_by_id(letter_id)
        if letter:
            letter['likes'] = letter.get('likes', 0) + 1
            self.save_letters()
            return True
        return False

    def update_letter_status(self, letter_id: str, status: str) -> bool:
        """Update letter status (active, archived, deleted)"""
        letter = self.get_letter_by_id(letter_id)
        if letter and status in ['active', 'archived', 'deleted']:
            letter['status'] = status
            self.save_letters()
            return True
        return False

    def get_letter_stats(self) -> Dict:
        """Get letter statistics"""
        total_letters = len(self.letters)
        active_letters = len([l for l in self.letters if l.get('status') == 'active'])
        total_views = sum(letter.get('views', 0) for letter in self.letters)
        total_likes = sum(letter.get('likes', 0) for letter in self.letters)
        
        # Get letters with attachments
        letters_with_files = len([l for l in self.letters if l.get('file_metadata')])
        
        return {
            'total_letters': total_letters,
            'active_letters': active_letters,
            'archived_letters': len([l for l in self.letters if l.get('status') == 'archived']),
            'deleted_letters': len([l for l in self.letters if l.get('status') == 'deleted']),
            'letters_with_files': letters_with_files,
            'total_views': total_views,
            'total_likes': total_likes,
            'average_views': round(total_views / total_letters, 2) if total_letters > 0 else 0
        }

    def search_letters(self, query: str) -> List[Dict]:
        """Search letters by message content"""
        query = query.lower()
        matching_letters = []
        for letter in self.letters:
            if query in letter['message'].lower():
                matching_letters.append(letter)
        return matching_letters

    def get_recent_letters(self, limit: int = 10) -> List[Dict]:
        """Get most recent letters"""
        sorted_letters = sorted(self.letters, key=lambda x: x['created_at'], reverse=True)
        return sorted_letters[:limit]

    def get_popular_letters(self, limit: int = 10) -> List[Dict]:
        """Get most popular letters by views"""
        sorted_letters = sorted(self.letters, key=lambda x: x.get('views', 0), reverse=True)
        return sorted_letters[:limit]
