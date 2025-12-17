# 🌍 Opportunity Connect

> A platform connecting refugees with job opportunities, scholarships, training programs, and resources.

[![CI/CD](https://github.com/yourusername/opportunity-connect/actions/workflows/ci.yml/badge.svg)](https://github.com/yourusername/opportunity-connect/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-blue.svg)](https://www.typescriptlang.org/)

## 📋 Overview

Opportunity Connect aggregates opportunities from multiple sources and delivers personalized recommendations to refugees and newcomers. The platform includes:

- **Web Scraping**: Automated scraping of refugee-focused websites
- **ML Classification**: Intelligent categorization and relevance filtering
- **Personalized Recommendations**: Matching opportunities to user preferences
- **Email Notifications**: Daily/weekly opportunity digests
- **Analytics Dashboard**: Comprehensive engagement tracking

## 🏗️ Architecture

```
opportunity-connect/
├── backend/                 # Python Flask API
│   ├── app.py              # Main Flask application
│   ├── api_v2.py           # Extended REST API
│   ├── db.py               # Database operations (570+ lines)
│   ├── analytics.py        # Analytics engine (500+ lines)
│   ├── ml_classifier.py    # ML models (300+ lines)
│   ├── scheduler.py        # Background jobs (400+ lines)
│   ├── data_pipeline.py    # ETL pipeline (450+ lines)
│   ├── email_templates.py  # HTML email templates (400+ lines)
│   ├── tests/              # Test suite (600+ lines)
│   ├── notebooks/          # Jupyter notebooks
│   └── sql/                # SQL scripts (300+ lines)
├── src/                    # React frontend
├── scripts/                # Shell deployment scripts
├── .github/workflows/      # CI/CD pipelines
└── docker-compose.yml      # Container orchestration
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker (optional)

### Development Setup

```bash
# Clone repository
git clone https://github.com/yourusername/opportunity-connect.git
cd opportunity-connect

# Run setup script
chmod +x scripts/*.sh
./scripts/setup.sh
```

### Docker Setup

```bash
# Development
./scripts/deploy.sh dev

# Production
./scripts/deploy.sh prod
```

## 📚 API Documentation

### Endpoints Overview

#### Users API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v2/users` | List all users |
| GET | `/api/v2/users/:id` | Get user by ID |
| PATCH | `/api/v2/users/:id` | Update user |
| GET | `/api/v2/users/:id/recommendations` | Get personalized recommendations |

#### Opportunities API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v2/opportunities` | List opportunities |
| GET | `/api/v2/opportunities/search?q=` | Search opportunities |
| POST | `/api/v2/opportunities` | Create opportunity |
| POST | `/api/v2/opportunities/classify` | ML classification |

#### Analytics API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v2/analytics/dashboard` | Dashboard stats |
| GET | `/api/v2/analytics/report/weekly` | Weekly report |
| GET | `/api/v2/analytics/export` | Export data |

## 🤖 Machine Learning Features

- **Relevance Classifier**: Determines if content is relevant for refugees
- **Category Classifier**: Auto-categorizes into job, scholarship, training, etc.
- **Recommendation Engine**: Personalized opportunity ranking

## 📊 Analytics & Reporting

- User growth tracking
- Engagement metrics (clicks, applications)
- Email performance
- Source performance analysis

## 🗓️ Scheduled Jobs

| Job | Schedule | Description |
|-----|----------|-------------|
| Scrape Opportunities | Every 6 hours | Web scraping |
| Daily Emails | 9 AM | Send digests |
| Weekly Reports | Monday | Generate analytics |
| Data Cleanup | Sunday | Remove old data |

## 🧪 Testing

```bash
cd backend
pytest tests/ -v --cov=.
```

## 🐳 Docker

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f backend
```

## 📁 Database Schema

- `users` - User accounts
- `opportunities` - Scraped opportunities
- `user_opportunities` - Engagement tracking
- `email_log` - Email history
- `analytics_events` - Event tracking

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit changes
4. Open a Pull Request

## 📝 License

MIT License - see [LICENSE](LICENSE)

---

Made with ❤️ for refugees worldwide
