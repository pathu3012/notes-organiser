# 📚 Notes Organiser

A personal web app for keeping study notes and saved resources in one place.

Each user has a private account where they can write notes, organise them by subject, add tags, search notes, and store useful links and files.

Built using **Python, Flask, and SQLite** as a college project.

🌐 **Live Demo:** https://priyadharsan.pythonanywhere.com

> Note: The demo runs on a free hosting plan, so it may take some time to load. Please do not store private or sensitive information.

---

## ✨ Features

### 👤 User Accounts
- Register and log in using email and password.
- Passwords are securely hashed.
- Show/hide password option.
- Each user can access only their own notes and resources.

### 📝 Notes Management
- Add, edit, and delete notes.
- Organise notes by subject.
- Add tags to notes.
- Search notes by title, content, and tags.
- Filter notes by subject.

### 📁 Resource Management
- Save useful web links.
- Upload PDF, PNG, JPG, GIF, TXT, DOC/DOCX, and PPT/PPTX files.
- Maximum upload size: 10 MB.
- Open supported files in the browser or download them.
- Delete uploaded resources.

### 🎨 Design
- Clean and responsive user interface.
- Mobile-friendly layout.
- Automatic dark mode based on device settings.

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Backend | Python 3, Flask |
| Database | SQLite |
| Templates | Jinja2 |
| Frontend | HTML, CSS, JavaScript |
| Hosting | PythonAnywhere |

---

## 📸 Screenshots

Add your project screenshots inside a `screenshots` folder and include them here.

```md
![Login Page](screenshots/login.png)
![Notes Page](screenshots/notes.png)
![Resources Page](screenshots/resources.png)
```

---

## 🚀 Installation and Setup

### Requirements
- Python 3
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/pathu3012/notes-organiser.git
cd notes-organiser
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
python app.py
```

Open your browser and visit:

http://127.0.0.1:5000

Register an account and start organising your notes!

---

## 📂 Project Structure

```text
notes-organiser/
│
├── app.py
├── requirements.txt
│
├── static/
│   ├── style.css
│   └── script.js
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── index.html
│   ├── add.html
│   ├── edit.html
│   ├── resources.html
│   └── add_resource.html
│
├── uploads/
└── database.db
```

---

## 🔐 Security

- Passwords are hashed using Werkzeug.
- Parameterised SQL queries help prevent SQL injection.
- Users can access only their own notes and resources.
- File uploads are restricted to approved file types.
- Uploaded files are stored with random filenames.
- Secret keys are managed using environment variables.

---

## ⚠️ Limitations

- Password reset and email verification are not implemented yet.
- SQLite is suitable for small projects.
- Free hosting has usage limits.

---

## 🔮 Future Improvements

- Pin important notes.
- Add Markdown formatting.
- Export notes as PDF.
- Add AI-powered note summarisation.
- Implement password reset through email.

---

## 👨‍💻 Author

**Priyadharsan**

GitHub: [@pathu3012](https://github.com/pathu3012)

---

⭐ If you find this project useful, consider giving it a star!
