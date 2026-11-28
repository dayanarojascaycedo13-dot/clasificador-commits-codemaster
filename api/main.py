import os
import requests
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen2.5:0.5b")
DB_DSN = (
    f"host=localhost port={os.getenv('POSTGRES_PORT', '5432')} "
    f"dbname={os.getenv('POSTGRES_DB', 'commits_db')} "
    f"user={os.getenv('POSTGRES_USER', 'commits_user')} "
    f"password={os.getenv('POSTGRES_PASSWORD', 'commits_pass')}"
)

VALID_TYPES = {"feat", "fix", "docs", "chore", "refactor", "test"}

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
            timeout=90,
        )
        resp.raise_for_status()
        raw = resp.json().get("response", "").strip().lower()
        lines = [ln.strip(" .\"'`") for ln in raw.splitlines() if ln.strip()]
        candidate = lines[0] if lines else "chore"
        tipo = candidate if candidate in VALID_TYPES else candidate[:32]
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
