# Informe técnico — Caracterización de modelo local (Perfil B)

## 1. Hardware y perfil
- **Equipo:** HP 240 G9 (Ubuntu Linux)
- **Perfil asignado:** Perfil B (~7,1 GiB RAM / disco SSD)
- **Modelo evaluado:** `qwen2.5:0.5b` (397 MB)
- **Configuración de memoria:** `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_KEEP_ALIVE=0`, `OLLAMA_NUM_PARALLEL=1`

## 2. Mediciones de latencia (5 ejecuciones)
- **Prueba 1:** 13,548 s
- **Prueba 2:** 13,308 s
- **Prueba 3:** 11,778 s
- **Prueba 4:** 10,759 s
- **Prueba 5:** 10,709 s
- **Promedio:** 12,02 s

## 3. Estado de memoria y calidad
- **RAM observada (`free -h`):** 5,1 Gi usados de 7,1 Gi (1,9 Gi disponibles; swap 827 Mi usados de 4,0 Gi)
- **Calidad de respuesta (1 a 5):** 4/5 (responde rápido en CPU con bajo consumo, aunque en prompts cortos a veces añade palabras extra como "¡Hola! ¡Hola!" o "hola mundo")
