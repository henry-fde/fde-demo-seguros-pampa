# Arquitectura C4

La CLI sigue en local. La tool de la denuncia guiada se publica en Railway. No hay base de datos en este repo. El CRM simulado corre en otro proceso, solo en local, y no está publicado. Keycloak es un sistema externo: el segundo servicio del proyecto SIGEC. Su configuración vive en el otro repo y esta sesión no lo despliega. El retorno del piloto se mide en local, con `pampa retorno` y el CSV de `data/piloto/`.

## 1. Contexto

```mermaid
C4Context
    title Contexto del asistente de denuncia

    Person(asegurado, "Asegurado", "Cuenta el siniestro de su auto por chat")
    Person(armador, "Armador de legajo", "Reúne datos y carga el legajo")
    Person(liquidador, "Liquidador", "Ve el legajo y decide la cobertura fuera de este sistema")
    System(asistente, "Asistente de denuncia", "Pre-valida denuncias de auto y deriva a una persona")
    System(crmsim, "CRM simulado", "Sustituto local del partner, con tope y campos exigidos")
    System_Ext(faro, "Faro AI", "Constructor del agente sobre ElevenLabs")
    System_Ext(crm, "CRM de siniestros", "Lo opera un partner. Sigue sin conexión")
    System_Ext(keycloak, "Keycloak", "Realm seguros-pampa para esta demo y realm energia-litoral para el otro equipo")
    System_Ext(langfuse, "Langfuse", "Trazas opcionales. Si no hay variables, no se llama")

    Rel(asegurado, faro, "Habla por chat")
    Rel(faro, asistente, "Llama a la tool", "HTTPS")
    Rel(asistente, crmsim, "Registra el legajo, sin la foto", "HTTP")
    Rel(asistente, armador, "Devuelve faltantes, el legajo y el registro")
    Rel(liquidador, asistente, "Consulta el legajo y las fotos", "HTTPS")
    Rel(asistente, keycloak, "Pregunta si el token sigue vigente", "HTTPS")
    Rel(asistente, langfuse, "Trazas enmascaradas, si hay LANGFUSE_*", "HTTPS")
    Rel(asegurado, asistente, "Sube la foto con el enlace firmado", "HTTPS")
    Rel(armador, liquidador, "Entrega el legajo")
    Rel(armador, crm, "Carga el legajo a mano en el CRM real")
```

| Elemento | Responsabilidad |
| --- | --- |
| Asegurado | Describe el hecho. En el chat no adjunta archivos. Carga la foto en el canal de Pampa |
| Armador de legajo | Pide lo que falta y mira si el CRM simulado guardó el legajo |
| Liquidador | Decide la cobertura. Ve el legajo si Keycloak lo reconoce en el realm `seguros-pampa` con el rol `liquidador` |
| Keycloak | Identidad del liquidador. Segundo servicio del proyecto SIGEC. Lo configura el otro repo |
| Asistente de denuncia | Pre-valida y, si no falta nada, arma el legajo y lo registra en el CRM simulado |
| CRM simulado | Acepta el legajo con tope, errores transitorios y campos exigidos. Solo local |
| Faro AI | Aloja el agente. El instructor pega prompt y tool. Esta sesión no lo usa |
| Langfuse | Trazas opcionales. Sin variables, el backend no lo llama |
| CRM de siniestros | Sistema externo del partner. Sigue sin conexión |

## 2. Contenedores

```mermaid
C4Container
    title Contenedores

    Person(operador, "Operador", "Corre la CLI y configura Faro y Railway")
    Person(asegurado, "Asegurado", "Habla con el agente")
    System_Ext(faro, "Agente Faro", "ElevenLabs", "Prompt, voz y tool HTTPS")
    Container(cli, "CLI pampa", "Python 3.12", "Revisa, compara, registra y mide el retorno en local")
    Person(liquidador, "Liquidador", "Ve el legajo y decide fuera del sistema")
    Container(api, "API HTTP", "FastAPI en Railway", "Tool guiada, salud y consulta del legajo")
    Container(crmsim, "CRM simulado", "FastAPI, solo local", "Tope, 503 y campos exigidos")
    ContainerDb(muestra, "Datos de muestra", "CSV, JSON y YAML", "Pólizas, denuncias, catálogo, secretos de demo y piloto")
    ContainerDb(fotos, "Almacén de fotos", "Archivos locales", "Bytes de FOTO-XXXXX, fuera de git")
    Container_Ext(idp, "Keycloak", "Imagen oficial en Railway", "Realm seguros-pampa, cliente pampa-liquidadores")
    Container_Ext(langfuse, "Langfuse", "SaaS u origen propio", "OTLP opcional")

    Rel(operador, cli, "Usa", "Terminal")
    Rel(operador, faro, "Pega prompt y tool")
    Rel(asegurado, faro, "Chatea")
    Rel(faro, api, "POST /api/v1/denuncias/guiada", "HTTPS JSON")
    Rel(liquidador, api, "GET legajo y GET foto", "HTTPS")
    Rel(asegurado, api, "PUT foto con firma de subida", "HTTPS")
    Rel(api, idp, "Introspección del token", "HTTPS")
    Rel(api, fotos, "Lee y escribe", "Archivos")
    Rel(api, langfuse, "POST OTLP /api/public/otel/v1/traces, si hay claves", "HTTPS")
    Rel(cli, crmsim, "pampa registrar", "HTTP JSON")
    Rel(api, crmsim, "POST y GET /api/v1/legajos", "HTTP JSON")
    Rel(cli, muestra, "Lee y regenera", "Archivos")
    Rel(api, muestra, "Lee", "Archivos")
    Rel(crmsim, muestra, "Lee reglas y campos", "YAML")
```

| Contenedor | Tecnología | Responsabilidad |
| --- | --- | --- |
| CLI pampa | Python 3.12 | `pampa datos`, `pampa revisar`, `pampa legajo`, `pampa registrar` y `pampa retorno`. Solo local |
| API HTTP | FastAPI en Railway | Tool guiada, salud, legajo del liquidador y fotos (subida firmada y vista). En local también sirve la revisión de HO1 |
| Almacén de fotos | Archivos en `data/fotos/` | Bytes por `FOTO-XXXXX`. No viaja en git ni en el CRM |
| CRM simulado | FastAPI, proceso aparte en el puerto 8001 | Guarda el legajo en memoria, con tope, 503 y campos exigidos. No está publicado |
| Agente Faro | ElevenLabs, externo | Conversa. Llama a la tool con el secreto en un encabezado. Sigue apuntando al servicio de `main` |
| Keycloak | Imagen oficial, servicio aparte en el proyecto SIGEC | Emite el token del liquidador y responde la introspección. El cliente de esta demo es `pampa-liquidadores`. La configuración no está en este repo |
| Datos de muestra | Archivos en `data/` | Lote ficticio, reglas del CRM simulado, secretos ficticios de la demo local y el CSV del piloto. No es el CRM del partner |

La CLI y la API son dos entradas del mismo paquete `pampa`. El CRM simulado es un tercer proceso del mismo paquete. En producción el proceso de la API no registra la ruta de HO1. Sí registra la consulta del legajo, y sin issuer queda cerrada. El CRM simulado no entra en esa imagen. Keycloak tampoco: corre en el proyecto SIGEC.

## 3. Componentes

```mermaid
C4Component
    title Componentes del paquete pampa

    Container_Ext(idp, "Keycloak", "Railway", "Introspección del token")

    Container_Boundary(paquete, "Paquete pampa") {
        Component(cli, "CLI", "argparse", "Comandos datos, revisar, legajo, registrar y retorno")
        Component(retorno, "Retorno", "Python", "Horas liberadas, demora estimada, sesgo de canal y precio del piloto")
        Component(http, "API HTTP", "FastAPI", "Rutas, secreto y errores")
        Component(identidad, "Identidad", "Python", "Relee el secreto de la tool y vuelve a preguntar el token")
        Component(fotos, "Fotos", "Python", "Almacén local y enlaces HMAC de subida o de vista")
        Component(mascara, "Enmascarado", "Python", "Patentes y nombres fuera de logs, trazas y tool")
        Component(trazas, "Trazas", "Python", "Log local, eventos operativos y Langfuse opcional")
        Component(guiada, "Denuncia guiada", "Python", "Legajo desde lo que dijo el chat")
        Component(registro, "Cliente del CRM", "Python", "Reintentos con tope. Solo un 2xx registra")
        Component(crmapp, "App del CRM", "FastAPI", "Memoria, tope, 503 y campos exigidos")
        Component(senales, "Señales", "Python", "Marca qué debe mirar una persona")
        Component(nucleo, "Revisión", "Python", "Faltantes y alertas")
        Component(norm, "Normalización", "Python", "Patentes y fechas")
        Component(cat, "Catálogo", "YAML", "Documentos, campos CRM y reglas del simulado")
        Component(datos, "Almacén", "CSV y JSON", "Carga la muestra")
        Component(gen, "Generador", "Python", "Reescribe la muestra con semilla fija")
        Component(piloto, "Piloto", "Python", "Lote de 8 semanas con semilla fija")
    }

    Rel(cli, nucleo, "Pide la revisión")
    Rel(cli, guiada, "Compara el legajo, sin secreto")
    Rel(cli, registro, "pampa registrar")
    Rel(http, identidad, "Autoriza la tool, el legajo y la vista de fotos")
    Rel(identidad, idp, "Introspección", "HTTPS")
    Rel(http, fotos, "PUT y GET de fotos")
    Rel(http, trazas, "Emite tool, identidad, fotos y latencia")
    Rel(registro, trazas, "Emite registro_crm")
    Rel(trazas, mascara, "Enmascara")
    Rel(guiada, mascara, "Recorta PAT_VEH hacia Faro")
    Rel(guiada, fotos, "Reserva el enlace de subida")
    Rel(http, guiada, "POST guiada")
    Rel(http, registro, "Si hay CRM_BASE_URL")
    Rel(http, nucleo, "POST revisar, solo local")
    Rel(registro, crmapp, "POST /api/v1/legajos")
    Rel(guiada, nucleo, "Reusa la pre-validación")
    Rel(guiada, senales, "Pide señales, fuera del legajo")
    Rel(guiada, cat, "Lee campos y requisitos")
    Rel(guiada, datos, "Busca la póliza")
    Rel(crmapp, cat, "Lee reglas y campos en cada pedido")
    Rel(nucleo, norm, "Normaliza")
    Rel(nucleo, cat, "Lee requisitos")
    Rel(nucleo, datos, "Lee denuncia y póliza")
    Rel(cli, gen, "Dispara pampa datos")
    Rel(cli, retorno, "pampa retorno")
    Rel(retorno, piloto, "Lee el CSV del piloto")
    Rel(piloto, datos, "Lee data/piloto")
    Rel(gen, datos, "Escribe la muestra")
```

| Componente | Responsabilidad |
| --- | --- |
| CLI | Entrada de terminal, revisión local, comparación de legajos, registro sin secreto y retorno del piloto |
| Retorno | Separa horas liberadas de dinero, muestra la demora aparte, ajusta el sesgo de canal y declara el precio del piloto |
| Piloto | Arma y lee las 1.200 denuncias ficticias seguidas hasta el cierre |
| API HTTP | Secreto, límite de pedidos, errores y las rutas publicadas |
| Identidad | Compara el secreto de la tool en cada llamada y vuelve a preguntar si el token del liquidador sigue vigente |
| Fotos | Guarda bytes, firma subida y vista, no pone URL en el CRM |
| Enmascarado | Patentes argentinas y nombres de la muestra |
| Trazas | Interfaz única: tool, CRM, identidad, fotos y latencia. Langfuse no frena la tool |
| Denuncia guiada | Traduce el chat a una revisión y, si no falta nada, arma el legajo |
| Cliente del CRM | Entrega el legajo, reintenta solo lo transitorio y no da por registrado un rechazo |
| App del CRM | Proceso del partner simulado. Memoria, tope, 503 y la lista `exigir_ademas` |
| Señales | Arma `senales_para_revision` con la muestra. No cambia el estado ni el legajo |
| Revisión | Calcula faltantes y alertas. El estado interno es `completa` o `incompleta` |
| Normalización | Unifica patentes y fechas antes de comparar |
| Catálogo | Requisitos por tipo, nombres internos del CRM y reglas del simulado |
| Almacén | Lee y escribe los archivos de muestra |
| Generador | Arma el lote reproducible de la muestra de 40 denuncias |
