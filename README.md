
# IS601 Module 14 - Complete BREAD Calculator

## Author
Helena Kasunmu

## Project Overview

This project implements complete BREAD functionality for a secure
calculator application using FastAPI, PostgreSQL, SQLAlchemy,
Pydantic, Docker, and Playwright.

Users can register, log in, create calculations, view calculation
history, update calculations, and delete calculations. Each user
can only access their own calculations.

## BREAD Functionality

| Operation | Method | Endpoint |
|---|---|---|
| Browse | GET | /calculations |
| Read | GET | /calculations/{id} |
| Edit | PUT | /calculations/{id} |
| Add | POST | /calculations |
| Delete | DELETE | /calculations/{id} |

## Features

- User registration and login
- JWT authentication
- Secure password hashing
- User-specific calculation history
- Addition, subtraction, multiplication, and division
- Client-side and server-side validation
- Division-by-zero protection
- PostgreSQL database integration
- Automated Python and Playwright testing
- Docker containerization
- GitHub Actions CI/CD

## Technologies Used

- Python 3.11
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic
- HTML, CSS, and JavaScript
- Pytest
- Playwright
- Docker
- GitHub Actions

## Running the Application Locally

Clone the repository:

    git clone https://github.com/hkasunmu/IS601-Module-14.git
    cd IS601-Module-14

Create a .env file using .env.example as a reference.

Configure the following environment variables with secure values:

    POSTGRES_PASSWORD
    JWT_SECRET_KEY
    PGADMIN_DEFAULT_EMAIL
    PGADMIN_DEFAULT_PASSWORD

Do not commit the .env file to GitHub.

Start Docker Desktop and run:

    docker compose up -d --build

Verify the containers:

    docker compose ps

## Application Links

- Application: http://localhost:8002
- API Documentation: http://localhost:8002/docs
- Registration: http://localhost:8002/register.html
- Login: http://localhost:8002/login.html
- Calculator: http://localhost:8002/dashboard.html
- Health Check: http://localhost:8002/health
- pgAdmin: http://localhost:5052

## Running Automated Tests

Run the complete test suite:

    docker compose exec app python -m pytest -v

Run the Playwright tests:

    docker compose exec app python -m pytest tests/test_e2e.py -v

## Local Testing Results

- Python automated tests: 28 passed
- Playwright end-to-end tests: 9 passed
- Total: 37 passed
- Failed tests: 0

The tests cover BREAD functionality, authentication, input
validation, database persistence, unauthorized access, and
user-specific calculation isolation.

## CI/CD Pipeline

GitHub Actions is configured to build the Docker image, start
the application and PostgreSQL database, execute automated
tests, and publish the Docker image to Docker Hub after
successful testing.

GitHub Actions:
https://github.com/hkasunmu/IS601-Module-14/actions

## Docker Hub

https://hub.docker.com/r/YOUR_DOCKERHUB_USERNAME/is601-module14

## Conclusion

This project demonstrates how to build a secure, database-driven
calculator application with complete BREAD functionality,
automated testing, and CI/CD integration.
