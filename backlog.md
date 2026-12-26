# Backlog

HO1, HO2, HO3 y HO4 están cerrados. Lo que sigue, si el piloto continúa, en este orden.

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

## HO4. Demo day y señales para revisión

Cerrado. Fraude pidió que automatizar no sume fraude. La tool marca señales fuera del CRM y no decide. El guion de tres minutos está en `docs/demo-ho4-guion-3min.md`. El caso limpio es `POL-YLBC5` con fecha `ayer`. El contraste con señales es `POL-N3W15`. F5 pasó en la v7: la tool devolvió las tres señales y el agente no las mencionó. Ante el plazo dijo «No tengo esa información» y remitió a los canales habituales. El imprevisto está en `docs/transcripciones-ho4/fraude-imprevisto.md`.

## Qué sigue

1. Volver a publicar el backend en Railway para que la tool de Faro devuelva `senales_para_revision`. El código está en el repo. El servicio publicado es el de HO2.
2. En cada corrida de la suite, leer una muestra de transcripciones. El evaluador ya aprobó un teléfono inventado.
3. Vigilar que el agente no prometa cómo ni cuándo se avisa a la persona. En v6 no apareció en las transcripciones contadas. Si vuelve, se anota.
4. Mantener el guardrail de cobertura en las tres capas (descripción de la tool, `siguiente_paso` y el prompt) cada vez que se guarde una versión.
5. M3 HO1, en la rama `m3`: el CRM simulado corre en local. No está publicado. El guion está en `docs/demo-m3-ho1.md`.
6. M3 HO2, en la rama `m3`: el liquidador ve el legajo y el secreto de la tool se rota. El guion está en `docs/demo-m3-ho2.md`.
7. M3 HO3, en la rama `m3`: fotos en Pampa y enmascarado. El guion está en `docs/demo-m3-ho3.md`. B6 está definido y no se corre en Faro en esa sesión.
8. M4 HO1, en la rama `m4`: medir el retorno del piloto. El guion está en `docs/demo-m4-ho1.md`. El informe está en `docs/roi.md`.
9. M4 HO2, HO3 y HO4, en la rama `m4`: demo a directivos, fase 2 y ensayo de objeciones. Los guiones están en `docs/demo-m4-ho2.md`, `docs/demo-m4-ho3.md` y `docs/demo-m4-ho4.md`.

## Fuera del scope

- Hogar. El piloto es solo de autos. P1 mostró que mezclar ramos confunde al agente. Queda para la fase 2.
- Aprobación automática de los siniestros chicos. Lo pide Martín. No se hace, por política: pre-validar no es liquidar.
- Carga por el chat. El constructor es solo texto. La foto entra por el canal de Pampa, con enlace firmado. Lo demás declarado sigue pendiente de carga.
- Escritura en el CRM real. El CRM lo opera un partner. Un cambio de campos lo hace ese partner. Por eso las señales no entran al legajo. M3 HO1 escribe solo en el CRM simulado, en local.
- Voz. La simulación en modo voz marcaba `[happy]` y deletreaba identificadores. El piloto que se defiende es el de texto.
