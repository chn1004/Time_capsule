# Time Capsule Project 🔮

A beautiful retro-styled web application for creating and sharing anonymous letters with multimedia attachments, powered by Firebase.

## Features ✨

- **Write Letters**: Create anonymous letters with optional image/video attachments
- **Random Discovery**: Open random letters from other users
- **File Storage**: Secure file storage using Firebase Storage
- **Database**: Cloud-based data storage with Firestore
- **Admin Panel**: View all submitted letters
- **Responsive Design**: Works on desktop and mobile devices
- **File Preview**: Preview images and videos before upload
- **Progress Indicators**: Upload progress and loading states

## Tech Stack 🛠️

- **Backend**: Flask (Python)
- **Database**: Firebase Firestore
- **File Storage**: Firebase Storage
- **Frontend**: HTML5, CSS3, JavaScript
- **Styling**: Custom retro-themed CSS

## Setup Instructions 🚀

### 1. Prerequisites

- Python 3.7+
- Firebase account
- Git

### 2. Firebase Setup

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Create a new project or select existing project
3. Enable Firestore Database:
   - Go to Firestore Database
   - Click "Create database"
   - Choose "Start in test mode"
   - Select a location
4. Enable Firebase Storage:
   - Go to Storage
   - Click "Get started"
   - Choose "Start in test mode"
   - Select same location as Firestore
5. Get Service Account Key:
   - Go to Project Settings (gear icon)
   - Go to "Service accounts" tab
   - Click "Generate new private key"
   - Download the JSON file

### 3. Project Setup

1. Clone the repository:
```bash
git clone <your-repo-url>
cd timecapsule_project
```

2. Create virtual environment:
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
# Run the setup script
python setup_firebase.py
```

5. Configure Firebase credentials:
   - Edit the `.env` file with your Firebase service account details
   - Copy values from the downloaded JSON file

### 4. Run the Application

```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Project Structure 📁

```
timecapsule_project/
├── app.py                 # Main Flask application
├── firebase_config.py     # Firebase configuration
├── setup_firebase.py      # Firebase setup helper
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this)
├── templates/
│   └── index.html        # Main HTML template
├── static/
│   ├── css/
│   │   └── style.css     # Enhanced styles
│   ├── js/
│   │   └── app.js        # JavaScript functionality
│   └── images/           # Static images
└── uploads/              # Local uploads (legacy)
```

## API Endpoints 🔌

- `GET /` - Home page
- `POST /upload` - Upload a new letter with optional file
- `GET /random` - Get a random letter
- `GET /admin/letters` - Get all letters (admin)

## Features in Detail 🎯

### File Upload
- Supports images (JPG, PNG, GIF, WebP)
- Supports videos (MP4, WebM, OGG)
- File preview before upload
- Progress indicators
- File size validation

### Letter Management
- Anonymous letter creation
- Timestamp tracking
- Random letter discovery
- Admin panel for viewing all letters

### Security
- Firebase Authentication (ready for implementation)
- Secure file storage
- Input validation
- CORS protection

## Customization 🎨

### Styling
- Edit `static/css/style.css` for custom styles
- The theme uses a retro/vintage color palette
- Responsive design for mobile devices

### Functionality
- Modify `static/js/app.js` for frontend behavior
- Update `app.py` for backend logic
- Add new routes as needed

## Deployment 🌐

### Firebase Hosting (Recommended)
1. Install Firebase CLI: `npm install -g firebase-tools`
2. Initialize Firebase: `firebase init`
3. Deploy: `firebase deploy`

### Other Platforms
- Heroku
- Google Cloud Platform
- AWS
- DigitalOcean

## Contributing 🤝

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License 📄

This project is open source and available under the [MIT License](LICENSE).

## Support 💬

If you encounter any issues:
1. Check the Firebase configuration
2. Verify environment variables
3. Check the console for errors
4. Open an issue on GitHub

## Future Enhancements 🚀

- User authentication
- Letter categories/tags
- Search functionality
- Social sharing
- Mobile app
- Email notifications
- Letter scheduling
- Comment system

---

**Happy Time Capsuling!** 📜✨
