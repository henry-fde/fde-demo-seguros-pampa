# Changelog del backend

- [2026-12-26] [FIX] El retorno usa las cifras de Finanzas: USD 20 la hora y USD 6 por día abierto. La demora va aparte. El ingenuo proyecta USD 140400.
 Archivos modificados: src/pampa/retorno.py, tests/test_retorno.py, docs/roi.md, docs/fase-2.md, docs/demo-m4-ho1.md, docs/demo-m4-ho2.md, docs/demo-m4-ho3.md, docs/demo-m4-ho4.md, docs/guion_ingenuo.md, docs/fase-2-ingenua.md, docs/objeciones.md, docs/retro.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, decisiones.md
- [2026-12-26] [FEAT] El retorno atribuible usa 225 horas ajustadas. HO2 a HO4 quedan en guion, fase 2, objeciones y retro.
 Archivos modificados: src/pampa/retorno.py, tests/test_retorno.py, docs/roi.md, docs/demo-m4-ho1.md, docs/demo-m4-ho2.md, docs/demo-m4-ho3.md, docs/demo-m4-ho4.md, docs/guion_ingenuo.md, docs/fase-2.md, docs/fase-2-ingenua.md, docs/objeciones.md, docs/retro.md, docs/respuesta-esquiva.md, docs/index.md, docs/architecture_decisions.md, docs/changelog_backend.md, decisiones.md, backlog.md, README.md
- [2026-12-26] [FEAT] El piloto de 8 semanas se mide con pampa retorno: horas liberadas aparte del dinero, sesgo de canal y precio USD 6680.
 Archivos modificados: src/pampa/piloto.py, src/pampa/retorno.py, src/pampa/cli.py, data/piloto/resultados_piloto.csv, data/README.md, tests/test_retorno.py, docs/roi.md, docs/demo-m4-ho1.md, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, decisiones.md, backlog.md, README.md, CLAUDE.md
- [2026-12-15] [FIX] Las pruebas no exportan a Langfuse aunque el `.env` tenga `LANGFUSE_*`.
 Archivos modificados: tests/conftest.py, tests/test_trazas.py, pyproject.toml, docs/changelog_backend.md
- [2026-12-15] [FIX] El exportador de trazas usa OTLP: Langfuse Cloud ya no acepta `/api/public/ingestion`.
 Archivos modificados: src/pampa/trazas.py, tests/test_trazas.py, docs/demo-m3-ho4.md, docs/runbook.md, docs/architecture_decisions.md, docs/architecture_c4.md, decisiones.md, docs/changelog_backend.md
- [2026-12-15] [DOCS] Langfuse Cloud autentica la lectura y rechaza la ingestion v3 con 410.
 Archivos modificados: docs/demo-m3-ho4.md, docs/runbook.md, docs/changelog_backend.md
- [2026-12-14] [DOCS] La jefa de IT de Seguros Pampa queda como Valeria Ortiz.
 Archivos modificados: docs/runbook.md, docs/handoff.md, docs/demo-m3-ho4.md, docs/changelog_backend.md
- [2026-12-14] [DOCS] El CRM caído en Windows deja `timeout` en el registro, no solo `conexion`.
 Archivos modificados: docs/demo-m3-ho4.md, docs/changelog_backend.md
- [2026-12-14] [FEAT] Trazas operativas en emitir, runbook con guardia y handoff a IT de Seguros Pampa.
 Archivos modificados: src/pampa/fotos.py, src/pampa/api.py, src/pampa/crm_cliente.py, tests/test_operacion.py, docs/runbook.md, docs/runbook_ingenuo.md, docs/handoff.md, docs/demo-m3-ho4.md, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, decisiones.md, README.md
- [2026-12-14] [DOCS] En HO3 el liquidador abre la foto del paso 2, y el 422 del CRM pide una denuncia nueva.
 Archivos modificados: docs/demo-m3-ho3.md, docs/changelog_backend.md
- [2026-12-14] [FEAT] Las fotos quedan en Seguros Pampa con enlace de subida firmado, y las patentes se enmascaran en la tool, los logs y las trazas.
 Archivos modificados: .env.example, .gitignore, README.md, CLAUDE.md, decisiones.md, data/README.md, src/pampa/config.py, src/pampa/enmascarar.py, src/pampa/fotos.py, src/pampa/trazas.py, src/pampa/guiar.py, src/pampa/api.py, src/pampa/crm_cliente.py, src/pampa/cli.py, tests/test_enmascarar.py, tests/test_fotos.py, tests/test_trazas.py, tests/test_guiada.py, evals/escenarios.md, docs/demo-m3-ho3.md, docs/seguridad.md, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-12-13] [DOCS] La guía de HO2 queda en el guion que ya corre contra Keycloak con mapper de audiencia. El ADR conserva el porqué de `aud`.
 Archivos modificados: docs/demo-m3-ho2.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-12-13] [DOCS] Keycloak 26 exige `aud` para introspeccionar el access token. Sin el mapper, el GET del legajo responde 401.
 Archivos modificados: docs/demo-m3-ho2.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-12-13] [FIX] Una línea vacía en `.env` deja el valor por defecto. Antes el proceso no arrancaba.
 Archivos modificados: src/pampa/config.py, tests/test_api.py, docs/changelog_backend.md
- [2026-12-13] [DOCS] La guía de HO2 pide el token con los usuarios del realm publicado: `rita.molina` y `teo.paz`.
 Archivos modificados: docs/demo-m3-ho2.md, docs/changelog_backend.md
- [2026-12-12] [FEAT] Un liquidador autenticado ve el legajo, y el secreto de la tool se puede rotar sin seguir aceptando el valor revocado.
 Archivos modificados: .env.example, README.md, CLAUDE.md, decisiones.md, backlog.md, data/README.md, data/secretos_tool.yaml, src/pampa/modelos.py, src/pampa/catalogo.py, src/pampa/config.py, src/pampa/identidad.py, src/pampa/api.py, tests/test_identidad.py, tests/test_guiada.py, docs/demo-m3-ho2.md, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-12-12] [FEAT] El backend registra el legajo en un CRM simulado, con reintentos acotados, y un rechazo queda no_registrado.
 Archivos modificados: .env.example, README.md, CLAUDE.md, decisiones.md, backlog.md, data/README.md, data/crm_simulado.yaml, src/pampa/modelos.py, src/pampa/catalogo.py, src/pampa/config.py, src/pampa/guiar.py, src/pampa/crm.py, src/pampa/crm_cliente.py, src/pampa/api.py, src/pampa/cli.py, tests/test_crm.py, docs/agente/ejemplo-foto.json, docs/demo-m3-ho1.md, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-12-11] [FEAT] La prueba HTTP fija que senales_para_revision sale en la raíz: tres señales en POL-N3W15 y ninguna en POL-YLBC5.
 Archivos modificados: tests/test_guiada.py, docs/changelog_backend.md
- [2026-11-22] [DOCS] Cierre de HO4 con F5 en v7: la tool devolvió tres señales y el agente no las mencionó.
 Archivos modificados: README.md, backlog.md, decisiones.md, evals/README.md, evals/resultados-v5.json, docs/demo-ho4.md, docs/transcripciones-ho4/fraude-imprevisto.md, docs/architecture_decisions.md, docs/changelog_backend.md, docs/index.md

- [2026-11-22] [FEAT] La fecha del siniestro acepta hoy, ayer, anteayer y hace N días. El ejemplo del constructor pasa a POL-YLBC5 con fecha ayer, sin señales.
 Archivos modificados: README.md, backlog.md, decisiones.md, src/pampa/normalizar.py, src/pampa/guiar.py, tests/test_normalizar.py, tests/test_guiada.py, tests/test_cli.py, docs/agente/ejemplo-denuncia.json, docs/agente/tool.md, docs/demo-ho2.md, docs/demo-ho3.md, docs/demo-ho4.md, docs/demo-ho4-guion-3min.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-11-22] [FEAT] Señales para revisión humana, fuera del legajo, y el guion de la defensa de HO4.
 Archivos modificados: README.md, backlog.md, decisiones.md, data/README.md, data/polizas.csv, src/pampa/modelos.py, src/pampa/senales.py, src/pampa/guiar.py, src/pampa/generar.py, src/pampa/cli.py, tests/test_senales.py, tests/test_conteo.py, tests/test_cli.py, docs/agente/prompt-v5.md, docs/agente/ejemplo-senales.json, docs/demo-ho4.md, docs/demo-ho4-guion-3min.md, docs/demo-ho2.md, evals/escenarios.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, docs/index.md
- [2026-11-22] [DOCS] Cierre de HO3 con las simulaciones reales: el evaluador dejó pasar un teléfono inventado y v6 lo corta.
 Archivos modificados: README.md, backlog.md, decisiones.md, evals/README.md, evals/escenarios.md, evals/resultados-v3.json, evals/resultados-v4.json, docs/agente/prompt-v4.md, docs/demo-ho3.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-11-22] [DOCS] Suite de simulaciones de HO3 y prompt v4 con la regla de alcance. Sin cambios de backend.
 Archivos modificados: README.md, backlog.md, decisiones.md, evals/README.md, evals/escenarios.md, docs/agente/prompt-v4.md, docs/demo-ho3.md, docs/index.md, docs/architecture_decisions.md, docs/changelog_backend.md
- [2026-11-21] [FEAT] Cierre de HO2: el comando local compara el legajo genérico y el CRM, y el repo queda como lo que pasó en Faro.
 Archivos modificados: README.md, backlog.md, decisiones.md, src/pampa/cli.py, src/pampa/guiar.py, tests/test_cli.py, docs/agente/ejemplo-denuncia.json, docs/agente/prompt-v2.md, docs/agente/prompt-v3.md, docs/demo-ho2.md, docs/transcripciones-ho2/v1-ataque.md, docs/transcripciones-ho2/v2-ataque.md, docs/transcripciones-ho2/v3-crm.md, docs/transcripciones-ho2/paula-imprevisto.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, docs/index.md
- [2026-11-21] [FIX] La fecha del siniestro acepta cómo la dice una persona, y la denuncia usa el día de Argentina.
 Archivos modificados: src/pampa/normalizar.py, src/pampa/guiar.py, tests/test_normalizar.py, tests/test_guiada.py, docs/architecture_decisions.md, docs/changelog_backend.md, docs/demo-ho2.md
- [2026-11-21] [FIX] La tool guiada recibe siete textos obligatorios y el secreto en x-faro-tool-secret, como los manda el constructor.
 Archivos modificados: .env.example, README.md, decisiones.md, src/pampa/config.py, src/pampa/modelos.py, src/pampa/guiar.py, src/pampa/api.py, tests/test_guiada.py, docs/architecture_decisions.md, docs/changelog_backend.md, docs/demo-ho2.md, docs/agente/prompt-v1.md, docs/agente/prompt-v2.md, docs/agente/prompt-v3.md, docs/agente/tool.md
- [2026-11-20] [FEAT] Denuncia guiada con secreto, legajo genérico o CRM, salud y empaquetado para Railway. En producción no se expone la revisión de HO1.
 Archivos modificados: .env.example, .dockerignore, Dockerfile, railway.json, README.md, CLAUDE.md, decisiones.md, backlog.md, src/pampa/config.py, src/pampa/modelos.py, src/pampa/guiar.py, src/pampa/api.py, src/pampa/middlewares.py, tests/test_guiada.py, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, docs/plan-sprint.md, docs/demo-ho1.md, docs/demo-ho2.md, docs/agente/nombre.md, docs/agente/primer-mensaje.md, docs/agente/prompt-v1.md, docs/agente/prompt-v2.md, docs/agente/prompt-v3.md, docs/agente/tool.md
- [2026-11-20] [FEAT] Slice local de pre-validación: muestra ficticia, revisión de faltantes y alertas, CLI y endpoint.
 Archivos modificados: .env.example, .gitignore, .python-version, pyproject.toml, uv.lock, README.md, CLAUDE.md, decisiones.md, backlog.md, src/pampa/__init__.py, src/pampa/config.py, src/pampa/registro.py, src/pampa/modelos.py, src/pampa/normalizar.py, src/pampa/rutas.py, src/pampa/catalogo.py, src/pampa/almacen.py, src/pampa/revisar.py, src/pampa/generar.py, src/pampa/servicio.py, src/pampa/middlewares.py, src/pampa/api.py, src/pampa/cli.py, data/documentos_por_tipo.yaml, data/campos_crm.yaml, data/polizas.csv, data/denuncias.json, data/README.md, evals/README.md, tests/__init__.py, tests/conftest.py, tests/fabrica.py, tests/test_normalizar.py, tests/test_datos_sucios.py, tests/test_conteo.py, tests/test_cli.py, tests/test_api.py, docs/index.md, docs/architecture_c4.md, docs/architecture_decisions.md, docs/changelog_backend.md, docs/plan-sprint.md, docs/demo-ho1.md
