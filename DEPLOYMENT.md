# 🚀 Instifier Deployment Guide

This guide covers different deployment strategies for the Instifier application, from development setup to production deployment.

## 📋 Prerequisites

Before deploying, ensure you have:

- **Docker & Docker Compose** (for containerized deployment)
- **Node.js 18+** and **pnpm** (for frontend)
- **Python 3.8+** (for backend)
- **MongoDB** (local or cloud instance)
- **Domain name** (for production)
- **SSL certificates** (for HTTPS in production)

## 🛠️ Development Setup

### Quick Start

```bash
# Clone the repository
git clone https://github.com/ishaanjain1507/instifier.git
cd instifier

# Run the development setup script
./setup-dev.sh
```

### Manual Setup

1. **Backend Setup**:
   ```bash
   # Create virtual environment
   python3 -m venv .venv
   source .venv/bin/activate
   
   # Install dependencies
   pip install -r requirements.txt
   ```

2. **Frontend Setup**:
   ```bash
   cd frontend-instifier
   pnpm install
   ```

3. **Environment Configuration**:
   ```bash
   # Copy environment file
   cp .env.example .env
   
   # Edit .env with your configuration
   nano .env
   ```

4. **Start Services**:
   ```bash
   # Start MongoDB (if using Docker)
   docker-compose -f docker-compose.dev.yml up -d mongo
   
   # Start backend
   source .venv/bin/activate
   python main.py
   
   # Start frontend (in another terminal)
   cd frontend-instifier
   pnpm dev
   ```

### Development URLs

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 🐳 Docker Development

For a complete containerized development environment:

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up

# Or in detached mode
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Stop services
docker-compose -f docker-compose.dev.yml down
```

## 🌐 Production Deployment

### Pre-deployment Checklist

- [ ] Production MongoDB instance ready
- [ ] Domain name configured
- [ ] SSL certificates obtained
- [ ] Environment variables configured
- [ ] Email and WhatsApp credentials set up
- [ ] Google OAuth configured for production domain

### Automated Production Deployment

```bash
# 1. Configure production environment
cp .env.prod .env.prod.local
nano .env.prod.local  # Update with production values

# 2. Run deployment script
./deploy.sh
```

### Manual Production Deployment

1. **Prepare Environment**:
   ```bash
   # Copy and configure production environment
   cp .env.prod .env
   
   # Update with actual production values
   nano .env
   ```

2. **Deploy with Docker Compose**:
   ```bash
   # Build and start production services
   docker-compose up -d --build
   
   # Check service status
   docker-compose ps
   
   # View logs
   docker-compose logs -f
   ```

### Production Services

The production deployment includes:

- **API Server** (FastAPI) - Port 8000
- **Frontend** (Next.js) - Port 3000
- **MongoDB** - Port 27017
- **Redis** (caching) - Port 6379
- **Nginx** (reverse proxy) - Ports 80/443

## 🔧 Configuration

### Environment Variables

#### Core Configuration
```env
ENV=production
DEBUG=false
MONGO_URI=mongodb+srv://user:pass@cluster.mongodb.net/instifier
SECRET_KEY=your-super-secret-jwt-key
```

#### Authentication
```env
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

#### Notifications
```env
ADMIN_EMAIL=admin@instifier.com
EMAIL_USERNAME=noreply@instifier.com
EMAIL_PASSWORD=your-email-app-password
WHATSAPP_TOKEN=your-whatsapp-token
```

### Nginx Configuration

The included `nginx.conf` provides:
- Reverse proxy for API and frontend
- Rate limiting
- CORS headers
- SSL configuration (commented out)

To enable SSL, uncomment the SSL sections and add your certificates to the `ssl/` directory.

### Database Configuration

For production, use a managed MongoDB service like:
- **MongoDB Atlas** (recommended)
- **AWS DocumentDB**
- **Self-hosted MongoDB** with replica sets

## 📊 Monitoring & Maintenance

### Health Checks

- **API Health**: http://localhost:8000/health
- **Frontend Health**: http://localhost:3000

### Logs

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f api
docker-compose logs -f frontend
docker-compose logs -f mongo
```

### Database Backups

```bash
# MongoDB backup
docker exec instifier_mongo_1 mongodump --db instifier --out /backup

# Restore
docker exec instifier_mongo_1 mongorestore /backup/instifier
```

### Updates

```bash
# Pull latest changes
git pull origin main

# Rebuild and restart services
docker-compose up -d --build

# Clean up old images
docker image prune -f
```

## 🔐 Security Considerations

### Production Security Checklist

- [ ] Strong SECRET_KEY configured
- [ ] SSL certificates installed and configured
- [ ] Database access restricted
- [ ] Rate limiting enabled
- [ ] CORS properly configured
- [ ] Environment variables secured
- [ ] Regular security updates applied
- [ ] Monitoring and alerting set up

### SSL Configuration

1. **Obtain SSL certificates** (Let's Encrypt, CloudFlare, etc.)
2. **Place certificates** in the `ssl/` directory
3. **Uncomment SSL sections** in `nginx.conf`
4. **Restart nginx** service

## 🐛 Troubleshooting

### Common Issues

1. **Port Conflicts**:
   ```bash
   # Check what's using the port
   lsof -i :8000
   
   # Kill the process or change ports in docker-compose.yml
   ```

2. **Database Connection Issues**:
   ```bash
   # Check MongoDB container
   docker-compose logs mongo
   
   # Test connection
   docker exec -it instifier_mongo_1 mongo
   ```

3. **Image Build Failures**:
   ```bash
   # Clean Docker cache
   docker system prune -a
   
   # Rebuild without cache
   docker-compose build --no-cache
   ```

### Performance Optimization

1. **Enable Redis caching**
2. **Configure CDN for static assets**
3. **Optimize database queries**
4. **Enable gzip compression in Nginx**
5. **Set up horizontal scaling**

## 📞 Support

For deployment issues:

1. Check the logs first: `docker-compose logs -f`
2. Review the environment configuration
3. Ensure all required services are running
4. Check network connectivity between services

## 🔄 CI/CD Integration

The repository includes configurations for:
- **GitHub Actions** (coming soon)
- **Docker Hub** automated builds
- **Health checks** for zero-downtime deployments

---

## Quick Reference Commands

```bash
# Development
./setup-dev.sh                           # Setup development environment
docker-compose -f docker-compose.dev.yml up  # Start dev services

# Production
./deploy.sh                              # Deploy to production
docker-compose up -d                     # Start production services
docker-compose logs -f                   # View logs
docker-compose restart                   # Restart services
docker-compose down                      # Stop services

# Maintenance
docker system prune                      # Clean up Docker
git pull && docker-compose up -d --build # Update and restart
```
