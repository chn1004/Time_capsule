"""
Firebase Setup Script for Time Capsule Project
Run this script to help set up your Firebase configuration
"""

import os
import json

def create_env_file():
    """Create .env file with Firebase configuration template"""
    env_content = """# Firebase Configuration
# Get these values from your Firebase Console > Project Settings > Service Accounts

FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY_ID=your-private-key-id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\\nyour-private-key\\n-----END PRIVATE KEY-----\\n"
FIREBASE_CLIENT_EMAIL=your-client-email@your-project-id.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=your-client-id
FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token
FIREBASE_AUTH_PROVIDER_X509_CERT_URL=https://www.googleapis.com/oauth2/v1/certs
FIREBASE_CLIENT_X509_CERT_URL=https://www.googleapis.com/robot/v1/metadata/x509/your-client-email%40your-project-id.iam.gserviceaccount.com
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env file with Firebase configuration template")
    print("📝 Please update the .env file with your actual Firebase credentials")

def setup_instructions():
    """Print setup instructions"""
    print("\n" + "="*60)
    print("🔥 FIREBASE SETUP INSTRUCTIONS")
    print("="*60)
    print("\n1. Go to Firebase Console: https://console.firebase.google.com/")
    print("2. Create a new project or select existing project")
    print("3. Enable Firestore Database:")
    print("   - Go to Firestore Database")
    print("   - Click 'Create database'")
    print("   - Choose 'Start in test mode'")
    print("   - Select a location")
    print("\n4. Enable Firebase Storage:")
    print("   - Go to Storage")
    print("   - Click 'Get started'")
    print("   - Choose 'Start in test mode'")
    print("   - Select same location as Firestore")
    print("\n5. Get Service Account Key:")
    print("   - Go to Project Settings (gear icon)")
    print("   - Go to 'Service accounts' tab")
    print("   - Click 'Generate new private key'")
    print("   - Download the JSON file")
    print("   - Copy the values to your .env file")
    print("\n6. Install dependencies:")
    print("   pip install -r requirements.txt")
    print("\n7. Run your Flask app:")
    print("   python app.py")
    print("\n" + "="*60)

if __name__ == "__main__":
    print("🚀 Setting up Firebase for Time Capsule Project...")
    
    # Create .env file
    create_env_file()
    
    # Print instructions
    setup_instructions()
    
    print("\n✨ Setup complete! Follow the instructions above to configure Firebase.")
