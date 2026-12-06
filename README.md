# 🧠 MemoryMesh

### Conflict-Aware Long-Term Memory for AI Systems

**Memory that understands change, preserves history, and reasons responsibly.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)

Developed for **SpectoV National Hackathon 2026 (SNH'26)**

- **Track:** Artificial Intelligence
- **Challenge:** SNH-AI-03 — Conflict-Aware Long-Term AI Memory
- **Developer:** Adithya Kumar Jha
- **Status:** Functional MVP

---

## 📌 Project Overview

MemoryMesh is an intelligent memory management system designed to help AI applications maintain reliable knowledge as information changes over time.

Unlike conventional memory systems that primarily store and retrieve information, MemoryMesh identifies contradictions, understands temporal validity, tracks information sources, preserves historical knowledge, and determines how new information should be handled.

It helps AI systems answer four important questions:

- What was true in the past?
- What is currently valid?
- What is expected to change in the future?
- What information requires further verification?

The objective is to make AI memory more reliable, explainable, and adaptable to changing real-world information.

---

## ❓ Problem Statement

Information changes constantly. However, conventional AI memory systems may struggle to distinguish outdated information from current knowledge or identify conflicting claims.

Consider an enterprise IT environment:

1. Server A initially uses Python 3.10.
2. The server is later upgraded to Python 3.12.
3. An unverified user claims that Server A uses Python 3.14.

A conventional memory system might retain all three statements without understanding which is valid or overwrite the previous information and lose its history.

This creates several challenges:

- Contradictory information
- Outdated knowledge retrieval
- Loss of historical information
- Unverified claims being treated as facts
- Lack of source traceability
- Difficulty understanding when information was valid

MemoryMesh addresses these challenges through AI-powered semantic analysis, contextual reasoning, temporal intelligence, and controlled knowledge resolution.

---

## 💡 Proposed Solution

MemoryMesh processes incoming information, identifies relevant existing knowledge, checks for contradictions, evaluates its context and temporal validity, and determines an appropriate resolution.

Instead of blindly overwriting previous knowledge, it preserves the complete lifecycle of information.

### Example Scenario

| Information | Memory Status | Explanation |
|---|---|---|
| Server A uses Python 3.10 | Historical / Superseded | Valid before the migration |
| Server A uses Python 3.12 | Active | Current production configuration |
| Server A uses Python 3.14 | Pending Verification | Unverified claim requiring review |
| Server A uses Python 2.7 | Rejected | Rejected through an authorized decision |

This allows the system to retrieve the appropriate information depending on the requested date, environment, and available evidence.

---

## ✨ Key Features

### 1. Intelligent Memory Ingestion

- Accepts natural-language and structured claims.
- Extracts entities, properties, values, context, and available temporal information.
- Preserves the original statement and its source.
- Prevents ordinary incoming claims from authorizing their own lifecycle changes.

### 2. Semantic Memory Retrieval

- Uses pretrained MiniLM embeddings.
- Converts textual information into 384-dimensional vectors.
- Retrieves semantically related memories using cosine similarity and structured matching.
- Identifies related statements even when their wording differs.

### 3. Contradiction Detection

- Uses a pretrained DeBERTa Natural Language Inference model.
- Analyzes entailment, contradiction, and neutral relationships.
- Combines model predictions with entity, property, context, and temporal checks.
- Avoids relying exclusively on semantic similarity or model predictions.

### 4. Temporal Reasoning

- Distinguishes current, historical, future, and unknown temporal applicability.
- Maintains validity intervals for stored knowledge.
- Preserves historical records after verified updates.
- Supports retrieval based on a particular point in time.
- Handles unknown and unbounded temporal boundaries separately.

### 5. Conflict Resolution

- Supports seven transactional resolution actions.
- Generates explainable resolution proposals.
- Defers uncertain or insufficiently authorized decisions.
- Prevents stale proposals from modifying newer knowledge.
- Preserves audit records of committed decisions.

### 6. Source Provenance

- Tracks where information originated.
- Maintains source verification status and evidence.
- Preserves relationships between supporting and conflicting information.
- Supports qualitative confidence assessments without inventing factual probabilities.

### 7. Interactive Knowledge Graph

- Visualizes memories, entities, sources, and conflicts.
- Displays persisted relationships between records.
- Supports zooming, dragging, node selection, fit-to-view, and reset controls.
- Enables inspection of individual node metadata.

### 8. Context-Aware Query Engine

- Retrieves current and historical information.
- Supports environment-specific retrieval.
- Displays scheduled and disputed information according to query mode.
- Explains why information was selected.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[React and TypeScript Frontend] --> B[FastAPI Backend]
    B --> C[Memory Ingestion]
    C --> D[Entity and Claim Extraction]
    D --> E[Hybrid Candidate Retrieval]

    E --> F[MiniLM Semantic Embeddings]
    E --> G[Structured Matching]

    F --> H[Contradiction Analysis]
    G --> H
    I[DeBERTa NLI Model] --> H

    H --> J[Contextual and Temporal Reasoning]
    J --> K[Resolution Planner]
    K --> L[Durable Resolution Proposal]
    L --> M[Authorization and Trusted Review]
    M --> N[Transactional Executor]
    N --> O[(SQLite Database)]

    O --> P[Knowledge Graph]
    O --> Q[Timeline]
    O --> R[Contextual Retrieval]
    O --> S[Source Provenance]
    O --> T[Audit and Resolution History]
```

The architecture separates AI-based analysis from authoritative memory updates.

AI predictions provide supporting evidence, while structured rules, temporal constraints, persisted evidence, and authorization determine whether a proposed change can be safely executed.

---

## ⚙️ How MemoryMesh Works

### Step 1 — Ingest Information

A user enters a new claim, such as:

`Server A uses Python 3.14 in production`

### Step 2 — Extract Structured Information

The system identifies relevant details.

| Attribute | Extracted Information |
|---|---|
| Entity | Server A |
| Property | Runtime version |
| Value | Python 3.14 |
| Environment | Production |
| Effective date | Unknown unless provided |

### Step 3 — Retrieve Related Memories

The MiniLM embedding model and structured retrieval identify existing knowledge related to Server A and its runtime configuration.

### Step 4 — Detect Conflicts

The DeBERTa NLI model and deterministic reasoning rules evaluate whether the new information supports or contradicts existing knowledge.

### Step 5 — Analyze Context and Time

The system evaluates whether the claims apply to the same environment, entity, property, and validity period.

### Step 6 — Generate a Resolution Proposal

An appropriate action is proposed based on the available information, evidence, and authorization requirements.

### Step 7 — Execute or Defer

Authorized decisions are executed transactionally.

Unsupported or uncertain claims are safely deferred for trusted review.

### Step 8 — Preserve Knowledge History

The system stores the original claim, source information, relationships, temporal validity, and resolution history.

---

## 🔄 Memory Resolution Actions

MemoryMesh implements seven resolution actions.

| Action | Description |
|---|---|
| `INSERT_NEW` | Adds previously unknown information when authorized |
| `REPLACE` | Replaces outdated knowledge while preserving its history |
| `MODIFY` | Applies supported contextual or metadata refinements |
| `COEXIST` | Allows compatible information to exist in different contexts |
| `REJECT` | Rejects a claim through an authorized decision |
| `MERGE_DUPLICATE` | Associates equivalent claims while preserving their evidence |
| `DEFER_FOR_REVIEW` | Preserves uncertain claims for trusted review |

### Temporal Replacement Example

```mermaid
flowchart LR
    A["Python 3.10"] --> B["Migration: June 1, 2026"]
    B --> C["Python 3.12"]
    A --> D["Historical Knowledge"]
    C --> E["Current Knowledge"]
    F["Unverified Python 3.14"] --> G["Pending Review"]
```

Historical knowledge is not deleted when a verified replacement takes place.

---

## 🤖 AI Models Used

| Component | Model | Purpose |
|---|---|---|
| Semantic Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Semantic similarity and candidate retrieval |
| Natural Language Inference | `cross-encoder/nli-deberta-v3-small` | Contradiction, entailment, and neutral classification |

### Model Configuration

- **Framework:** PyTorch and Sentence Transformers
- **Model distribution:** Hugging Face
- **Embedding dimensions:** 384
- **Similarity metric:** Cosine similarity
- **Inference:** Local CPU inference
- **Fine-tuning:** Not performed
- **Training time:** Not applicable; pretrained models are used
- **GPU:** Not used
- **VRAM:** Not applicable
- **Vector storage:** SQLite-backed embedding persistence

MemoryMesh does not require a paid generative AI API or a dedicated external vector database.

### AI Approach

The project uses a hybrid approach combining:

- Natural Language Processing
- Semantic Embeddings
- Natural Language Inference
- Structured Knowledge Representation
- Contextual Reasoning
- Temporal Reasoning
- Deterministic Resolution Policies

Model predictions are not treated as verified facts or authorization to modify authoritative knowledge.

---

## 🖥️ Application Interface

MemoryMesh provides a React and TypeScript operator console with nine functional views.

| Page | Functionality |
|---|---|
| Overview | Displays memory statistics, conflicts, sources, and system readiness |
| Ingest Memory | Processes new natural-language and structured claims |
| Memory Explorer | Inspects stored memories, lifecycle state, history, and evidence |
| Conflict Center | Displays detected conflicts and resolution proposals |
| Knowledge Graph | Visualizes relationships between knowledge records |
| Timeline | Displays chronological knowledge transitions |
| Query Playground | Retrieves information using temporal and contextual filters |
| Sources | Displays information sources and verification status |
| Evaluation | Presents measured synthetic benchmark results |

---

## 📸 Application Screenshots

### Overview Dashboard

![MemoryMesh Overview](assets/overview.png)

The main dashboard displays stored memories, active knowledge, open conflicts, sources, and system readiness.

### Evaluation Dashboard

![MemoryMesh Evaluation](assets/evaluation.png)

The evaluation dashboard displays measured contradiction detection and temporal reasoning results, together with benchmark limitations.

---

## 📊 Evaluation Results

MemoryMesh was evaluated using synthetic enterprise IT knowledge scenarios.

The benchmark contains 61 labeled cases covering contradiction detection and temporal reasoning.

### Contradiction Detection

| Metric | Result |
|---|---:|
| Evaluation Cases | 50 |
| True Positives | 13 |
| True Negatives | 37 |
| False Positives | 0 |
| False Negatives | 0 |
| Precision | 1.00 |
| Recall | 1.00 |
| F1 Score | 1.00 |
| Accuracy | 1.00 |

### Temporal and Resolution Evaluation

| Metric | Result |
|---|---:|
| Temporal Evaluation | 11/11 |
| Temporal Accuracy | 100% |
| Resolution Planner Scenarios | 7/7 |
| Resolution Execution Diagnostics | 24/24 |
| Unauthorized Mutations in Evaluation | 0 |
| Stale Retrievals in Evaluation | 0 |

### Software Validation

| Validation | Result |
|---|---|
| Backend Regression Tests | 105 passed |
| Browser Acceptance Checks | 36/36 passed |
| Frontend TypeScript Check | Passed |
| Frontend Production Build | Passed |
| Frontend Pages Visited | 9/9 |

The benchmark dataset and results are available in:

- [Evaluation Dataset](evaluation/dataset.json)
- [Evaluation Results](evaluation/results.json)
- [Final QA Report](FINAL_QA_REPORT.md)
- [Frontend Visual QA Report](FRONTEND_VISUAL_QA_REPORT.md)

### Evaluation Limitations

- The dataset is synthetic and is not an independently collected real-world benchmark.
- Two temporal reference labels were corrected during final quality assurance.
- The retrieval-only baseline does not provide directly comparable contradiction classification metrics.
- End-to-end latency and encoder token counts were not measured.
- The system consumes no generative API tokens during normal inference.
- The reported results apply to the tested scenarios and do not guarantee perfect real-world accuracy.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Languages | Python, TypeScript |
| Frontend | React, Vite |
| Backend | FastAPI, Pydantic |
| Database | SQLite |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| AI and NLP | PyTorch, Sentence Transformers, Hugging Face Transformers |
| Semantic Model | MiniLM-L6-v2 |
| NLI Model | DeBERTa-v3-small |
| Numerical Computing | NumPy |
| API Architecture | REST API |
| Backend Testing | Pytest |
| Browser Testing | Chrome DevTools Protocol |
| Version Control | Git and GitHub |

---

## 📁 Project Structure

```text
MemoryMesh/
│
├── backend/                    # Backend services and APIs
│   ├── app/                   # Core application implementation
│   ├── alembic/               # Database migrations
│   ├── tests/                 # Backend automated tests
│   ├── requirements-dev.txt   # Development dependencies
│   └── requirements-ai.txt    # AI model dependencies
│
├── frontend/                   # React and TypeScript application
├── docs/                       # Technical documentation
├── scripts/                    # Demo, diagnostics, and evaluation
├── evaluation/                 # Synthetic dataset and results
├── assets/                     # README screenshots
│
├── AGENTS.md
├── README.md
├── SUBMISSION.md
├── DEMO_SCRIPT.md
├── FINAL_QA_REPORT.md
├── FRONTEND_VISUAL_QA_REPORT.md
└── run_demo.ps1
```

Runtime databases, virtual environments, and downloaded model artifacts are maintained locally rather than committed to the source repository.

---

## 🚀 Getting Started

### Prerequisites

- Python
- Node.js
- npm
- Git
- Windows PowerShell for the provided demo launcher

Refer to [Environment Documentation](docs/ENVIRONMENT.md) for the validated development environment.

### 1. Clone the Repository

```bash
git clone https://github.com/AdithyaKumarJha21/MemoryMesh.git
cd MemoryMesh
```

### 2. Create a Python Virtual Environment

```powershell
python -m venv .venv
```

### 3. Install Backend Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-ai.txt
```

### 4. Initialize Database Migrations

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

### 5. Validate AI Models

```powershell
.\.venv\Scripts\python.exe scripts\check_models.py
```

The model diagnostic is opt-in and may download pretrained artifacts into the configured local Hugging Face cache.

Once the required models are cached, offline inference is supported.

If model artifacts are unavailable, the system reports degraded availability rather than fabricating model predictions.

### 6. Install Frontend Dependencies

```powershell
cd frontend
npm.cmd install
cd ..
```

### 7. Start the Application

From the project root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\run_demo.ps1"
```

The launcher initializes the dedicated synthetic demo database when necessary and starts the frontend and backend processes.

### Application URLs

| Service | URL |
|---|---|
| Frontend Application | http://localhost:5173 |
| Backend API | http://127.0.0.1:8000 |
| Swagger API Documentation | http://127.0.0.1:8000/docs |

---

## 🎬 Demonstration Workflow

The application includes a reproducible synthetic enterprise IT demonstration.

1. Open the Overview dashboard.
2. Navigate to Ingest Memory.
3. Enter an unsupported claim that Server A uses Python 3.14 in production.
4. Observe the safe deferral outcome.
5. Inspect the pending claim in Memory Explorer.
6. Explore detected conflicts and resolution proposals.
7. Retrieve Python 3.10 before the migration.
8. Retrieve Python 3.12 after the migration.
9. Explore the interactive Knowledge Graph and Timeline.
10. Inspect source provenance and evaluation results.

Detailed instructions are available in [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

---

## 🔌 Backend API

The backend exposes 18 endpoints under the `/api/v1` prefix.

The available API capabilities include:

- Health and readiness checks
- Memory ingestion and exploration
- Contextual and temporal querying
- Memory history and provenance
- Conflict and proposal management
- Trusted local review
- Knowledge graph retrieval
- Timeline retrieval
- Source management
- Dashboard statistics
- Evaluation results

Interactive API documentation is available at:

http://127.0.0.1:8000/docs

See [Frontend API Contract](docs/FRONTEND_API_CONTRACT.md) for detailed request and response examples.

---

## 🧪 Running Tests

Run all commands from the project root unless otherwise specified.

### Backend Regression Tests

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

### Database Validation

```powershell
.\.venv\Scripts\python.exe scripts\check_database.py
```

### Model Validation

```powershell
.\.venv\Scripts\python.exe scripts\check_models.py
```

### Resolution Execution Diagnostics

```powershell
.\.venv\Scripts\python.exe scripts\check_resolution_execution.py
```

### Regenerate Evaluation Results

```powershell
.\.venv\Scripts\python.exe scripts\evaluate_memorymesh.py
```

### Frontend Validation

```powershell
cd frontend
npm.cmd run typecheck
npm.cmd run build
cd ..
```

---

## 🔐 Safety and Reliability

MemoryMesh separates memory analysis from authoritative lifecycle execution.

The system implements:

- Trusted local review for sensitive decisions
- Persisted resolution proposals
- Proposal fingerprint validation
- Memory version validation
- Stale proposal protection
- Transactional database operations
- Execution replay protection
- Context and temporal boundary validation
- Evidence-preserving relationships
- Safe deferral for uncertain claims

Ordinary user input and AI model predictions cannot independently authorize authoritative memory changes.

The local review mechanism is designed for a single-user prototype and should not be considered production-grade authentication or complete multi-tenant isolation.

---

## 🌍 Potential Applications

MemoryMesh can serve as a foundation for:

### AI Assistants

Maintain evolving user preferences and avoid outdated information.

### Enterprise Knowledge Management

Preserve changing policies, procedures, configurations, and supporting evidence.

### IT Infrastructure Management

Track software upgrades, deployment environments, and historical configurations.

### Customer Support Systems

Retrieve relevant policy information while maintaining previous versions.

### AI Agents

Provide conflict-aware long-term knowledge for more reliable decision-making.

These are potential application areas. The current implemented demonstration focuses on synthetic enterprise IT knowledge.

---

## 💎 What Makes MemoryMesh Different?

| Conventional Memory Systems | MemoryMesh |
|---|---|
| Primarily stores and retrieves information | Stores, analyzes, and resolves knowledge |
| May overwrite existing records | Preserves historical knowledge |
| Semantic similarity-based retrieval | Hybrid semantic, contextual, and temporal retrieval |
| May retain contradictory information | Detects and manages conflicts |
| Limited temporal awareness | Explicit temporal validity intervals |
| May lack evidence traceability | Preserves source provenance |
| May accept unsupported changes | Requires appropriate authorization |
| Limited lifecycle explainability | Maintains resolution and audit history |

---

## 🔮 Future Scope

Potential future improvements include:

- Production-grade authentication and role-based access control
- Complete multi-tenant isolation
- Larger independently collected evaluation datasets
- Dedicated vector database integration for larger deployments
- Cloud deployment and distributed processing
- Performance and scalability benchmarking
- Integration with external AI assistants and agent frameworks
- Expanded natural-language claim extraction

---

## 📚 Documentation

| Document | Description |
|---|---|
| [Project Specification](docs/PROJECT_SPEC.md) | Architecture and project requirements |
| [Environment](docs/ENVIRONMENT.md) | Development environment details |
| [API Contract](docs/FRONTEND_API_CONTRACT.md) | Frontend and backend integration |
| [Submission](SUBMISSION.md) | Hackathon project submission |
| [Demo Script](DEMO_SCRIPT.md) | Application demonstration instructions |
| [Final QA Report](FINAL_QA_REPORT.md) | Comprehensive technical validation |
| [Frontend Visual QA](FRONTEND_VISUAL_QA_REPORT.md) | Live browser acceptance verification |

---

## 🙏 Acknowledgements and AI Usage

MemoryMesh was developed as part of SpectoV National Hackathon 2026.

The project uses open-source frameworks and pretrained AI models provided through the Hugging Face and Sentence Transformers ecosystems.

ChatGPT and OpenAI Codex were used as AI-assisted development tools for architecture planning, implementation assistance, debugging, documentation, and testing.

The demonstration and evaluation use clearly identified synthetic data.

---

## 👨‍💻 Developer

**Adithya Kumar Jha**

Bachelor of Engineering — Artificial Intelligence and Data Science

Nitte Meenakshi Institute of Technology, Bengaluru

[GitHub Profile](https://github.com/AdithyaKumarJha21)

---

<div align="center">

### MemoryMesh

**Remember the past. Understand the present. Prepare for change.**

Built for SNH'26 — Build. Break. Innovate.

⭐ If you find this project interesting, consider starring the repository.

</div>
