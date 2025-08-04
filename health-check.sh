#!/bin/bash

# Health Check Script for Instifier
# This script checks the health of all services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Check if a service is responding
check_service() {
    local url=$1
    local service_name=$2
    local timeout=${3:-10}
    
    if curl -f -s --max-time $timeout "$url" > /dev/null 2>&1; then
        print_success "$service_name is healthy"
        return 0
    else
        print_error "$service_name is not responding"
        return 1
    fi
}

# Check Docker containers
check_containers() {
    print_status "Checking Docker containers..."
    
    if ! command -v docker &> /dev/null; then
        print_warning "Docker not available, skipping container checks"
        return 0
    fi
    
    local containers=("api" "frontend" "mongo" "redis" "nginx")
    local all_healthy=true
    
    for container in "${containers[@]}"; do
        if docker-compose ps | grep -q "$container.*Up"; then
            print_success "$container container is running"
        else
            print_error "$container container is not running"
            all_healthy=false
        fi
    done
    
    if [ "$all_healthy" = true ]; then
        return 0
    else
        return 1
    fi
}

# Check API endpoints
check_api() {
    print_status "Checking API endpoints..."
    
    local base_url="http://localhost:8000"
    local healthy=true
    
    # Health endpoint
    if check_service "$base_url/health" "API Health"; then
        echo "  API is responding correctly"
    else
        healthy=false
    fi
    
    # Documentation endpoint
    if check_service "$base_url/docs" "API Documentation"; then
        echo "  API documentation is accessible"
    else
        print_warning "API documentation might not be accessible"
    fi
    
    # Check some core endpoints
    local endpoints=("/creators" "/auth/me")
    for endpoint in "${endpoints[@]}"; do
        if curl -f -s --max-time 5 "$base_url$endpoint" > /dev/null 2>&1; then
            echo "  Endpoint $endpoint is responding"
        else
            print_warning "Endpoint $endpoint might require authentication"
        fi
    done
    
    if [ "$healthy" = true ]; then
        return 0
    else
        return 1
    fi
}

# Check Frontend
check_frontend() {
    print_status "Checking Frontend..."
    
    local frontend_url="http://localhost:3000"
    
    if check_service "$frontend_url" "Frontend Application"; then
        echo "  Frontend is accessible"
        return 0
    else
        return 1
    fi
}

# Check Database
check_database() {
    print_status "Checking Database..."
    
    if command -v docker &> /dev/null && docker-compose ps | grep -q "mongo.*Up"; then
        # Try to connect to MongoDB
        if docker exec $(docker-compose ps -q mongo) mongo --eval "db.adminCommand('ismaster')" > /dev/null 2>&1; then
            print_success "MongoDB is accessible"
            return 0
        else
            print_error "MongoDB is not accessible"
            return 1
        fi
    else
        print_warning "Cannot check database (Docker not available or MongoDB not running in container)"
        return 0
    fi
}

# Check disk space
check_disk_space() {
    print_status "Checking disk space..."
    
    local usage=$(df / | awk 'NR==2 {print $5}' | sed 's/%//')
    
    if [ "$usage" -lt 80 ]; then
        print_success "Disk space is adequate ($usage% used)"
    elif [ "$usage" -lt 90 ]; then
        print_warning "Disk space is getting low ($usage% used)"
    else
        print_error "Disk space is critically low ($usage% used)"
        return 1
    fi
    
    return 0
}

# Check memory usage
check_memory() {
    print_status "Checking memory usage..."
    
    local mem_usage=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100}')
    
    if [ "$mem_usage" -lt 80 ]; then
        print_success "Memory usage is normal ($mem_usage% used)"
    elif [ "$mem_usage" -lt 90 ]; then
        print_warning "Memory usage is high ($mem_usage% used)"
    else
        print_error "Memory usage is critically high ($mem_usage% used)"
        return 1
    fi
    
    return 0
}

# Generate health report
generate_report() {
    local api_status=$1
    local frontend_status=$2
    local db_status=$3
    local containers_status=$4
    local disk_status=$5
    local memory_status=$6
    
    echo
    print_status "=== HEALTH CHECK SUMMARY ==="
    
    if [ $api_status -eq 0 ]; then
        print_success "API: Healthy"
    else
        print_error "API: Unhealthy"
    fi
    
    if [ $frontend_status -eq 0 ]; then
        print_success "Frontend: Healthy"
    else
        print_error "Frontend: Unhealthy"
    fi
    
    if [ $db_status -eq 0 ]; then
        print_success "Database: Healthy"
    else
        print_error "Database: Unhealthy"
    fi
    
    if [ $containers_status -eq 0 ]; then
        print_success "Containers: All Running"
    else
        print_error "Containers: Issues Detected"
    fi
    
    if [ $disk_status -eq 0 ]; then
        print_success "Disk Space: OK"
    else
        print_error "Disk Space: Warning"
    fi
    
    if [ $memory_status -eq 0 ]; then
        print_success "Memory: OK"
    else
        print_error "Memory: Warning"
    fi
    
    echo
    
    # Overall status
    local total_issues=$((! api_status + ! frontend_status + ! db_status + ! containers_status + ! disk_status + ! memory_status))
    
    if [ $total_issues -eq 0 ]; then
        print_success "🎉 All systems are healthy!"
        return 0
    elif [ $total_issues -le 2 ]; then
        print_warning "⚠️  Some issues detected, but system is mostly healthy"
        return 1
    else
        print_error "🚨 Multiple issues detected, immediate attention required"
        return 2
    fi
}

# Main health check
main() {
    echo "🏥 Instifier Health Check"
    echo "========================"
    echo
    
    # Run all checks
    check_containers; containers_status=$?
    check_api; api_status=$?
    check_frontend; frontend_status=$?
    check_database; db_status=$?
    check_disk_space; disk_status=$?
    check_memory; memory_status=$?
    
    # Generate report
    generate_report $api_status $frontend_status $db_status $containers_status $disk_status $memory_status
    return $?
}

# Run main function
main "$@"
