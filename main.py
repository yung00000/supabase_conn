import os
import logging
from datetime import date, datetime
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Security, Request, status, Query
from fastapi.security import APIKeyHeader, APIKeyQuery
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from psycopg2.pool import SimpleConnectionPool
from psycopg2 import OperationalError, DatabaseError
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from fastapi.openapi.utils import get_openapi
import secrets

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Environment variables with validation
DB_USER = os.getenv("user")
DB_PASSWORD = os.getenv("password")
DB_HOST = os.getenv("host")
DB_PORT = os.getenv("port")
DB_NAME = os.getenv("dbname")
API_KEY = os.getenv("API_KEY", secrets.token_urlsafe(32))  # Generate if not set
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "*").split(",")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

# Validate required environment variables
if not all([DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME]):
    raise ValueError("Missing required database environment variables")

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Swagger UI Configuration
ENABLE_DOCS = os.getenv("ENABLE_DOCS", "true").lower() == "true"
DOCS_URL = "/docs" if ENABLE_DOCS else None
REDOC_URL = "/redoc" if ENABLE_DOCS else None

# Create FastAPI app with enhanced Swagger UI configuration
app = FastAPI(
    title="Supabase API",
    description="""
    ## Secure API for accessing Supabase articles
    
    This API provides access to articles stored in Supabase database.
    
    ### Features:
    - 🔐 API Key Authentication
    - 📊 Rate Limiting
    - 📝 Pagination Support
    - 🔍 Full-text Search Capabilities
    
    ### Authentication:
    All endpoints require an API key. You can provide it via:
    - **Header**: `X-API-Key: your-api-key`
    - **Query Parameter**: `?api_key=your-api-key`
    
    Click the **Authorize** button above to set your API key for all requests.
    """,
    version="1.0.0",
    docs_url=DOCS_URL,
    redoc_url=REDOC_URL,
    openapi_url="/openapi.json" if ENABLE_DOCS else None,
    openapi_tags=[
        {
            "name": "Health",
            "description": "Health check and status endpoints"
        },
        {
            "name": "Articles",
            "description": "Operations related to articles"
        }
    ],
    contact={
        "name": "API Support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT",
    },
)

# Attach rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Custom OpenAPI schema for Swagger UI authentication
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # Add API Key security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "Enter your API key. You can also use query parameter: ?api_key=your-key"
        },
        "ApiKeyQuery": {
            "type": "apiKey",
            "in": "query",
            "name": "api_key",
            "description": "API key as query parameter"
        }
    }
    
    # Apply security to protected endpoints
    for path_data in openapi_schema["paths"].values():
        for operation in path_data.values():
            if isinstance(operation, dict) and "summary" in operation:
                # Skip health check and root endpoints
                if "health" not in str(operation.get("tags", [])) and "Health" not in str(operation.get("tags", [])):
                    operation["security"] = [
                        {"ApiKeyAuth": []},
                        {"ApiKeyQuery": []}
                    ]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    max_age=3600,
)

# Trusted Host Middleware (for production)
if os.getenv("ENVIRONMENT") == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=ALLOWED_HOSTS
    )

# Protect Swagger UI endpoints in production
@app.middleware("http")
async def protect_docs(request: Request, call_next):
    """
    Protect Swagger UI documentation endpoints with API key authentication in production.
    In development, docs are accessible without authentication.
    """
    # Only protect docs in production environment
    if os.getenv("ENVIRONMENT") == "production":
        # Check if accessing documentation endpoints
        if request.url.path in ["/docs", "/redoc", "/openapi.json"]:
            # Get API key from query parameter or header
            api_key = request.query_params.get("api_key") or request.headers.get("X-API-Key")
            
            # Validate API key
            if not api_key or api_key != API_KEY:
                logger.warning(
                    f"Unauthorized access attempt to {request.url.path} from {get_remote_address(request)}"
                )
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={
                        "error": "Unauthorized",
                        "message": "API key required to access documentation in production.",
                        "hint": "Add ?api_key=your-api-key to the URL or use X-API-Key header."
                    }
                )
    
    # Allow request to proceed
    return await call_next(request)

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    # Allow Swagger UI to be embedded if docs are enabled
    if ENABLE_DOCS and request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
    else:
        response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # Relax CSP for Swagger UI if docs are enabled
    if ENABLE_DOCS and request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        response.headers["Content-Security-Policy"] = "default-src 'self' 'unsafe-inline' 'unsafe-eval'"
    else:
        response.headers["Content-Security-Policy"] = "default-src 'self'"
    return response

# Request Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = datetime.now()
    response = await call_next(request)
    process_time = (datetime.now() - start_time).total_seconds()
    
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.3f}s - "
        f"IP: {get_remote_address(request)}"
    )
    return response

# Database connection pool with error handling
try:
    pool = SimpleConnectionPool(
        minconn=1,
        maxconn=10,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        sslmode="require"
    )
    logger.info("Database connection pool created successfully")
except Exception as e:
    logger.error(f"Failed to create database connection pool: {e}")
    raise

# API Key Authentication
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
api_key_query = APIKeyQuery(name="api_key", auto_error=False)

async def verify_api_key(
    header_key: Optional[str] = Security(api_key_header),
    query_key: Optional[str] = Security(api_key_query)
):
    """Verify API key from header or query parameter"""
    if not header_key and not query_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is missing. Provide it via X-API-Key header or api_key query parameter."
        )
    
    api_key = header_key or query_key
    
    if api_key != API_KEY:
        logger.warning(f"Invalid API key attempt from {get_remote_address}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    return api_key

# Pydantic Models for Validation
class ArticleResponse(BaseModel):
    title: str = Field(..., description="Article title")
    content: str = Field(..., description="Article content")
    created_at: Optional[str] = Field(None, description="Article creation date")

class TodayArticlesResponse(BaseModel):
    today_articles: list[ArticleResponse]
    count: int

class AllArticlesResponse(BaseModel):
    articles: list[ArticleResponse]
    count: int
    page: Optional[int] = None
    limit: Optional[int] = None

class ErrorResponse(BaseModel):
    error: str
    timestamp: str

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "An internal server error occurred",
            "timestamp": datetime.now().isoformat()
        }
    )

# Health check endpoint (no auth required)
@app.get(
    "/health",
    tags=["Health"],
    summary="Health Check",
    description="Check the health status of the API and database connection",
    response_description="Health status information"
)
async def health_check():
    """
    Health check endpoint to verify API and database connectivity.
    
    Returns:
    - **status**: Service status (healthy/unhealthy)
    - **database**: Database connection status
    - **timestamp**: Current server timestamp
    """
    try:
        conn = pool.getconn()
        conn.close()
        pool.putconn(conn)
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed"
        )

@app.get(
    "/",
    tags=["Health"],
    summary="Root Endpoint",
    description="Get API information and available endpoints"
)
async def root():
    """
    Root endpoint providing API information.
    
    Returns basic API information including version and documentation links.
    """
    return {
        "message": "Supabase FastAPI 服務已啟動",
        "version": "1.0.0",
        "docs": "/docs" if ENABLE_DOCS else "disabled",
        "redoc": "/redoc" if ENABLE_DOCS else "disabled",
        "openapi": "/openapi.json" if ENABLE_DOCS else "disabled"
    }

@app.get(
    "/today-articles",
    response_model=TodayArticlesResponse,
    tags=["Articles"],
    summary="Get Today's Articles",
    description="Retrieve all articles created today from the database",
    responses={
        200: {
            "description": "Successfully retrieved today's articles",
            "content": {
                "application/json": {
                    "example": {
                        "today_articles": [
                            {
                                "title": "Sample Article Title",
                                "content": "Sample article content",
                                "created_at": "2024-01-01T12:00:00"
                            }
                        ],
                        "count": 1
                    }
                }
            }
        },
        401: {"description": "Unauthorized - Invalid or missing API key"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Server Error"},
        503: {"description": "Service Unavailable - Database connection error"}
    }
)
@limiter.limit("10/minute")  # Rate limit: 10 requests per minute
async def get_today_articles(
    request: Request,
    api_key: str = Depends(verify_api_key)
):
    """
    Get today's articles from the database.
    
    This endpoint retrieves all articles that were created today, ordered by creation date (newest first).
    
    **Authentication Required**: Yes (API Key)
    
    **Rate Limit**: 10 requests per minute per IP address
    
    **Returns**:
    - List of articles created today
    - Total count of articles
    """
    conn = None
    cursor = None
    
    try:
        conn = pool.getconn()
        cursor = conn.cursor()
        
        today = date.today().isoformat()
        
        # Parameterized query to prevent SQL injection
        cursor.execute("""
            SELECT title, content, created_at::text
            FROM running_articles
            WHERE created_at::date = %s
            ORDER BY created_at DESC;
        """, (today,))
        
        rows = cursor.fetchall()
        articles = [
            ArticleResponse(
                title=row[0],
                content=row[1],
                created_at=row[2] if len(row) > 2 else None
            )
            for row in rows
        ]
        
        return TodayArticlesResponse(
            today_articles=articles,
            count=len(articles)
        )
        
    except OperationalError as e:
        logger.error(f"Database operational error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection error"
        )
    except DatabaseError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database query error"
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_today_articles: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching articles"
        )
    finally:
        if cursor:
            cursor.close()
        if conn:
            pool.putconn(conn)

@app.get(
    "/all-articles",
    response_model=AllArticlesResponse,
    tags=["Articles"],
    summary="Get All Articles",
    description="Retrieve all articles from the database with pagination support",
    responses={
        200: {
            "description": "Successfully retrieved articles",
            "content": {
                "application/json": {
                    "example": {
                        "articles": [
                            {
                                "title": "Sample Article Title",
                                "content": "Sample article content",
                                "created_at": "2024-01-01T12:00:00"
                            }
                        ],
                        "count": 1,
                        "page": 1,
                        "limit": 50
                    }
                }
            }
        },
        400: {"description": "Bad Request - Invalid pagination parameters"},
        401: {"description": "Unauthorized - Invalid or missing API key"},
        429: {"description": "Too Many Requests - Rate limit exceeded"},
        500: {"description": "Internal Server Error"},
        503: {"description": "Service Unavailable - Database connection error"}
    }
)
@limiter.limit("20/minute")  # Rate limit: 20 requests per minute
async def get_all_articles(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (minimum: 1)", example=1),
    limit: int = Query(50, ge=1, le=100, description="Number of articles per page (1-100)", example=50),
    api_key: str = Depends(verify_api_key)
):
    """
    Get all articles from the database with pagination.
    
    This endpoint retrieves all articles from the database, ordered by creation date (newest first),
    with support for pagination to handle large datasets efficiently.
    
    **Authentication Required**: Yes (API Key)
    
    **Rate Limit**: 20 requests per minute per IP address
    
    **Parameters**:
    - **page**: Page number (default: 1, minimum: 1)
    - **limit**: Number of articles per page (default: 50, maximum: 100)
    
    **Returns**:
    - List of articles for the requested page
    - Total count of articles on the current page
    - Current page number
    - Limit per page
    """
    conn = None
    cursor = None
    
    # Validate pagination parameters
    if page < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page number must be greater than 0"
        )
    
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100"
        )
    
    try:
        conn = pool.getconn()
        cursor = conn.cursor()
        
        # Calculate offset
        offset = (page - 1) * limit
        
        # Get total count
        cursor.execute("SELECT COUNT(*) FROM running_articles;")
        total_count = cursor.fetchone()[0]
        
        # Get paginated articles
        cursor.execute("""
            SELECT title, content, created_at::text
            FROM running_articles
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s;
        """, (limit, offset))
        
        rows = cursor.fetchall()
        articles = [
            ArticleResponse(
                title=row[0],
                content=row[1],
                created_at=row[2] if len(row) > 2 else None
            )
            for row in rows
        ]
        
        return AllArticlesResponse(
            articles=articles,
            count=len(articles),
            page=page,
            limit=limit
        )
        
    except OperationalError as e:
        logger.error(f"Database operational error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection error"
        )
    except DatabaseError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database query error"
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_all_articles: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching articles"
        )
    finally:
        if cursor:
            cursor.close()
        if conn:
            pool.putconn(conn)

# 執行：uvicorn main:app --reload