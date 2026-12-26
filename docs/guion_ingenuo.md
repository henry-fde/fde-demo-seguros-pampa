# Guion ingenuo

# DEMO: para rehacer el error en vivo, abre este archivo. Empieza por la arquitectura e infla el retorno.

## Apertura

El sistema tiene una CLI, una API en Railway, un CRM simulado, Keycloak, Faro sobre ElevenLabs y Langfuse por OTLP. La tool recibe siete textos. El secreto va en un encabezado. Las fotos usan HMAC. El liquidador se autentica con introspección.

## Arquitectura

Primero el contexto C4, después los contenedores, después los componentes. El asegurado habla con Faro. Faro llama a `POST /api/v1/denuncias/guiada`. El backend registra en el CRM simulado. El liquidador ve el legajo.

## Retorno

El canal guiado pasó de 35% a 70% y de 41 a 33 días. Eso vale USD 140400 proyectado a 2.400 denuncias: USD 25200 de horas más USD 115200 de demora. El piloto se pagó solo. En la fase siguiente se puede garantizar el plazo.

## Cierre

Cuando IT publique el servicio, el retorno escala solo.
