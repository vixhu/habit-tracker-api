
# Habit Tracker API

A RESTful backend for habit tracking, designed to help users build consistent routines, track daily progress, maintain streaks, and gain meaningful insights into their habits.

Built with FastAPI, with a focus on performance, maintainability, and developer experience.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=flat-square)
![Alembic](https://img.shields.io/badge/Alembic-333333?style=flat-square)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

## Overview

Habit Tracker API provides the backend infrastructure for a habit-tracking application. It handles habit management, daily completions, progress tracking, streak calculations, and dashboard analytics through a structured REST API.

The project is designed around modular architecture, separation of concerns, and maintainable backend development practices.

## Features

- Habit creation and management
- Daily habit completion tracking
- Habit completion history
- Streak calculation and tracking
- Progress monitoring
- Dashboard analytics
- RESTful API architecture
- Interactive API documentation
- Database schema migrations
- Environment-based configuration
- Automated testing

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Backend programming language |
| FastAPI | REST API framework |
| SQLAlchemy | Object-relational mapping |
| Alembic | Database migrations |
| Pydantic | Data validation and serialization |
| Pytest | Automated testing |
| Uvicorn | ASGI server |
| OpenAPI | API specification and documentation |
| Git & GitHub | Version control |

## Project Structure

```text
habit-tracker-api/
├── alembic/              # Database migrations
├── app/                  # Application modules
├── tests/                # Automated tests
├── .env.example          # Environment variable template
├── .gitignore
├── .python-version       # Python version configuration
├── alembic.ini           # Migration configuration
├── config.py             # Application configuration
├── database.py           # Database configuration
├── main.py               # Application entry point
├── pyproject.toml        # Project configuration
├── pytest.ini            # Test configuration
├── requirements.txt      # Project dependencies
└── README.md
```

## Architecture

The application follows a modular backend architecture that separates API handling, application logic, data validation, and database operations.

```mermaid
flowchart TD
    A[Client Application] --> B[FastAPI]
    B --> C[Application Logic]
    C --> D[SQLAlchemy ORM]
    D --> E[(Database)]
    F[Alembic] --> E
    G[Pytest] --> B
```

## Getting Started

### Prerequisites

- Python
- pip
- Git
- A configured database

### 1. Clone the repository

```bash
git clone https://github.com/vixhu/habit-tracker-api.git
cd habit-tracker-api
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate the virtual environment:

**Windows**

```bash
.venv\Scripts\activate
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

```bash
cp .env.example .env
```

Update the environment variables with your database credentials and application configuration.

Never commit your `.env` file or sensitive credentials to version control.

### 5. Run database migrations

```bash
alembic upgrade head
```

### 6. Start the application

```bash
uvicorn main:app --reload
```

The API will be available at:

http://localhost:8000

## API Documentation

FastAPI provides interactive API documentation through Swagger UI and ReDoc.

| Documentation | URL |
| --- | --- |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI Schema | http://localhost:8000/openapi.json |

## Database Migrations

Database schema changes are managed using Alembic.

Create a migration:

```bash
alembic revision --autogenerate -m "describe changes"
```

Apply migrations:

```bash
alembic upgrade head
```

Roll back the latest migration:

```bash
alembic downgrade -1
```

View migration history:

```bash
alembic history
```

## Testing

Run the automated test suite:

```bash
pytest
```

Run tests with detailed output:

```bash
pytest -v
```

## Development Principles

- Separation of concerns
- Modular application architecture
- Consistent API design
- Type-safe data validation
- Maintainable database schemas
- Secure configuration management
- Testable application logic

## Roadmap

- [ ] Advanced habit analytics
- [ ] Custom habit schedules
- [ ] Habit reminders
- [ ] Weekly and monthly reports
- [ ] Data export
- [ ] API rate limiting
- [ ] Docker support
- [ ] CI/CD automation
- [ ] Application monitoring

## Author

Developed and maintained by **Viswajith KS**.

[GitHub](https://github.com/vixhu)
