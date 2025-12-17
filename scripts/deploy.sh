#!/bin/bash
# ============================================
# Opportunity Connect - Deployment Script
# Handles deployment to various environments
# ============================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="opportunity-connect"
DOCKER_REGISTRY="${DOCKER_REGISTRY:-docker.io}"
DOCKER_IMAGE="${DOCKER_IMAGE:-opportunityconnect/backend}"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi
    
    log_success "All prerequisites met"
}

# Build Docker images
build_images() {
    log_info "Building Docker images..."
    
    # Build backend
    log_info "Building backend image..."
    docker build -t ${DOCKER_IMAGE}:latest -f backend/Dockerfile backend/
    
    # Tag with git hash
    GIT_HASH=$(git rev-parse --short HEAD 2>/dev/null || echo "dev")
    docker tag ${DOCKER_IMAGE}:latest ${DOCKER_IMAGE}:${GIT_HASH}
    
    log_success "Docker images built successfully"
}

# Run tests
run_tests() {
    log_info "Running tests..."
    
    cd backend
    
    # Create virtual environment if not exists
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    source venv/bin/activate
    pip install -r requirements.txt -q
    pip install pytest pytest-cov -q
    
    # Run tests
    pytest tests/ -v --cov=. --cov-report=term-missing
    
    deactivate
    cd ..
    
    log_success "All tests passed"
}

# Deploy to development
deploy_dev() {
    log_info "Deploying to development environment..."
    
    docker-compose --profile dev up -d --build
    
    log_success "Development environment is running"
    log_info "Backend: http://localhost:5000"
    log_info "Frontend: http://localhost:3000"
    log_info "Adminer: http://localhost:8080"
}

# Deploy to production
deploy_prod() {
    log_info "Deploying to production environment..."
    
    # Check for required environment variables
    if [ -z "$EMAIL_ADDRESS" ] || [ -z "$EMAIL_PASSWORD" ]; then
        log_warning "EMAIL_ADDRESS and EMAIL_PASSWORD not set"
    fi
    
    # Pull latest images
    docker-compose pull
    
    # Start services
    docker-compose --profile production up -d
    
    # Wait for health check
    log_info "Waiting for services to be healthy..."
    sleep 10
    
    # Check health
    if curl -s http://localhost:5000/health | grep -q "ok"; then
        log_success "Production deployment successful"
    else
        log_error "Health check failed"
        docker-compose logs backend
        exit 1
    fi
}

# Backup database
backup_database() {
    log_info "Creating database backup..."
    
    BACKUP_DIR="./backups"
    mkdir -p ${BACKUP_DIR}
    
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="${BACKUP_DIR}/opportunity_connect_${TIMESTAMP}.db"
    
    # Copy database from container
    docker cp opportunity-backend:/app/data/opportunity_connect.db ${BACKUP_FILE}
    
    # Compress backup
    gzip ${BACKUP_FILE}
    
    log_success "Backup created: ${BACKUP_FILE}.gz"
    
    # Cleanup old backups (keep last 7)
    ls -t ${BACKUP_DIR}/*.gz | tail -n +8 | xargs -r rm
}

# Restore database
restore_database() {
    if [ -z "$1" ]; then
        log_error "Please specify backup file"
        exit 1
    fi
    
    log_info "Restoring database from $1..."
    
    # Decompress if needed
    if [[ "$1" == *.gz ]]; then
        gunzip -k "$1"
        BACKUP_FILE="${1%.gz}"
    else
        BACKUP_FILE="$1"
    fi
    
    # Stop backend
    docker-compose stop backend
    
    # Copy database to container
    docker cp ${BACKUP_FILE} opportunity-backend:/app/data/opportunity_connect.db
    
    # Start backend
    docker-compose start backend
    
    log_success "Database restored successfully"
}

# Show logs
show_logs() {
    SERVICE=${1:-backend}
    docker-compose logs -f ${SERVICE}
}

# Cleanup
cleanup() {
    log_info "Cleaning up..."
    
    docker-compose down -v
    docker system prune -f
    
    log_success "Cleanup complete"
}

# Show status
show_status() {
    log_info "Current status:"
    docker-compose ps
    echo ""
    
    log_info "Resource usage:"
    docker stats --no-stream
}

# Show help
show_help() {
    echo "Opportunity Connect Deployment Script"
    echo ""
    echo "Usage: $0 <command>"
    echo ""
    echo "Commands:"
    echo "  build       Build Docker images"
    echo "  test        Run tests"
    echo "  dev         Deploy to development"
    echo "  prod        Deploy to production"
    echo "  backup      Backup database"
    echo "  restore     Restore database from backup"
    echo "  logs        Show logs (optionally specify service)"
    echo "  status      Show current status"
    echo "  cleanup     Clean up containers and images"
    echo "  help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 dev              # Start development environment"
    echo "  $0 logs backend     # Show backend logs"
    echo "  $0 backup           # Create database backup"
}

# Main
main() {
    check_prerequisites
    
    case "$1" in
        build)
            build_images
            ;;
        test)
            run_tests
            ;;
        dev)
            deploy_dev
            ;;
        prod)
            deploy_prod
            ;;
        backup)
            backup_database
            ;;
        restore)
            restore_database "$2"
            ;;
        logs)
            show_logs "$2"
            ;;
        status)
            show_status
            ;;
        cleanup)
            cleanup
            ;;
        help|*)
            show_help
            ;;
    esac
}

main "$@"
