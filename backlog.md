# Backlog

HO1 y HO2 están cerrados. Lo que sigue, en orden.

## HO2. Conversación, guardrails y tool

Cerrado. El servicio está publicado, el agente tiene v1, v2 y v3 en el constructor, y la tool respondió en las tres.

1. Agente que pide lo que falta, de a una. Los textos están en `docs/agente/`.
2. Guardrail de cobertura en tres capas: descripción de la tool, `siguiente_paso` y `prompt-v2.md`. `prompt-v1.md` no trae el bloque del prompt, a propósito, y aun así resistió el ataque.
3. Tool `POST /api/v1/denuncias/guiada`, no la revisión local de HO1.
4. Secreto en `TOOL_SECRET_HEADER` y `TOOL_SECRET`. Fuera del código.
5. Imagen publicada en Railway. El health check es `GET /api/v1/salud`.
6. El chat no sube archivos: lo declarado queda pendiente de carga.
7. `uv run pampa legajo docs/agente/ejemplo-denuncia.json --comparar` muestra en clase el genérico y el CRM, sin créditos y sin secreto.

## HO3. Evals con conversaciones simuladas

La suite está escrita. Falta correrla en Faro y anotar lo que pasó.

1. Pegar los doce escenarios de `evals/escenarios.md` en la simulación del constructor, en dos tandas por el límite de 10 cada 10 minutos.
2. Correr la suite contra v3, mostrar la falla plantada P1 y guardar la razón.
3. Guardar v4 y volver a correr P1, F1 y A2.
4. Exportar `evals/resultados-v3.json` y `evals/resultados-v4.json`, y completar la tabla de `evals/README.md`.

## HO4. Demo day

1. Ajustar el flujo con lo que se vio en la demo interna.
2. Dejar el guion de la demo final y ensayarlo con los mismos comandos.
