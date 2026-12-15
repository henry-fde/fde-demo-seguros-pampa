# Runbook

Operación del asistente de denuncia de autos de Seguros Pampa. El agente no decide cobertura. Las trazas salen por `emitir`: log JSON local y, si están las variables, Langfuse. No llevan patentes, relatos en claro ni secretos.

# DEMO: para rehacer el error en vivo, abre `docs/runbook_ingenuo.md`. Ahí no hay quién atiende a las 3 AM.

## Cómo se detecta cada falla esperada

Las trazas locales son líneas JSON a stderr, `mensaje: "traza"`, con `contexto.nombre` y `contexto.carga`. Nombres útiles:

| Nombre | Qué indica |
| --- | --- |
| `registro_crm` | El CRM guardó o no. Trae `estado`, `intentos`, `codigo` y `duracion_ms` |
| `secreto_rechazado` | La tool llegó con un secreto que ya no entra |
| `identidad_rechazada` | Token ausente, inactivo, sin rol o Keycloak no respondió (`motivo`) |
| `foto_enlace_rechazado` | Enlace de foto inválido. `motivo` es `vencido` o `firma` |
| `latencia_pedido` | Duración de la tool, en milisegundos |
| `denuncia_guiada` | Pre-validación. El relato llega enmascarado |

Códigos de `registro_crm` que ya existen: `conexion`, `timeout`, `tope`, `transitorio`, `campos_obligatorios`.

## CRM caído o con límite

**Detectar.** `registro_crm` con `estado: no_registrado` y `codigo: conexion` o `timeout` (caído) o `tope` (429). La CLI dice “Registro: no_registrado” y “Intentos: 3”. El `GET` de salud del CRM no responde.

**Hacer.** Comprobá el proceso del CRM (o el partner, en producción). No reintentes a mano en un bucle: el backend ya hace tres intentos. Si es tope, esperá el `Retry-After` y subí el cupo con quien opera el CRM. No inventes campos que el contrato no tiene.

**Volver atrás.** Si el cambio fue de este servicio, publicá la revisión anterior (imagen previa del despliegue). El CRM del partner no se “revierte” desde aquí: se deja de enviar hasta que ellos confirmen.

## Keycloak sin responder

**Detectar.** `identidad_rechazada` con `motivo: identidad_no_disponible` o `sin_configuracion`. El `GET` del legajo o de la foto responde 401. La tool sigue andando: el secreto de la máquina no pasa por Keycloak.

**Hacer.** El dueño de identidad en IT (Mesa de Identidad) revisa el realm `seguros-pampa` y el cliente `pampa-liquidadores`. No uses el client secret como secreto de la tool. Si Keycloak está bien y el token está revocado, es el resultado esperado: no “arregles” aceptando el JWT sin introspección.

**Volver atrás.** Restaurar la configuración del cliente en Identidad, no un atajo en Pampa.

## Secreto de la tool comprometido

**Detectar.** `secreto_rechazado` en ráfaga, o un aviso de que el valor filtró. En local, `data/secretos_tool.yaml` se relee en cada llamada. En el servicio publicado, `TOOL_SECRET` puede traer viejo y nuevo separados por coma.

**Hacer.** Poné el valor nuevo junto al viejo, confirmá que la tool entra con el nuevo, quitá el viejo. Guardar la variable reinicia el proceso. No rotés el client secret de Keycloak en el mismo paso: es otra credencial.

**Volver atrás.** Si el valor nuevo no llegó a Faro, dejá otra vez el par viejo,nuevo hasta completar la rotación. No vuelvas a un valor que ya se filtró.

## Enlace de foto vencido

**Detectar.** `foto_enlace_rechazado` con `motivo: vencido`. El `GET` o el `PUT` responde 401. El TTL es de cinco minutos. Un enlace de subida no sirve para ver.

**Hacer.** Pedí otro enlace de subida con la tool, o un enlace de vista con un liquidador autenticado. No publiques `/api/v1/publico/fotos/`.

## Despliegue fallido

**Detectar.** Salud 500 o el proceso no arranca. Una línea vacía en `.env` no pisa el valor por defecto; un secreto mal citado sí.

**Hacer.** No dejes el servicio a medias. Volvé a la imagen anterior del mismo servicio. Comprobá `GET /api/v1/salud`. No toques el servicio que todavía atiende el chat hasta que Valeria lo indique.

**Volver atrás.** Despliegue de la revisión previa. No borres etiquetas. El almacén local de fotos no viaja en la imagen: no lo asumas restaurado.

## Langfuse, cuando existan las variables

Sin `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y `LANGFUSE_BASE_URL` (o `LANGFUSE_HOST`), no hay llamada. Para conectar, sin cambiar código:

1. Cargá las tres variables en el proceso de la API. No las imprimas.
2. Reiniciá la API.
3. Dispará una denuncia de prueba y un registro al CRM.
4. `emitir` manda OTLP a `POST /api/public/otel/v1/traces`. En Langfuse, `GET /api/public/v2/observations` lista las mismas trazas (`registro_crm`, `denuncia_guiada`, `latencia_pedido`), con patentes y nombres ya enmascarados.
5. Si Langfuse no responde, la tool no se corta: queda `traza_langfuse_local` en el log.

## ¿Quién atiende a las 3 AM?

Contactos ficticios del piloto, hasta que IT cargue los reales.

| Rol | Quién | Canal | Tiempo de respuesta |
| --- | --- | --- | --- |
| Guardia L1 | Nora Quispe | canal `#pampa-denuncias` y interno 4501 | acuse en 15 minutos |
| Escalamiento L2 | Valeria Ortiz, jefa de IT | mismo canal, mención `@valeria.ortiz` | 30 minutos si L1 no cierra |
| Identidad (Keycloak) | Mesa de Identidad, turno noche | canal `#pampa-identidad` | 30 minutos para 401 masivos del liquidador |
| CRM del partner | Mesa del partner, según contrato | el ticket que abre L1 | el SLA del contrato, no el de este piloto |

Fuera de horario no se pagina el celular personal. Si el incidente es el CRM caído, L1 confirma las trazas `registro_crm` y escala a Valeria si a los 15 minutos no hay proceso o partner en línea.
