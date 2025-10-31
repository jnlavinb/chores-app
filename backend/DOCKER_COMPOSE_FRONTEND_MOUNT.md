# Cómo Montar el Frontend en el Contenedor del Backend

## Cambios Necesarios en docker-compose.yml

Para que el frontend esté accesible desde el contenedor del backend, necesitas agregar un volumen al servicio del backend.

### Ejemplo de Configuración

Busca el servicio del backend en tu `docker-compose.yml` y agrega un volumen para el frontend:

```yaml
services:
  backend:
    # ... otras configuraciones ...
    volumes:
      - ./backend:/app  # Ya existe (monta el backend)
      - ./frontend:/frontend  # ✅ AGREGAR ESTA LÍNEA
      # ... otros volúmenes ...
```

### Pasos

1. **Abre el archivo `docker-compose.yml`** en la raíz del proyecto (CHORE-APP/)

2. **Encuentra el servicio `backend`** y busca la sección `volumes:`

3. **Agrega esta línea**:
   ```yaml
   - ./frontend:/frontend
   ```

4. **Reinicia el contenedor**:
   ```bash
   docker-compose restart backend
   # O si necesitas reconstruir:
   docker-compose up -d --build backend
   ```

### Ejemplo Completo

```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    volumes:
      - ./backend:/app
      - ./frontend:/frontend  # ✅ Nueva línea
    environment:
      - DATABASE_URL=...
    # ... resto de configuración

  frontend:
    build: ./frontend
    # ... configuración del frontend
```

## Después de Montar

Una vez montado, podrás acceder al frontend desde `/frontend` dentro del contenedor del backend:

```bash
ls /frontend
```

Y podré revisar los archivos del frontend usando:
- `read_file('/frontend/app/dashboard/page.tsx')`
- `list_dir('/frontend')`
- etc.

## Verificación

Después de hacer los cambios, ejecuta:
```bash
docker-compose exec backend ls /frontend
```

Si ves los archivos del frontend, estará correctamente montado.




