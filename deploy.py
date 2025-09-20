"""
Deployment script for Time Capsule Project
"""

import os
import subprocess
import sys

def check_requirements():
    """Check if all requirements are met"""
    print("🔍 Checking requirements...")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("Please run 'python setup_firebase.py' first")
        return False
    
    # Check if virtual environment is activated
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("⚠️  Virtual environment not activated!")
        print("Please activate your virtual environment first")
        return False
    
    print("✅ Requirements check passed!")
    return True

def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
        print("✅ Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies!")
        return False

def run_tests():
    """Run basic tests"""
    print("🧪 Running basic tests...")
    try:
        # Test Firebase connection
        from firebase_config import db, bucket
        print("✅ Firebase connection successful!")
        
        # Test Flask app
        from app import app
        with app.test_client() as client:
            response = client.get('/')
            if response.status_code == 200:
                print("✅ Flask app working correctly!")
            else:
                print("❌ Flask app test failed!")
                return False
        
        return True
    except Exception as e:
        print(f"❌ Tests failed: {e}")
        return False

def start_server():
    """Start the development server"""
    print("🚀 Starting development server...")
    print("📱 Your Time Capsule will be available at: http://localhost:5000")
    print("🛑 Press Ctrl+C to stop the server")
    
    try:
        subprocess.run([sys.executable, 'app.py'])
    except KeyboardInterrupt:
        print("\n👋 Server stopped!")

def main():
    """Main deployment function"""
    print("🎯 Time Capsule Deployment Script")
    print("=" * 40)
    
    if not check_requirements():
        return
    
    if not install_dependencies():
        return
    
    if not run_tests():
        return
    
    print("\n🎉 All checks passed! Ready to deploy!")
    start_server()

if __name__ == "__main__":
    main()
