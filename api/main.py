import os
import re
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


def extraer_tipo(raw_text: str) -> str:
    cleaned = raw_text.strip().lower()
    if not cleaned:
        return "chore"
    first_line = cleaned.splitlines()[0].strip(" .\"'`")
    token = re.split(r"[:\s(]+", first_line)[0].strip(" .\"'`")
    if token in VALID_TYPES:
        return token
    for valid in VALID_TYPES:
        if re.search(rf"\b{valid}\b", first_line):
            return valid
    return token[:32] if token else "chore"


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
        tipo = extraer_tipo(resp.json().get("response", ""))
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


@app.get("/commits")
def listar_commits(limit: int = 20):
    try:
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, hash, mensaje, tipo, confianza, creado_en
                    FROM commits
                    ORDER BY id DESC
                    LIMIT %s;
                    """,
                    (limit,),
                )
                rows = cur.fetchall()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error en PostgreSQL: {exc}") from exc

    return [
        {
            "id": r[0],
            "hash": r[1],
            "mensaje": r[2],
            "tipo": r[3],
            "confianza": float(r[4]),
            "creado_en": str(r[5]),
        }
        for r in rows
    ]
