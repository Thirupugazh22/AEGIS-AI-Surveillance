# AEGIS - AI-Powered Visual Surveillance

**AEGIS** is a full-stack visual surveillance platform for analysing CCTV videos and images. It combines person tracking, role classification, weapon detection, pose estimation, behaviour recognition, temporal incident classification, and security alerts into a contextual analysis pipeline.

> AEGIS is a research and engineering project, not a certified public-safety or emergency-response system.

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [AI/ML Methodology](#aiml-methodology)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Model Assets](#model-assets)
- [Installation](#installation)
- [Running the Application](#running-the-application)
- [Demo](#demo)
- [API Overview](#api-overview)
- [Dataset Status](#dataset-status)
- [Screenshots](#screenshots)
- [Evaluation and Results](#evaluation-and-results)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Security](#security)
- [Contributing](#contributing)
- [License](#license)

## Overview

The system accepts CCTV video uploads and runs a background analysis pipeline. The backend persists sessions and detections in SQLite or PostgreSQL, exposes status and result APIs, and writes processed video output. The React frontend provides login, dashboard, video upload, session status, and result views.

Verified implemented capabilities include:

- Person tracking across video frames
- Role classification
- Primary and secondary YOLO-based weapon verification
- YOLOv8 pose estimation
- ST-GCN behaviour prediction
- R3D-18 second-stage temporal incident confirmation
- Weapon, behaviour, and alert event persistence
- Processed video generation and in-browser result presentation

## Problem Statement

Surveillance teams commonly receive large volumes of footage and isolated detections from multiple tools. Correlating people, movement, poses, weapon detections, and temporal context requires a unified pipeline that can turn frame-level observations into session-level evidence.

## Key Features

- Uploaded CCTV video and image analysis
- Real-time session progress polling
- Multi-stage weapon detection and confirmation
- Person tracking and role labels
- Temporal R3D-18 incident classification
- Historical session and event APIs
- JWT authentication
- FastAPI interactive API documentation
- React/Vite/Tailwind interface

## System Architecture

```text
React / Vite Frontend
        |
        | HTTP / JWT
        v
FastAPI Backend
        |
        +--> Authentication / Session APIs
        |
        +--> Video Processing Service
                  |
                  +--> Person / role detection
                  +--> Primary and secondary weapon models
                  +--> YOLO pose estimation
                  +--> ST-GCN behaviour model
                  +--> R3D-18 temporal classifier
                  |
                  v
          SQLAlchemy database
          Upload / processed-video storage
```

For implementation details, see [docs/architecture.md](docs/architecture.md).

## AI/ML Methodology

### Video Pipeline

The backend processes uploaded CCTV footage in a background thread. It extracts frames, tracks subjects, runs model inference, verifies weapons, derives behaviour evidence, updates session progress, writes processed video, and persists events.

### Weapon Detection

The pipeline uses a primary YOLO weapon model and a secondary YOLO verification model. Primary detections are matched against secondary evidence before the result is persisted.

### Human Pose and Behaviour

`yolov8n-pose.pt` supplies pose keypoints. Role and behaviour components use trained checkpoints stored under `models_storage/` and the ST-GCN implementation in `backend/app/services/`.

### Temporal Incident Confirmation

An R3D-18 video classifier processes 16-frame windows to classify Normal, Violence, and Weaponized temporal incidents. The repository's display mapping presents the original Weaponized class as Aggression to distinguish temporal incident context from localized weapon bounding boxes.

## Technology Stack

| Area | Technology |
|---|---|
| Backend API | FastAPI, Uvicorn |
| Database | SQLAlchemy, SQLite / PostgreSQL |
| Authentication | PyJWT, Passlib, Bcrypt |
| ML / CV | PyTorch, Torchvision, Ultralytics YOLO, OpenCV |
| Video | OpenCV, imageio-ffmpeg |
| Frontend | React, Vite, Tailwind CSS |
| Charts | Recharts |
| Routing | React Router |

## Project Structure

```text
AEGIS-AI-Surveillance/
├── ai/                         # AI module areas
├── backend/
│   ├── app/
│   │   ├── api/v1/             # Health, auth, detection, and session endpoints
│   │   ├── services/           # Video, model, and classification services
│   │   └── models/             # SQLAlchemy models
│   ├── alembic/                # Database migrations
│   ├── tests/                  # Backend tests
│   └── requirements.txt
├── frontend/                   # React / Vite application
├── models_storage/             # Required trained model weights
├── docs/                       # Project documentation
├── experiments/                # Reproducible experiment entry points
├── second_model.pth            # R3D-18 incident classifier
├── yolov8n-pose.pt             # YOLOv8 pose estimator
└── README.md
```

Generated uploads, databases, virtual environments, build outputs, logs, and private configuration are intentionally excluded from Git.

## Model Assets

The following trained assets are required by the implemented pipeline:

| Asset | Purpose |
|---|---|
| `second_model.pth` | R3D-18 temporal incident classifier |
| `yolov8n-pose.pt` | Pose keypoint extraction |
| `models_storage/weapon_detection/best.pt` | Primary weapon detector |
| `models_storage/weapon_detection/best_2.pt` | Secondary weapon verifier |
| `models_storage/behavior_detection/cctv_stgcn_best.pth` | Behaviour recognition |
| `models_storage/role_detection/role detection.pt` | Person-role classification |

Large model files and the demo video are stored with Git LFS. Clone with LFS support:

```bash
git lfs install
git lfs pull
```

The `yolov8n.pt` and `yolov8n-pose.pt` weights in the training script are not automatically copied to `models_storage`. The pose checkpoint is loaded by the backend, and Ultralytics may obtain missing base weights when network access is available.

## Installation

### Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- Git and Git LFS
- FFmpeg support (recommended)
- Optional NVIDIA GPU with a compatible PyTorch/CUDA installation

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Update `backend/.env` with a strong `SECRET_KEY` and database configuration. The default SQLite configuration is suitable for local development.

Run migrations and the server:

```bash
alembic upgrade head
uvicorn main:app --reload --port 8000
```

FastAPI documentation:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Running the Application

1. Start the backend on port `8000`.
2. Start the frontend on port `5173`.
3. Sign in through the frontend login screen.
4. Upload a supported CCTV video.
5. Poll the session status and open the completed results.

Supported upload formats are declared as MP4, AVI, MOV, and MKV.

## Demo

The original project demonstration video is included through Git LFS:

- [Download or view `project video .mp4`](https://github.com/Thirupugazh22/AEGIS-AI-Surveillance/raw/main/project%20video%20.mp4)

<video src="https://github.com/Thirupugazh22/AEGIS-AI-Surveillance/raw/main/project%20video%20.mp4" controls width="720"></video>

## API Overview

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Backend and database health |
| `POST` | `/auth/login` | JSON authentication |
| `POST` | `/auth/login/oauth2` | OAuth2 form authentication |
| `POST` | `/auth/refresh` | Refresh JWT token |
| `GET` | `/auth/me` | Current authenticated user |
| `POST` | `/detection/predict` | Uploaded image weapon detection |
| `POST` | `/session/upload` | Upload and start CCTV analysis |
| `GET` | `/session/{session_id}/status` | Processing status |
| `GET` | `/session/{session_id}/results` | Complete session results |
| `GET` | `/session/history` | Historical sessions |
| `GET` | `/api/v1/session/{session_id}/status` | Versioned status alias |
| `GET` | `/api/v1/session/{session_id}/results` | Versioned results alias |

## Dataset Status

The repository does not publish the local `datasets/weapon_detection/` contents until redistribution rights and source provenance are verified. Dataset structure documentation is retained locally and in [datasets/README.md](datasets/README.md). No dataset size or performance metric is claimed in this README.

## Screenshots

No application screenshot source was verified in the repository. Add application screenshots to `assets/screenshots/` before publication if desired.

## Evaluation and Results

Verified benchmark/report files exist in the project, but this README does not reproduce metrics without a direct, traceable source review. Refer to the existing validation reports in the repository for project-specific claims:

- [AEGIS Classification Label Update and Validation Report](AEGIS_CLASSIFICATION_LABEL_UPDATE_AND_VALIDATION_REPORT.md)
- [Backend Cascade Optimization Report](backend/AEGIS_CASCADE_OPTIMIZATION_REPORT.md)
- [Backend Event-Level Validation Report](backend/AEGIS_EVENT_LEVEL_VALIDATION_REPORT.md)
- [Backend Final Validation Report](backend/AEGIS_FINAL_VALIDATION_REPORT.md)

## Limitations

- Requires trained checkpoint assets and suitable model runtime dependencies.
- SQLite is convenient locally but PostgreSQL is recommended for deployment.
- Uploaded user data and generated videos must be managed by an operator.
- Detection and behaviour results are probabilistic and may produce false positives or negatives.
- Accuracy depends on camera quality, framing, lighting, and distribution shift.

## Future Enhancements

- Formal dataset provenance and model evaluation documentation
- Containerized deployment
- External object storage for uploads
- Distributed or queue-based video processing
- Production authentication and user administration
- Reversible/reproducible model card metadata
- CI/CD testing and model artifact checks

## Security

- Never commit `.env` files or credentials.
- Rotate the JWT secret and any credentials that may have been exposed.
- The local SQLite and SQL databases are excluded from Git.
- Generated uploads and logs are excluded from Git.
- Review `backend/.env.example` for safe variable names and placeholders.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

This project is licensed under the [MIT License](LICENSE).
