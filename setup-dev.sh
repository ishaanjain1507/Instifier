#!/bin/bash

# Development Setup Script for Instifier
# This script sets up the development environment

set -e  # Exit on any error

echo "🛠️ Setting up Instifier Development Environment..."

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

# Check if required tools are installed
check_dependencies() {
    print_status "Checking dependencies..."
    
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed. Please install Python 3.8 or higher."
        exit 1
    fi
    
    if ! command -v node &> /dev/null; then
        print_error "Node.js is not installed. Please install Node.js 18 or higher."
        exit 1
    fi
    
    if ! command -v pnpm &> /dev/null; then
        print_warning "pnpm is not installed. Installing pnpm..."
        npm install -g pnpm
    fi
    
    print_success "Dependencies check passed"
}

# Set up Python environment
setup_backend() {
    print_status "Setting up Python backend environment..."
    
    # Create virtual environment if it doesn't exist
    if [ ! -d ".venv" ]; then
        python3 -m venv .venv
    fi
    
    # Activate virtual environment and install dependencies
    source .venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    
    print_success "Backend environment setup completed"
}

# Set up Frontend environment
setup_frontend() {
    print_status "Setting up Frontend environment..."
    
    cd frontend-instifier
    
    # Install dependencies
    pnpm install
    
    cd ..
    
    print_success "Frontend environment setup completed"
}

# Create environment file if it doesn't exist
setup_env_file() {
    print_status "Setting up environment file..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_warning "Created .env file from .env.example"
            print_warning "Please update .env with your actual configuration values"
        else
            print_error ".env.example file not found. Please create .env manually."
        fi
    else
        print_status ".env file already exists"
    fi
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p static/temp_images
    mkdir -p logs
    
    print_success "Directories created"
}

# Start development servers
start_dev_servers() {
    print_status "Starting development servers..."
    
    # Start with Docker Compose for development
    if command -v docker-compose &> /dev/null; then
        print_status "Starting services with Docker Compose..."
        docker-compose -f docker-compose.dev.yml up -d mongo
        print_success "MongoDB started with Docker"
        
        print_status "To start the full development environment:"
        echo "  Backend: source .venv/bin/activate && python main.py"
        echo "  Frontend: cd frontend-instifier && pnpm dev"
        echo "  Or use: docker-compose -f docker-compose.dev.yml up"
    else
        print_warning "Docker Compose not available. Please start MongoDB manually."
        print_status "To start development servers:"
        echo "  Backend: source .venv/bin/activate && python main.py"
        echo "  Frontend: cd frontend-instifier && pnpm dev"
    fi
}

# Display setup information
show_setup_info() {
    print_success "🎉 Development environment setup completed!"
    echo
    print_status "Next steps:"
    echo "  1. Update .env with your configuration values"
    echo "  2. Start the backend: source .venv/bin/activate && python main.py"
    echo "  3. Start the frontend: cd frontend-instifier && pnpm dev"
    echo
    print_status "Development URLs:"
    echo "  Frontend: http://localhost:3000"
    echo "  Backend API: http://localhost:8000"
    echo "  API Documentation: http://localhost:8000/docs"
    echo
    print_status "Useful commands:"
    echo "  Backend tests: source .venv/bin/activate && python -m pytest"
    echo "  Frontend build: cd frontend-instifier && pnpm build"
    echo "  Full dev environment: docker-compose -f docker-compose.dev.yml up"
}

# Main setup flow
main() {
    echo "🛠️ Instifier Development Setup Script"
    echo "====================================="
    echo
    
    check_dependencies
    setup_backend
    setup_frontend
    setup_env_file
    create_directories
    start_dev_servers
    show_setup_info
}

# Run main function
main "$@"
