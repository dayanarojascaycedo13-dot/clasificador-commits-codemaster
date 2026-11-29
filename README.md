# Clasificador de Commits - Code Master

Servicio REST desarrollado en **FastAPI** que clasifica mensajes de commits usando **Ollama (`qwen2.5:0.5b`)** y persiste los registros en **PostgreSQL** dentro de Docker.

## Requisitos previos
- Docker y Docker Compose
- Ollama ejecutandose en `http://localhost:11434` con el modelo `qwen2.5:0.5b`
- Python 3.10+

## Puesta en marcha

1. **Levantar PostgreSQL:**
   docker compose up -d

2. **Activar entorno virtual e instalar dependencias:**
   python3 -m venv api/.venv
   source api/.venv/bin/activate
   pip install -r api/requirements.txt

3. **Iniciar la API REST:**
   uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

## Endpoints principales
- `GET /health`: Verifica el estado del servicio y el modelo configurado.
- `POST /clasificar`: Recibe `{"hash": "...", "mensaje": "..."}`, clasifica el commit con Ollama y guarda el resultado en PostgreSQL.
- `GET /commits?limit=20`: Consulta los commits clasificados almacenados en la base de datos.
