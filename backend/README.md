# 🚀 Todo Backend API Server

A high-performance FastAPI backend for modern Todo applications with full authentication and task management capabilities.

## 🏗️ **Architecture Stack**

| Component | Technology | Purpose |
|-----------|------------|---------|
| **API Framework** | FastAPI 0.125+ | High-performance async API |
| **Database ORM** | SQLModel 0.0.14+ | Type-safe SQL operations |
| **Database** | Neon PostgreSQL | Serverless Postgres |
| **Authentication** | JWT + bcrypt | Secure user management |
| **Migrations** | Alembic | Database version control |
| **Package Manager** | uv | Fast dependency management |

## 📁 **Project Structure**
backend/
├── src/
│ ├── api/ → API route handlers
│ │ ├── auth.py # User auth endpoints
│ │ └── tasks.py # Task CRUD operations
│ ├── core/ → Core utilities
│ │ ├── config.py # App configuration
│ │ ├── database.py # DB connections
│ │ └── security.py # Auth & encryption
│ ├── middleware/ → HTTP middleware
│ │ ├── logging.py # Request logging
│ │ └── errors.py # Error handling
│ ├── models/ → Database models
│ │ ├── user.py # User entity
│ │ └── task.py # Task entity
│ ├── services/ → Business logic
│ │ ├── auth.py # Auth service layer
│ │ └── tasks.py # Task service layer
│ └── main.py → App entry point
├── alembic/ → DB migrations
├── tests/ → Test suite
└── pyproject.toml → Dependencies

text

## ⚙️ **Configuration Setup**

Create `.env` file in backend directory:

```env
# 🔐 Security Settings
JWT_SECRET=your-32-character-secret-key-here
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# 🗄️ Database Configuration
DATABASE_URL=postgresql://user:password@host.neon.tech/dbname?sslmode=require

# 🌐 Network Settings
CORS_ORIGINS=http://localhost:3000
HOST=0.0.0.0
PORT=8000

# 🛠️ Application Settings
APP_NAME=Todo Backend API
APP_VERSION=1.0.0
DEBUG=True
🚀 Quick Start Guide
Prerequisites Required
Python 3.11 or higher

uv package manager (pip install uv)

Neon PostgreSQL account

Installation Steps
bash
# Navigate to backend directory
cd backend

# Install all dependencies
uv sync

# Setup environment
cp .env.example .env
# Edit .env with your credentials

# Initialize database
alembic upgrade head

# Start development server
fastapi dev src/main.py
📡 API Endpoints Reference
🔐 Authentication Routes
Method	Endpoint	Description	Auth Required
POST	/api/auth/register	Create new user account	No
POST	/api/auth/login	Authenticate user	No
POST	/api/auth/logout	Invalidate session	Yes
✅ Task Management Routes
All endpoints require JWT authentication

Method	Endpoint	Description
GET	/api/tasks	List user's tasks
POST	/api/tasks	Create new task
GET	/api/tasks/{id}	Get specific task
PUT	/api/tasks/{id}	Update task details
DELETE	/api/tasks/{id}	Remove task
PATCH	/api/tasks/{id}/complete	Toggle completion
🗃️ Database Migrations
bash
# Generate new migration
alembic revision --autogenerate -m "Add new feature"

# Apply migrations
alembic upgrade head

# Rollback changes
alembic downgrade -1

# View migration history
alembic history --verbose
🔒 Security Features
JWT Authentication: 24-hour expiring tokens

Password Hashing: bcrypt with cost factor 12

Data Isolation: User-specific data access

CORS Protection: Origin-restricted requests

Input Validation: Pydantic schema validation

🚢 Production Deployment
Environment Configuration
env
DEBUG=False
JWT_SECRET=generate-strong-secret-here
CORS_ORIGINS=https://yourdomain.com
DATABASE_URL=production-db-connection-string
Deployment Commands
bash
# Install production dependencies
uv sync --production

# Run with uvicorn
uvicorn src.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --proxy-headers
Recommended Setup
Reverse Proxy: Nginx or Apache

Process Manager: systemd or supervisor

SSL Certificate: Let's Encrypt

Monitoring: Logging + Health checks

📚 API Documentation
Once running, visit:

Interactive Docs: http://localhost:8000/docs

Alternative Docs: http://localhost:8000/redoc

Health Check: http://localhost:8000/health

🧪 Testing
bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test module
pytest tests/test_auth.py -v
🔧 Troubleshooting
Issue	Solution
Database connection failed	Check DATABASE_URL in .env
Migration errors	Run alembic stamp head
Import errors	Run uv sync --dev
CORS issues	Verify CORS_ORIGINS setting
📄 License & Support
This project follows standard REST API conventions and includes comprehensive documentation. For issues or questions, refer to the API documentation endpoints.