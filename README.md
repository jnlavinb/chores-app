# Shared Tasks Manager (House Chores) 🚀

An intelligent assistant to organize household chores, reduce conflict, and bring harmony back to your home.

## Project Vision

This project is a smart web-based platform that helps families and roommates manage household chores collaboratively. The long-term vision is to create an "AI Chore Coach" that offers proactive advice and adapts to each household's unique lifestyle to improve routines and family dynamics.

---

## Architecture & Tech Stack 🛠️

This project is built as a **modular monolith** within a **monorepo**, clearly separating frontend and backend responsibilities.

* **Frontend**: Next.js (React & TypeScript)
* **Backend**: FastAPI (Python)
* **Database**: PostgreSQL
* **Development Environment**: Docker & Docker Compose
* **AI**: To be defined

---

## Getting Started (Local Development)

Follow these steps to set up the complete development environment on your local machine.

### Prerequisites

* [Docker](https://www.docker.com/get-started/) installed and running.
* Docker Compose (usually included with Docker Desktop).

### Installation Steps

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/naftalanga/chores-app
    cd chore-app
    ```

2.  **Create the environment variables file:**
    Create a file named `.env` in the project root and copy the contents from an `.env.example` file if available.

    ```env
    # PostgreSQL Credentials
    POSTGRES_USER=user
    POSTGRES_PASSWORD=password
    POSTGRES_DB=mydatabase

    # Backend Configuration
    DATABASE_URL=postgresql://user:password@db:5432/mydatabase

    # Frontend Configuration
    NEXT_PUBLIC_API_URL=http://localhost:8000
    ```

3.  **Launch the containers:**
    From the project root, run the following command. The first time may take a few minutes while the Docker images are being built.
    ```bash
    sudo docker compose up --build
    ```

4.  **Ready!**
    Once the services are running, you can access them at:
    * 🌐 **Frontend (Next.js):** `http://localhost:3000`
    * ⚙️ **Backend (FastAPI):** `http://localhost:8000`
