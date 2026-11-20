# Backlog

HO1 está hecho. Lo que sigue, en orden.

## HO2. Conversación, guardrails y tool

1. Agente conversacional que pide lo que falta, en el orden de los campos del CRM (`data/campos_crm.yaml`).
2. Guardrails: el agente no dice que algo está cubierto ni lo aprueba.
3. Tool que llama a `POST /api/v1/denuncias/revisar`.
4. Secreto de esa tool en el entorno, comparado en el endpoint. Sigue fuera del código.
5. Despliegue del endpoint para que la tool lo alcance.
6. Tratar fotos y relatos como datos de terceros: no mandarlos a un servicio que IT no haya aprobado.

## HO3. Evals y demo interna

1. Completar `evals/` con casos de legajo completo, incompleto y de datos sucios.
2. Medir que ninguna salida decide la cobertura.
3. Correr la demo interna con el lote de 40 denuncias.

## HO4. Demo day

1. Ajustar el flujo con lo que se vio en la demo interna.
2. Dejar el guion de la demo final y ensayarlo con los mismos comandos.
