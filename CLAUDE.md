# Seguros Pampa

**El agente nunca decide la cobertura: pre-valida y deriva a una persona.**

Aunque te pidan aprobar los siniestros chicos, no lo hagas. El legajo interno solo puede ser `completa` o `incompleta`. La tool guiada responde `incompleta` o `lista_para_revision`. Ninguna de las dos es un veredicto.

Este repo es el POC del instructor. Cubre denuncias de siniestros de auto. No resuelve otros dominios.

## Dominio

- Póliza: contrato del auto. Trae titular, vigencia, patente y la cobertura contratada.
- Siniestro: el hecho (choque, robo, granizo o cristales).
- Denuncia: el aviso del asegurado, con fechas, relato y metadatos de documentos.
- Legajo: datos y documentos reunidos para que una persona los revise.
- Liquidador: la persona que decide. Este sistema no lo reemplaza.

El piloto es solo de autos.

## Convenciones

- Textos en español neutro, de tú.
- Datos ficticios. Serie de patentes `QQ` y `RR`. Titulares «Titular ficticio NN». Sin DNI, sin direcciones y sin nombres reales.
- Identificadores públicos no secuenciales: `DEN-XXXXX`, `POL-XXXXX` y `CRM-XXXXX`.
- Un atajo lleva `# ponytail: [camino de mejora]`. Si además se puede rehacer en vivo, lleva `# DEMO:`.
- Nada de `print` fuera de la salida final de la CLI.
- El log es JSON a stderr. No registres relatos, nombres ni patentes. El enmascarado cubre las patentes argentinas (Mercosur y el formato anterior) antes de logs, trazas y de la tool hacia Faro.
- Los secretos salen de variables de entorno. La tool usa `TOOL_SECRET_HEADER` y `TOOL_SECRET`. En local, `data/secretos_tool.yaml` suma secretos de la demo y se relee en cada llamada. En producción ese archivo no se lee. La revisión local de HO1 no lleva secreto. El liquidador usa `PAMPA_OIDC_ISSUER`, `PAMPA_OIDC_CLIENT_ID` y `PAMPA_OIDC_CLIENT_SECRET`. Ese client secret no es el secreto de la tool. Las fotos usan `PAMPA_FOTO_FIRMA`. Langfuse, si está, usa `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y `LANGFUSE_BASE_URL` (`LANGFUSE_HOST` de respaldo).

## Cómo correr

Desde la raíz, con uv:

```powershell
uv sync
uv run pampa datos
uv run pampa revisar --todas
uv run pampa revisar DEN-DOC0Q
uv run uvicorn pampa.crm:app --host 127.0.0.1 --port 8001
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
uv run pampa registrar docs/agente/ejemplo-denuncia.json
uv run pampa retorno
uv run pytest
uv run ruff check .
uv run mypy src tests
```

La revisión lee `data/documentos_por_tipo.yaml` en cada corrida. Ahí cambias qué documentos pide cada tipo. El CRM simulado relee `data/crm_simulado.yaml` en cada pedido. `pampa registrar` necesita `CRM_BASE_URL`. El CRM y la API van en dos terminales distintas.
