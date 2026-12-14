# Modelo de amenazas · M3 HO3

Compliance del piloto de denuncias de auto. Una página. El resto de las decisiones está en `architecture_decisions.md`.

## Qué se protege

- Las fotos de los daños: bytes en el almacén de Seguros Pampa, no en Faro ni en el CRM del partner.
- La referencia opaca `FOTO-XXXXX` en `DOC_ADJ`. No una URL pública.
- Patentes, nombres ficticios de la muestra y, si aparecen, teléfonos, correos y DNI, fuera de logs, trazas y de la respuesta de la tool hacia Faro.
- El token del liquidador y el secreto de la tool, como en HO2.
- La clave HMAC de los enlaces firmados (`PAMPA_FOTO_FIRMA`).

## Quién podría atacarlo

- Quien habla en el chat (asegurado o alguien que se hace pasar).
- Quien intercepta o reusa un enlace de subida o de vista.
- Un operador o un proceso que copie logs y trazas.
- El partner del CRM, si el legajo llevara la foto o una URL abierta.
- Un modelo alojado fuera de Pampa (Faro, ElevenLabs, Langfuse si está configurado).

## Por dónde

- El chat de Faro: el texto llega al modelo del agente antes de este backend.
- `POST /api/v1/denuncias/guiada`: relato, patente y tercero en el cuerpo de la tool.
- `PUT /api/v1/fotos/{id}` con firma de subida. `GET` de la misma ruta con token o firma de vista.
- `GET /api/v1/publico/fotos/{id}`: solo tiene archivo si se activó el camino ingenuo.
- Logs JSON a stderr y el envío opcional a Langfuse.
- El POST al CRM simulado, con el legajo completo.

## Qué lo mitiga

- Las fotos no pasan por el agente. La instrucción de carga sale en `siguiente_paso`, con un enlace de subida firmado, de corta duración, sin permiso de lectura.
- Ver la foto exige el rol `liquidador` (introspección en Keycloak) o un enlace firmado de vista, aparte del de subida.
- El CRM rechaza una referencia que no sea `FOTO-` y cinco caracteres.
- El enmascarado corre antes de logs, trazas y de la tool hacia Faro. `PAT_VEH` en esa respuesta deja solo los últimos tres caracteres. El cuerpo que va al CRM sigue completo.
- Langfuse es opcional. Timeout corto. Si falla, la traza queda local y la respuesta de la tool no se corta.
- Secretos en el entorno. El directorio `data/fotos/` no se versiona.

## Residuos

El asegurado escribe en Faro. Ese texto, con patente o nombre, llega al modelo de ElevenLabs antes de que Pampa pueda enmascararlo. La respuesta de la tool, ya enmascarada, vuelve a ese mismo modelo. Pampa no opera Faro: no puede afirmar que ElevenLabs no vio la patente. Eso queda como riesgo residual, con mitigación de prompt y de contrato, no de este backend.
