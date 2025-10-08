# Shared Tasks Manager (House Chores) 🚀

An intelligent assistant to organize household chores, reduce conflict, and bring harmony back to your home.

## Project Vision

This project is a smart web-based platform that helps families and roommates manage household chores collaboratively. The long-term vision is to create an "AI Chore Coach" that offers proactive advice and adapts to each household's unique lifestyle to improve routines and family dynamics.

---

## 🛠️ Architecture & Tech Stack

This project is built as a **modular monolith** within a **monorepo**, clearly separating frontend and backend responsibilities. It uses an Nginx reverse proxy to manage traffic.

* **Frontend**: Next.js (React & TypeScript)
* **Backend**: FastAPI (Python)
* **Database**: PostgreSQL
* **Migrations**: Alembic (Python)
* **Development Environment**: Docker & Docker Compose
* **Reverse Proxy**: Nginx
* **AI / Logic**: Custom layered architecture powered by **Anthropic's Claude 3 Haiku**

---

## 🧠 Conversational Logic Architecture

This project utilizes a layered conversational architecture to ensure efficiency, control costs, and provide a responsive user experience. Instead of calling an advanced LLM for every user message, requests are processed through a multi-step routing system.

The flow of a user's message is as follows:

```mermaid
graph TD
    A[User sends message] --> B{Layer 1: Is it a simple command?};
    B -- Yes --> C[Execute Rule-Based Action];
    B -- No --> D{Layer 2: Is it a DB query?};
    D -- Yes --> E[Query Database Directly];
    D -- No --> F[Intent Classifier Engine];
    F --> G{Is intent IN_SCOPE?};
    G -- No (OUT_OF_SCOPE) --> H[Return Pre-defined Response];
    G -- Yes --> I[Layer 3: Call Advanced LLM];
    I --> J[Process LLM response & update DB];
    C --> K[Format Response];
    E --> K;
    H --> Z[End];
    J --> K;
    K --> L[Send Response to User];
```
---

## 🎨 Sistema de Diseño y Flujo de Trabajo

Este proyecto utiliza **Tailwind CSS** para los estilos y **Shadcn/ui** como nuestra librería de componentes base. Esto nos permite construir una interfaz de usuario consistente y de alta calidad de manera eficiente.

### Flujo de Trabajo (Diseño a Código)

Para mantener la agilidad durante el desarrollo del MVP, seguimos un enfoque **"directo al código" (code-first)**.

1.  **Construcción Directa**: En lugar de crear mockups de alta fidelidad en herramientas como Figma, construimos nuevas interfaces y características directamente en el código utilizando los componentes pre-existentes de `shadcn/ui` y los nuestros personalizados que se encuentran en `frontend/app/components/ui/`.
2.  **Revisión en el Navegador**: El refinamiento visual y de UX se realiza directamente en el navegador durante el desarrollo y las revisiones de Pull Requests.

Este enfoque nos permite iterar rápidamente, asegurando que la funcionalidad y la experiencia de usuario evolucionen juntas.

## 🖥️ Getting Started (Local Development)

Follow these steps to set up the complete development environment on your local machine.

### Prerequisites

* Docker installed and running.
* Docker Compose (usually included with Docker Desktop).

### Installation Steps

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/naftalanga/chores-app](https://github.com/naftalanga/chores-app)
    cd chores-app
    ```

2.  **Create the environment variables file:**
    Create a file named `.env` in the project root. This file is used by `docker-compose.yml` to configure the services.

    ```env
    # PostgreSQL Credentials
    POSTGRES_USER=user
    POSTGRES_PASSWORD=password
    POSTGRES_DB=mydatabase

    # Backend Configuration
    DATABASE_URL=postgresql://user:password@db:5432/mydatabase

    ANTHROPIC_API_KEY="TBD"

    # Frontend Configuration for Reverse Proxy
    NEXT_PUBLIC_API_URL=/api
    ```

3.  **Launch the containers:**
    From the project root, run the following command. The first time may take a few minutes while the Docker images are being built.
    ```bash
    sudo docker-compose up --build
    ```
    The backend service will automatically run any pending database migrations on startup.

### Ready!

Once the services are running, you can access the entire application at a single address:

* 🌐 **Application URL:** `http://localhost`

The Nginx reverse proxy will automatically route traffic to the appropriate frontend or backend service.



### Generating Database Migrations

After making changes to your SQLAlchemy models in `backend/app/models.py`, you need to generate a new migration script.

1.  Make sure your containers are running (`sudo docker-compose up`).
2.  In a new terminal, run the following command to generate the migration script:
    ```bash
    # Replace 'chore-app-backend-1' with your actual backend container name if it's different
    sudo docker exec -it chore-app_backend_1 alembic revision --autogenerate -m "Your descriptive migration message"
    ```
3.  The new migration script will be created in `backend/alembic/versions/`. When you restart the containers, this migration will be applied automatically.

```bash
  Important Note: This project uses Alembic to manage database migrations.
  After pulling new changes with git pull, there may be new migration files.
  The docker-compose up --build command automatically runs any pending migrations when the backend service starts.
  Make sure to use it to keep your database schema in sync.
```

---

## 🧪 Testing

This project includes automated tests for both the frontend and backend to ensure code quality and prevent regressions.

### Backend Testing

The backend uses `pytest` for unit and integration testing.

1.  Make sure your Docker containers are running.
2.  Run all backend tests by executing the following command in your terminal:
    ```bash
    # Replace 'chore-app_backend_1' with your actual container name if it differs
    sudo docker exec -it chore-app_backend_1 pytest
    ```

### Frontend Testing

The frontend uses `Jest` and `React Testing Library` for component testing.

1.  Navigate to the frontend directory:
    ```bash
    cd frontend
    ```
2.  Run the tests in interactive "watch mode":
    ```bash
    npm test
    ```

