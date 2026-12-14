# Runbook (ingenuo)

Cómo se opera el asistente de denuncia de Seguros Pampa. Esta versión no alcanza para un incidente de madrugada.

## Cómo se detecta

Si alguien avisa que “no anda”, mira los logs JSON a stderr. Busca mensajes `registro_crm`, `secreto_rechazado` o `identidad_rechazada`. Si el CRM no responde, el registro queda `no_registrado`.

## Qué hacer

Reinicia el proceso. Si sigue mal, avisa por el grupo. No hay un número de guardia ni un tiempo de respuesta.

## Cómo volver a una versión anterior

Publicá otra vez la imagen anterior. No hay dueño de esa decisión en este documento.

## Marca `# DEMO:`

Esta es la versión que se abre en vivo para mostrar el hueco. La que se deja es `docs/runbook.md`.
