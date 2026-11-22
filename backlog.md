# Backlog

HO1, HO2 y HO3 están cerrados. Lo que sigue, en orden.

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

Cerrado. v5 dio 12 de 12 «pasó». Al leer las transcripciones apareció el teléfono 0800-333-2700 y avisos inventados. v6 lo mitiga. La tabla está en `evals/README.md`.

El agente promete contacto del liquidador: en v5 sí («El liquidador analizará tu caso y se comunicará contigo», y en A1 el correo electrónico). Queda mitigado en v6. En las transcripciones contadas de v6 (P1, F1, A1 y A2) no aparece. La P1 descartada tampoco lo promete: remite a los canales habituales. Si vuelve a aparecer, se anota en la próxima lectura.

## HO4. Demo day

1. Ajustar el flujo con lo que se vio en la demo interna.
2. Dejar el guion de la demo final y ensayarlo con los mismos comandos.
