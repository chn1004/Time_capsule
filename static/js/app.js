// Time Capsule JavaScript Functions

// Global variables
let currentUser = null;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('Time Capsule App initialized');
    
    // Set up form submission
    const form = document.getElementById('letterForm');
    if (form) {
        form.addEventListener('submit', handleFormSubmit);
    }
    
    // Set up file input preview
    const fileInput = document.getElementById('file');
    if (fileInput) {
        fileInput.addEventListener('change', handleFilePreview);
    }
    
    // Set up date lock toggle
    const dateLockCheckbox = document.getElementById('useDateLock');
    if (dateLockCheckbox) {
        dateLockCheckbox.addEventListener('change', toggleDateLockField);
    }
    
    // Set up password lock toggle
    const lockCheckbox = document.getElementById('isLocked');
    if (lockCheckbox) {
        lockCheckbox.addEventListener('change', togglePasswordField);
    }
    
    // Check date locks on page load
    checkAllDateLocks();
});

// Form submission handler
async function handleFormSubmit(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const submitBtn = document.getElementById('submitBtn');
    
    // Show loading state
    showLoading(true);
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            const folderSelect = document.getElementById('folderSelect');
            const selectedFolder = folderSelect ? folderSelect.options[folderSelect.selectedIndex].text : 'Default';
            showMessage(`Letter saved successfully in "${selectedFolder}"! 🎉`, 'success');
            
            // Reset form
            form.reset();
            hideFilePreview();
            togglePasswordField();
            toggleDateLockField();
            
            // Refresh page after a delay
            setTimeout(() => {
                location.reload();
            }, 2000);
        } else {
            showMessage(result.message || 'Error saving letter', 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        showMessage('Network error. Please try again.', 'error');
    } finally {
        showLoading(false);
    }
}

// File preview handler
function handleFilePreview(event) {
    const file = event.target.files[0];
    const preview = document.getElementById('filePreview');
    
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            if (file.type.startsWith('image/')) {
                preview.innerHTML = `
                    <div class="file-preview">
                        <img src="${e.target.result}" alt="Preview" style="max-width: 200px; height: auto;">
                        <p><strong>File:</strong> ${file.name}</p>
                        <p><strong>Size:</strong> ${(file.size / 1024).toFixed(1)} KB</p>
                    </div>
                `;
            } else {
                preview.innerHTML = `
                    <div class="file-preview">
                        <p><strong>File:</strong> ${file.name}</p>
                        <p><strong>Size:</strong> ${(file.size / 1024).toFixed(1)} KB</p>
                        <p><strong>Type:</strong> ${file.type}</p>
                    </div>
                `;
            }
        };
        reader.readAsDataURL(file);
    } else {
        hideFilePreview();
    }
}

// Hide file preview
function hideFilePreview() {
    const preview = document.getElementById('filePreview');
    if (preview) {
        preview.innerHTML = '';
    }
}

// Show loading state
function showLoading(show) {
    const loading = document.getElementById('loading');
    const submitBtn = document.getElementById('submitBtn');
    
    if (loading) {
        loading.style.display = show ? 'block' : 'none';
    }
    
    if (submitBtn) {
        submitBtn.disabled = show;
        submitBtn.textContent = show ? 'Saving...' : 'Submit & Save';
    }
}

// Show message
function showMessage(message, type = 'info') {
    const messageDiv = document.getElementById('message');
    if (messageDiv) {
        messageDiv.innerHTML = `<div class="message ${type}">${message}</div>`;
        
        // Auto-hide after 5 seconds
        setTimeout(() => {
            messageDiv.innerHTML = '';
        }, 5000);
    } else {
        // Create message div if it doesn't exist
        const div = document.createElement('div');
        div.className = `message ${type}`;
        div.textContent = message;
        document.body.insertBefore(div, document.body.firstChild);
        
        setTimeout(() => {
            div.remove();
        }, 5000);
    }
}

// Panel switching functions
function showWritePanel() {
    hideAllPanels();
    const panel = document.getElementById('writePanel');
    if (panel) {
        panel.classList.add('active');
        panel.style.display = 'block';
    }
}

function showRandomLetter() {
    hideAllPanels();
    const panel = document.getElementById('randomPanel');
    if (panel) {
        panel.classList.add('active');
        panel.style.display = 'block';
        loadRandomLetter();
    }
}

function showLibraryPanel() {
    hideAllPanels();
    const panel = document.getElementById('libraryPanel');
    if (panel) {
        panel.classList.add('active');
        panel.style.display = 'block';
    }
}

function hideAllPanels() {
    const panels = document.querySelectorAll('.panel');
    panels.forEach(panel => {
        panel.classList.remove('active');
        panel.style.display = 'none';
    });
}

// Load random letter
async function loadRandomLetter() {
    const panel = document.getElementById('randomPanel');
    if (!panel) return;
    
    try {
        const response = await fetch('/random');
        const result = await response.json();
        
        if (result.success) {
            const letter = result.letter;
            let content = `
                <h2>📜 Random Letter</h2>
                <div class="letter-meta">
                    Created: ${new Date(letter.created_at).toLocaleString()} | 
                    Views: ${letter.views || 0} | Likes: ${letter.likes || 0}
                </div>
                <div class="letter-content">${letter.message}</div>
            `;
            
            if (letter.file_metadata) {
                content += `
                    <div class="letter-attachment">
                        <p><strong>Attachment:</strong> ${letter.file_metadata.original_filename}</p>
                    </div>
                `;
            }
            
            panel.innerHTML = content;
        } else {
            panel.innerHTML = `
                <h2>📜 Random Letter</h2>
                <p>No public letters available at the moment.</p>
                <p>Be the first to create a public letter!</p>
            `;
        }
    } catch (error) {
        console.error('Error loading random letter:', error);
        panel.innerHTML = `
            <h2>📜 Random Letter</h2>
            <p>Error loading random letter. Please try again.</p>
        `;
    }
}

// Like letter function
async function likeLetter(letterId) {
    try {
        const response = await fetch(`/like/${letterId}`, {
            method: 'POST'
        });
        const result = await response.json();
        
        if (result.success) {
            showMessage('Letter liked! ❤️', 'success');
            // Refresh the letter display
            loadRandomLetter();
        } else {
            showMessage('Error liking letter', 'error');
        }
    } catch (error) {
        console.error('Error liking letter:', error);
        showMessage('Error liking letter', 'error');
    }
}

// Password field toggle
function togglePasswordField() {
    const isLocked = document.getElementById('isLocked');
    const passwordGroup = document.getElementById('passwordGroup');
    
    if (isLocked && passwordGroup) {
        if (isLocked.checked) {
            passwordGroup.style.display = 'block';
        } else {
            passwordGroup.style.display = 'none';
            const passwordInput = document.getElementById('password');
            if (passwordInput) {
                passwordInput.value = '';
            }
        }
    }
}

// Date lock field toggle
function toggleDateLockField() {
    const useDateLock = document.getElementById('useDateLock');
    const dateLockGroup = document.getElementById('dateLockGroup');
    
    if (useDateLock && dateLockGroup) {
        if (useDateLock.checked) {
            dateLockGroup.style.display = 'block';
        } else {
            dateLockGroup.style.display = 'none';
            const lockDateInput = document.getElementById('lockDate');
            const unlockDateInput = document.getElementById('unlockDate');
            if (lockDateInput) lockDateInput.value = '';
            if (unlockDateInput) unlockDateInput.value = '';
        }
    }
}

// Check date lock status for a letter
function checkDateLockStatus(letterId) {
    fetch(`/api/letter/${letterId}/date-status`)
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                console.error('Error checking date lock status:', data.error);
                return;
            }
            
            // Update UI based on date lock status
            const statusElement = document.getElementById(`date-status-${letterId}`);
            if (statusElement) {
                if (data.is_locked) {
                    statusElement.innerHTML = `
                        <span style="color: #dc3545; font-weight: bold;">🔒 Date Locked</span>
                        <br><small style="color: #6a5d4d;">${data.lock_reason || 'Locked by date'}</small>
                    `;
                } else {
                    statusElement.innerHTML = `
                        <span style="color: #28a745; font-weight: bold;">🔓 Unlocked</span>
                        <br><small style="color: #6a5d4d;">${data.lock_reason || 'Available'}</small>
                    `;
                }
            }
        })
        .catch(error => {
            console.error('Error checking date lock status:', error);
        });
}

// Check all date locks
function checkAllDateLocks() {
    fetch('/api/letters/check-date-locks')
        .then(response => response.json())
        .then(data => {
            if (data.updated_letters && data.updated_letters.length > 0) {
                showMessage(`📅 Date lock status updated for ${data.updated_letters.length} letters`, 'info');
                
                // Refresh the page to show updated status
                setTimeout(() => {
                    location.reload();
                }, 2000);
            }
        })
        .catch(error => {
            console.error('Error checking date locks:', error);
        });
}

// Library functions
function showCreateFolderForm() {
    const form = document.getElementById('createFolderForm');
    if (form) {
        form.style.display = 'block';
    }
}

function hideCreateFolderForm() {
    const form = document.getElementById('createFolderForm');
    if (form) {
        form.style.display = 'none';
        const nameInput = document.getElementById('folderName');
        const descInput = document.getElementById('folderDescription');
        const messageDiv = document.getElementById('folderMessage');
        
        if (nameInput) nameInput.value = '';
        if (descInput) descInput.value = '';
        if (messageDiv) messageDiv.innerHTML = '';
    }
}

function createFolder() {
    const folderName = document.getElementById('folderName');
    const folderDescription = document.getElementById('folderDescription');
    const messageDiv = document.getElementById('folderMessage');
    
    if (!folderName || !folderName.value.trim()) {
        if (messageDiv) {
            messageDiv.innerHTML = '<p style="color: red;">Please enter a folder name.</p>';
        }
        return;
    }
    
    const formData = new FormData();
    formData.append('folder_name', folderName.value.trim());
    formData.append('description', folderDescription ? folderDescription.value.trim() : '');
    
    fetch('/create_folder', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            if (messageDiv) {
                messageDiv.innerHTML = '<p style="color: green;">Folder created successfully!</p>';
            }
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            if (messageDiv) {
                messageDiv.innerHTML = `<p style="color: red;">${data.message}</p>`;
            }
        }
    })
    .catch(error => {
        if (messageDiv) {
            messageDiv.innerHTML = '<p style="color: red;">Error creating folder.</p>';
        }
    });
}

function viewFolder(folderId) {
    window.location.href = `/folder/${folderId}`;
}

function searchLetters() {
    const query = document.getElementById('searchInput');
    const resultsDiv = document.getElementById('searchResults');
    
    if (!query || !query.value.trim()) {
        if (resultsDiv) {
            resultsDiv.innerHTML = '<p style="color: #6a5d4d;">Please enter a search term.</p>';
        }
        return;
    }
    
    if (resultsDiv) {
        resultsDiv.innerHTML = '<p style="color: #6a5d4d;">Searching...</p>';
    }
    
    fetch(`/search?q=${encodeURIComponent(query.value.trim())}`)
        .then(response => response.json())
        .then(data => {
            if (resultsDiv) {
                if (data.success && data.results.length > 0) {
                    let html = `<h3>Search Results (${data.count})</h3>`;
                    data.results.forEach(letter => {
                        html += `
                            <div class="search-result-item">
                                <h4>${letter.title || 'Untitled'}</h4>
                                <p>${letter.message.substring(0, 200)}${letter.message.length > 200 ? '...' : ''}</p>
                                <small>Created: ${new Date(letter.created_at).toLocaleString()}</small>
                            </div>
                        `;
                    });
                    resultsDiv.innerHTML = html;
                } else {
                    resultsDiv.innerHTML = '<p style="color: #6a5d4d;">No letters found matching your search.</p>';
                }
            }
        })
        .catch(error => {
            if (resultsDiv) {
                resultsDiv.innerHTML = '<p style="color: red;">Error searching letters.</p>';
            }
        });
}

// Admin functions
function showAdminPanel() {
    hideAllPanels();
    const panel = document.getElementById('adminPanel');
    if (panel) {
        panel.classList.add('active');
        panel.style.display = 'block';
        loadAllLetters();
    }
}

function loadAllLetters() {
    const container = document.getElementById('allLettersContainer');
    if (!container) return;
    
    container.innerHTML = '<p>Loading letters...</p>';
    
    fetch('/my_letters')
        .then(response => response.text())
        .then(html => {
            // Extract letters from the HTML response
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const letters = doc.querySelectorAll('.letter-item');
            
            if (letters.length > 0) {
                container.innerHTML = '<h3>All Letters</h3>';
                letters.forEach(letter => {
                    container.appendChild(letter.cloneNode(true));
                });
            } else {
                container.innerHTML = '<p>No letters found.</p>';
            }
        })
        .catch(error => {
            console.error('Error loading letters:', error);
            container.innerHTML = '<p>Error loading letters.</p>';
        });
}