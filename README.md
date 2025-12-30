# Supabase FastAPI Connection Service

A secure, production-ready FastAPI service for accessing Supabase PostgreSQL database with comprehensive security features, rate limiting, and API documentation.

## 📋 Table of Contents

- [Overview](#overview)
- [Infrastructure Design](#infrastructure-design)
- [Features](#features)
- [Security Features](#security-features)
- [API Endpoints](#api-endpoints)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [Architecture Diagram](#architecture-diagram)

## 🎯 Overview

This service provides a RESTful API interface to Supabase PostgreSQL database, specifically designed for retrieving article data with enterprise-grade security, authentication, and rate limiting capabilities.

**Key Technologies:**
- **FastAPI** - Modern, fast web framework for building APIs
- **PostgreSQL** (via Supabase) - Relational database
- **Docker** - Containerization
- **Uvicorn** - ASGI server
- **Python 3.12** - Programming language

## 🏗️ Infrastructure Design

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Layer                          │
│  (Web Apps, Mobile Apps, API Consumers)                     │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTPS/TLS
                     │
┌────────────────────▼────────────────────────────────────────┐
│                    API Gateway Layer                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  FastAPI Application (main.py)                        │  │
│  │  - Request Routing                                   │  │
│  │  - Authentication Middleware                         │  │
│  │  - Rate Limiting                                     │  │
│  │  - CORS Handling                                     │  │
│  │  - Security Headers                                 │  │
│  │  - Request Logging                                   │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
┌───────▼────────┐      ┌─────────▼──────────┐
│  Connection     │      │   Swagger UI       │
│  Pool Manager   │      │   Documentation    │
│  (psycopg2)     │      │   (/docs, /redoc)  │
└───────┬────────┘      └────────────────────┘
        │
        │ SSL/TLS Connection
        │
┌───────▼─────────────────────────────────────┐
│         Supabase PostgreSQL Database         │
│  - running_articles table                    │
│  - SSL Required                              │
│  - Connection Pooling (1-10 connections)     │
└──────────────────────────────────────────────┘
```

### Infrastructure Components

#### 1. **Application Layer**
- **FastAPI Application**: Main API server handling HTTP requests
- **Uvicorn ASGI Server**: High-performance async server
- **Port**: 8000 (configurable)

#### 2. **Security Layer**
- **API Key Authentication**: Header or query parameter based
- **Rate Limiting**: Per-IP address rate limiting
- **CORS Middleware**: Configurable cross-origin resource sharing
- **Security Headers**: XSS protection, HSTS, CSP, Frame options
- **Trusted Host**: Production host validation

#### 3. **Database Layer**
- **Connection Pooling**: psycopg2 SimpleConnectionPool
  - Min connections: 1
  - Max connections: 10
  - SSL Mode: Required
- **Query Optimization**: Parameterized queries (SQL injection prevention)

#### 4. **Documentation Layer**
- **Swagger UI**: Interactive API documentation (`/docs`)
- **ReDoc**: Alternative API documentation (`/redoc`)
- **OpenAPI Schema**: JSON schema endpoint (`/openapi.json`)
- **Production Protection**: API key required in production mode

#### 5. **Monitoring & Logging**
- **Request Logging**: All requests logged with IP, method, path, status, timing
- **Error Logging**: Comprehensive error tracking with stack traces
- **Health Check**: Database connectivity monitoring (`/health`)

### Container Architecture

```
┌─────────────────────────────────────────┐
│         Docker Container                 │
│  ┌───────────────────────────────────┐  │
│  │  Python 3.12 Runtime              │  │
│  │  ┌─────────────────────────────┐  │  │
│  │  │  FastAPI Application        │  │  │
│  │  │  - main.py                  │  │  │
│  │  │  - Port 8000                │  │  │
│  │  └─────────────────────────────┘  │  │
│  │  ┌─────────────────────────────┐  │  │
│  │  │  Dependencies               │  │  │
│  │  │  - fastapi                  │  │  │
│  │  │  - uvicorn                  │  │  │
│  │  │  - psycopg2-binary          │  │  │
│  │  │  - slowapi                  │  │  │
│  │  └─────────────────────────────┘  │  │
│  └───────────────────────────────────┘  │
│  ┌───────────────────────────────────┐  │
│  │  Environment Variables (.env)     │  │
│  │  - Database credentials            │  │
│  │  - API keys                       │  │
│  │  - Configuration                  │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
         │
         │ Network
         │
┌────────▼────────────────────────────────┐
│    Supabase PostgreSQL (External)       │
└─────────────────────────────────────────┘
```

## ✨ Features

### Core Features
- ✅ **RESTful API** - Standard HTTP methods and status codes
- ✅ **Article Retrieval** - Get today's articles or all articles with pagination
- ✅ **Pagination Support** - Efficient data retrieval for large datasets
- ✅ **Health Monitoring** - Database connectivity checks

### Security Features
- 🔐 **API Key Authentication** - Secure endpoint access
- 🛡️ **Rate Limiting** - Prevent abuse (10-20 requests/minute)
- 🔒 **SQL Injection Prevention** - Parameterized queries
- 🚫 **CORS Protection** - Configurable origin restrictions
- 📋 **Security Headers** - XSS, HSTS, CSP protection
- 🔍 **Request Logging** - Audit trail for all requests
- 🎯 **Production Mode** - Enhanced security for production

### Developer Experience
- 📚 **Interactive Documentation** - Swagger UI and ReDoc
- 🧪 **Easy Testing** - Built-in API testing interface
- 📝 **Type Validation** - Pydantic models for request/response
- 🐛 **Error Handling** - Comprehensive error messages
- 📊 **Request Tracking** - Detailed logging and monitoring

## 🔒 Security Features

### Authentication
- **API Key**: Required for all protected endpoints
- **Methods**: 
  - Header: `X-API-Key: your-api-key`
  - Query Parameter: `?api_key=your-api-key`

### Rate Limiting
- **Today Articles**: 10 requests/minute per IP
- **All Articles**: 20 requests/minute per IP
- **Health Check**: No rate limit

### Security Headers
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY` (SAMEORIGIN for docs)
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000`
- `Content-Security-Policy: default-src 'self'`

### Production Security
- Swagger UI protected with API key in production
- Trusted host validation
- Enhanced error handling (no internal details exposed)
- SSL/TLS required for database connections

## 📡 API Endpoints

### Health Check
```
GET /health
```
- **Authentication**: Not required
- **Description**: Check API and database connectivity
- **Response**: `{"status": "healthy", "database": "connected", "timestamp": "..."}`

### Root
```
GET /
```
- **Authentication**: Not required
- **Description**: API information and version
- **Response**: API metadata

### Get Today's Articles
```
GET /today-articles
```
- **Authentication**: Required (API Key)
- **Rate Limit**: 10 requests/minute
- **Description**: Retrieve all articles created today
- **Response**: 
```json
{
  "today_articles": [
    {
      "title": "Article Title",
      "content": "Article content",
      "created_at": "2024-01-01T12:00:00"
    }
  ],
  "count": 1
}
```

### Get All Articles
```
GET /all-articles?page=1&limit=50
```
- **Authentication**: Required (API Key)
- **Rate Limit**: 20 requests/minute
- **Parameters**:
  - `page` (int, default: 1, min: 1): Page number
  - `limit` (int, default: 50, max: 100): Items per page
- **Description**: Retrieve all articles with pagination
- **Response**:
```json
{
  "articles": [...],
  "count": 50,
  "page": 1,
  "limit": 50
}
```

### Documentation
```
GET /docs          # Swagger UI (protected in production)
GET /redoc         # ReDoc (protected in production)
GET /openapi.json  # OpenAPI schema (protected in production)
```

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Supabase PostgreSQL database credentials
- Python 3.12+ (for local development)

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd supabase_conn

# Create .env file
cp .env.example .env
```

### 2. Configure Environment Variables

Edit `.env` file:

```env
# Database Configuration
user=your_supabase_user
password=your_supabase_password
host=db.your-project.supabase.co
port=5432
dbname=postgres

# Security Configuration
API_KEY=your-secret-api-key-here
ENVIRONMENT=development

# Host Configuration
ALLOWED_HOSTS=localhost,127.0.0.1,yourdomain.com
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com

# Documentation
ENABLE_DOCS=true
```

### 3. Generate API Key (Optional)

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 4. Run with Docker Compose

```bash
# Build and start container
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop container
docker-compose down
```

### 5. Run Locally (Development)

```bash
# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Access API

- **API**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `user` | Database username | - | ✅ |
| `password` | Database password | - | ✅ |
| `host` | Database host | - | ✅ |
| `port` | Database port | - | ✅ |
| `dbname` | Database name | - | ✅ |
| `API_KEY` | API authentication key | Auto-generated | ⚠️ |
| `ENVIRONMENT` | Environment mode (development/production) | - | ⚠️ |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `*` | ❌ |
| `CORS_ORIGINS` | Comma-separated CORS origins | `*` | ❌ |
| `ENABLE_DOCS` | Enable Swagger UI | `true` | ❌ |

### Production Configuration

For production deployment:

```env
ENVIRONMENT=production
ENABLE_DOCS=true  # Docs protected with API key
ALLOWED_HOSTS=yourdomain.com,api.yourdomain.com
CORS_ORIGINS=https://yourdomain.com
```

## 🐳 Deployment

### Docker Deployment

```bash
# Build image
docker build -t supabase-api:latest .

# Run container
docker run -d \
  --name supabase-api \
  -p 8000:8000 \
  --env-file .env \
  supabase-api:latest
```

### Docker Compose Deployment

```bash
# Production deployment
docker-compose -f docker-compose.yml up -d

# With custom environment file
docker-compose --env-file .env.production up -d
```

### Production Considerations

1. **Use HTTPS**: Deploy behind reverse proxy (Nginx/Traefik)
2. **Set Strong API Key**: Use secure random key generation
3. **Monitor Logs**: Set up log aggregation (ELK, CloudWatch)
4. **Database Connection**: Use connection pooling limits
5. **Rate Limiting**: Adjust limits based on usage patterns
6. **Backup**: Regular database backups
7. **Monitoring**: Health check endpoints for monitoring tools

### Reverse Proxy Example (Nginx)

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 📊 Architecture Diagram

### Request Flow

```
Client Request
    │
    ├─► [Rate Limiter] ──► Check IP-based limits
    │
    ├─► [CORS Middleware] ──► Validate origin
    │
    ├─► [Trusted Host] ──► Validate host (production)
    │
    ├─► [Docs Protection] ──► Validate API key for docs (production)
    │
    ├─► [Security Headers] ──► Add security headers
    │
    ├─► [Request Logger] ──► Log request details
    │
    ├─► [API Endpoint] ──► Process request
    │       │
    │       ├─► [API Key Auth] ──► Verify authentication
    │       │
    │       ├─► [Input Validation] ──► Validate parameters
    │       │
    │       ├─► [Database Pool] ──► Get connection
    │       │
    │       ├─► [Query Execution] ──► Execute SQL
    │       │
    │       └─► [Response] ──► Return data
    │
    └─► [Response Logger] ──► Log response
```

### Database Connection Pool Flow

```
Application Request
    │
    ├─► [Connection Pool] ──► Check available connections
    │       │
    │       ├─► Available? ──► Use existing connection
    │       │
    │       ├─► Under max? ──► Create new connection
    │       │
    │       └─► At max? ──► Wait for available connection
    │
    ├─► [Execute Query] ──► Parameterized SQL
    │
    ├─► [Return Connection] ──► Back to pool
    │
    └─► [Return Response] ──► To client
```

## 📝 Usage Examples

### Using cURL

```bash
# Health check (no auth)
curl http://localhost:8000/health

# Get today's articles (with API key header)
curl -H "X-API-Key: your-api-key" \
  http://localhost:8000/today-articles

# Get all articles with pagination (query parameter)
curl "http://localhost:8000/all-articles?page=1&limit=10&api_key=your-api-key"

# Access Swagger UI in production
curl "http://yourdomain.com/docs?api_key=your-api-key"
```

### Using Python

```python
import requests

API_KEY = "your-api-key"
BASE_URL = "http://localhost:8000"

headers = {"X-API-Key": API_KEY}

# Get today's articles
response = requests.get(
    f"{BASE_URL}/today-articles",
    headers=headers
)
print(response.json())

# Get all articles with pagination
response = requests.get(
    f"{BASE_URL}/all-articles",
    headers=headers,
    params={"page": 1, "limit": 20}
)
print(response.json())
```

### Using JavaScript/TypeScript

```javascript
const API_KEY = 'your-api-key';
const BASE_URL = 'http://localhost:8000';

// Get today's articles
fetch(`${BASE_URL}/today-articles`, {
  headers: {
    'X-API-Key': API_KEY
  }
})
  .then(res => res.json())
  .then(data => console.log(data));

// Get all articles
fetch(`${BASE_URL}/all-articles?page=1&limit=20`, {
  headers: {
    'X-API-Key': API_KEY
  }
})
  .then(res => res.json())
  .then(data => console.log(data));
```

## 🔧 Troubleshooting

### Common Issues

**Database Connection Failed**
- Verify database credentials in `.env`
- Check network connectivity to Supabase
- Ensure SSL is enabled

**API Key Authentication Failed**
- Verify API key matches `.env` file
- Check if using correct header name (`X-API-Key`)
- Ensure API key is not expired

**Rate Limit Exceeded**
- Wait for rate limit window to reset
- Check rate limit settings
- Consider increasing limits for production

**Swagger UI Not Accessible in Production**
- Add API key to URL: `/docs?api_key=your-key`
- Or use `X-API-Key` header
- Check `ENABLE_DOCS` environment variable

## 📄 License

MIT License

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Support

For support, email support@example.com or open an issue in the repository.

---

**Built with ❤️ using FastAPI and Supabase**
