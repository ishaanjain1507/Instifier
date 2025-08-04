# Instifier Backend Documentation

## Overview

Instifier is a comprehensive platform that connects businesses with content creators for collaboration opportunities. The backend is built using FastAPI, MongoDB, and includes features like user authentication, creator management, cart functionality, notifications, and admin controls.

## Table of Contents

1. [Architecture](#architecture)
2. [Setup and Installation](#setup-and-installation)
3. [Environment Variables](#environment-variables)
4. [Database Schema](#database-schema)
5. [API Endpoints](#api-endpoints)
6. [Authentication](#authentication)
7. [Notification System](#notification-system)
8. [Features](#features)
9. [Admin Panel](#admin-panel)
10. [Error Handling](#error-handling)
11. [Testing](#testing)

## Architecture

The Instifier backend follows a modular architecture:

```
├── main.py                    # FastAPI application entry point
├── requirements.txt           # Python dependencies
├── .env                      # Environment configuration
│
├── api/                      # API route handlers
│   ├── auth.py              # Authentication endpoints
│   ├── admin.py             # Admin management endpoints
│   ├── cart.py              # Shopping cart functionality
│   ├── endpoints.py         # General API endpoints
│   ├── image_proxy.py       # Image handling and proxying
│   ├── metrics.py           # Analytics and metrics
│   └── notifications.py     # Notification management
│
├── auth/                     # Authentication utilities
│   ├── dependencies.py      # Auth dependencies and middleware
│   └── utils.py             # JWT and password utilities
│
├── database/                 # Database configuration
│   └── mongo.py             # MongoDB connection and setup
│
├── services/                 # Business logic services
│   ├── notifications.py     # Email/WhatsApp notification service
│   ├── in_app_notifications.py # In-app notification system
│   └── weekly_metrics.py    # Analytics and reporting
│
└── scraper/                  # Instagram scraping functionality
    ├── core.py              # Main scraping logic
    ├── login.py             # Instagram authentication
    ├── snapshot.py          # Creator data extraction
    └── utils.py             # Utility functions
```

## Setup and Installation

### Prerequisites

- Python 3.8+
- MongoDB 4.0+
- Redis (optional, for caching)

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd instifier
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Start MongoDB:**
   ```bash
   # Using Docker
   docker run -d -p 27017:27017 mongo:latest
   
   # Or start your local MongoDB service
   mongod
   ```

5. **Run the application:**
   ```bash
   python main.py
   # or
   uvicorn main:app --reload
   ```

The API will be available at `http://localhost:8000`

## Environment Variables

Create a `.env` file in the root directory with the following variables:

```env
# Database Configuration
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=instifier

# JWT Configuration
SECRET_KEY=your-super-secret-jwt-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Google OAuth
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret

# Email Configuration (SMTP)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# WhatsApp Business API
WHATSAPP_ACCESS_TOKEN=your-whatsapp-access-token
WHATSAPP_PHONE_NUMBER_ID=your-phone-number-id

# Admin Configuration
ADMIN_EMAIL=admin@instifier.com
ADMIN_PHONE=+1234567890

# Instagram Scraping (Optional)
INSTAGRAM_USERNAME=your-instagram-username
INSTAGRAM_PASSWORD=your-instagram-password

# Environment
ENV=development
DEBUG=true
```

## Database Schema

### Collections

#### 1. Users Collection (`users`)
```javascript
{
  _id: ObjectId,
  email: String (unique),
  name: String,
  password_hash: String,
  is_admin: Boolean (default: false),
  google_id: String (optional),
  created_at: DateTime,
  updated_at: DateTime,
  last_login: DateTime,
  profile: {
    avatar_url: String,
    bio: String,
    company: String,
    website: String
  }
}
```

#### 2. Creators Collection (`creators`)
```javascript
{
  _id: ObjectId,
  username: String (unique),
  full_name: String,
  bio: String,
  followers_count: Number,
  following_count: Number,
  posts_count: Number,
  profile_pic_url: String,
  is_verified: Boolean,
  is_private: Boolean,
  category: String,
  engagement_rate: Number,
  average_likes: Number,
  average_comments: Number,
  hashtags: [String],
  recent_posts: [Object],
  contact_info: {
    email: String,
    website: String
  },
  pricing: {
    post: Number,
    story: Number,
    reel: Number
  },
  created_at: DateTime,
  updated_at: DateTime,
  last_scraped: DateTime
}
```

#### 3. Carts Collection (`carts`)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId,
  items: [{
    creator_id: ObjectId,
    option: String, // "collaborate", "hire", "shortlist"
    added_at: DateTime,
    notes: String
  }],
  created_at: DateTime,
  updated_at: DateTime
}
```

#### 4. Notifications Collection (`notifications`)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId, // null for admin notifications
  type: String, // "info", "success", "warning", "error"
  title: String,
  message: String,
  read: Boolean (default: false),
  action_url: String (optional),
  metadata: Object (optional),
  created_at: DateTime,
  expires_at: DateTime (optional)
}
```

#### 5. Orders Collection (`orders`)
```javascript
{
  _id: ObjectId,
  user_id: ObjectId,
  items: [{
    creator_id: ObjectId,
    option: String,
    price: Number,
    notes: String
  }],
  status: String, // "pending", "confirmed", "completed", "cancelled"
  total_amount: Number,
  created_at: DateTime,
  updated_at: DateTime
}
```

## API Endpoints

### Authentication Endpoints (`/auth`)

#### POST `/auth/signup`
Register a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword",
  "name": "John Doe"
}
```

**Response:**
```json
{
  "message": "User created successfully",
  "user": {
    "id": "user_id",
    "email": "user@example.com",
    "name": "John Doe"
  }
}
```

#### POST `/auth/login`
Authenticate user and get access token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword"
}
```

**Response:**
```json
{
  "access_token": "jwt_token_here",
  "token_type": "bearer",
  "user": {
    "id": "user_id",
    "email": "user@example.com",
    "name": "John Doe",
    "is_admin": false
  }
}
```

#### POST `/auth/google`
Authenticate using Google OAuth.

**Request Body:**
```json
{
  "token": "google_oauth_token"
}
```

**Response:**
```json
{
  "access_token": "jwt_token_here",
  "token_type": "bearer",
  "user": {
    "id": "user_id",
    "email": "user@example.com",
    "name": "John Doe",
    "google_id": "google_user_id"
  }
}
```

#### GET `/auth/me`
Get current user information.

**Headers:**
```
Authorization: Bearer jwt_token_here
```

**Response:**
```json
{
  "id": "user_id",
  "email": "user@example.com",
  "name": "John Doe",
  "is_admin": false,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Creator Endpoints

#### GET `/creators`
Get list of creators with optional filtering.

**Query Parameters:**
- `skip`: Number of creators to skip (pagination)
- `limit`: Maximum number of creators to return
- `category`: Filter by creator category
- `min_followers`: Minimum follower count
- `max_followers`: Maximum follower count
- `verified_only`: Only verified creators (true/false)

**Response:**
```json
{
  "creators": [
    {
      "id": "creator_id",
      "username": "influencer123",
      "full_name": "Influencer Name",
      "bio": "Content creator and lifestyle blogger",
      "followers_count": 50000,
      "profile_pic_url": "https://...",
      "is_verified": true,
      "category": "lifestyle",
      "engagement_rate": 3.5
    }
  ],
  "total": 100,
  "skip": 0,
  "limit": 20
}
```

#### GET `/creators/{creator_id}`
Get detailed information about a specific creator.

**Response:**
```json
{
  "id": "creator_id",
  "username": "influencer123",
  "full_name": "Influencer Name",
  "bio": "Content creator and lifestyle blogger",
  "followers_count": 50000,
  "following_count": 1000,
  "posts_count": 500,
  "profile_pic_url": "https://...",
  "is_verified": true,
  "category": "lifestyle",
  "engagement_rate": 3.5,
  "average_likes": 1500,
  "average_comments": 100,
  "recent_posts": [...],
  "hashtags": ["#lifestyle", "#fashion"],
  "pricing": {
    "post": 500,
    "story": 200,
    "reel": 800
  }
}
```

### Cart Endpoints (`/cart`)

#### GET `/cart`
Get current user's cart contents.

**Headers:**
```
Authorization: Bearer jwt_token_here
```

**Response:**
```json
{
  "items": [
    {
      "creator": {
        "id": "creator_id",
        "username": "influencer123",
        "full_name": "Influencer Name",
        "profile_pic_url": "https://..."
      },
      "option": "collaborate",
      "added_at": "2024-01-01T00:00:00Z",
      "notes": "Interested in lifestyle collaboration"
    }
  ],
  "total_items": 1
}
```

#### POST `/cart/add`
Add creator to cart.

**Request Body:**
```json
{
  "creator_id": "creator_id",
  "option": "collaborate", // "collaborate", "hire", "shortlist"
  "notes": "Interested in lifestyle collaboration"
}
```

**Response:**
```json
{
  "message": "Creator added to cart successfully"
}
```

#### DELETE `/cart/remove/{creator_id}`
Remove creator from cart.

**Response:**
```json
{
  "message": "Creator removed from cart successfully"
}
```

### Notification Endpoints (`/notifications`)

#### GET `/notifications`
Get user's notifications.

**Query Parameters:**
- `skip`: Pagination offset
- `limit`: Maximum number of notifications
- `unread_only`: Only unread notifications (true/false)

**Response:**
```json
{
  "notifications": [
    {
      "id": "notification_id",
      "type": "info",
      "title": "New Creator Added",
      "message": "A new creator has been added to your recommendations",
      "read": false,
      "created_at": "2024-01-01T00:00:00Z",
      "action_url": "/creators/new_creator_id"
    }
  ],
  "total": 10,
  "unread_count": 3
}
```

#### PUT `/notifications/{notification_id}/read`
Mark notification as read.

**Response:**
```json
{
  "message": "Notification marked as read"
}
```

#### DELETE `/notifications/{notification_id}`
Delete notification.

**Response:**
```json
{
  "message": "Notification deleted successfully"
}
```

### Admin Endpoints (`/admin`)

#### GET `/admin/users`
Get list of all users (admin only).

**Headers:**
```
Authorization: Bearer admin_jwt_token
```

**Response:**
```json
{
  "users": [
    {
      "id": "user_id",
      "email": "user@example.com",
      "name": "John Doe",
      "is_admin": false,
      "created_at": "2024-01-01T00:00:00Z",
      "last_login": "2024-01-02T00:00:00Z"
    }
  ],
  "total": 50
}
```

#### POST `/admin/creators`
Add new creator manually (admin only).

**Request Body:**
```json
{
  "username": "new_influencer",
  "full_name": "New Influencer",
  "bio": "Amazing content creator",
  "followers_count": 10000,
  "category": "fashion"
}
```

#### PUT `/admin/creators/{creator_id}`
Update creator information (admin only).

#### DELETE `/admin/creators/{creator_id}`
Delete creator (admin only).

### Metrics Endpoints (`/metrics`)

#### GET `/metrics/dashboard`
Get dashboard statistics.

**Response:**
```json
{
  "total_users": 100,
  "total_creators": 500,
  "active_carts": 25,
  "recent_signups": 10,
  "popular_categories": [
    {"category": "lifestyle", "count": 150},
    {"category": "fashion", "count": 120}
  ]
}
```

## Authentication

The API uses JWT (JSON Web Tokens) for authentication. Here's how it works:

### 1. User Registration/Login
- User provides email and password
- Server validates credentials
- Server generates JWT token with user information
- Token is returned to client

### 2. Google OAuth
- User clicks "Sign in with Google"
- Google returns OAuth token
- Server validates token with Google
- Server creates or finds user account
- Server generates JWT token

### 3. Token Usage
- Client includes token in Authorization header: `Bearer <token>`
- Server validates token on protected routes
- Token contains user ID and expiration time

### 4. Token Refresh
- Tokens expire after 30 minutes (configurable)
- Client should handle token expiration
- User needs to re-authenticate when token expires

## Notification System

The platform includes a comprehensive notification system with multiple channels:

### 1. Email Notifications
- **Service**: SMTP (Gmail, Outlook, etc.)
- **Triggers**: User registration, cart updates, admin alerts
- **Templates**: HTML email templates with company branding
- **Configuration**: Set up in environment variables

### 2. WhatsApp Business Notifications
- **Service**: WhatsApp Business API
- **Purpose**: Instant admin alerts for important events
- **Messages**: New user registrations, order placements
- **Setup**: Requires WhatsApp Business API access

### 3. In-App Notifications
- **Storage**: MongoDB notifications collection
- **Real-time**: WebSocket support (future enhancement)
- **Types**: Info, success, warning, error notifications
- **Management**: Users can mark as read/delete notifications

### Notification Service Usage

```python
from services.notifications import NotificationService
from services.in_app_notifications import InAppNotificationService

# Email/WhatsApp notifications
notification_service = NotificationService()
await notification_service.send_new_user_alert(user_email)

# In-app notifications
in_app_service = InAppNotificationService()
await in_app_service.create_notification(
    user_id="user_id",
    type="info",
    title="Welcome!",
    message="Welcome to Instifier platform"
)
```

## Features

### 1. Creator Discovery
- **Instagram Scraping**: Automated creator data collection
- **Filtering**: By followers, engagement, category, verification
- **Search**: Username and hashtag search functionality
- **Analytics**: Engagement rates, average likes/comments

### 2. Cart System
- **Options**: Collaborate, hire, or shortlist creators
- **Persistence**: Cart contents saved to database
- **Notes**: Add custom notes for each creator
- **Management**: Add/remove creators easily

### 3. User Management
- **Registration**: Email/password and Google OAuth
- **Profiles**: User information and preferences
- **Admin Roles**: Special permissions for platform management
- **Authentication**: Secure JWT-based authentication

### 4. Image Proxy
- **Purpose**: Serve Instagram images through our domain
- **Benefits**: Avoid CORS issues, image caching
- **Endpoint**: `/image-proxy?url=<instagram_image_url>`

### 5. Metrics and Analytics
- **User Analytics**: Registration trends, active users
- **Creator Analytics**: Popular categories, engagement stats
- **Platform Metrics**: Cart usage, search patterns

### 6. Admin Panel
- **User Management**: View, edit, delete users
- **Creator Management**: Add, update, remove creators
- **Notifications**: Send platform-wide announcements
- **Analytics**: Comprehensive platform statistics

## Admin Panel

### Access Control
- Admin access controlled by `is_admin` flag in user record
- JWT tokens include admin status
- Protected routes check admin permissions

### Admin Capabilities
1. **User Management**
   - View all registered users
   - Edit user information
   - Delete user accounts
   - Grant/revoke admin privileges

2. **Creator Management**
   - Add creators manually
   - Update creator information
   - Delete creators from platform
   - Trigger creator data refresh

3. **Notification Management**
   - Send platform-wide notifications
   - Configure notification settings
   - View notification delivery status

4. **Analytics Dashboard**
   - User registration trends
   - Creator engagement statistics
   - Platform usage metrics
   - Revenue tracking (future)

### Admin Endpoints Security
```python
from auth.dependencies import get_admin_user

@app.get("/admin/users")
async def get_users(admin: dict = Depends(get_admin_user)):
    # Only accessible by admin users
    pass
```

## Error Handling

The API implements comprehensive error handling:

### HTTP Status Codes
- `200`: Success
- `201`: Created
- `400`: Bad Request (validation errors)
- `401`: Unauthorized (authentication required)
- `403`: Forbidden (insufficient permissions)
- `404`: Not Found
- `422`: Unprocessable Entity (validation errors)
- `500`: Internal Server Error

### Error Response Format
```json
{
  "detail": "Error message describing what went wrong",
  "error_code": "SPECIFIC_ERROR_CODE",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### Common Error Scenarios
1. **Authentication Errors**
   - Invalid credentials
   - Expired tokens
   - Missing authorization header

2. **Validation Errors**
   - Invalid email format
   - Password too short
   - Required fields missing

3. **Business Logic Errors**
   - Creator already in cart
   - User not found
   - Insufficient permissions

### Error Logging
- All errors logged with stack traces
- Structured logging with timestamps
- Different log levels (DEBUG, INFO, WARNING, ERROR)

## Testing

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html
```

### Test Structure
```
tests/
├── test_auth.py          # Authentication tests
├── test_creators.py      # Creator endpoint tests
├── test_cart.py          # Cart functionality tests
├── test_notifications.py # Notification system tests
└── test_admin.py         # Admin panel tests
```

### Example Test
```python
import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
async def test_create_user():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/auth/signup", json={
            "email": "test@example.com",
            "password": "testpassword",
            "name": "Test User"
        })
    assert response.status_code == 200
    assert response.json()["message"] == "User created successfully"
```

## Performance Considerations

### Database Optimization
- **Indexes**: Created on frequently queried fields
- **Aggregation**: Used for complex queries and analytics
- **Connection Pooling**: Efficient database connections

### Caching
- **Image Caching**: Creator profile pictures cached
- **Query Caching**: Frequent queries cached in Redis
- **Response Caching**: API responses cached when appropriate

### Rate Limiting
- **API Rate Limits**: Prevent abuse and ensure fair usage
- **Scraping Limits**: Avoid Instagram rate limiting
- **Authentication Limits**: Prevent brute force attacks

## Deployment

### Docker Deployment
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Setup
- **Production**: Use environment variables for all secrets
- **SSL**: Enable HTTPS in production
- **Database**: Use MongoDB Atlas or dedicated MongoDB server
- **Monitoring**: Implement health checks and monitoring

### Scaling Considerations
- **Horizontal Scaling**: Multiple API server instances
- **Database Scaling**: MongoDB sharding for large datasets
- **Background Tasks**: Use Celery for long-running tasks
- **CDN**: Use CDN for static assets and images

## API Documentation

The API documentation is automatically generated using FastAPI's built-in OpenAPI support:

- **Swagger UI**: Available at `/docs`
- **ReDoc**: Available at `/redoc`
- **OpenAPI Schema**: Available at `/openapi.json`

These provide interactive documentation where you can test API endpoints directly from the browser.

## Security Best Practices

1. **Password Security**
   - Passwords hashed using bcrypt
   - Minimum password requirements enforced
   - No plain text password storage

2. **JWT Security**
   - Secure secret key configuration
   - Token expiration implemented
   - Refresh token strategy recommended

3. **Input Validation**
   - Pydantic models for request validation
   - SQL injection prevention
   - XSS protection

4. **CORS Configuration**
   - Proper CORS headers configured
   - Origin validation in production
   - Secure cookie settings

## Future Enhancements

1. **Real-time Features**
   - WebSocket support for live notifications
   - Real-time chat with creators
   - Live collaboration updates

2. **Advanced Analytics**
   - Creator performance tracking
   - ROI calculations for collaborations
   - Predictive analytics for creator success

3. **Payment Integration**
   - Stripe/PayPal integration
   - Subscription management
   - Revenue sharing features

4. **Mobile API**
   - Mobile-optimized endpoints
   - Push notification support
   - Offline functionality

5. **Machine Learning**
   - Creator recommendation system
   - Fraud detection
   - Content analysis and categorization

---

## Support and Contact

For technical support or questions about the Instifier backend:

- **Documentation**: This README and inline code comments
- **API Documentation**: Available at `/docs` when running the server
- **Issues**: Create issues in the project repository
- **Email**: Contact the development team

This documentation covers the core functionality of the Instifier backend. For specific implementation details, refer to the source code and inline comments.
