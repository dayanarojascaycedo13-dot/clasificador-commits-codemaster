from pathlib import Path
import os
import requests
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

env_path = Path(__file__).resolve().parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip())

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen2.5:0.5b")
DB_DSN = (
    f"host=localhost port={os.getenv('POSTGRES_PORT', '5432')} "
    f"dbname={os.getenv('POSTGRES_DB', 'commits_db')} "
    f"user={os.getenv('POSTGRES_USER', 'commits_user')} "
    f"password={os.getenv('POSTGRES_PASSWORD', 'commits_pass')}"
)

ALLOWED_TYPES = {"feat", "fix", "docs", "chore", "refactor", "test"}

app = FastAPI(title="Clasificador de Commits API")


class CommitRequest(BaseModel):
    hash: str
    mensaje: str


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/clasificar")
def clasificar_commit(payload: CommitRequest):
    prompt = (
        "Clasifica este mensaje de commit en una sola etiqueta de estas: "
        "feat, fix, docs, chore, refactor, test. Responde solo con la etiqueta.\n"
        f"Commit: {payload.mensaje}"
    )
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": MODEL_NAME, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        raw_text = resp.json().get("response", "").strip().lower()
        first_token = raw_text.split()[0].strip(".,:;\"'`") if raw_text else "chore"
        tipo = first_token if first_token in ALLOWED_TYPES else "chore"
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Error con Ollama: {exc}") from exc

    confianza = 0.800
    try:
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO commits (hash, mensaje, tipo, confianza)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, hash, mensaje, tipo, confianza, creado_en;
                    """,
                    (payload.hash, payload.mensaje, tipo, confianza),
                )
                row = cur.fetchone()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error en PostgreSQL: {exc}") from exc

    return {
        "id": row[0],
        "hash": row[1],
        "mensaje": row[2],
        "tipo": row[3],
        "confianza": float(row[4]),
        "creado_en": str(row[5]),
    }
