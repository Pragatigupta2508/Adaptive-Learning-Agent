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

The system currently focuses on **Python Programming**, covering:

- Variables
- Loops
- Functions
- Lists
- Object-Oriented Programming

## Key Features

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

## Application Workflow

1. Open the application.
2. Enter student details and complete the assessment.
3. Review the performance analysis.
4. Explore the personalized learning path.
5. Generate and attempt the assigned questions.
6. Submit answers for automated evaluation.
7. Receive an adapted learning path based on performance.
8. Visit My Progress to review recorded assessments and learning history.

## Deployment

The application is deployed using **Streamlit Community Cloud**, with MongoDB Atlas providing persistent database storage.

- Frontend and application workflow: Streamlit Community Cloud
- Persistent database: MongoDB Atlas
- Course retrieval: ChromaDB
- Source code: GitHub

Live application:  
https://adaptive-learning-agent-92peswgasaj3mpjxuxgtiq.streamlit.app/

For deployment, configure `MONGODB_URL` and `DATABASE_NAME` through Streamlit Cloud's Secrets settings. Do not store credentials in source code.

<img width="1486" height="678" alt="Screenshot 2026-12-09 211004" src="https://github.com/user-attachments/assets/8eb1f541-cf46-4c91-b5c8-e68550e8059f" />
<img width="1905" height="916" alt="Screenshot 2026-12-09 210916" src="https://github.com/user-attachments/assets/5fa063fe-e206-4fa9-baa1-01ab6160b8b5" />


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
