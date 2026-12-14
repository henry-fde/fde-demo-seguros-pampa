# Handoff a IT de Seguros Pampa

Entrega del piloto de denuncias de auto al equipo de IT. Dueña de la recepción: Valeria Ortiz. El sistema pre-valida y deriva a una persona. No decide cobertura.

## Qué se entrega

- El servicio HTTP de la tool, la salud, el legajo del liquidador y las fotos (subida firmada y vista).
- El CRM simulado de este piloto, solo para ensayos. El CRM de producción es del partner y todavía no está conectado.
- El almacén local de fotos (`FOTO-XXXXX`). El CRM solo guarda esa referencia, nunca una URL.
- El enmascarado de patentes (Mercosur y el formato anterior) en logs, trazas y en la respuesta de la tool.
- Runbook de operación (`docs/runbook.md`) y este handoff.
- Identidad del liquidador contra Keycloak, realm `seguros-pampa`, cliente `pampa-liquidadores`, rol `liquidador`.

No se entrega un veredicto automático, carga de archivos por el chat, ni el CRM real.

## Accesos y dueño de cada cosa

| Qué | Dueño en Seguros Pampa | Notas |
| --- | --- | --- |
| API de denuncias | IT, Valeria Ortiz | Secretos por variables de entorno. Ninguno en el código |
| Secreto de la tool | IT, Valeria Ortiz | Credencial de la máquina. Rotación: valor viejo y nuevo, después solo el nuevo |
| Keycloak (identidad del liquidador) | Mesa de Identidad, reporta a Valeria | No es el secreto de la tool. El client secret no se mezcla |
| CRM de siniestros | Partner, con contrato que firma IT | Este piloto habla con un simulado |
| Fotos de daños | IT, Valeria Ortiz | Hoy archivos locales. Producción pide un almacén de la compañía |
| Trazas y Langfuse | IT, Valeria Ortiz | Hoy log local. Langfuse cuando existan las variables |
| Runbook y guardia | IT, Valeria Ortiz | Los nombres de las 3 AM del runbook son del piloto, no los de producción |
| Decisión de cobertura | Liquidadores | Fuera de este sistema |

## Cómo se opera

- Salud: `GET /api/v1/salud`.
- Tool: `POST /api/v1/denuncias/guiada` con el secreto en el encabezado configurado.
- Registro al CRM: la tool, si hay URL de CRM, o el comando local `pampa registrar`.
- Fotos: el asegurado sube con el enlace `uso=subir` (cinco minutos). El liquidador ve con token o con `uso=ver`.
- Logs JSON a stderr. Las trazas operativas salen de `emitir` (CRM, secretos, identidad, fotos, latencia).
- Un cambio de código pide reiniciar la API. `data/secretos_tool.yaml` y `data/crm_simulado.yaml` se releen en cada pedido, solo en local.

El detalle de fallas, rollback y guardia está en `docs/runbook.md`.

## Qué queda pendiente

- Cuenta y variables de observabilidad (`LANGFUSE_*`).
- Contrato, credenciales y URL del CRM real.
- Almacén de fotos de producción, con retención.
- Contactos de guardia reales, en lugar de los ficticios del piloto.
- Ensayo de rotación del secreto de la tool en el entorno que va a producción.
- Política de qué se guarda de cada denuncia y por cuánto tiempo (legajo en el CRM, bytes de foto, trazas ya enmascaradas).

## Revisión con Valeria

**Resultado: aprobado con condiciones.**

Condiciones de la jefa de IT, a cerrar antes de producción:

1. Contactos de guardia reales (no los nombres del piloto) cargados en el runbook.
2. Credenciales y contrato del CRM real, con SLA de la mesa del partner.
3. Almacenamiento de fotos de producción, fuera del disco local de la demo.
4. Observabilidad conectada, con el enmascarado verificado en un caso que traiga patente.
5. Rotación del secreto de la tool ensayada en el entorno destino.
6. Definido qué se guarda de cada denuncia y por cuánto tiempo.

Hasta entonces el piloto sigue en pre-validación: no decide cobertura y no reemplaza al liquidador.
