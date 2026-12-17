# Drishyamitra – AI-Powered Photo Management System

## Overview

**Drishyamitra** is an AI-powered photo management system designed to intelligently organize, search, and distribute digital photographs.

The platform uses **deep learning–based facial recognition and conversational AI** to automate photo categorization and delivery.

Unlike traditional gallery systems that require manual sorting, Drishyamitra automatically:

* Detects faces in uploaded images
* Recognizes individuals
* Organizes photos into person-specific folders

Users can also interact with their photo collections through a **natural language chatbot** to search and distribute images.

---

# Problem Domain

Managing large photo collections has become increasingly difficult due to the massive number of images captured during:

* Events
* Vacations
* Professional activities

Traditional gallery applications rely heavily on **manual organization**, which is time-consuming and inefficient.

Users often struggle to:

* Locate specific images
* Share them with the right people
* Distribute large photo sets after events

**Drishyamitra solves this using AI-driven automation for photo recognition, categorization, and delivery.**

---

# Technology Stack

## Backend

* Python 3.11 (Flask)
* SQLAlchemy ORM
* DeepFace AI Models
* NumPy
* OpenCV

## Frontend

* React.js
* TailwindCSS
* Axios
* React Router

## APIs & Services

* Groq API (Chatbot)
* Gmail SMTP (Email delivery)
* WhatsApp Web API (Messaging)

## Deployment

* Docker
* Docker Compose
* Nginx

---

# Key Features

* Automatic face detection and recognition
* Intelligent photo organization into person folders
* Natural language chatbot interaction
* Automated photo delivery via email and WhatsApp
* Secure and scalable full-stack architecture

---

# Target Users

* Individuals managing personal photo collections
* Event photographers
* Media teams and marketing agencies
* Organizations managing digital assets

---

# Use Cases

## Family Photo Organization

A user uploads thousands of photos.

Drishyamitra automatically:

* Detects faces
* Groups images by person

Example query:

```
Show me photos of Grandma from Diwali 2022
```

The system instantly retrieves the images and can send them via email.

---

## Event Photographer Workflow

A wedding photographer uploads thousands of photos.

Drishyamitra:

* Detects bride, groom, and guests
* Groups images automatically

Example query:

```
Show all photos of the bride and groom during the ceremony
```

Photos can be delivered automatically via **email or WhatsApp**.

---

## Corporate Media Management

A marketing team manages event photos.

Example query:

```
Find photos of Rohan and Priya from the product launch
```

The system retrieves images and sends them to the PR team.

---

# System Architecture

### High-Level Flow

```
User
 ↓
React Frontend
 ↓
Flask Backend
 ↓
AI Models
 ↓
Database
 ↓
External APIs
 ↓
Response to User
```

---

# Architecture Components

## Frontend Layer

Built using **React.js and TailwindCSS**.

Features include:

* Photo uploads
* Gallery viewing
* Face labeling
* Chatbot interaction

---

## Backend Layer

Built with **Flask REST APIs** responsible for:

* Photo processing
* Face recognition
* Chatbot queries
* Delivery services

Frontend communicates using **Axios HTTP requests**.

---

## Database Layer

Database: **SQLite** for local development, **PostgreSQL** with Docker

Managed using **SQLAlchemy ORM**

Stores:

* Users
* Photos
* Faces
* Persons
* Delivery history

Database migrations handled via **Alembic**.

---

## External Services

* Groq API → Chatbot AI
* Gmail SMTP (App Password) → Email delivery
* WhatsApp Web API → Messaging

---

# System Workflow

1. User uploads photos via frontend
2. Backend receives images through REST API
3. DeepFace performs face detection
4. Face embeddings are generated
5. Faces are matched with stored identities
6. Photos are organized into person folders
7. Users interact with chatbot to search photos
8. Photos can be delivered via email or WhatsApp

---

# Getting Started

## Option A: Docker (full stack)

Requires Docker with Compose v2.24 or newer.

```bash
git clone https://github.com/LightningHat/Drishyamitra
cd Drishyamitra
cp .env.example .env          # then fill in the values you need (all optional)
docker compose up --build
```

Open **http://localhost** and create an account.

This starts PostgreSQL, Redis, the Flask API (gunicorn), a Celery worker for face processing, the WhatsApp service and the React app behind nginx (which proxies `/api` to the backend). DeepFace model weights (~600 MB) download on the first upload and are cached in a Docker volume.

To enable WhatsApp, run `docker compose logs -f whatsapp` once and scan the QR code with WhatsApp (Settings → Linked devices).

## Option B: Local development

Prerequisites: Python **3.11** (TensorFlow 2.15 does not support 3.12+), Node.js 18+.

**Backend** (http://localhost:5000):

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # optional: Groq / Gmail keys
python download_models.py         # optional: pre-download the AI models
python app.py
```

Locally the backend uses SQLite (`backend/data/drishyamitra.db`) and processes photos in a background thread, so Redis and Celery are not needed. The schema is created automatically on first start; later schema changes are applied automatically through Alembic migrations.

**Frontend** (http://localhost:3000):

```bash
cd frontend
npm install
npm start
```

**WhatsApp service** (optional, http://localhost:3001):

```bash
cd whatsapp_service
npm install
npm start                         # scan the QR code printed in the terminal
```

Quick check of the AI pipeline on its own: `python backend/test_ai.py path/to/photo.jpg`.

---

# Configuration

Backend settings come from environment variables (`backend/.env` locally, `.env` next to `docker-compose.yml` for Docker). Everything is optional; features that need a missing key are reported in the UI.

| Variable | Purpose | Default |
| --- | --- | --- |
| `SECRET_KEY`, `JWT_SECRET_KEY` | Signing keys: **change them in production** | dev values |
| `DATABASE_URL` | SQLAlchemy URL (PostgreSQL in Docker) | SQLite in `backend/data/` |
| `GROQ_API_KEY` | Groq LLM for the assistant ([console.groq.com](https://console.groq.com)); without it a built-in rule-based parser is used | – |
| `GROQ_MODEL` | Groq model | `llama-3.3-70b-versatile` |
| `GMAIL_EMAIL`, `GMAIL_PASSWORD` | Gmail address and an **App Password** (Google Account → Security → App passwords) for email delivery | – |
| `WHATSAPP_SERVICE_URL` | Where the WhatsApp microservice runs | `http://localhost:3001` |
| `DEFAULT_COUNTRY_CODE` | Prefix added to 10-digit phone numbers | `91` |
| `USE_CELERY`, `REDIS_URL` | Use Celery + Redis instead of the in-process thread | `false` |
| `FACE_MATCH_THRESHOLD` | Cosine similarity needed to treat two faces as the same person | `0.70` |
| `FACE_MIN_CONFIDENCE` | Minimum detector confidence for a face | `0.90` |
| `FACE_MODEL`, `FACE_DETECTOR` | DeepFace model / detector | `Facenet512` / `retinaface` |
| `MAX_UPLOAD_MB` | Upload size limit per request | `32` |

---

# How to Use

1. **Upload** photos in the Gallery (button or drag & drop). Faces are detected in the background; the gallery updates when processing finishes.
2. **Name faces**: open a photo and type a name under each detected face. Drishyamitra then labels every similar face in your library automatically, and recognises that person in future uploads.
3. **People**: each person gets a page with all their photos. Add their email or WhatsApp number there so you can say "send Priya her photos".
4. **Search**: filter the gallery by person, year, tag or "unnamed faces", or ask the **AI Assistant**:
   * `Who is in my photos?`
   * `Show me photos of Priya from Diwali 2022`
   * `Find photos of Rohan and Priya`
   * `Send Rohan's photos to rohan@example.com`
   * `Share photos of Priya on WhatsApp 9876543210`

   Sharing from the assistant always asks you to confirm before anything is sent. Voice input works in Chrome and Edge.
5. **Share** photos by email or WhatsApp from the gallery (Select → Share), a photo, a person page or the assistant. Every attempt, successful or not, appears in **History**.

---

# Project Structure

```
backend/
 ├── app.py                 Flask app factory, error handlers, automatic DB setup
 ├── config.py              Settings (environment variables)
 ├── tasks.py               Celery worker entry point
 ├── models/                User, Photo, Face, Person, DeliveryHistory
 ├── routes/                auth, photos, faces, people, chat, delivery
 ├── services/
 │    ├── ai_service.py           DeepFace: RetinaFace detection + Facenet512 embeddings + attributes
 │    ├── recognition_service.py  Matching against labeled faces, label propagation
 │    ├── processing_service.py   Background processing (thread or Celery)
 │    ├── search_service.py       Photo search by people / year / tags
 │    ├── chatbot_service.py      Groq intent parsing with a rule-based fallback
 │    ├── email_service.py        Gmail SMTP delivery
 │    ├── whatsapp_service.py     Client for the WhatsApp microservice
 │    └── image_utils.py          EXIF rotation and dates, face thumbnails
 ├── migrations/            Alembic migrations
 └── tests/                 pytest suite (DeepFace is stubbed, so it runs in seconds)
frontend/src/
 ├── pages/                 Home, Auth, Gallery, People, PersonDetail, Chatbot, History
 ├── components/            Layout, PhotoGrid, PhotoModal, ShareDialog, ChatAssistant, chat UI
 ├── hooks/                 useChat, useVoiceInput
 ├── Context/AppContext.js  Auth state
 └── utils/                 API client (token refresh), config
whatsapp_service/           Node.js + whatsapp-web.js microservice
docker-compose.yml          Full stack: postgres, redis, backend, worker, whatsapp, frontend (nginx)
```

## API overview

All endpoints except register/login/health need `Authorization: Bearer <token>`.

| Method & path | Description |
| --- | --- |
| `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `GET /api/auth/me` | Accounts and JWT tokens |
| `GET /api/photos?person=&name=&year=&q=&unlabeled=1` | List / search photos |
| `POST /api/photos/upload` | Upload one or more photos (`files`, optional `tags`) |
| `GET/PATCH/DELETE /api/photos/<id>`, `GET /api/photos/<id>/file`, `POST /api/photos/<id>/reprocess` | Photo details, tags, file, re-run AI |
| `GET /api/photos/stats` | Counts for the dashboard |
| `POST/DELETE /api/faces/<id>/label`, `DELETE /api/faces/<id>`, `GET /api/faces/<id>/thumbnail`, `GET /api/faces/unlabeled` | Name / unname / remove faces |
| `GET /api/people`, `GET/PATCH/DELETE /api/people/<id>` | People, contact details, rename and merge |
| `POST /api/chat/ask` | Natural-language assistant |
| `POST /api/delivery/email`, `POST /api/delivery/whatsapp`, `GET /api/delivery/history`, `GET /api/delivery/status` | Sharing and delivery log |
| `GET /api/health` | Service status |

---

# Testing

```bash
cd backend && pytest                      # API and unit tests
cd frontend && CI=true npm test           # React tests
```

The backend suite covers authentication, upload and background processing, automatic recognition and label propagation, user isolation, people management, the assistant's search and share intents, and email/WhatsApp delivery and history.

---

# Performance Metrics

| Operation        | Time        |
| ---------------- | ----------- |
| Face Detection   | 1–2 seconds |
| Face Recognition | 1–3 seconds |
| Chat Query       | < 1 second  |
| Photo Delivery   | 2–5 seconds |

---

# Advantages

* Automated photo organization
* Natural language search
* Multi-platform delivery
* Scalable architecture

---

# Limitations

* Requires initial face labeling
* High computational requirements for large datasets
* Recognition accuracy depends on image quality

---

# Future Enhancements

* Mobile application
* Cloud storage integration
* Real-time camera recognition
* Multi-language chatbot

---

# Conclusion

Drishyamitra demonstrates how **AI and modern web technologies** can transform photo management systems.

By combining:

* Facial recognition
* Conversational AI
* Automated delivery services

the platform simplifies photo organization and sharing for both individuals and organizations.

---

# Repository

GitHub Repository
https://github.com/LightningHat/Drishyamitra

Live Demo
Clone the Repo and install dependencies to test out Drishyamitra
