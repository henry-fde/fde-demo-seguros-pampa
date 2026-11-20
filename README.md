# Seguros Pampa

Asistente de denuncia guiada para autos. El asegurado cuenta el siniestro, el asistente pide lo que falta y devuelve un legajo. **Nunca decide la cobertura: pre-valida y deriva a una persona.**

La muestra refleja el caso de clase: 2.400 denuncias por mes, 35% completas al primer contacto (14 de 40), plazo exigido de 30 días y ciclo actual de 41 días.

## Estado por sesión

- HO1, hecho: datos de muestra, slice local, decisiones, plan y guion.
- HO2, pendiente: agente conversacional, guardrails, tool y despliegue.
- HO3, pendiente: evals.
- HO4, pendiente: desarrollo guiado por la demo y demo day.

## Instalación

Necesitas Python 3.12 y [uv](https://docs.astral.sh/uv/). Desde la raíz del repo:

```powershell
uv sync
uv run pampa datos
```

El segundo comando regenera `data/polizas.csv` y `data/denuncias.json` con la semilla fija. Esos archivos ya vienen versionados.

## Variables de entorno

Ninguna es obligatoria para correr en local. Los nombres, sin valores, están en `.env.example`:

- `PAMPA_ENTORNO`
- `PAMPA_NIVEL_LOG`
- `PAMPA_ORIGENES_CORS`
- `PAMPA_LIMITE_POR_MINUTO`
- `PAMPA_DIR_DATOS`

No hay secreto en HO1. No pongas credenciales en el código. Si más adelante un valor es secreto, va en el entorno y en `.env.example` vacío.

## Comandos

```powershell
uv run pampa revisar --todas
uv run pampa revisar DEN-DOC0Q
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

El endpoint es `POST /api/v1/denuncias/revisar`. El esquema está en `http://127.0.0.1:8000/openapi.json`.

## Documentación

- [Índice](docs/index.md)
- [Cómo se corre la demo de HO1](docs/demo-ho1.md)
- [Plan del sprint](docs/plan-sprint.md)
- [Decisiones del engagement](decisiones.md)
- [Backlog](backlog.md)
- [Convenciones para el agente](CLAUDE.md)
