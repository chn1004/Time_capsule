#!/usr/bin/env python3
"""
Firebase Setup Helper for Time Capsule Project
This script helps you set up Firebase for your Time Capsule application
"""

import os
import json

def setup_firebase():
    """Interactive Firebase setup"""
    print("🔥 Firebase Setup for Time Capsule")
    print("=" * 50)
    
    print("\n📋 Prerequisites:")
    print("1. Go to https://console.firebase.google.com/")
    print("2. Create a new project (or use existing)")
    print("3. Enable Firestore Database")
    print("4. Enable Firebase Storage")
    print("5. Go to Project Settings > Service Accounts")
    print("6. Generate a new private key (download JSON file)")
    
    print("\n🔧 Setup Steps:")
    
    # Check if firebase_admin is installed
    try:
        import firebase_admin
        print("✅ firebase-admin is already installed")
    except ImportError:
        print("❌ firebase-admin not found. Installing...")
        os.system("pip install firebase-admin")
        print("✅ firebase-admin installed")
    
    # Check if python-dotenv is installed
    try:
        import dotenv
        print("✅ python-dotenv is already installed")
    except ImportError:
        print("❌ python-dotenv not found. Installing...")
        os.system("pip install python-dotenv")
        print("✅ python-dotenv installed")
    
    print("\n📁 File Structure:")
    print("You need to create these files:")
    print("1. .env - Environment variables")
    print("2. firebase_service_account.json - Firebase credentials")
    print("3. firebase_config.py - Firebase configuration")
    
    print("\n🔑 Environment Variables (.env file):")
    print("FIREBASE_PROJECT_ID=your-project-id")
    print("FIREBASE_STORAGE_BUCKET=your-project-id.appspot.com")
    print("FIREBASE_DATABASE_URL=https://your-project-id.firebaseio.com")
    
    print("\n📄 Service Account JSON:")
    print("Download from Firebase Console > Project Settings > Service Accounts")
    print("Save as 'firebase_service_account.json' in your project root")
    
    print("\n🚀 Next Steps:")
    print("1. Complete the Firebase project setup")
    print("2. Download the service account JSON")
    print("3. Create the .env file with your project details")
    print("4. Run: python firebase_config.py")
    
    return True

if __name__ == "__main__":
    setup_firebase()
