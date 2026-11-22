# Arquitectura C4

La CLI sigue en local. La tool de la denuncia guiada se publica en Railway. No hay base de datos ni conexión con el CRM.

## 1. Contexto

```mermaid
C4Context
    title Contexto del asistente de denuncia

    Person(asegurado, "Asegurado", "Cuenta el siniestro de su auto por chat")
    Person(armador, "Armador de legajo", "Reúne datos y carga el legajo")
    Person(liquidador, "Liquidador", "Decide la cobertura fuera de este sistema")
    System(asistente, "Asistente de denuncia", "Pre-valida denuncias de auto y deriva a una persona")
    System_Ext(faro, "Faro AI", "Constructor del agente sobre ElevenLabs")
    System_Ext(crm, "CRM de siniestros", "Lo opera un partner. El legajo se copia a mano")

    Rel(asegurado, faro, "Habla por chat")
    Rel(faro, asistente, "Llama a la tool", "HTTPS")
    Rel(asistente, armador, "Devuelve faltantes o el legajo")
    Rel(armador, liquidador, "Entrega el legajo")
    Rel(armador, crm, "Carga el legajo a mano")
```

| Elemento | Responsabilidad |
| --- | --- |
| Asegurado | Describe el hecho. En el chat no adjunta archivos |
| Armador de legajo | Pide lo que falta y carga el legajo en el CRM |
| Liquidador | Decide la cobertura. El asistente no lo hace |
| Asistente de denuncia | Pre-valida y, si no falta nada, arma el legajo |
| Faro AI | Aloja el agente. El instructor pega prompt y tool |
| CRM de siniestros | Sistema externo del partner. Sigue sin conexión |

## 2. Contenedores

```mermaid
C4Container
    title Contenedores

    Person(operador, "Operador", "Corre la CLI y configura Faro y Railway")
    Person(asegurado, "Asegurado", "Habla con el agente")
    System_Ext(faro, "Agente Faro", "ElevenLabs", "Prompt, voz y tool HTTPS")
    Container(cli, "CLI pampa", "Python 3.12", "Genera la muestra y revisa denuncias")
    Container(api, "API HTTP", "FastAPI en Railway", "Tool guiada y salud")
    ContainerDb(muestra, "Datos de muestra", "CSV, JSON y YAML", "Pólizas, denuncias y catálogo")

    Rel(operador, cli, "Usa", "Terminal")
    Rel(operador, faro, "Pega prompt y tool")
    Rel(asegurado, faro, "Chatea")
    Rel(faro, api, "POST /api/v1/denuncias/guiada", "HTTPS JSON")
    Rel(cli, muestra, "Lee y regenera", "Archivos")
    Rel(api, muestra, "Lee", "Archivos")
```

| Contenedor | Tecnología | Responsabilidad |
| --- | --- | --- |
| CLI pampa | Python 3.12 | `pampa datos` y `pampa revisar`. Solo local |
| API HTTP | FastAPI en Railway | `POST /api/v1/denuncias/guiada` y `GET /api/v1/salud`. En local también sirve la revisión de HO1 |
| Agente Faro | ElevenLabs, externo | Conversa. Llama a la tool con el secreto en un encabezado |
| Datos de muestra | Archivos en `data/` | Lote ficticio, copiado en la imagen. No es el CRM |

La CLI y la API son dos entradas del mismo paquete `pampa`. En producción el proceso no registra la ruta de HO1.

## 3. Componentes

```mermaid
C4Component
    title Componentes del paquete pampa

    Container_Boundary(paquete, "Paquete pampa") {
        Component(cli, "CLI", "argparse", "Comandos datos, revisar y legajo")
        Component(http, "API HTTP", "FastAPI", "Rutas, secreto y errores")
        Component(guiada, "Denuncia guiada", "Python", "Legajo desde lo que dijo el chat")
        Component(senales, "Señales", "Python", "Marca qué debe mirar una persona")
        Component(nucleo, "Revisión", "Python", "Faltantes y alertas")
        Component(norm, "Normalización", "Python", "Patentes y fechas")
        Component(cat, "Catálogo", "YAML", "Documentos por tipo y campos CRM")
        Component(datos, "Almacén", "CSV y JSON", "Carga la muestra")
        Component(gen, "Generador", "Python", "Reescribe la muestra con semilla fija")
    }

    Rel(cli, nucleo, "Pide la revisión")
    Rel(cli, guiada, "Compara el legajo, sin secreto")
    Rel(http, guiada, "POST guiada")
    Rel(http, nucleo, "POST revisar, solo local")
    Rel(guiada, nucleo, "Reusa la pre-validación")
    Rel(guiada, senales, "Pide señales, fuera del legajo")
    Rel(guiada, cat, "Lee campos y requisitos")
    Rel(guiada, datos, "Busca la póliza")
    Rel(nucleo, norm, "Normaliza")
    Rel(nucleo, cat, "Lee requisitos")
    Rel(nucleo, datos, "Lee denuncia y póliza")
    Rel(cli, gen, "Dispara pampa datos")
    Rel(gen, datos, "Escribe la muestra")
```

| Componente | Responsabilidad |
| --- | --- |
| CLI | Entrada de terminal, revisión local y comparación de legajos sin secreto |
| API HTTP | Secreto, límite de pedidos, errores y las rutas publicadas |
| Denuncia guiada | Traduce el chat a una revisión y, si no falta nada, arma el legajo |
| Señales | Arma `senales_para_revision` con la muestra. No cambia el estado ni el CRM |
| Revisión | Calcula faltantes y alertas. El estado interno es `completa` o `incompleta` |
| Normalización | Unifica patentes y fechas antes de comparar |
| Catálogo | Requisitos por tipo y nombres internos del CRM |
| Almacén | Lee y escribe los archivos de muestra |
| Generador | Arma el lote reproducible |
