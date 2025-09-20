from flask import Flask, request, render_template, redirect, jsonify
import os
import uuid
from datetime import datetime, timedelta
from firebase_config import db, bucket
from config import config

app = Flask(__name__)

# Load configuration
config_name = os.environ.get('FLASK_ENV', 'default')
app.config.from_object(config[config_name])

# Firebase Storage bucket
storage_bucket = bucket

# Generate signed URL for Firebase Storage files
def get_file_url(filename):
    """Generate a signed URL for a file in Firebase Storage"""
    if not filename:
        return None
    
    blob = storage_bucket.blob(f"uploads/{filename}")
    return blob.generate_signed_url(
        version="v4",
        expiration=datetime.now() + timedelta(hours=24),
        method="GET"
    )

# Home page
@app.route('/')
def index():
    return render_template('index.html')

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Upload letters + files
@app.route('/upload', methods=['POST'])
def upload():
    message = request.form['message']
    file = request.files.get('file')

    filename = None
    if file and file.filename != '':
        # Validate file
        if not allowed_file(file.filename):
            return jsonify({'error': 'File type not allowed'}), 400
        
        # Check file size
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > app.config['MAX_CONTENT_LENGTH']:
            return jsonify({'error': 'File too large'}), 400
        
        # Generate unique filename to avoid conflicts
        file_extension = os.path.splitext(file.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        
        # Upload to Firebase Storage
        blob = storage_bucket.blob(f"uploads/{filename}")
        blob.upload_from_file(file)
        blob.make_public()

    # Save letter to Firestore
    letter_data = {
        'message': message,
        'filename': filename,
        'created_at': datetime.now(),
        'id': str(uuid.uuid4())
    }
    
    db.collection('letters').add(letter_data)

    return redirect('/')

# Fetch a random letter
@app.route('/random')
def random_letter():
    # Get all letters from Firestore
    letters_ref = db.collection('letters')
    letters = letters_ref.stream()
    
    letters_list = []
    for letter in letters:
        letter_data = letter.to_dict()
        letters_list.append(letter_data)
    
    if letters_list:
        # Select a random letter
        import random
        random_letter = random.choice(letters_list)
        
        # Generate file URL if filename exists
        file_url = None
        if random_letter.get('filename'):
            file_url = get_file_url(random_letter['filename'])
        
        return jsonify({
            "message": random_letter['message'], 
            "file": file_url
        })
    
    return jsonify({"message": "No letters found", "file": None})

# Admin route to view all letters
@app.route('/admin/letters')
def admin_letters():
    letters_ref = db.collection('letters')
    letters = letters_ref.order_by('created_at', direction='DESCENDING').stream()
    
    letters_list = []
    for letter in letters:
        letter_data = letter.to_dict()
        letter_data['id'] = letter.id
        letters_list.append(letter_data)
    
    return jsonify(letters_list)

if __name__ == '__main__':
    app.run(debug=True)
