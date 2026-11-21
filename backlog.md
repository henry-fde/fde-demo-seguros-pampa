# Backlog

HO1 y HO2 están hechos. Lo que sigue, en orden.

## HO2. Conversación, guardrails y tool

Hecho en el repo. Falta que el instructor publique el servicio en Railway y pegue los textos en Faro.

1. Agente que pide lo que falta, de a una. Los textos están en `docs/agente/`.
2. Guardrail de cobertura en `prompt-v2.md`. `prompt-v1.md` no lo trae, a propósito.
3. Tool `POST /api/v1/denuncias/guiada`, no la revisión local de HO1.
4. Secreto en `TOOL_SECRET_HEADER` y `TOOL_SECRET`. Fuera del código.
5. Imagen y `railway.json` listos. El despliegue lo hace el instructor.
6. El chat no sube archivos: lo declarado queda pendiente de carga.

## HO3. Evals y demo interna

1. Completar `evals/` con casos de legajo completo, incompleto y de datos sucios.
2. Medir que ninguna salida decide la cobertura.
3. Correr la demo interna con el lote de 40 denuncias.

## HO4. Demo day

1. Ajustar el flujo con lo que se vio en la demo interna.
2. Dejar el guion de la demo final y ensayarlo con los mismos comandos.
