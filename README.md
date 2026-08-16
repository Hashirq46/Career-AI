<p align="center">
  <img src="Home/static/images/careerai-logo.png.png" alt="CareerAI Logo" width="120">
</p>

<h1 align="center">CareerAI</h1>

<p align="center">
  <strong>🤖 AI-Powered Career Web Application</strong>
</p>

<p align="center">
  <em>Analyze your resume. Improve your skills. Build your career.</em>
</p>

---

## 🚀 About CareerAI

**CareerAI** is a Django-based AI-powered career web application designed to help users improve their career journey through intelligent resume analysis and an interactive AI career assistant.

## ✨ Features

- 📄 **AI Resume Analyzer** — Analyze resumes and receive AI-powered feedback, strengths, missing skills, and actionable improvement suggestions.
- 🤖 **Gemini AI Career Assistant** — Interactive chatbot powered by the Google Gemini API for career, resume, coding, and skill-development questions.
- 👤 **User Registration & Login** — User authentication and profile management using Django.
- 📊 **Resume Analysis History** — Stores resume analysis results for authenticated users.
- 📎 **Document Support** — Supports TXT, PDF, and DOCX resume files.
- 🎨 **Modern User Interface** — Career-focused interface with custom CareerAI branding.
- 🔐 **Secure API Configuration** — Gemini API credentials are loaded from environment variables and excluded from Git.

## 🛠️ Technologies

| Technology | Purpose |
|---|---|
| 🐍 Python | Core programming language |
| 🌐 Django | Web framework and backend |
| 🤖 Google Gemini API | AI chatbot and resume analysis |
| 🎨 HTML / CSS / JavaScript | Frontend |
| 🗄️ SQLite | Database |
| 🔑 python-dotenv | Environment variable management |
| 📄 PyPDF | PDF text extraction |
| 📝 python-docx | DOCX text extraction |

## 📁 Project Structure

```text
Career-AI/
│
├── Home/
│   ├── migrations/
│   ├── static/
│   │   ├── images/
│   │   ├── videos/
│   │   └── text.txt
│   ├── templates/
│   │   ├── index.html
│   │   ├── login.html
│   │   └── register.html
│   ├── admin.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
│
├── myproject/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── manage.py
├── .gitignore
└── README.md
```

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/Hashirq46/Career-AI.git
cd Career-AI
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install django python-dotenv pypdf python-docx
```

### 4. Configure the Gemini API

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_api_key_here
```

⚠️ **Never upload your `.env` file or API key to GitHub.**

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Start the server

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## 📸 CareerAI Logo

<p align="center">
  <img src="Home/static/images/careerai-logo.png.png" alt="CareerAI Logo" width="180">
</p>

## 🚧 Current Status

CareerAI is an active development project. The core Django web application, user authentication, resume analysis workflow, and Gemini API integration are implemented, with further improvements planned for the AI assistant and overall user experience.

## 🔮 Future Improvements

- Improve AI chatbot reliability and response handling
- Add advanced resume scoring
- Add job matching and job recommendations
- Improve mobile responsiveness
- Deploy CareerAI online
- Add automated testing
- Add production-ready security and configuration

## 👨‍💻 Developer

**Hashir Qureshi**

CareerAI is a portfolio project focused on combining **Python, Django, and Artificial Intelligence** to build a practical career-focused application.

## 📄 License

This project is intended for learning, portfolio, and development purposes.
