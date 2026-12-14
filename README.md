
# Adaptive Learning Agent

### A Multi-Agent AI System for Personalized Learning and Adaptive Curriculum Generation

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red.svg)](https://streamlit.io/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-orange.svg)](https://www.langchain.com/langgraph)
[![MongoDB](https://img.shields.io/badge/Database-MongoDB%20Atlas-green.svg)](https://www.mongodb.com/atlas)

**Adaptive Learning Agent** is an AI-powered educational platform that personalizes learning through assessments, performance analysis, knowledge-gap identification, and adaptive assignment generation.

Instead of providing every learner with the same learning experience, the system analyzes individual performance and generates personalized learning paths and assignments based on areas that need improvement.

**Live Application:** [Launch Adaptive Learning Agent](https://adaptive-learning-agent-92peswgasaj3mpjxuxgtiq.streamlit.app/)

---

## Project Overview

Traditional learning platforms often follow a fixed curriculum regardless of a student's understanding or performance.

Adaptive Learning Agent aims to make learning more personalized by combining multi-agent AI orchestration, Retrieval-Augmented Generation (RAG), and persistent learner progress tracking.

The catalog contains six courses, each with five topics, verified course notes and a 210-question bank:

| Course | Topics |
|---|---|
| Python Programming | Variables, Loops, Functions, Lists, OOP |
| SQL and Relational Databases | Queries, Filtering, Joins, Aggregation, Database Design |
| Web Development Fundamentals | HTML, CSS, JavaScript, DOM, HTTP |
| Data Structures and Algorithms | Complexity, Arrays, Stacks and Queues, Linked Lists, Sorting and Searching |
| Machine Learning Foundations | Data Preparation, Supervised Learning, Model Evaluation, Overfitting, Clustering |

Courses are defined in `backend/app/core/config.py` (`COURSE_CATALOG`), their notes live in `data/course_materials/course_catalog.txt` (one `COURSE:` section per course), and their questions in `backend/app/agents/assignment_generator.py`.

## Project Documentation
https://drive.google.com/file/d/1CkfGGWw6V9bQ_eWXSem_CCpsZg7GiNjd/view?usp=sharing

## Key Features

- **Student Accounts:** Students sign in with a student ID and password (PBKDF2-hashed); progress is restored on every sign-in.
- **Course Catalog:** Six courses with per-course progress and status.
- **ML Scientist Career Path:** A five-week schedule with daily and weekly analysis showing how far behind the student is and what is lacking.
- **Placement Check:** New learners take a short five-question check before a course starts; answers are graded server-side.
- **Student Assessment:** Evaluates student responses to identify strengths and weaknesses.
- **Performance Analysis:** Analyzes assessment results and identifies knowledge gaps.
- **Multi-Agent Workflow:** Coordinates specialized AI components for performance analysis, curriculum planning, and assignment generation.
- **RAG-Based Knowledge Retrieval:** Retrieves relevant context from verified Python course materials.
- **Personalized Learning Paths:** Generates learning recommendations based on student performance.
- **Adaptive Assignments:** Creates assignments aligned with identified learning gaps.
- **Automated Evaluation:** Evaluates submitted assignment answers and provides performance feedback.
- **Curriculum Adaptation:** Updates the learning path based on assignment evaluation.
- **Persistent Student History:** Stores assessment records, assignments, and learning progress in MongoDB Atlas.
- **Progress Dashboard:** Displays recorded assessments and student learning history.

## System Architecture

```mermaid
flowchart TD
    A[Student] --> B[Assessment]
    B --> C[Performance Analysis]
    C --> D[Knowledge Gap Identification]
    D --> E[Curriculum Planner]
    E --> F[Personalized Assignment Generator]
    F --> G[Student Submits Assignment]
    G --> H[Evaluation Agent]
    H --> I[Adaptive Learning Engine]
    I --> J[Updated Learning Path]
    J --> F
    C --> K[(MongoDB Atlas)]
    H --> K
    I --> K
    L[Course Materials] --> M[ChromaDB Vector Store]
    M --> C
    M --> E
    M --> F
    K --> N[Student Progress Dashboard]
```

## AI Workflow

The system follows an assessment-driven adaptive learning cycle.

| Stage | Component | Responsibility |
|---|---|---|
| 1 | Assessment | Collects student responses |
| 2 | Performance Analysis | Evaluates student understanding |
| 3 | Knowledge Retrieval | Retrieves relevant course context |
| 4 | Curriculum Planner | Creates a personalized learning path |
| 5 | Assignment Generator | Generates targeted assignments |
| 6 | Evaluation Agent | Evaluates submitted answers |
| 7 | Adaptive Engine | Updates the learning path using evaluation results |
| 8 | Progress Tracking | Persists learning history and performance |

The workflow is orchestrated using LangGraph, with specialized components handling different stages of the learning process.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend Framework | FastAPI |
| Agent Orchestration | LangGraph |
| LLM Integration | LangChain |
| RAG | ChromaDB |
| Embeddings | Sentence Transformers — `all-MiniLM-L6-v2` |
| Database | MongoDB Atlas |
| Data Validation | Pydantic |
| Deployment | Streamlit Community Cloud |
| Version Control | Git and GitHub |

## RAG Pipeline

The platform uses Retrieval-Augmented Generation to ground learning content in course materials.

1. Python course materials are loaded from the knowledge base.
2. The documents are divided into smaller chunks.
3. Sentence Transformers generates vector embeddings.
4. ChromaDB stores the embedded documents.
5. Relevant context is retrieved for learning-related queries.
6. Retrieved context is used within the learning workflow.

This helps ground generated learning content in the supplied course material rather than relying exclusively on general model knowledge.

## Database Design

MongoDB Atlas provides persistent storage for student learning data.

The application uses the following collections:

| Collection | Purpose |
|---|---|
| `students` | Student profiles and identifiers |
| `assessment_history` | Assessment and assignment evaluation records |
| `learning_progress` | Latest performance and adaptive learning state |
| `assignments` | Generated assignments and their status |

Student records are associated with a student ID, allowing the application to retrieve learning history across sessions.

## Getting Started

### Prerequisites

- Python 3.10
- Git
- MongoDB Atlas account
- VS Code or another Python IDE

### 1. Clone the repository

```bash
git clone https://github.com/Pragatigupta2508/Adaptive-Learning-Agent.git

cd Adaptive-Learning-Agent
```

### 2. Create a virtual environment

```bash
py -3.10 -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
MONGODB_URL=your_mongodb_atlas_connection_string
DATABASE_NAME=adaptive_learning
```

Replace the values with your own MongoDB Atlas configuration.

To turn on the LLM coach, add a free Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey):

```env
LLM_API_KEY=your_gemini_api_key
# Optional, these are the defaults:
LLM_MODEL=gemini-flash-lite-latest
LLM_MAX_REQUESTS_PER_DAY=300
```

To enable the admin panel, set an admin password (the username defaults to `admin`):

```env
ADMIN_PASSWORD=choose_a_strong_password
# Optional: ADMIN_USERNAME=admin
```

Open the **Admin** tab on the sign-in page. The panel shows students, attempts, average scores per course, daily activity and LLM usage, and has a switch to choose **LLM coach** or **rule-based advice only**. Admin sign-in stays disabled until `ADMIN_PASSWORD` is set.

The coach uses Gemini Flash-Lite through Google's OpenAI-compatible API. It sends **one request per placement check and one per practice-set adaptation** (never one per topic). Answers are cached, requests are spaced at least 5 seconds apart, and a daily cap stored in MongoDB keeps usage well inside the free tier. Without a key, or if the LLM fails or the cap is reached, the agents fall back to their rule-based advice, so the app keeps working.

**Important:** Never commit your `.env` file or expose database credentials in your repository.

### 5. Run the application

```bash
streamlit run frontend/app.py --server.fileWatcherType none
```

The application will be available at:

```text
http://localhost:8501
```

The course knowledge base is initialized automatically when required.

### 6. Run the tests

```bash
pip install -r requirements.txt
pytest -q
```

The tests mock every external service: no Hugging Face model is downloaded, no Gemini request is sent and MongoDB is never contacted.

## ML Scientist Career Path

The career path runs over five weeks, one course per week: Python Programming → Math and Statistics for ML → SQL and Relational Databases → Data Structures and Algorithms → Machine Learning Foundations. Each week has five study days (one topic a day), a weekly assessment on day 6 (a placement check or practice set in that week's course) and a review day.

The career analyzer (`analyze_career_progress` in `backend/app/services/performance_service.py`) compares the schedule with the student's latest score in every topic (target 80%):

- **Daily analysis:** today's task, the status of today's topic and today's activity.
- **Weekly analysis:** topics mastered per week, average topic score and the weekly assessment result.
- **How far behind:** study days behind (topics due by today that are not mastered), or topics ahead.
- **What is lacking:** every overdue topic with its score and how many points it is short.

## Learning Objectives

The curriculum agent gives every module (topic) of a learning path a `learning_objective`, using only our own course notes in `data/course_materials/`:

| Situation | `objective_source` | What the student sees |
|---|---|---|
| Notes retrieved and the LLM returns an objective built from them | `llm` | The LLM objective |
| LLM off, failed, malformed or ungrounded reply | `course_notes` | "Explain in your own words: <sentence from the notes>" |
| Weak or missing notes (fewer than 25 words) | `unavailable` | "Objective unavailable" notice, nothing invented |

LLM objectives are accepted only when most of their key words appear in that topic's notes and they are 15–220 characters long. Objectives stay the same after each practice set. Plans saved before this feature keep working and receive objectives at the next adaptation.

## Application Workflow

1. Open the application and sign in, or create an account with a student ID and password.
2. Choose one of the six courses from the catalog, or open the ML Scientist career path.
3. New to the course? Take the five-question placement check (one question per topic).
4. The agents run: performance analysis, knowledge retrieval, curriculum planning and assignment generation.
5. Review your topic mastery and personalised learning path, with a learning objective and retrieved study notes per topic.
6. Attempt the practice set in the **Practice** tab and submit it for evaluation.
7. The evaluation agent grades it and the adaptive engine re-prioritises your path.
8. Generate the next practice set (previously seen questions are avoided) and track scores in **Progress**.
9. Returning to a course resumes exactly where you left off; you can retake the placement check at any time.

## Deployment

The application is deployed using **Streamlit Community Cloud**, with MongoDB Atlas providing persistent database storage.

- Frontend and application workflow: Streamlit Community Cloud
- Persistent database: MongoDB Atlas
- Course retrieval: ChromaDB
- Source code: GitHub

Live application:  
https://adaptive-learning-agent-92peswgasaj3mpjxuxgtiq.streamlit.app/

For deployment, configure `MONGODB_URL`, `DATABASE_NAME`, `LLM_API_KEY` and `ADMIN_PASSWORD` through Streamlit Cloud's Secrets settings. Do not store credentials in source code.

The in-app Streamlit chrome (toolbar, Deploy button, menu and footer) is hidden by the app's theme. The "Created by … / Hosted with Streamlit" badge on Community Cloud is drawn by the hosting page outside the app, so it cannot be removed from app code; share the app with `?embed=true` appended to the URL to present it without that badge.

<img width="1905" height="921" alt="Screenshot 2026-12-14 103910" src="https://github.com/user-attachments/assets/1d47f51e-9f57-422f-a0e6-e4d324eab167" />

<img width="1911" height="907" alt="Screenshot 2026-12-14 103923" src="https://github.com/user-attachments/assets/9cc53934-bfb3-4743-9993-2179665a9c66" />



## Future Scope

Potential areas for further development include:

- Supporting additional subjects and course materials.
- More granular learner knowledge modelling.
- Difficulty calibration based on historical performance.
- Richer learning analytics and visualizations.
- Expanded evaluation metrics for measuring learning improvement.
- More comprehensive testing and monitoring of agent workflows.

## Author

**Pragati Gupta**

B.Tech — Computer Science and Engineering (Artificial Intelligence)

GitHub: [@Pragatigupta2508](https://github.com/Pragatigupta2508)  
LinkedIn: [Pragati Gupta](https://www.linkedin.com/in/pragati-gupta-632b45335/)

---

*Built to explore the intersection of Multi-Agent AI, Retrieval-Augmented Generation, and Personalized Learning.*
