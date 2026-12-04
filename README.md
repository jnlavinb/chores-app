# Chores App: an AI assistant for shared household chores

A web app that helps families and roommates split household chores through a conversational assistant, with a dashboard that shows each person what they need to do today.

I built it as a side project to get hands-on with full-stack development and LLM-based products, working with AI coding assistants as part of the workflow and running it like a real product: user stories, technical tickets, pull requests and tests.

---

## What it does

- **Conversational onboarding:** a new household sets up its members and chores by chatting with the assistant instead of filling out forms.
- **Weekly planning:** the assistant proposes and adjusts a weekly plan of chores, including recurring ones.
- **"My tasks today" dashboard:** each member sees and checks off their tasks for the day.
- **Household invitations:** members are invited by email.

---

## Product decision: an LLM only when it's worth it

Calling an advanced LLM for every message is slow and expensive. Messages go through a layered router, and only the ones that truly need reasoning reach the model:

```mermaid
graph TD
    A[User sends message] --> B{Layer 1: Is it a simple command?};
    B -- Yes --> C[Execute rule-based action];
    B -- No --> D{Layer 2: Is it a DB query?};
    D -- Yes --> E[Query database directly];
    D -- No --> F[Intent classifier];
    F --> G{Is intent in scope?};
    G -- No --> H[Return predefined response];
    G -- Yes --> I[Layer 3: Call the LLM];
    I --> J[Process response and update DB];
    C --> K[Format response];
    E --> K;
    H --> Z[End];
    J --> K;
    K --> L[Send response to user];
```

Simple commands and data lookups are answered instantly at no model cost. A fast, cheap model classifies intent, and the LLM (Claude 3 Haiku) handles only in-scope requests that need it.

---

## How it was built

- **Product process:** work was planned as user stories (`HU-xx`) and technical tickets (`HT-xx`) with acceptance criteria, and shipped through 38 merged pull requests. `issues-export.json` holds the backlog.
- **Code-first design:** UI built directly with Tailwind CSS and shadcn/ui, iterating on working software instead of high-fidelity mockups.
- **Tests:** backend unit and integration tests with pytest (auth, chat, planning, onboarding, members, email) and frontend component tests with Jest and React Testing Library.

---

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js (React, TypeScript), Tailwind CSS, shadcn/ui, Zustand |
| Backend | FastAPI (Python), SQLAlchemy, Alembic |
| Database | PostgreSQL |
| AI | Anthropic API (Claude 3 Haiku) |
| Email | Resend |
| Infrastructure | Docker Compose, Nginx reverse proxy |

---

## Running it locally

**Prerequisites:** Docker and Docker Compose.

1. Clone the repository:
   ```bash
   git clone https://github.com/jnlavinb/chores-app
   cd chores-app
   ```

2. Create a `.env` file in the project root:
   ```env
   POSTGRES_USER=user
   POSTGRES_PASSWORD=password
   POSTGRES_DB=mydatabase
   DATABASE_URL=postgresql://user:password@db:5432/mydatabase

   ANTHROPIC_API_KEY=your_anthropic_key
   RESEND_API_KEY=your_resend_key
   SENDER_EMAIL=you@example.com

   NEXT_PUBLIC_API_URL=/api
   ```

3. Start the services:
   ```bash
   docker compose up --build
   ```
   Pending database migrations run automatically when the backend starts.

4. Open **http://localhost**. Nginx routes traffic to the frontend and the backend.

### Database migrations

After changing the models in `backend/app/models.py`, generate a migration with the containers running:

```bash
docker compose exec backend alembic revision --autogenerate -m "describe your change"
```

### Tests

```bash
# Backend
docker compose exec backend pytest

# Frontend
cd frontend && npm test
```

---

## Status

MVP built as a personal project. Not deployed to production.
