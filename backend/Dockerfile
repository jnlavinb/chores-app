# backend/Dockerfile

# Usamos build-time arguments para pasar el UID y GID desde docker-compose
ARG UID=1000
ARG GID=1000

# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Re-declaramos los argumentos porque se resetean después de cada FROM
ARG UID
ARG GID

# Set the working directory in the container
WORKDIR /app

# --- NUEVO: Crear un usuario y grupo no-root ---
# Creamos un grupo llamado 'dev' con nuestro GID y un usuario 'dev' con nuestro UID.
# El flag -m crea un directorio home para este usuario en /home/dev.
RUN groupadd --gid $GID dev && useradd --uid $UID --gid $GID -m dev

# Copiamos los requirements ANTES de cambiar de usuario para temas de caché
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el resto de la aplicación
COPY ./app .

# --- NUEVO: Cambiar el propietario de los archivos de la app ---
# Le damos al nuevo usuario 'dev' la propiedad de la carpeta de la aplicación.
RUN chown -R dev:dev /app

# --- NUEVO: Cambiar al usuario no-root ---
# A partir de aquí, todos los comandos se ejecutarán como el usuario 'dev'.
USER dev

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application (sin cambios)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]