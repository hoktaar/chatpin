# Contributing to ChatPin

Thank you for your interest in contributing to ChatPin! This document provides guidelines and best practices for contributing to the project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Commit Messages](#commit-messages)
- [Architecture Overview](#architecture-overview)

## Code of Conduct

This project and everyone participating in it is governed by our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/YOUR-USERNAME/chatpin.git
   cd chatpin
   ```
3. **Add upstream remote**:
   ```bash
   git remote add upstream https://github.com/hoktaar/chatpin.git
   ```

## Development Setup

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose
- PostgreSQL (via Docker Compose)

### Local Development

```bash
# 1. Copy environment template
cp .env.example .env
# Edit .env with your values (see .env.example for required fields)

# 2. Start development stack
docker compose up -d --build

# 3. Verify health
curl -fsS http://127.0.0.1:5180/health
```

### Running Tests

```bash
# Backend tests
cd backend
pip install -r requirements.txt
pytest -v

# Frontend tests
cd frontend
npm ci
npm test
```

## Pull Request Process

1. **Create a feature branch** from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

2. **Make your changes** following the [coding standards](#coding-standards)

3. **Run tests and linting** locally before pushing

4. **Push to your fork** and create a Pull Request against `hoktaar/chatpin:main`

5. **Fill out the PR template** (if available) with:
   - Description of changes
   - Related issue number (if applicable)
   - Testing performed
   - Screenshots (for UI changes)

6. **Wait for review** — address any feedback

7. **Merge** — maintainers will merge after approval

### PR Requirements

- All CI checks must pass (lint, type-check, tests, docker build)
- Commits should be clean and logical
- No direct commits to `main` — always use PRs
- Keep PRs focused — one feature/fix per PR

## Coding Standards

### Python (Backend)

- **Formatter**: `ruff format` (or `black`)
- **Linter**: `ruff check`
- **Type hints**: Required for public functions
- **Imports**: Sorted with `isort` (via ruff)
- **Line length**: 100 characters

```bash
# Quick check
cd backend
ruff check .
ruff format --check .
```

### TypeScript/React (Frontend)

- **Formatter**: Prettier (via `npm run format`)
- **Linter**: ESLint (via `npm run lint`)
- **Type-checking**: `tsc --noEmit`

```bash
# Quick check
cd frontend
npm run lint
npm run format --check
```

### Git Commits

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Formatting, missing semicolons, etc.
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `perf`: Performance improvement
- `test`: Adding missing tests
- `chore`: Maintenance tasks

Examples:
```
feat(backend): add webhook deduplication for reward redemptions
fix(frontend): resolve overlay token expiry race condition
docs: update Twitch setup guide with new EventSub requirements
```

## Testing

### Backend

- Unit tests: `backend/tests/unit/`
- Integration tests: `backend/tests/integration/`
- Run with: `pytest -v --tb=short`

### Frontend

- Unit tests: `frontend/src/**/*.test.tsx`
- Run with: `npm test`

### E2E (future)

- Planned: Playwright tests for critical user flows

## Architecture Overview

```
chatpin/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/            # API routes (REST + WebSocket)
│   │   ├── core/           # Config, security, crypto
│   │   ├── db/             # SQLAlchemy models, session
│   │   ├── services/       # Business logic (Twitch, moderation, etc.)
│   │   └── main.py         # App entry point
│   ├── alembic/            # Database migrations
│   └── requirements.txt
├── frontend/                # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Page-level components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── services/       # API clients, WebSocket
│   │   └── types/          # Shared TypeScript types
│   └── package.json
├── docker-compose.yml       # Local dev stack
├── Dockerfile               # Production image
└── deploy-production.sh     # Unraid deployment script
```

### Key Concepts

- **Multi-tenant**: Each Twitch channel is a separate tenant
- **EventSub**: Real-time Twitch events via webhooks
- **Mock Mode**: `DEV_MOCK_TWITCH=true` for offline development
- **Overlay Tokens**: Signed JWTs for OBS browser source auth

## Questions?

Open a GitHub Discussion or issue — we're happy to help!