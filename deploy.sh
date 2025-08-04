#!/bin/bash

# Production Deployment Script for Instifier
# This script deploys the application to a production environment

set -e  # Exit on any error

echo "🚀 Starting Instifier Production Deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker and Docker Compose are installed
check_dependencies() {
    print_status "Checking dependencies..."
    
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    print_success "Dependencies check passed"
}

# Check if production environment file exists
check_env_file() {
    print_status "Checking environment configuration..."
    
    if [ ! -f ".env.prod" ]; then
        print_error "Production environment file (.env.prod) not found!"
        print_status "Please copy .env.prod.example to .env.prod and configure it with production values."
        exit 1
    fi
    
    # Check if critical environment variables are set
    if grep -q "CHANGE-THIS-TO-A-STRONG-SECRET-KEY" .env.prod; then
        print_error "Please update the SECRET_KEY in .env.prod with a strong secret key!"
        exit 1
    fi
    
    print_success "Environment configuration check passed"
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p static/temp_images
    mkdir -p logs
    mkdir -p ssl
    
    print_success "Directories created"
}

# Build and start the application
deploy_application() {
    print_status "Building and starting the application..."
    
    # Copy production environment file
    cp .env.prod .env
    
    # Build and start services
    docker-compose -f docker-compose.yml down --remove-orphans
    docker-compose -f docker-compose.yml build --no-cache
    docker-compose -f docker-compose.yml up -d
    
    print_success "Application deployed and started"
}

# Check application health
check_health() {
    print_status "Checking application health..."
    
    # Wait for services to start
    sleep 30
    
    # Check API health
    if curl -f http://localhost:8000/health &> /dev/null; then
        print_success "API is healthy"
    else
        print_error "API health check failed"
        print_status "Checking logs..."
        docker-compose logs api
        exit 1
    fi
    
    # Check frontend
    if curl -f http://localhost:3000 &> /dev/null; then
        print_success "Frontend is accessible"
    else
        print_warning "Frontend might still be starting up"
    fi
}

# Display deployment information
show_deployment_info() {
    print_success "🎉 Deployment completed successfully!"
    echo
    print_status "Application URLs:"
    echo "  Frontend: http://localhost:3000"
    echo "  API: http://localhost:8000"
    echo "  API Documentation: http://localhost:8000/docs"
    echo
    print_status "Useful commands:"
    echo "  View logs: docker-compose logs -f"
    echo "  Stop application: docker-compose down"
    echo "  Restart application: docker-compose restart"
    echo "  View running containers: docker-compose ps"
    echo
    print_warning "Don't forget to:"
    echo "  1. Configure SSL certificates for HTTPS"
    echo "  2. Set up domain DNS records"
    echo "  3. Configure monitoring and backups"
    echo "  4. Review security settings"
}

# Main deployment flow
main() {
    echo "🚀 Instifier Production Deployment Script"
    echo "========================================="
    echo
    
    check_dependencies
    check_env_file
    create_directories
    deploy_application
    check_health
    show_deployment_info
}

# Run main function
main "$@"
