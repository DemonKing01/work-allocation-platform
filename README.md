# Compliance Operations Platform

A production-ready Compliance Operations Platform for Indian CA/CS firms.

## Tech Stack

- **Backend**: Python FastAPI (Asynchronous)
- **Primary DB**: PostgreSQL (Clients, Tasks, Auth, Audit Logs)
- **Analytics DB**: DuckDB (In-memory analytics for AI queries & Dashboards)
- **Frontend**: React + Tailwind CSS + Shadcn/UI
- **Charts**: Recharts
- **AI Integration**: OpenAI/Groq API
- **Worker/Task**: APScheduler
- **Security**: JWT Authentication + Fernet encryption

## Features

1. **Client & Compliance Engine** - Manage Indian clients with GSTIN/PAN validation
2. **Dual-DB Analytics Dashboard** - Lightning-fast aggregation with DuckDB
3. **AI Chat & Natural Language Query** - Text-to-SQL for analytics
4. **AI-Powered Email Reminder System** - Automated deadline reminders

## Quick Start

### Backend Setup

```bash
cd backend
cp .env.example .env
# Configure your environment variables

# Using Docker
docker-compose up -d

# Or local development
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get JWT token
- `POST /api/v1/auth/refresh` - Refresh JWT token
- `GET /api/v1/auth/me` - Get current user info

### Clients
- `GET /api/v1/clients` - List all clients
- `POST /api/v1/clients` - Create new client
- `GET /api/v1/clients/{id}` - Get client details
- `PUT /api/v1/clients/{id}` - Update client
- `DELETE /api/v1/clients/{id}` - Delete client

### Compliance Tasks
- `GET /api/v1/tasks` - List all tasks
- `POST /api/v1/tasks` - Create new task
- `GET /api/v1/tasks/{id}` - Get task details
- `PUT /api/v1/tasks/{id}` - Update task
- `PATCH /api/v1/tasks/{id}/status` - Update task status

### Analytics
- `GET /api/v1/analytics/heatmap` - Task completion heatmap
- `GET /api/v1/analytics/staff-load` - Staff workload distribution
- `GET /api/v1/analytics/liquidity-risk` - Upcoming penalties risk
- `POST /api/v1/analytics/query` - Run custom DuckDB query

### AI Chat
- `POST /api/v1/ai/chat` - Send message to AI chat
- `GET /api/v1/ai/chat/history` - Get chat history

### Email Reminders
- `GET /api/v1/reminders` - List pending reminders
- `POST /api/v1/reminders/generate` - Generate AI-powered reminders
- `POST /api/v1/reminders/{id}/send` - Approve and send reminder

### Settings
- `GET /api/v1/settings` - Get user settings
- `PUT /api/v1/settings` - Update user settings
- `POST /api/v1/settings/smtp` - Configure SMTP credentials

## Database Schema

### Users
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| email | VARCHAR(255) | Unique email |
| password_hash | VARCHAR(255) | Argon2 hash |
| full_name | VARCHAR(255) | User's full name |
| role | ENUM | admin, staff, viewer |
| is_active | BOOLEAN | Account status |
| created_at | TIMESTAMP | Creation time |
| updated_at | TIMESTAMP | Last update |

### Clients
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| company_name | VARCHAR(255) | Company name |
| gstin | VARCHAR(15) | GSTIN (validated) |
| pan | VARCHAR(10) | PAN number |
| entity_type | ENUM | Pvt Ltd, LLP, Partnership, Prop |
| contact_person | VARCHAR(255) | Contact name |
| contact_email | VARCHAR(255) | Contact email |
| contact_phone | VARCHAR(20) | Phone number |
| address | TEXT | Full address |
| created_by | UUID | FK to users |
| created_at | TIMESTAMP | Creation time |
| updated_at | TIMESTAMP | Last update |

### Compliance Tasks
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| client_id | UUID | FK to clients |
| task_type | ENUM | GST, Income Tax, ROC, Audit |
| task_name | VARCHAR(255) | Task name |
| description | TEXT | Task description |
| due_date | DATE | Due date |
| frequency | ENUM | Monthly, Quarterly, Annual, One-time |
| priority | ENUM | Low, Medium, High, Critical |
| status | ENUM | Pending, In Progress, Completed, Overdue |
| assigned_to | UUID | FK to users |
| completed_at | TIMESTAMP | Completion time |
| created_at | TIMESTAMP | Creation time |
| updated_at | TIMESTAMP | Last update |

### Audit Logs
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| action | VARCHAR(100) | Action performed |
| entity_type | VARCHAR(50) | Entity type |
| entity_id | UUID | Entity ID |
| changes | JSONB | Old/new values |
| created_at | TIMESTAMP | Action time |

### Settings
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| user_id | UUID | FK to users (unique) |
| theme | VARCHAR(20) | light/dark |
| primary_color | VARCHAR(20) | Brand color |
| smtp_encrypted | TEXT | Encrypted SMTP config |

## Development

### Running Tests
```bash
# Backend tests
cd backend && pytest

# Frontend tests
cd frontend && npm test
```

### Code Quality
```bash
# Backend linting
cd backend && ruff check .

# Frontend linting
cd frontend && npm run lint
```

## License

MIT
