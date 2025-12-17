#!/bin/bash
# ============================================
# Opportunity Connect - Initial Setup Script
# Sets up the development environment
# ============================================

set -e

echo "Setting up Opportunity Connect..."
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check Python version
echo -e "${BLUE}Checking Python...${NC}"
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo "[OK] Python ${PYTHON_VERSION} found"
else
    echo "[ERROR] Python 3 is required"
    exit 1
fi

# Check Node.js version
echo -e "${BLUE}Checking Node.js...${NC}"
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    echo "[OK] Node.js ${NODE_VERSION} found"
else
    echo "[ERROR] Node.js is required"
    exit 1
fi

# Setup Backend
echo ""
echo -e "${BLUE}Setting up backend...${NC}"
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "[OK] Virtual environment created"
fi

# Activate and install dependencies
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "[OK] Python dependencies installed"

# Initialize database
python -c "from db import init_db; init_db()"
echo "[OK] Database initialized"

# Create .env if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "[OK] Created .env file (please update with your settings)"
fi

deactivate
cd ..

# Setup Frontend
echo ""
echo -e "${BLUE}Setting up frontend...${NC}"
npm install -q
echo "[OK] Node dependencies installed"

# Create .env if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "[OK] Created .env file"
fi

# Summary
echo ""
echo -e "${GREEN}[OK] Setup complete!${NC}"
echo ""
echo "To start development:"
echo "  Backend:  cd backend && source venv/bin/activate && python app.py"
echo "  Frontend: npm run dev"
echo ""
echo "Or use Docker:"
echo "  ./scripts/deploy.sh dev"
echo ""
