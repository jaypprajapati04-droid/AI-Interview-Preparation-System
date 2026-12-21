# 🤖 AI Interview Preparation System

A web-based mock interview platform that runs a **local, open-source LLM (Qwen3-4B)** to generate role-specific interview questions, score your answers, and give detailed feedback, **fully offline, with no paid API and no data leaving your machine**.

Built as a project for **AI-504: Artificial Intelligence Application Using Open-Source Tools (AIOT)**, TYBCA (AI).

---

## 📌 Problem Statement

Job seekers and students face several problems when preparing for interviews:

- **Expensive coaching**: professional mentors are unaffordable for most students
- **No instant feedback**: books and videos can't evaluate your answers
- **Privacy concerns**: cloud AI tools send your data online and often need paid API keys
- **Static content**: PDFs and videos don't adapt to a specific job role or experience level
- **No progress tracking**: no easy way to measure improvement over time

## ✅ Solution

A free, private, offline-capable platform that simulates a real interview: it asks role-specific questions, evaluates every answer with an AI model running on your own computer, and tracks your progress with charts and history.

---

## ✨ Features

- 🔐 **Secure registration and login** with PBKDF2 password hashing and route protection
- 🎯 **Interview setup wizard**: choose Job Role, Difficulty (Easy / Medium / Hard), Category (Technical / Behavioral / HR / Mixed), and Number of Questions (3–10)
- 🧠 **AI question generation**: role-specific questions from a local LLM
- ⏱️ **Live interview workspace** with timer, progress bar, and character counter
- 📝 **Instant AI evaluation** with a score out of 10, strengths, weaknesses, an ideal answer, and improvement tips, shown in a modal without page reload
- 📊 **Result report** with total score, percentage, color-coded grade, and an AI-written overall assessment
- 📈 **Dashboard** with total interviews, average score, best score, and a Chart.js progress graph
- 📋 **History** of all past interviews with detailed Q&A review
- 💬 **Ask AI Tutor**: ask any interview question and get a 10/10 model answer with key points, common mistakes to avoid, and follow-up questions
- 💡 **Tips section** with 8 interview strategies (STAR method, company research, body language, and more)
- 🛟 **Fallback handling**: the app doesn't crash if the local LLM server goes offline

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Backend | Flask 3.0 |
| Database | SQLite + Flask-SQLAlchemy (ORM) |
| Security | Werkzeug (PBKDF2:SHA-256 password hashing) |
| Frontend | HTML5, CSS3, Vanilla JavaScript, Jinja2 |
| Charts | Chart.js |
| AI Model | **Qwen3-4B-Q4_K_M** (GGUF, 4-bit quantized) from Hugging Face |
| Inference Engine | **llama.cpp / llama-server** (OpenAI-compatible API) |
| HTTP Client | Requests |

### Why Qwen3-4B?

| Criterion | Qwen3-4B (selected) | LLaMA-2 7B | GPT-3.5 | Gemini API |
|---|---|---|---|---|
| Open-source | ✅ | ✅ | ❌ | ❌ |
| Runs offline | ✅ | ✅ | ❌ | ❌ |
| Memory needed | ~3.5 GB | ~6.5 GB | Cloud | Cloud |
| API cost | Free | Free | Paid | Paid / limited |

---

## 🧱 Architecture

```
┌──────────────┐        ┌──────────────┐        ┌──────────────────┐
│     USER     │ ─────▶ │  FLASK APP   │ ─────▶ │   QWEN3-4B LLM   │
│  (Browser)   │ ◀───── │   (app.py)   │ ◀───── │  (llama-server)  │
└──────────────┘        └──────┬───────┘        └──────────────────┘
                               │
                               ▼
                        ┌──────────────┐
                        │  SQLite DB   │
                        │ (SQLAlchemy) │
                        └──────────────┘
```

**Workflow:** Register / Login → Interview Setup → AI Question Generation → Live Interview → AI Answer Evaluation → Overall Result → Saved to Database → Dashboard Analytics

Flask talks to the local model with HTTP POST requests to `http://127.0.0.1:8080/v1/chat/completions`.

### How the AI output is handled

- Separate **prompt templates** for question generation, answer evaluation, and the Ask AI Tutor
- Low temperature (`0.4`) for consistent scoring
- A custom `clean_json_response()` parser strips markdown fences and extracts valid JSON from the model's reply
- Hardcoded fallback data when the LLM server is unavailable

### Key routes

| Route | Purpose |
|---|---|
| `/register`, `/login` | Authentication |
| `/submit-answer` (AJAX POST) | Sends an answer for AI evaluation |
| `/api/chart-data` (AJAX GET) | Provides data for the dashboard chart |

---

## 🗄️ Database Design

Four tables, managed with Flask-SQLAlchemy and created automatically on first run (`db.create_all()`):

| Table | Purpose |
|---|---|
| `users` | Name, unique email, hashed password, created_at |
| `interviews` | Job role, difficulty, category, scores, percentage, overall AI feedback (JSON), date |
| `responses` | Each question, the user's answer, score out of 10, per-answer AI feedback (JSON) |
| `ask_ai_history` | Ask AI Tutor questions, role, experience level, model answer (JSON) |

AI feedback is stored as JSON text in SQLite columns, which keeps the schema flexible.

---

## 🗂️ Project Structure

```
ai-interview-prep/
├── app.py                  # Flask app: routes, sessions, database models
├── config.py               # SECRET_KEY and app configuration
├── gemini_helper.py        # LLM helper: generate_questions(), evaluate_answer(), generate_overall_feedback()
├── requirements.txt
├── templates/              # Jinja2 HTML templates (base.html and page templates)
├── static/                 # CSS, JavaScript, images
├── instance/
│   └── interview_system.db # SQLite database (auto-created, not uploaded)
├── models/
│   └── Qwen3-4B-Q4_K_M.gguf  # Downloaded separately (not in this repo)
├── images/                 # Screenshots used in this README
└── docs/
    ├── documentation.pdf   # Full project report
    └── presentation.pptx   # Project presentation
```

> Adjust file names and folders if your repository differs. The helper file keeps the name `gemini_helper.py` from an earlier version, but it now calls the **local Qwen3-4B model**, not Google Gemini.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or higher
- About 10 GB free disk space
- 8 GB RAM minimum (a GPU is **not** required; it runs on CPU)
- Internet only for the initial installation

### Hardware (minimum)

| Component | Requirement |
|---|---|
| CPU | Intel Core i5 (8th Gen) / AMD Ryzen 5 |
| RAM | 8 GB |
| Storage | 10 GB free |

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/ai-interview-prep.git
cd ai-interview-prep
```

### 2. Install Python dependencies

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

### 3. Set up the local AI model

1. Install **llama.cpp** (it includes `llama-server`): https://github.com/ggml-org/llama.cpp
2. Download **Qwen3-4B-Q4_K_M.gguf** from Hugging Face and place it in the `models/` folder.
3. Start the local model server:

```bash
llama-server -m "models/Qwen3-4B-Q4_K_M.gguf" --host 127.0.0.1 --port 8080 --jinja
```

Keep this terminal open while using the app.

### 4. Run the Flask app

In a second terminal:

```bash
python app.py
```

Open the address shown in the terminal (usually **http://127.0.0.1:5000**), create an account, and start your first mock interview.

---

## 📸 Screenshots

| Home Page | Create Account |
|---|---|
| ![Home](images/home.png) | ![Register](images/register.png) |

| Dashboard | New Interview Setup |
|---|---|
| ![Dashboard](images/dashboard.png) | ![Setup](images/setup.png) |

| Interview History | Ask AI Tutor |
|---|---|
| ![History](images/history.png) | ![Ask AI](images/ask_ai.png) |

| Tips Page |
|---|
| ![Tips](images/tips.png) |

> Add your screenshots to the `images/` folder using these names, or update the paths above.

---

## 🧪 Testing

15 core test cases passed across five categories:

- **Unit**: password hashing, score boundary clamping, JSON cleaning
- **Integration**: Flask ↔ SQLite and Flask ↔ llama-server, AJAX data transfer
- **System**: Register → Login → Setup → Live Interview → AI Feedback → Scorecard → Dashboard
- **Security**: `@login_required` route guards
- **Offline fallback**: behaviour when the LLM server is unavailable

---

## 🔮 Future Scope

- Voice-based answers with speech-to-text
- Support for more local models and a model selector
- Resume-based question generation
- Admin dashboard in the app
- Cloud deployment option

---

## 👥 Team

- **Dhaval A. Patel**
- **Jay P. Prajapati**
- **Jainish H. Tandel**

TYBCA (AI), DUIAS & DSIM&C, Valsad

---

## 📚 References

- Flask: https://flask.palletsprojects.com/
- SQLAlchemy: https://www.sqlalchemy.org/
- SQLite: https://www.sqlite.org/docs.html
- Python: https://docs.python.org/3/
- Google Interview Warmup, Big Interview, Final Round AI, Exponent, and Interviewing.io were studied for design and feature ideas
