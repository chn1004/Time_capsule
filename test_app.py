"""
Test script for Time Capsule Application
"""

import requests
import json

def test_app():
    base_url = "http://localhost:5000"
    
    print("🧪 Testing Time Capsule Application...")
    
    # Test 1: Health check
    print("\n1. Testing health check...")
    try:
        response = requests.get(f"{base_url}/api/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            print(f"   Status: {response.json()['status']}")
        else:
            print("❌ Health check failed")
    except Exception as e:
        print(f"❌ Health check error: {e}")
    
    # Test 2: Home page
    print("\n2. Testing home page...")
    try:
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            print("✅ Home page accessible")
        else:
            print("❌ Home page failed")
    except Exception as e:
        print(f"❌ Home page error: {e}")
    
    # Test 3: My letters page
    print("\n3. Testing my letters page...")
    try:
        response = requests.get(f"{base_url}/my_letters")
        if response.status_code == 200:
            print("✅ My letters page accessible")
        else:
            print("❌ My letters page failed")
    except Exception as e:
        print(f"❌ My letters page error: {e}")
    
    # Test 4: Random letter
    print("\n4. Testing random letter...")
    try:
        response = requests.get(f"{base_url}/random")
        if response.status_code == 200:
            data = response.json()
            print("✅ Random letter endpoint working")
            print(f"   Message: {data.get('message', 'No message')[:50]}...")
        else:
            print("❌ Random letter failed")
    except Exception as e:
        print(f"❌ Random letter error: {e}")
    
    print("\n🎉 Testing completed!")
    print("\n📱 Your Time Capsule is ready!")
    print("   🌐 Open: http://localhost:5000")
    print("   📁 Library: http://localhost:5000 (click 'My Library')")
    print("   📜 All Letters: http://localhost:5000/my_letters")

if __name__ == "__main__":
    test_app()
