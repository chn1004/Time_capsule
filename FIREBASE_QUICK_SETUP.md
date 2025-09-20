# 🔥 Firebase Quick Setup Guide

## ✅ **Your App is Ready!**

Your Time Capsule app is now running with Firebase support! It's currently using **local storage** but can easily be upgraded to **Firebase** for cloud storage.

## 🌐 **Access Your App**

**Open your browser and go to:** `http://localhost:5000`

**❌ DON'T use:** `http://127.0.0.1:5501` (this won't work)

## 🔥 **To Enable Firebase (Optional)**

### Step 1: Create Firebase Project
1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Click "Create a project"
3. Enter project name: `timecapsule-app`
4. Enable Google Analytics (optional)
5. Click "Create project"

### Step 2: Enable Services
1. **Firestore Database:**
   - Go to "Firestore Database" → "Create database"
   - Choose "Start in test mode"
   - Select location (choose closest to you)

2. **Storage:**
   - Go to "Storage" → "Get started"
   - Choose "Start in test mode"
   - Select location (same as Firestore)

### Step 3: Get Credentials
1. Go to "Project Settings" (gear icon)
2. Go to "Service accounts" tab
3. Click "Generate new private key"
4. Download the JSON file

### Step 4: Configure Environment
1. Copy `firebase_env_template.txt` to `.env`
2. Open the downloaded JSON file
3. Copy values from JSON to `.env`:

```env
FIREBASE_PROJECT_ID=your-actual-project-id
FIREBASE_PRIVATE_KEY_ID=your-actual-private-key-id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nyour-actual-private-key\n-----END PRIVATE KEY-----\n"
FIREBASE_CLIENT_EMAIL=your-actual-client-email@your-project-id.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=your-actual-client-id
FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token
FIREBASE_AUTH_PROVIDER_X509_CERT_URL=https://www.googleapis.com/oauth2/v1/certs
FIREBASE_CLIENT_X509_CERT_URL=https://www.googleapis.com/robot/v1/metadata/x509/your-client-email%40your-project-id.iam.gserviceaccount.com
```

### Step 5: Restart Server
```bash
python app_firebase_simple.py
```

You'll see: `✅ Firebase initialized successfully!`

## 🎯 **Current Features**

✅ **Write Letters** - Create time capsule letters  
✅ **Date Locking** - Lock letters until specific dates  
✅ **File Uploads** - Attach images and files  
✅ **My Letters** - View all your letters  
✅ **Random Discovery** - Find random public letters  
✅ **Search** - Search through your letters  
✅ **Analytics** - View statistics and insights  
✅ **Firebase Ready** - Easy upgrade to cloud storage  

## 📱 **How to Use**

1. **Write a Letter:**
   - Click "✍️ Write Letter"
   - Add title, message, tags
   - Upload files (images, documents)
   - Set date locks (optional)
   - Click "Submit & Save"

2. **View Your Letters:**
   - Click "📜 My Letters"
   - See all your saved letters
   - View file attachments
   - Check lock status

3. **Discover Random Letters:**
   - Click "🎲 Random Letter"
   - Read public letters from others
   - Like letters you enjoy

4. **Search Letters:**
   - Click "🔍 Search"
   - Search by title, content, or tags

5. **View Analytics:**
   - Click "📊 Analytics"
   - See your statistics

## 🔒 **Date Locking Features**

- **Lock Until Date:** Letter hidden until future date
- **Lock After Date:** Letter hidden after specific date
- **Automatic Updates:** Lock status updates daily
- **Visual Indicators:** See lock status in letter list

## 📁 **File Storage**

**Current:** Local files in `uploads/` folder  
**With Firebase:** Cloud storage with public URLs  
**Supported:** Images (JPG, PNG, GIF), Documents (PDF, TXT)

## 🚀 **Next Steps**

1. **Test the app** at `http://localhost:5000`
2. **Create some letters** to test functionality
3. **Set up Firebase** for cloud storage (optional)
4. **Deploy to production** when ready

## 🆘 **Troubleshooting**

**Problem:** CSS/JS not loading  
**Solution:** Use `http://localhost:5000` not `http://127.0.0.1:5501`

**Problem:** Firebase not working  
**Solution:** Check `.env` file has correct credentials

**Problem:** Files not uploading  
**Solution:** Check file size (max 16MB) and type

## 🎉 **Enjoy Your Time Capsule!**

Your app is ready to use! Create letters, lock them for the future, and discover random letters from others. When you're ready for cloud storage, just follow the Firebase setup steps above.
