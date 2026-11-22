# HANDOFF

## Objetivo de la sesión

Cerrar HO2 de Seguros Pampa: tool conversacional que pre-valida y deriva a un liquidador, textos para el constructor de Faro, y el contrato real de ese constructor. El agente no decide la cobertura. El despliegue en Railway lo hace el instructor.

## Estado actual

HO1 está en `178a103`, etiqueta local `ho1`. HO2 de la tool plana está commiteado en `dbd988c` (encima de `809c878`). Working tree no limpio, verificado el 2026-11-21: 8 archivos modificados sin commit, el ajuste de fechas. `git diff --stat`: +273 / −15.

Ese ajuste, verificado con `ruff`, `mypy` y `pytest` (63 pruebas) antes de este traspaso:

- `leer_fecha_dicha` en `src/pampa/normalizar.py` (línea 67, `# DEMO:`). Acepta `3 de abril de 2026`, `03/04/2026`, `3-4-2026` y `2026-04-03` como 2026-04-03. Sin año (`3 de abril`) el motivo es `falta_anio` y la pregunta es `¿De qué año fue?`. Año de dos cifras: `ambigua`. Fecha imposible: `invalida`.
- `hoy_del_caso` en `src/pampa/guiar.py` usa UTC−3 fijo (`ZONA_CASO`). A las 01:30 UTC del 2026-11-22 el día de la denuncia es 2026-11-21. No se usa `ZoneInfo`: en Windows falta el paquete `tzdata`.
- Si el siniestro es posterior a ese día, sigue la alerta `fechas_invertidas` y el estado puede ser `lista_para_revision`.

`docs/agente/` no se tocó en el ajuste de fechas. Esos textos ya están en `dbd988c`.

Railway no se desplegó. Faro no se configuró desde aquí.

## Decisiones clave

Engagement, en `decisiones.md` (implementadas): muestra local, solo autos, el agente no decide, secreto fuera del código, dos formatos de legajo, documentos `pendiente_de_carga`, y parámetros planos obligatorios (2026-11-21).

Técnicas, en `docs/architecture_decisions.md` (implementadas): excepción de entregables del curso (incluye `docs/agente/` y `docs/demo-ho2.md`), sin base de datos, log JSON estándar, tope en memoria, HO1 oculto si `PAMPA_ENTORNO=produccion`, secreto con `hmac.compare_digest` sobre SHA-256, cuerpo de siete textos, fecha de denuncia en el día de Argentina, fecha dicha en español sin inventar el año.

Otras, en el código:

- Encabezado por defecto `x-faro-tool-secret`. Valor en crudo, sin Bearer. Vacío, `desconocido`, `no sabe`, `no sé`, `ninguno` y el resto de `VALORES_AUSENTES` en `src/pampa/guiar.py` cuentan como dato faltante.
- `poliza_o_patente` es póliza si trae `POL-XXXXX`; si no, patente.
- `formato_legajo` distinto de `generico` o `crm` queda en genérico y suma alerta `formato_legajo`.
- Numérico con día y mes se lee día/mes/año (`normalizar.py`, línea 18). `03/04/2026` no se rechaza por ambigua.
- Argentina va a UTC−3 fijo, no a `ZoneInfo`, porque este Windows no tiene `tzdata`.

## Archivos relevantes

- `src/pampa/guiar.py`: tool. `hoy_del_caso`, `_fecha_siniestro`, `_ajustar_fecha`. `# DEMO:` en líneas 59, 165, 367 y 369.
- `src/pampa/normalizar.py`: `leer_fecha_dicha` y `FechaDicha`. `# DEMO:` en la línea 67.
- `src/pampa/api.py`: secreto en la línea 129. Producción solo `POST /api/v1/denuncias/guiada` y `GET /api/v1/salud`.
- `src/pampa/config.py`: default del encabezado `x-faro-tool-secret`. `TOOL_SECRET` sin default.
- `src/pampa/modelos.py`: `PedidoGuiado`, siete `str` obligatorios.
- `tests/test_guiada.py` y `tests/test_normalizar.py`: secreto, CRM, formatos de fecha, año faltante, zona y alerta invertida.
- `docs/agente/`: textos para pegar. Conteos anotados al final de cada archivo (v1 2209, v2 2650, v3 2645, `tool.md` 2724). v1 no tiene el bloque de cobertura. v2 y v3 sí, entre las dos marcas `### BLOQUE DEMO: no decide la cobertura`. v3 manda `formato_legajo` `crm`.
- `docs/demo-ho2.md`: guion. Paso 6 señala la línea 165. Capturas a `docs/transcripciones-ho2/` (el instructor las exporta; la carpeta no se creó).
- `.env.example`: `TOOL_SECRET_HEADER=x-faro-tool-secret` y `TOOL_SECRET=` vacío.

## Comandos útiles

Desde la raíz, con uv y Python 3.12:

```powershell
uv sync
uv run pampa revisar --todas
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
```

La tool local exige el encabezado y `TOOL_SECRET`. Sin secreto configurado responde 401. Producción: `PAMPA_ENTORNO=produccion`. El despliegue está en el README: `Dockerfile`, `railway.json`, health `GET /api/v1/salud`. No desplegar desde el agente.

## Errores y bloqueos

Ninguno abierto en las pruebas. `ZoneInfo("America/Argentina/Buenos_Aires")` falla en este Windows con `ModuleNotFoundError: No module named 'tzdata'`. Por eso el offset fijo. En Linux el mismo offset sigue siendo el día correcto.

## Próximos pasos

1. El instructor commitea el ajuste de fechas que está sin commit. Mensaje ya sugerido: «Lee la fecha del siniestro como la dice una persona y fecha la denuncia en el día de Argentina.» No hacer git de escritura.
2. No rehacer HO2 ni tocar `docs/agente/` salvo pedido explícito. HO3 sigue en `backlog.md`: `evals/`, medir que ninguna salida decide la cobertura, demo interna con las 40 denuncias.

## Pendientes y preguntas abiertas

- Publicar Railway y pegar Faro: lo hace el instructor. El secreto lo carga él en el panel.
- Etiqueta `ho1` existe en local. Si está en el remoto: por confirmar. No hay etiqueta `ho2`.
- `docs/transcripciones-ho2/` todavía no existe.
- `httpx2` no se instaló. El aviso de Starlette sigue filtrado en `pyproject.toml`.

## Restricciones y preferencias

- Español neutro, de tú. Responder en español. PowerShell, no CMD.
- El agente nunca decide la cobertura. La tool responde `incompleta` o `lista_para_revision`. El legajo interno sigue en `completa` o `incompleta`.
- Datos ficticios. Patentes `QQ` y `RR`. Sin DNI ni nombres reales. Piloto solo de autos.
- No commits, push, tags ni otros git de escritura. No créditos de ElevenLabs en lo nuevo.
- `AGENTS.md` sigue vigente, con las excepciones de `docs/architecture_decisions.md`. No modificar `.gitignore` por cuenta propia.
- No enlazar este archivo desde `docs/`. No entra en el changelog. No es documentación viva.
- `HANDOFF.md` no está en `.gitignore`. Conviene que el usuario agregue esa línea.
