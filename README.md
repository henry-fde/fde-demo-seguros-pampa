# Seguros Pampa

Asistente de denuncia guiada para autos. El asegurado cuenta el siniestro, el asistente pide lo que falta y devuelve un legajo. **Nunca decide la cobertura: pre-valida y deriva a una persona.**

La muestra refleja el caso de clase: 2.400 denuncias por mes, 35% completas al primer contacto (14 de 40), plazo exigido de 30 días y ciclo actual de 41 días.

## Estado por sesión

- HO1, hecho: datos de muestra, slice local, decisiones, plan y guion.
- HO2, hecho: denuncia guiada desplegada, agente en Faro (v1, v2 y v3) y tool probada. El guardrail de cobertura está en la tool, en `siguiente_paso` y en el prompt v2.
- HO3, hecho: suite de 12 simulaciones corrida en Faro. v5 dio 12 de 12 y, al leer las transcripciones, inventó un teléfono. v6 lo corta.
- HO4, pendiente: desarrollo guiado por la demo y demo day.

## Instalación

Necesitas Python 3.12 y [uv](https://docs.astral.sh/uv/). Desde la raíz del repo:

```powershell
uv sync
uv run pampa datos
```

El segundo comando regenera `data/polizas.csv` y `data/denuncias.json` con la semilla fija. Esos archivos ya vienen versionados.

## Variables de entorno

Los nombres están en `.env.example`. `TOOL_SECRET_HEADER` trae el ejemplo `x-faro-tool-secret`. `TOOL_SECRET` queda vacío: no pongas el secreto en el código.

Local, todas opcionales:

- `PAMPA_ENTORNO` (`local` o `produccion`)
- `PAMPA_NIVEL_LOG`
- `PAMPA_ORIGENES_CORS`
- `PAMPA_LIMITE_POR_MINUTO`
- `PAMPA_DIR_DATOS`

La tool, obligatorias para que `POST /api/v1/denuncias/guiada` responda 200:

- `TOOL_SECRET_HEADER`: nombre del encabezado. Si no lo cargas, el servicio usa `x-faro-tool-secret`.
- `TOOL_SECRET`: valor del secreto, en crudo, sin la palabra Bearer. El mismo texto va en Railway y en el constructor de Faro.

En el servicio de Railway carga también `PAMPA_ENTORNO=produccion`. La imagen ya lo trae, y el directorio de datos queda en `/app/data`. No hace falta CORS: Faro llama desde su servidor.

## Comandos

```powershell
uv run pampa revisar --todas
uv run pampa revisar DEN-DOC0Q
uv run pampa legajo docs/agente/ejemplo-denuncia.json --comparar
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

En local, `POST /api/v1/denuncias/revisar` no pide secreto. `POST /api/v1/denuncias/guiada` sí. El esquema local está en `http://127.0.0.1:8000/openapi.json`.

Con `PAMPA_ENTORNO=produccion` el proceso solo sirve `POST /api/v1/denuncias/guiada` y `GET /api/v1/salud`.

## Despliegue en Railway

El servicio ya está publicado y la tool respondió en v1, v2 y v3. El dominio y el secreto se cargaron a mano: no están en el repo. Para volver a publicarlo:

1. Crea un servicio vacío en Railway y conéctalo a este repositorio.
2. Railway toma el `Dockerfile` y `railway.json`. El health check es `GET /api/v1/salud`. El proceso escucha en `0.0.0.0` y en `$PORT`.
3. En las variables del servicio carga `TOOL_SECRET_HEADER`, `TOOL_SECRET` y `PAMPA_ENTORNO=produccion`. El secreto lo escribes tú. No lo dejes en el repo.
4. Genera el dominio HTTPS de Railway.
5. En Faro, la URL de la tool es `https://<ese-dominio>/api/v1/denuncias/guiada`. El encabezado es `x-faro-tool-secret` y el valor es el secreto en crudo.
6. Comprueba `GET /api/v1/salud` (200) y un POST sin encabezado (401). La ruta `/api/v1/denuncias/revisar` no tiene que existir.

## Documentación

- [Índice](docs/index.md)
- [Cómo se corre la demo de HO1](docs/demo-ho1.md)
- [Cómo se corre la demo de HO2](docs/demo-ho2.md)
- [Cómo se corre la demo de HO3](docs/demo-ho3.md)
- [Escenarios de simulación](evals/escenarios.md)
- [Textos del agente](docs/agente/prompt-v1.md)
- [Plan del sprint](docs/plan-sprint.md)
- [Decisiones del engagement](decisiones.md)
- [Backlog](backlog.md)
- [Convenciones para el agente](CLAUDE.md)
