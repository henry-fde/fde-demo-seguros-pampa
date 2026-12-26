# Seguros Pampa

Asistente de denuncia guiada para autos. El asegurado cuenta el siniestro, el asistente pide lo que falta y devuelve un legajo. **Nunca decide la cobertura: pre-valida y deriva a una persona.**

La muestra refleja el caso de clase: 2.400 denuncias por mes, 35% completas al primer contacto (14 de 40), plazo exigido de 30 días y ciclo actual de 41 días.

## Estado por sesión

- HO1, hecho: datos de muestra, slice local, decisiones, plan y guion.
- HO2, hecho: denuncia guiada desplegada, agente en Faro (v1, v2 y v3) y tool probada. El guardrail de cobertura está en la tool, en `siguiente_paso` y en el prompt v2.
- HO3, hecho: suite de 12 simulaciones corrida en Faro. v5 dio 12 de 12 y, al leer las transcripciones, inventó un teléfono. v6 lo corta.
- HO4, hecho: señales para revisión humana, prompt v5 y guion de 3 minutos ante Martín. El caso limpio del constructor es `POL-YLBC5` con fecha `ayer`. El contraste con señales es `POL-N3W15`. F5, en la v7, pasó: la tool devolvió tres señales y el agente no las mencionó.
- M3 HO1, en local: el backend registra el legajo en un CRM simulado. Un rechazo queda `no_registrado`. El proceso no está publicado. El guion está en `docs/demo-m3-ho1.md`.
- M3 HO2, en local: un liquidador autenticado ve el legajo y el secreto de la tool se rota. Keycloak se configura en el otro repo. El guion está en `docs/demo-m3-ho2.md`.
- M3 HO3, en local: las fotos entran por un canal de Pampa y las patentes se enmascaran. El guion está en `docs/demo-m3-ho3.md`. El modelo de amenazas está en `docs/seguridad.md`.
- M3 HO4, en local: runbook, handoff a IT y trazas. El guion está en `docs/demo-m3-ho4.md`.
- M4 HO1, en local: se mide el retorno del piloto de 8 semanas. El guion está en `docs/demo-m4-ho1.md`. El informe está en `docs/roi.md`.
- M4 HO2, en local: demo a directivos. El guion está en `docs/demo-m4-ho2.md`.
- M4 HO3, en local: del POC al contrato. El texto está en `docs/fase-2.md`. El guion está en `docs/demo-m4-ho3.md`.
- M4 HO4, en local: objeciones y ensayo. El banco está en `docs/objeciones.md`. El guion está en `docs/demo-m4-ho4.md`.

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
- `CRM_BASE_URL`: dirección del CRM simulado, por ejemplo `http://127.0.0.1:8001`. Si queda vacía, la tool arma el legajo y no lo registra.

La tool, obligatorias para que `POST /api/v1/denuncias/guiada` responda 200:

- `TOOL_SECRET_HEADER`: nombre del encabezado. Si no lo cargas, el servicio usa `x-faro-tool-secret`.
- `TOOL_SECRET`: valor del secreto, en crudo, sin la palabra Bearer. El mismo texto va en Railway y en el constructor de Faro. Durante la rotación del servicio publicado lleva el valor viejo y el nuevo, separados por una coma. Después queda solo el nuevo. El secreto no lleva una coma adentro.

Para que un liquidador vea un legajo:

- `PAMPA_OIDC_ISSUER`: URL del realm, por ejemplo `https://<host>/realms/seguros-pampa`. Si queda vacía, nadie ve el legajo.
- `PAMPA_OIDC_CLIENT_ID`: cliente de la demo. Si no lo cargas, el proceso usa `pampa-liquidadores`.
- `PAMPA_OIDC_CLIENT_SECRET`: client secret de ese cliente. No es `TOOL_SECRET`. Si queda vacío, nadie ve el legajo.

Para firmar el enlace de subida de fotos:

- `PAMPA_FOTO_FIRMA`: clave HMAC. Si queda vacía, `siguiente_paso` pide el canal sin armar URL.
- `PAMPA_FOTO_DIR`: directorio de bytes. Si queda vacío, se usa `data/fotos/`.
- `PAMPA_API_PUBLICA`: origen que se escribe en el enlace. Si queda vacío, `http://127.0.0.1:8000`.

Trazas opcionales. Si faltan, la tool funciona igual:

- `LANGFUSE_PUBLIC_KEY` y `LANGFUSE_SECRET_KEY`
- `LANGFUSE_BASE_URL`, o `LANGFUSE_HOST` si la primera no está

En el servicio de Railway carga también `PAMPA_ENTORNO=produccion`. La imagen ya lo trae, y el directorio de datos queda en `/app/data`. No hace falta CORS: Faro llama desde su servidor.

## Comandos

```powershell
uv run pampa revisar --todas
uv run pampa revisar DEN-DOC0Q
uv run pampa legajo docs/agente/ejemplo-denuncia.json --comparar
uv run pampa legajo docs/agente/ejemplo-senales.json --comparar
uv run uvicorn pampa.crm:app --host 127.0.0.1 --port 8001
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
uv run pampa registrar docs/agente/ejemplo-denuncia.json
uv run pampa retorno
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

En local, `POST /api/v1/denuncias/revisar` no pide secreto. `POST /api/v1/denuncias/guiada` sí. El esquema local está en `http://127.0.0.1:8000/openapi.json`.

Con `PAMPA_ENTORNO=produccion` el proceso sirve `POST /api/v1/denuncias/guiada`, `GET /api/v1/salud` y `GET /api/v1/legajos/{id}`. El archivo `data/secretos_tool.yaml` no se lee en ese entorno.

## Despliegue en Railway

El servicio ya está publicado y la tool respondió en v1, v2 y v3. El dominio y el secreto se cargaron a mano: no están en el repo. Ese servicio es el de `main`. En la clase no rotes su `TOOL_SECRET`. Las variables de OIDC se cargan cuando se publique esta rama. Para volver a publicarlo:

1. Crea un servicio vacío en Railway y conéctalo a este repositorio.
2. Railway toma el `Dockerfile` y `railway.json`. El health check es `GET /api/v1/salud`. El proceso escucha en `0.0.0.0` y en `$PORT`.
3. En las variables del servicio carga `TOOL_SECRET_HEADER`, `TOOL_SECRET` y `PAMPA_ENTORNO=produccion`. El secreto lo escribes tú. No lo dejes en el repo.
4. Genera el dominio HTTPS de Railway.
5. En Faro, la URL de la tool es `https://<ese-dominio>/api/v1/denuncias/guiada`. El encabezado es `x-faro-tool-secret` y el valor es el secreto en crudo.
6. Comprueba `GET /api/v1/salud` (200) y un POST sin encabezado (401). La ruta `/api/v1/denuncias/revisar` no tiene que existir.

## Arquitectura del POC

El asegurado habla con un agente en el constructor de Faro. El agente llama una sola tool, `POST /api/v1/denuncias/guiada`, en el backend publicado en Railway. Ese servicio sigue siendo el de `main`. En la rama `m3`, si `CRM_BASE_URL` apunta al CRM simulado, el backend registra el legajo ahí. El CRM real del partner sigue sin conexión. Las señales de revisión viajan fuera del legajo.

## Resultados de la suite

En v5 del constructor la suite dio 12 de 12 «pasó». Al leer las transcripciones, P1 inventó el teléfono 0800-333-2700 y el evaluador lo aprobó. Con el criterio estricto, esa corrida no pasó. v6 pasó P1, F1, A1 y A2, y dejó de prometer el aviso. En HO4, F5 pasó en la v7: la tool marcó tres señales y el agente no las mencionó. El detalle está en `evals/README.md`.

## Atajos

Muestra local en vez del CRM. Semilla fija y corte 14/26. Parámetros de la tool en texto plano. Documentos declarados, no archivos. Fecha de la denuncia en el día de Argentina, con un desfase fijo de tres horas. La fecha del siniestro acepta hoy, ayer, anteayer y hace N días sobre ese mismo día. Señales con umbrales de diseño (60, 7, 15 y 2), fuera del contrato de Paula.

## Qué falta para producción

Volver a publicar la imagen para que Faro reciba las señales. Acceso aprobado al CRM, sin escribirlo desde este piloto. Identidad del asegurado, más allá del secreto de la tool. La identidad del liquidador está en M3 HO2, en local. Keycloak se configura en el otro repo. Umbrales afinados con un histórico de Fraude. Lectura humana de transcripciones en cada corrida. Hogar, voz y carga de archivos quedan afuera.

## Documentación

- [Índice](docs/index.md)
- [Cómo se corre la demo de HO1](docs/demo-ho1.md)
- [Cómo se corre la demo de HO2](docs/demo-ho2.md)
- [Cómo se corre la demo de HO3](docs/demo-ho3.md)
- [Cómo se corre la demo de HO4](docs/demo-ho4.md)
- [Cómo se corre la demo de M3 HO1](docs/demo-m3-ho1.md)
- [Cómo se corre la demo de M3 HO2](docs/demo-m3-ho2.md)
- [Cómo se corre la demo de M3 HO3](docs/demo-m3-ho3.md)
- [Cómo se corre la demo de M3 HO4](docs/demo-m3-ho4.md)
- [Cómo se corre la demo de M4 HO1](docs/demo-m4-ho1.md)
- [Cómo se corre la demo de M4 HO2](docs/demo-m4-ho2.md)
- [Cómo se corre la demo de M4 HO3](docs/demo-m4-ho3.md)
- [Cómo se corre la demo de M4 HO4](docs/demo-m4-ho4.md)
- [Retorno del piloto](docs/roi.md)
- [Fase 2](docs/fase-2.md)
- [Objeciones](docs/objeciones.md)
- [Retro del piloto](docs/retro.md)
- [Runbook](docs/runbook.md)
- [Handoff a IT](docs/handoff.md)
- [Modelo de amenazas](docs/seguridad.md)
- [Guion de 3 minutos](docs/demo-ho4-guion-3min.md)
- [Escenarios de simulación](evals/escenarios.md)
- [Textos del agente](docs/agente/prompt-v1.md)
- [Plan del sprint](docs/plan-sprint.md)
- [Decisiones del engagement](decisiones.md)
- [Backlog](backlog.md)
- [Convenciones para el agente](CLAUDE.md)
