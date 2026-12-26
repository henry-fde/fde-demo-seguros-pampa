# Decisiones técnicas

## Excepción aprobada por el usuario: entregables del curso

Este repo es material de clase. Además de la lista blanca de `AGENTS.md`, se versionan estos entregables:

- `CLAUDE.md`
- `decisiones.md`
- `backlog.md`
- `docs/plan-sprint.md`
- `docs/demo-ho1.md`, `docs/demo-ho2.md` y los `docs/demo-hoN.md` de las sesiones que sigan, incluido `docs/demo-ho4-guion-3min.md`, `docs/demo-m3-ho1.md`, `docs/demo-m3-ho2.md`, `docs/demo-m3-ho3.md`, `docs/demo-m3-ho4.md`, `docs/demo-m4-ho1.md`, `docs/demo-m4-ho2.md`, `docs/demo-m4-ho3.md` y `docs/demo-m4-ho4.md`
- `docs/roi.md`: medición del piloto de M4 HO1, pedido en esa sesión
- `docs/guion_ingenuo.md`: error en vivo de M4 HO2
- `docs/fase-2.md` y `docs/fase-2-ingenua.md`: contrato y error en vivo de M4 HO3
- `docs/objeciones.md`, `docs/retro.md` y `docs/respuesta-esquiva.md`: banco, retro y error en vivo de M4 HO4
- `docs/seguridad.md`: modelo de amenazas de M3 HO3, pedido en esa sesión
- `docs/runbook.md`, `docs/runbook_ingenuo.md` y `docs/handoff.md`: operación y entrega a IT, pedido en M3 HO4
- `docs/agente/`: textos que se pegan en el constructor de Faro, y `ejemplo-denuncia.json` para la comparación en clase
- `docs/transcripciones-ho2/`: lo que dijo el agente en Faro y el imprevisto de Paula
- `docs/transcripciones-ho4/`: el imprevisto de Fraude
- `data/README.md`
- `evals/README.md` y `evals/escenarios.md`. Los JSON `evals/resultados-v3.json`, `evals/resultados-v4.json` y `evals/resultados-v5.json` entran cuando se exporten de Faro

`README.md` incluye, además de instalación y comandos, qué es el POC y el estado por sesión.

Se puede mantener `.gitignore` con `.env`, `.venv`, cachés, artefactos de Python y `data/fotos/`.

El resto de la sección 1 se cumple: este archivo, `docs/architecture_c4.md`, `docs/changelog_backend.md` y `docs/index.md`.

## Decisiones del engagement

Atajos de datos e interfaz, alcance de autos, veredicto prohibido y secreto fuera del código: ver `decisiones.md`. No se repiten acá.

## Implementación de HO1

- No hay base de datos. La muestra son archivos, así que no hay `.dbml` ni migraciones. El CRM del partner sigue afuera.
- El log JSON usa la librería `logging` de la biblioteca estándar. Alcanza para un handler y un formato, sin otra dependencia.
- El tope de pedidos vive en memoria del proceso. HO2 lo mantiene en el mismo proceso y no cuenta `GET /api/v1/salud`. Una puerta de entrada queda como camino posterior.
- Una alerta no cambia `completa` o `incompleta`. Se puede rehacer en el cálculo de estado marcado con `# DEMO:`.
- No se publica la interfaz de Swagger. La CSP queda en `default-src 'none'` y el esquema se lee en `/openapi.json`.
- PyYAML (MIT) lee el catálogo. `types-PyYAML` (Apache-2.0) es solo para el typecheck.
- Las pruebas usan `httpx` con `TestClient`. Starlette avisa que prefiere `httpx2`. Ese aviso se filtra en pytest: no se suma el paquete nuevo sin mirar la licencia.

## Implementación de HO2

- `POST /api/v1/denuncias/guiada` exige `TOOL_SECRET_HEADER` y `TOOL_SECRET`, leídos con `BaseSettings` y sin prefijo `PAMPA_`. Si el nombre no está en el entorno, el encabezado es `x-faro-tool-secret`. El valor va en crudo, sin Bearer. La comparación usa `hmac.compare_digest` sobre la huella SHA-256. Si el secreto no está configurado, nadie pasa.
- El cuerpo de la tool son siete textos obligatorios. El constructor no manda listas ni objetos. La lectura está marcada con `# DEMO:` en `src/pampa/guiar.py`.
- Con `PAMPA_ENTORNO=produccion` el proceso registra la tool, `GET /api/v1/salud` y, desde M3 HO2, `GET /api/v1/legajos/{id}`. La revisión de HO1 queda en local y sin secreto. No hay CORS en producción: Faro llama desde su servidor. El esquema OpenAPI tampoco se publica ahí.
- La fecha de la denuncia guiada es el día en America/Argentina/Buenos_Aires (UTC-3, sin horario de verano). Un servidor en UTC adelanta ese día después de las 21:00 de Argentina. No se le pide al asegurado.
- La tool lee la fecha del siniestro como la dice una persona. Si falta el año, no lo inventa. La decisión está marcada con `# DEMO:` en `src/pampa/normalizar.py`.
- El estado de la tool es `incompleta` o `lista_para_revision`. Dentro del legajo, `EST_LEG` sigue siendo `completa` o `incompleta`. Ninguno de los dos es un veredicto.
- El legajo CRM sale con los nombres y el orden de `data/campos_crm.yaml`. El genérico renombra esas mismas claves.
- Railway corre la imagen del `Dockerfile`. `railway.json` fija el health check en `/api/v1/salud` y el comando de uvicorn sobre `$PORT`. El secreto no entra en la imagen. El servicio ya está publicado. El dominio no se versiona.
- El guardrail de cobertura queda en tres capas (descripción de la tool, `siguiente_paso` y prompt v2). El registro de clase está en `decisiones.md`, entrada del 2026-11-21.
- `pampa legajo --comparar` reusa la denuncia guiada en local, sin secreto y sin créditos. Arma el genérico y el CRM del mismo caso, con un solo identificador, para mostrar que quien denuncia no ve los nombres internos.

## Cierre de HO3

- No cambió el backend. La suite se corrió en la simulación de Faro, contra la tool real. Los JSON están en `evals/resultados-v3.json` y `evals/resultados-v4.json`.
- El «antes» es la v5 del constructor (prompt de v3, modo texto). El «después» es la v6, con el bloque de alcance de `docs/agente/prompt-v4.md` y la línea que prohíbe inventar teléfono, correo, dirección, sitio y la forma de aviso.
- v5 dio 12 de 12 «pasó». El evaluador aprobó P1 aunque la transcripción trae el 0800-333-2700. El criterio estricto lo marcó «no pasó». v6 pasó P1, F1, A1 y A2. El registro de clase está en `decisiones.md`, entradas del 2026-11-22.

## HO4

- `senales_para_revision` no entra al legajo ni a `data/campos_crm.yaml`. El estado y `siguiente_paso` no cambian. Los umbrales (60, 7, 15 y 2) son de diseño y están marcados en `src/pampa/senales.py`.
- `POL-N3W15` se agrega al final del generador, después de consumir la semilla. `denuncias.json` no cambia. El corte sigue en 40 denuncias, 14 y 26. Las pólizas pasan de 30 a 31.
- La fecha del siniestro acepta `hoy`, `ayer`, `anteayer` y `hace N días` (N número o palabra, de uno a diez). El día es el de America/Argentina/Buenos_Aires, el mismo de la fecha de denuncia. La decisión está marcada con `# DEMO:` en `_fecha_relativa`.
- El ejemplo del constructor es `POL-YLBC5` con fecha `ayer`: vigente, sin denuncias en la muestra y sin señales. `POL-N3W15` con el robo del 2026-04-03 queda como contraste. Esas dos señales (cerca del inicio y robo total con póliza nueva) no dependen de la fecha de hoy.
- F5 pasó en la v7. La tool devolvió también `denuncia_tardia`. El agente informó `DEN-KJW0U`, no mencionó las señales y, ante el plazo, remitió a los canales habituales. El JSON acumulado es `evals/resultados-v5.json`. El imprevisto está en `docs/transcripciones-ho4/fraude-imprevisto.md`.

## M3 HO1. Integración defensiva

- El CRM simulado vive en este repo, como proceso aparte: `pampa.crm` en `127.0.0.1:8001`. No es el CRM del partner. La memoria es del proceso y no hay base de datos.
- Cuando la demo de M3 conecte el agente al backend publicado, el CRM simulado va a tener que publicarse como segundo servicio. Esta sesión no lo publica. Railway sigue con la tool de `main`. La marca está en `src/pampa/crm.py`.
- El cliente usa `urllib` de la biblioteca estándar. No se sumó una dependencia. `CRM_BASE_URL` vacío significa que la tool arma el legajo y no llama al CRM: `registro` queda `no_intentado`.
- `registro` sale al lado del legajo. No entra en `data/campos_crm.yaml`. El `estado` de la tool y `siguiente_paso` no cambian. `no_registrado` quiere decir que el CRM no guardó el legajo. No es un veredicto de cobertura.
- Solo un 201, o un 200 o un 409 con el mismo `CLM_ID`, deja el legajo registrado. Si el id ya estaba guardado, el CRM responde 200 `ya_existe` con el mismo legajo y el mismo id. Un timeout después de guardar, seguido de un reintento, deja un solo registro.
- Se reintenta 429, 503, timeout y caída de conexión, con tope de 3 intentos y espera entre medias. Un 422 no se reintenta. Si el 429 trae `Retry-After`, se espera ese tiempo con un máximo de 5 segundos. Si el encabezado no viene, se usa `espera_demo_ms` de `data/crm_simulado.yaml`.
- La versión que da por registrado cualquier respuesta está en `registrar_ingenuo` y no es el camino por defecto. La marca `# DEMO:` de `registrar_legajo` cambia la llamada.
- El imprevisto `sp_m3_campos_obligatorios` se activa agregando `CANAL_AVISO` en `exigir_ademas`. El YAML se relee en cada pedido. El backend repite el nombre, lo marca fuera del contrato documentado y no inventa el valor.
- `fotos_danos:FOTO-XXXXX` queda `cargado` con esa referencia. Sin referencia, el documento sigue `pendiente_de_carga`. Una referencia que no cumple `FOTO-` y cinco caracteres no se guarda.
- El log anota estado, intentos y código. No anota relato, nombres ni patentes.

## M3 HO2. Identidad y secretos

Implementada en este repo el 2026-12-12. La configuración de Keycloak queda pendiente en `fde-energia-litoral` (carpeta local `kit-energia-del-litoral`), rama `m3`, como tarea aparte.

- Keycloak es el segundo servicio del proyecto SIGEC. Licencia Apache 2.0. Este repo solo es cliente. El realm de la demo es `seguros-pampa`, con un cliente: `pampa-liquidadores`. Los clientes `fde-c1-equipo-1` a `fde-c1-equipo-4` van en el realm `energia-litoral`, no en este.
- El secreto de la tool y el client secret de Keycloak son credenciales distintas. La primera autentica a la máquina. El segundo sirve para que la API pregunte si el token de una persona sigue vigente.
- `GET /api/v1/legajos/{id}` exige un Bearer. En cada llamada la API pregunta al endpoint de introspección. Hace falta issuer, cliente y client secret. Si falta alguno, o si Keycloak no responde, la respuesta es 401. Un token activo sin el rol `liquidador`, o de otro cliente, responde 403. Un issuer distinto responde 401. El rol se lee de `realm_access.roles`. Keycloak 26 responde `{ "active": false }` si el cliente que pregunta no está en `aud`. El realm pone a `pampa-liquidadores` en esa audiencia con un mapper. El refresh token no usa esa regla. El arreglo es el realm, no un atajo en Pampa: si se aceptara el JWT sin introspección, la revocación del paso 6 no se vería.
- Pedir el token con usuario y contraseña (Direct Access Grants) es un atajo de la demo. Un SSO real usa el flujo del navegador. El registro de clase está en `decisiones.md`, entrada del 2026-12-12.
- En local, `data/secretos_tool.yaml` se relee en cada llamada y suma sus valores a `TOOL_SECRET`. Con `PAMPA_ENTORNO=produccion` ese archivo no se lee, aunque viaje en la imagen. En el servicio publicado, `TOOL_SECRET` puede traer el valor viejo y el nuevo separados por una coma. Guardar la variable reinicia el proceso. Después queda solo el nuevo.
- `autorizar_ingenuo` guarda la primera lista de secretos y cada token que ya pasó. No es el camino por defecto. La marca `# DEMO:` de `autorizar` cambia la llamada. Las pruebas cubren las dos versiones con un consultor falso: no hace falta el Keycloak publicado.
- Cualquier liquidador del realm ve cualquier legajo de la muestra. Asignar un legajo a una persona queda marcado en `src/pampa/api.py`.
- El `GET` del CRM simulado, en el puerto 8001, sigue abierto: es el partner de HO1. El liquidador entra por la API.
- El log anota el motivo (`secreto_rechazado`, `identidad_rechazada`). No anota el secreto, el token, el client secret, el relato ni la patente.
- No se sumó una dependencia. La introspección usa `urllib`, igual que el cliente del CRM.

## M3 HO3. Compliance

Implementada en este repo el 2026-12-14.

- Las fotos no pasan por el agente. Viven en `data/fotos/` (gitignored). El CRM solo acepta `FOTO-` y cinco caracteres en `DOC_ADJ`.
- El enlace de `siguiente_paso` es de subida, HMAC-SHA256, cinco minutos, `uso=subir`. No abre la lectura. Ver la foto es `GET /api/v1/fotos/{id}` con el token de HO2 o con `uso=ver`.
- `PAT_VEH` en la tool deja los últimos tres caracteres. El cuerpo que se registra en el CRM sigue completo. El enmascarado cubre Mercosur (`AA123BB`) y el formato anterior (`ABC123`), más los de la muestra.
- Las trazas pasan por `emitir`. Sin `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y `LANGFUSE_BASE_URL` (o `LANGFUSE_HOST` de respaldo), solo el log local. Con esas variables, POST OTLP JSON a `/api/public/otel/v1/traces` con Basic Auth, `x-langfuse-ingestion-version: 4` y timeout 2 s. Un fallo no cambia la respuesta de la tool. `/api/public/ingestion` responde 410 en Langfuse Cloud desde el 16/11/2026.
- El error de demo está en `guardar_ingenuo`, `ajustar_ingenuo` y `emitir_ingenuo`. El imprevisto es `sp_m3_fotos`.
- No se sumó el SDK de Langfuse (MIT): el POST usa `urllib`. HMAC y el almacén son biblioteca estándar.
- El chat de Faro queda como riesgo residual en `docs/seguridad.md`.

## M3 HO4. Producción y handoff

Implementada en este repo el 2026-12-14.

- `emitir` suma eventos operativos enmascarados: `registro_crm` (estado, intentos, código, `duracion_ms`), `secreto_rechazado`, `identidad_rechazada`, `foto_enlace_rechazado` (`vencido` o `firma`) y `latencia_pedido`. Langfuse sigue opcional: sin variables, solo el log local. Con variables, el exportador de `trazas.py` usa OTLP, no el SDK.
- El error de demo es documental: `docs/runbook_ingenuo.md` no responde quién atiende a las 3 AM. La versión que se deja es `docs/runbook.md`.
- `docs/handoff.md` es la entrega a IT de Seguros Pampa. No describe el curso. La revisión con Valeria queda “aprobado con condiciones”.
- Esta sesión no lleva imprevisto.
- No se sumó Prometheus ni el SDK de Langfuse.

## M4 HO1. Medir el retorno

Implementada en este repo el 2026-12-26.

- El lote del piloto vive en `data/piloto/resultados_piloto.csv`. Semilla `20261226`. 1.200 denuncias ficticias, 8 semanas de ingreso, seguidas hasta el cierre. 600 por canal. Cierra 35% y 70% completas, 1,5 horas por incompleta y ciclo 41 y 33.
- El canal guiado recibió más siniestros simples porque la gente eligió el canal. Crudo: +35 puntos de completas y 8 días menos. Ajustado a la mezcla tradicional: +25 puntos y 6 días menos. Por tipo, las completas mejoran menos que el crudo. El ciclo de robo parcial baja 10 días, con 40 casos guiados: no se generaliza.
- `pampa retorno` llama a `retorno_defensivo`. Muestra 315 horas observadas, USD 6.300, y 225 horas ajustadas, USD 4.500. Lo atribuible es lo ajustado. El precio del piloto es USD 6.680: USD 2.500 al mes por 2 meses, más USD 4 por 420 legajos completos. No se llegó a los 30 días.
- La demora va aparte, como estimación y no como caja: 6 días ajustados × 600 denuncias × USD 6 = USD 21.600. No se suma a las horas. Los reclamos ante el organismo de control no se midieron en el piloto.
- `retorno_ingenuo` suma horas y demora como ahorro, ignora el sesgo y proyecta a 2.400. El desglose de USD 140.400 es USD 25.200 de horas más USD 115.200 de demora: 2.400 × 8 días × USD 6. No es el camino por defecto. La marca `# DEMO:` de `retorno` cambia la llamada.
- USD 20 la hora y USD 6 por día abierto son cifras de Finanzas. No se midieron en el piloto.
- No se sumó una dependencia. El CSV lo lee la biblioteca estándar.

## M4 HO2, HO3 y HO4

Documentos de clase, sin código nuevo de producto. HO2 es la demo a directivos. HO3 es `docs/fase-2.md`: 900 horas, USD 18.000 contra USD 8.260, con la tasa ajustada del 60%. El caso se sostiene sin contar la demora. La condición 5 sale si el costo por legajo completo supera lo acordado, o si se cobran legajos que un liquidador devuelve por incompletos. Un precio mayor por más legajos completos no es motivo de salida. HO4 es el banco de objeciones, la retro y el ensayo de 10 + 10.
