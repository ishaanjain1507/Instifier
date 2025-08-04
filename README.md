# Instifier

A comprehensive Instagram creator marketplace platform with automated notifications and admin management capabilities.

## 🚀 Features

- **Instagram Creator Scraping**: Automated profile data collection with advanced DOM parsing
- **Creator Marketplace**: Browse, filter, and discover Instagram creators
- **Shopping Cart**: Add creators to cart with different collaboration options
- **Order Management**: Complete order processing and tracking system
- **Admin Dashboard**: Comprehensive admin panel for managing creators, orders, and settings
- **🆕 Real-time Notifications**: Email and WhatsApp alerts for admin
- **Analytics Dashboard**: Weekly metrics and performance tracking
- **Google OAuth**: Seamless authentication integration
- **Image Caching**: Optimized image proxy system

## 📋 Quick Start

### Development Setup

```bash
# Clone the repository
git clone https://github.com/ishaanjain1507/instifier.git
cd instifier

# Run the automated setup script
./setup-dev.sh

# Or manual setup:
# 1. Backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Frontend
cd frontend-instifier
pnpm install

# 3. Environment
cp .env.example .env
# Edit .env with your configuration

# 4. Start services
python main.py  # Backend
pnpm dev        # Frontend (in another terminal)
```

### Production Deployment

```bash
# Quick production deployment
./deploy.sh

# Or with Docker Compose
docker-compose up -d --build
```

See [DEPLOYMENT.md](./DEPLOYMENT.md) for detailed deployment instructions.

## 🔔 Notification System

The platform includes an advanced notification system that automatically alerts administrators about:

- **New User Registrations**: Get notified when new users sign up
- **New Orders**: Instant alerts when customers place orders
- **Email & WhatsApp Support**: Dual-channel notification delivery
- **In-app Notifications**: Real-time notification center

### Quick Setup

1. Configure email notifications in `.env`:
```env
ADMIN_EMAIL="your-admin@email.com"
EMAIL_USERNAME="your-email@gmail.com"
EMAIL_PASSWORD="your-app-password"
```

2. (Optional) Set up WhatsApp Business API:
```env
WHATSAPP_TOKEN="your-token"
WHATSAPP_PHONE_ID="your-phone-id"
ADMIN_WHATSAPP_NUMBER="your-number"
```

3. Test notifications from the admin dashboard at `/admin/notifications`

For detailed setup instructions, see [NOTIFICATION_SETUP.md](./NOTIFICATION_SETUP.md)

## 🛠️ API Endpoints

### Authentication
- `POST /auth/signup` - Register new user (triggers notification)
- `POST /auth/login` - User login
- `POST /auth/google` - Google OAuth authentication
- `GET /auth/me` - Get current user info

### Creators
- `GET /creators/` - Filter and search creators
- `POST /creators/scrape/{username}` - Scrape Instagram profile
- `GET /creators/profile/{username}` - Get creator profile

### Shopping Cart
- `POST /cart/add` - Add items to cart
- `GET /cart/view` - View cart items
- `POST /cart/checkout` - Process checkout (triggers notification)
- `GET /cart/orders` - View order history

### Admin
- `GET /admin/creators` - Manage creators
- `GET /admin/orders` - View all orders
- `GET /admin/notification-status` - Check notification setup
- `POST /admin/test-notifications` - Test notification system
- `POST /admin/update-notification-settings` - Update notification settings

### Analytics
- `GET /metrics/weekly/{username}` - Get weekly creator metrics
- `GET /metrics/dashboard` - Dashboard statistics

### Notifications
- `GET /notifications/` - Get user notifications
- `PUT /notifications/{id}/read` - Mark notification as read
- `GET /notifications/count` - Get unread count

## 🌐 Deployment Options

### Docker Compose (Recommended)

```bash
# Development
docker-compose -f docker-compose.dev.yml up

# Production
docker-compose up -d --build
```

### Manual Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for comprehensive deployment instructions including:
- Production environment setup
- SSL configuration
- Database configuration
- Monitoring and maintenance

## 🏥 Health Monitoring

```bash
# Check system health
./health-check.sh

# Access health endpoints
curl http://localhost:8000/health
```

## 🧪 Testing

```bash
# Test notification system
python test_notifications.py

# Run health checks
./health-check.sh

# Test API endpoints
curl http://localhost:8000/docs
```

## 📁 Project Structure

```
instifier/
├── api/                    # FastAPI route handlers
├── auth/                   # Authentication utilities
├── database/               # MongoDB configuration
├── frontend-instifier/     # Next.js frontend application
├── scraper/               # Instagram scraping logic
├── services/              # Business logic services
├── static/                # Static files and cache
├── docker-compose.yml     # Production Docker setup
├── docker-compose.dev.yml # Development Docker setup
├── deploy.sh             # Production deployment script
├── setup-dev.sh          # Development setup script
├── health-check.sh       # System health monitoring
└── DEPLOYMENT.md         # Detailed deployment guide
```

## 🔧 Technologies

- **Backend**: FastAPI, MongoDB, Playwright
- **Frontend**: Next.js, TypeScript, Tailwind CSS, React
- **Authentication**: JWT, Google OAuth
- **Notifications**: SMTP (Email), WhatsApp Business API
- **Scraping**: Instagram API + DOM fallback
- **Deployment**: Docker, Docker Compose, Nginx
- **Monitoring**: Health checks, logging

## 📚 Documentation

- [Deployment Guide](./DEPLOYMENT.md) - Complete deployment instructions
- [Backend Documentation](./BACKEND_DOCUMENTATION.md) - API and backend details
- [Notification Setup](./NOTIFICATION_SETUP.md) - Notification configuration
- [Admin Guide](./ADMIN_NOTIFICATION_GUIDE.md) - Admin user guide

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**Quick Commands Reference:**

```bash
# Development
./setup-dev.sh                              # Setup development environment
docker-compose -f docker-compose.dev.yml up # Start development services

# Production
./deploy.sh                                  # Deploy to production
docker-compose up -d                         # Start production services

# Monitoring
./health-check.sh                           # Check system health
docker-compose logs -f                      # View logs

# Maintenance
git pull && docker-compose up -d --build    # Update and restart
docker system prune                         # Clean up Docker resources
```

