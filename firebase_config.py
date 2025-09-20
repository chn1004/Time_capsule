"""
Firebase Configuration for Time Capsule Project
Handles Firebase initialization and connection setup
"""

import os
import json
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore, storage

# Load environment variables
load_dotenv()

class FirebaseConfig:
    def __init__(self):
        self.db = None
        self.bucket = None
        self.app = None
        self.initialized = False
        
    def initialize_firebase(self):
        """Initialize Firebase with service account credentials"""
        try:
            # Check if Firebase is already initialized
            if self.initialized:
                return True
                
            # Get Firebase configuration from environment
            project_id = os.getenv('FIREBASE_PROJECT_ID')
            storage_bucket = os.getenv('FIREBASE_STORAGE_BUCKET')
            
            if not project_id:
                print("❌ FIREBASE_PROJECT_ID not found in environment variables")
                return False
                
            # Check for service account file
            service_account_path = 'firebase_service_account.json'
            if not os.path.exists(service_account_path):
                print(f"❌ Service account file not found: {service_account_path}")
                print("Please download your service account JSON from Firebase Console")
                return False
            
            # Initialize Firebase Admin SDK
            cred = credentials.Certificate(service_account_path)
            
            # Initialize the app
            self.app = firebase_admin.initialize_app(cred, {
                'storageBucket': storage_bucket or f'{project_id}.appspot.com'
            })
            
            # Initialize Firestore
            self.db = firestore.client()
            
            # Initialize Storage
            self.bucket = storage.bucket()
            
            self.initialized = True
            print("✅ Firebase initialized successfully!")
            print(f"📊 Project ID: {project_id}")
            print(f"🗄️ Storage Bucket: {storage_bucket or f'{project_id}.appspot.com'}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error initializing Firebase: {e}")
            return False
    
    def get_firestore(self):
        """Get Firestore database instance"""
        if not self.initialized:
            if not self.initialize_firebase():
                return None
        return self.db
    
    def get_storage_bucket(self):
        """Get Firebase Storage bucket instance"""
        if not self.initialized:
            if not self.initialize_firebase():
                return None
        return self.bucket
    
    def test_connection(self):
        """Test Firebase connection"""
        try:
            if not self.initialized:
                if not self.initialize_firebase():
                    return False
            
            # Test Firestore connection
            test_doc = self.db.collection('test').document('connection')
            test_doc.set({'test': True, 'timestamp': firestore.SERVER_TIMESTAMP})
            test_doc.delete()
            
            print("✅ Firestore connection test successful!")
            
            # Test Storage connection
            bucket_name = self.bucket.name
            print(f"✅ Storage bucket accessible: {bucket_name}")
            
            return True
            
        except Exception as e:
            print(f"❌ Firebase connection test failed: {e}")
            return False

# Global Firebase instance
firebase_config = FirebaseConfig()

def get_firestore():
    """Get Firestore database instance"""
    return firebase_config.get_firestore()

def get_storage_bucket():
    """Get Firebase Storage bucket instance"""
    return firebase_config.get_storage_bucket()

def initialize_firebase():
    """Initialize Firebase"""
    return firebase_config.initialize_firebase()

def test_firebase():
    """Test Firebase connection"""
    return firebase_config.test_connection()

if __name__ == "__main__":
    print("🔥 Testing Firebase Configuration")
    print("=" * 40)
    
    if test_firebase():
        print("\n🎉 Firebase is ready to use!")
    else:
        print("\n❌ Firebase setup failed. Please check your configuration.")
        print("\n📋 Setup Checklist:")
        print("1. Create .env file with FIREBASE_PROJECT_ID")
        print("2. Download firebase_service_account.json from Firebase Console")
        print("3. Enable Firestore Database in Firebase Console")
        print("4. Enable Firebase Storage in Firebase Console")