from flask import Flask, request, render_template, redirect, jsonify, send_from_directory
import os
import uuid
from datetime import datetime

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Simple in-memory storage for testing
letters = []

# Home page
@app.route('/')
def index():
    return render_template('index.html')

# Upload letters + files
@app.route('/upload', methods=['POST'])
def upload():
    message = request.form['message']
    file = request.files.get('file')

    filename = None
    if file and file.filename != '':
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        
        # Save file locally
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

    # Save letter data
    letter_data = {
        'message': message,
        'filename': filename,
        'created_at': datetime.now(),
        'id': str(uuid.uuid4())
    }
    
    letters.append(letter_data)
    return redirect('/')

# Serve uploaded files
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Fetch a random letter
@app.route('/random')
def random_letter():
    if letters:
        import random
        random_letter = random.choice(letters)
        
        # Generate file URL if filename exists
        file_url = None
        if random_letter.get('filename'):
            file_url = f"/uploads/{random_letter['filename']}"
        
        return jsonify({
            "message": random_letter['message'], 
            "file": file_url
        })
    
    return jsonify({"message": "No letters found", "file": None})

# Admin route to view all letters
@app.route('/admin/letters')
def admin_letters():
    return jsonify(letters)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
