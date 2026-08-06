# 🚀 Uptime Monitor - Full-Stack MVP

A lightweight, production-ready health-check monitoring system that automatically tracks website uptime and response times.

**Built in:** Python (FastAPI), React, PostgreSQL, Docker  
**Deployment:** AWS App Runner + RDS (Terraform included)

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [Project Structure](#project-structure)
3. [How It Works](#how-it-works)
4. [API Documentation](#api-documentation)
5. [Testing & Verification](#testing--verification)
6. [Deployment](#deployment)
7. [AI Collaboration Details](#ai-collaboration-details)
8. [Troubleshooting](#troubleshooting)

---

## 🎯 Quick Start

### Prerequisites

- Docker & Docker Compose (version 20.10+)
- Git
- Internet connection (for pulling images)

### 1-Line Setup

```bash
docker-compose up
```

That's it! The entire application will spin up:

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **Database:** PostgreSQL on localhost:5432

---

## 📂 Project Structure

```
uptime-monitor/
├── backend/                    # FastAPI REST API
│   ├── main.py                # FastAPI app + endpoints
│   ├── database.py            # SQLAlchemy setup
│   ├── models.py              # ORM models (URL, HealthCheck)
│   ├── schemas.py             # Pydantic request/response schemas
│   ├── scheduler.py           # APScheduler background jobs
│   ├── requirements.txt        # Python dependencies
│   └── Dockerfile             # Container for backend
│
├── frontend/                   # React + Vite dashboard
│   ├── src/
│   │   ├── App.jsx            # Main component
│   │   ├── App.css            # App styles
│   │   ├── index.css          # Global styles
│   │   └── main.jsx           # Entry point
│   ├── index.html             # HTML template
│   ├── package.json           # Node dependencies
│   ├── vite.config.js         # Vite configuration
│   └── Dockerfile             # Container for frontend
│
├── terraform/                  # AWS deployment (sketch)
│   └── main.tf                # Terraform IaC for AWS
│
├── docker-compose.yml         # Multi-container orchestration
├── AI_LOG.md                  # AI collaboration details ⭐
├── README.md                  # This file
└── .gitignore                 # Git ignore rules
```

---

## 🔧 How It Works

### Architecture

```
┌─────────────────────────────────────────────────────┐
│              React Frontend (Vite)                  │
│              localhost:5173                         │
└──────────────────┬──────────────────────────────────┘
                   │
                   │ HTTP/REST
                   │
┌──────────────────▼──────────────────────────────────┐
│            FastAPI Backend                          │
│            localhost:8000                           │
│  ┌───────────────────────────────────────────────┐  │
│  │   APScheduler Background Job (every 60s)     │  │
│  │   - Pings all registered URLs                │  │
│  │   - Stores status + response time            │  │
│  │   - Determines UP/DOWN                       │  │
│  └───────────────────────────────────────────────┘  │
└──────────────────┬──────────────────────────────────┘
                   │
                   │ SQLAlchemy ORM
                   │
┌──────────────────▼──────────────────────────────────┐
│          PostgreSQL Database                        │
│          Tables: urls, health_checks                │
└─────────────────────────────────────────────────────┘
```

### Data Flow

1. **User adds URL** → Frontend POSTs to `/api/urls`
2. **Backend stores URL** → Saves in PostgreSQL
3. **Scheduler pings** → Every 60 seconds, APScheduler runs health checks
4. **Results stored** → Status, response time, timestamp saved to `health_checks` table
5. **Frontend refreshes** → Every 10 seconds, fetches latest status via `/api/urls`
6. **Dashboard updates** → Shows UP/DOWN with response times

---

## 📡 API Documentation

### Base URL
```
http://localhost:8000
```

### Endpoints

#### 1. Register a URL for Monitoring

**POST** `/api/urls`

```bash
curl -X POST http://localhost:8000/api/urls \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

**Response:**
```json
{
  "id": 1,
  "url": "https://example.com",
  "created_at": "2024-01-15T10:30:00"
}
```

---

#### 2. List All Monitored URLs

**GET** `/api/urls`

```bash
curl http://localhost:8000/api/urls
```

**Response:**
```json
[
  {
    "id": 1,
    "url": "https://example.com",
    "status": "UP",
    "status_code": 200,
    "response_time": 245.5,
    "last_checked": "2024-01-15T10:35:00",
    "error": null
  },
  {
    "id": 2,
    "url": "https://invalid-url.xyz",
    "status": "DOWN",
    "status_code": 0,
    "response_time": 0,
    "last_checked": "2024-01-15T10:34:55",
    "error": "Connection Error: Name or service not known"
  }
]
```

---

#### 3. Get Health Check History

**GET** `/api/urls/{url_id}/history?limit=50`

```bash
curl http://localhost:8000/api/urls/1/history
```

**Response:**
```json
[
  {
    "id": 1,
    "status": "UP",
    "status_code": 200,
    "response_time": 245.5,
    "checked_at": "2024-01-15T10:35:00",
    "error": null
  },
  {
    "id": 2,
    "status": "UP",
    "status_code": 200,
    "response_time": 253.2,
    "checked_at": "2024-01-15T10:34:00",
    "error": null
  }
]
```

---

#### 4. Delete a Monitored URL

**DELETE** `/api/urls/{url_id}`

```bash
curl -X DELETE http://localhost:8000/api/urls/1
```

**Response:**
```json
{
  "message": "URL 1 deleted successfully"
}
```

---

#### 5. Health Check (Docker)

**GET** `/health`

```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "ok"
}
```

---

## 🧪 Testing & Verification

### Test Scenario: UP vs. DOWN States

#### Step 1: Start the Application

```bash
docker-compose up
```

Wait ~10 seconds for services to be healthy.

#### Step 2: Add a Healthy URL

Open http://localhost:5173 in your browser.

Fill the "Add URL to Monitor" form:
- **URL:** `https://example.com`
- Click **Add URL**

Expected result: ✓ "URL added successfully!" message

#### Step 3: Add an Unreachable URL

In the same form:
- **URL:** `https://this-domain-definitely-does-not-exist-12345-xyz.com`
- Click **Add URL**

Expected result: ✓ "URL added successfully!" message

#### Step 4: Wait for Health Checks

- **Wait 60 seconds** for the first scheduled health check to run
- Watch the dashboard refresh every 10 seconds

#### Step 5: Verify Results

After 60 seconds, the table should show:

| URL | Status | Response Time | Last Checked |
|-----|--------|---------------|--------------|
| `https://example.com` | 🟢 UP | ~200-300ms | 2 seconds ago |
| `https://this-domain-...xyz.com` | 🔴 DOWN | — | 2 seconds ago |

**Explanation:**
- ✅ `example.com` returns HTTP 200 → Status = UP
- ❌ `this-domain-...xyz.com` fails to resolve → Status = DOWN

#### Step 6: Verify API Directly (Optional)

```bash
# Get all URLs
curl http://localhost:8000/api/urls | jq

# Expected output includes:
# - "status": "UP" or "DOWN"
# - "response_time": 245.5 (milliseconds)
# - "status_code": 200, 0, etc.

# Get health history for URL #1
curl http://localhost:8000/api/urls/1/history | jq

# Delete URL #1
curl -X DELETE http://localhost:8000/api/urls/1
```

---

### Test Scenario: Error States

#### Adding a Duplicate URL

```bash
curl -X POST http://localhost:8000/api/urls \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Expected: 400 error "URL already registered"
```

#### Adding an Invalid URL Format

```bash
curl -X POST http://localhost:8000/api/urls \
  -H "Content-Type: application/json" \
  -d '{"url": "not-a-valid-url"}'

# Expected: Validation error from Pydantic
```

---

## 🚀 Deployment

### AWS Deployment with Terraform

The `terraform/` directory contains a **hypothetical** AWS deployment configuration.

#### Architecture Overview

```
Internet
   ↓
CloudFront (CDN)
   ├→ S3 (React static files)
   └→ App Runner Backend
       └→ RDS PostgreSQL
```

#### Deployment Steps (Sketch)

1. **Prerequisites:**
   ```bash
   terraform init
   ```

2. **Plan deployment:**
   ```bash
   terraform plan -out=tfplan
   ```

3. **Apply:**
   ```bash
   terraform apply tfplan
   ```

4. **Build & push Docker images to ECR:**
   ```bash
   # Get ECR login
   aws ecr get-login-password --region us-east-1 | \
     docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

   # Build & push backend
   docker build -t uptime-monitor-backend ./backend
   docker tag uptime-monitor-backend:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/uptime-monitor-backend:latest
   docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/uptime-monitor-backend:latest

   # Same for frontend
   ```

5. **Access deployed application:**
   ```bash
   terraform output backend_url
   terraform output frontend_url
   ```

#### Cost Estimate

- **App Runner:** ~$1/day per service (0.25 CPU, 512MB RAM)
- **RDS:** ~$15/month (db.t3.micro, free tier eligible)
- **CloudFront:** ~$0.085/GB (minimal traffic)

**Total:** ~$2–5/month for light usage

#### Important Notes

⚠️ **This Terraform configuration is a deployment sketch**, not production-hardened:
- No SSL/TLS termination setup (configure ACM certificate)
- Database password in plain terraform (use AWS Secrets Manager in production)
- VPC configuration is basic (add private subnets, NAT gateway for production)
- No auto-scaling policies
- No monitoring/alerting setup

---

## 🤖 AI Collaboration Details

### Overview

This entire project was built using **Claude (Anthropic)** as a collaborative partner. See **AI_LOG.md** for:

- ✅ Raw prompts used for each component
- ✅ AI-generated code vs. manually corrected code
- ✅ Course corrections where AI hallucinated or failed
- ✅ Efficiency metrics (80% time saved)

### Quick Summary

| Component | AI Tool | Time Saved |
|-----------|---------|-----------|
| FastAPI backend | Claude | ~3.5 hours |
| React frontend | Claude | ~2.5 hours |
| Docker setup | Claude | ~1.25 hours |
| Terraform IaC | Claude | ~2.5 hours |
| **Total** | **Claude** | **~10 hours** |

---

## 🐛 Troubleshooting

### Issue: "Backend connection refused"

**Symptom:** Frontend shows "Failed to load URLs"

**Solution:**
```bash
# Check if backend is running
docker ps | grep uptime-monitor-backend

# Check backend logs
docker logs uptime-monitor-backend

# Restart services
docker-compose restart backend
```

---

### Issue: "Database connection error"

**Symptom:** Backend crashes with PostgreSQL connection error

**Solution:**
```bash
# Wait for postgres to be healthy (can take 10-15s)
docker-compose logs postgres

# Restart all services
docker-compose down && docker-compose up
```

---

### Issue: "Health checks not running"

**Symptom:** Status shows "PENDING" after 2+ minutes

**Solution:**
```bash
# Check backend logs for scheduler
docker logs uptime-monitor-backend | grep -i "scheduler\|health"

# Manually trigger health check (for testing)
curl http://localhost:8000/api/urls
```

---

### Issue: "React frontend not loading"

**Symptom:** Browser shows blank page or 404

**Solution:**
```bash
# Check if frontend is running
docker ps | grep uptime-monitor-frontend

# Check frontend logs
docker logs uptime-monitor-frontend

# Verify it's on port 5173
curl http://localhost:5173
```

---

### Issue: "Port already in use"

**Symptom:** Error when starting docker-compose

**Solution:**
```bash
# Kill existing containers
docker-compose down

# OR release specific ports
sudo lsof -i :5173  # Find process on port 5173
kill -9 <PID>

# Then restart
docker-compose up
```

---

## 📝 Environment Variables

### Backend (.env)

```env
DATABASE_URL=postgresql://admin:password@postgres:5432/uptime_db
DEBUG=false
SCHEDULER_INTERVAL=60  # seconds
REQUEST_TIMEOUT=10  # seconds
```

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
```

---

## 🔗 References

- **FastAPI:** https://fastapi.tiangolo.com
- **React:** https://react.dev
- **SQLAlchemy:** https://sqlalchemy.org
- **APScheduler:** https://apscheduler.readthedocs.io
- **Docker Compose:** https://docs.docker.com/compose
- **Terraform AWS:** https://registry.terraform.io/providers/hashicorp/aws

---

## 📄 License

MIT License - Feel free to use for learning and projects.

---

## 👤 Author

Built with ❤️ using Claude AI as a collaborative partner.

See **AI_LOG.md** for detailed collaboration insights.

---

**Last Updated:** January 2024  
**Version:** 1.0.0 (MVP)
