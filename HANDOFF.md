# HANDOFF

## Objetivo de la sesión

Construir la base común y la entrega HO1 del POC de Seguros Pampa: muestra ficticia, slice local que dice si una denuncia está completa o incompleta, y el material de clase (decisiones, plan, guion). El agente pre-valida y deriva a una persona. HO2 (agente, tool, despliegue) quedó fuera de esta sesión.

## Estado actual

HO1 está hecho, commiteado y etiquetado. Hecho verificado el 2026-11-20:

- Working tree limpio. Rama `main`, al día con `origin/main`. Commit `178a103` con el mensaje sugerido en el chat.
- Etiqueta local `ho1` existe. Si también está en el remoto: por confirmar (`git ls-remote --tags origin refs/tags/ho1` no se corrió al cerrar).
- `uv run pampa revisar --todas` imprime 40 revisadas, 14 completas, 26 incompletas.
- `ruff check`, `ruff format --check`, `mypy src tests` y `pytest` (33 pruebas) pasaron en esa corrida.
- `POST /api/v1/denuncias/revisar` con `DEN-DOC0Q` respondió 200, `incompleta`, faltante `fotos_danos`. Después se detuvo uvicorn a propósito (el exit 4294967295 es ese cierre).

No hay trabajo a medias en el árbol. HO2 a HO4 siguen pendientes en `backlog.md`.

## Decisiones clave

Engagement, en `decisiones.md` (registro de clase, implementadas en el slice): muestra en vez del CRM, CLI más endpoint y solo autos, el agente no decide la cobertura, secretos y datos de terceros fuera de servicios no aprobados.

Técnicas, en `docs/architecture_decisions.md` (implementadas): excepción de entregables del curso, sin base de datos, log JSON de la biblioteca estándar, tope de pedidos en memoria, alerta que no cambia el estado, sin Swagger para dejar la CSP en `default-src 'none'`, aviso de Starlette sobre `httpx` filtrado en pytest.

Otras, tomadas en el código y no repetidas ahí:

- `DEN-FEC2K`, `DEN-VEN8C` y `DEN-PAT7M` son completas con alerta. `DEN-DOC0Q` (nombre de fotos vacío) y `DEN-FEC0X` (`32/13/2026`) son incompletas. Así el corte sigue en 14 y 26.
- Patentes de muestra en series `QQ` y `RR`. Titulares `Titular ficticio NN`.
- Semilla `20261120` en `src/pampa/generar.py` (`SEMILLA`). Fecha fija del lote: 2026-11-20.
- `.env.example` no declara un secreto: HO1 no lo usa.

## Archivos relevantes

- `src/pampa/revisar.py`: núcleo. `documento_presente` (línea 19) y el estado en la línea 158. El error plantado del guion no está en este archivo.
- `src/pampa/normalizar.py`: patentes y fechas. Marcas `# DEMO:` en las líneas 7 y 15.
- `src/pampa/generar.py`: lote reproducible. Casos fijos `DEN-DOC0Q`, `DEN-FEC2K`, `DEN-VEN8C`, `DEN-PAT7M`, `DEN-FEC0X`, póliza `POL-V3NCQ`.
- `src/pampa/api.py`: `POST /api/v1/denuncias/revisar`. `# DEMO:` del secreto en la línea 70. `app = crear_app()`.
- `src/pampa/cli.py`: `pampa datos` y `pampa revisar`. Único `print` permitido.
- `data/denuncias.json`, `data/polizas.csv`: generados y versionados. Los YAML no se regeneran.
- `data/campos_crm.yaml`: lo lee un test. La revisión de HO1 no lo usa. Es para HO2.
- `docs/demo-ho1.md`: guion, prompt en vivo, error de la clave vacía y tabla de `# DEMO:`.
- `docs/plan-sprint.md`, `backlog.md`, `CLAUDE.md`, `decisiones.md`.

## Comandos útiles

Desde la raíz, con uv y Python 3.12:

```powershell
uv sync
uv run pampa datos
uv run pampa revisar --todas
uv run pampa revisar DEN-DOC0Q
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

Variables opcionales, sin valores: `PAMPA_ENTORNO`, `PAMPA_NIVEL_LOG`, `PAMPA_ORIGENES_CORS`, `PAMPA_LIMITE_POR_MINUTO`, `PAMPA_DIR_DATOS`.

## Errores y bloqueos

Ninguno abierto. Durante la sesión, hatchling falló el build hasta que existió `README.md`. Se corrigió. El proceso de uvicorn se mató con `Stop-Process` tras la prueba HTTP.

## Próximos pasos

1. Comprobar si la etiqueta está en el remoto: `git ls-remote --tags origin refs/tags/ho1`. Si no aparece, decirle al usuario que la publique. No hacer push ni otro git de escritura.
2. No rehacer HO1 ni implementar HO2 hasta que el usuario lo pida en el turno. Al pedirlo, seguir `backlog.md`: agente que pide faltantes, guardrails, tool sobre el endpoint, secreto solo en el entorno, despliegue, y no enviar fotos ni relatos a un servicio no aprobado.

## Pendientes y preguntas abiertas

- Publicación remota de la etiqueta `ho1`: por confirmar.
- HO2 a HO4 no están pedidos todavía.
- `httpx2` (el reemplazo que avisa Starlette 1.10) no se instaló. La licencia no se consultó. El aviso está filtrado en `pyproject.toml`.

## Restricciones y preferencias

- Español neutro, de tú. Responder en español. PowerShell, no CMD.
- El agente nunca decide la cobertura. Estado solo `completa` o `incompleta`.
- Datos ficticios. No mencionar Energía del Litoral en el código. Piloto solo de autos.
- No commits, push, tags ni otros git de escritura. El usuario versiona.
- `AGENTS.md` sigue vigente, con las excepciones ya escritas en `docs/architecture_decisions.md`. `.gitignore` versionado también ignora `AGENTS.md`.
- No enlazar este archivo desde `docs/`. No entrar en el changelog. No es documentación viva.
- `HANDOFF.md` no está en `.gitignore`. Conviene que el usuario agregue esa línea. No modificar `.gitignore` por cuenta propia.
- Marcas `# DEMO:` y `# ponytail:` se conservan. Los `# DEMO:` y sus líneas están en `docs/demo-ho1.md`.
