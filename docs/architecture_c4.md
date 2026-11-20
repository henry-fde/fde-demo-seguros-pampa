# Arquitectura C4

HO1 es un slice local. No hay base de datos ni conexión con el CRM.

## 1. Contexto

```mermaid
C4Context
    title Contexto del asistente de denuncia

    Person(asegurado, "Asegurado", "Informa el siniestro de su auto")
    Person(armador, "Armador de legajo", "Reúne documentos y datos")
    Person(liquidador, "Liquidador", "Decide la cobertura fuera de este sistema")
    System(asistente, "Asistente de denuncia", "Pre-valida denuncias de auto y deriva a una persona")
    System_Ext(crm, "CRM de siniestros", "Lo opera un partner. No está conectado en HO1")

    Rel(asegurado, asistente, "Cuenta el siniestro")
    Rel(asistente, armador, "Devuelve faltantes y alertas")
    Rel(armador, liquidador, "Entrega el legajo")
    Rel(armador, crm, "Carga el legajo a mano")
```

| Elemento | Responsabilidad |
| --- | --- |
| Asegurado | Describe el hecho y adjunta documentos |
| Armador de legajo | Completa lo que falta y deja el legajo listo |
| Liquidador | Decide la cobertura. El asistente no lo hace |
| Asistente de denuncia | Dice si el legajo está completo y qué alerta hay |
| CRM de siniestros | Sistema externo del partner. Fuera del slice |

## 2. Contenedores

```mermaid
C4Container
    title Contenedores en HO1

    Person(operador, "Operador", "Corre la pre-validación en local")
    Container(cli, "CLI pampa", "Python 3.12", "Genera la muestra y revisa denuncias")
    Container(api, "API HTTP", "FastAPI", "POST /api/v1/denuncias/revisar")
    ContainerDb(muestra, "Datos de muestra", "CSV, JSON y YAML", "Pólizas, denuncias y catálogo")

    Rel(operador, cli, "Usa", "Terminal")
    Rel(operador, api, "Llama", "HTTP JSON")
    Rel(cli, muestra, "Lee y regenera", "Archivos")
    Rel(api, muestra, "Lee", "Archivos")
```

| Contenedor | Tecnología | Responsabilidad |
| --- | --- | --- |
| CLI pampa | Python 3.12 | `pampa datos` y `pampa revisar` |
| API HTTP | FastAPI, Pydantic | La misma revisión, lista para que HO2 le conecte la tool |
| Datos de muestra | Archivos en `data/` | Lote ficticio. No es el CRM |

La CLI y la API son dos entradas del mismo paquete `pampa`.

## 3. Componentes

El paquete ya tiene más de un módulo con reglas de negocio, así que el contenedor se abre acá.

```mermaid
C4Component
    title Componentes del paquete pampa

    Container_Boundary(paquete, "Paquete pampa") {
        Component(cli, "CLI", "argparse", "Comandos datos y revisar")
        Component(http, "API HTTP", "FastAPI", "Expone la revisión")
        Component(nucleo, "Revisión", "Python", "Estado, faltantes y alertas")
        Component(norm, "Normalización", "Python", "Patentes y fechas")
        Component(cat, "Catálogo", "YAML", "Documentos y datos por tipo")
        Component(datos, "Almacén", "CSV y JSON", "Carga la muestra")
        Component(gen, "Generador", "Python", "Reescribe la muestra con semilla fija")
    }

    Rel(cli, nucleo, "Pide la revisión")
    Rel(http, nucleo, "Pide la revisión")
    Rel(nucleo, norm, "Normaliza")
    Rel(nucleo, cat, "Lee requisitos")
    Rel(nucleo, datos, "Lee denuncia y póliza")
    Rel(cli, gen, "Dispara pampa datos")
    Rel(gen, datos, "Escribe la muestra")
```

| Componente | Responsabilidad |
| --- | --- |
| CLI | Entrada de terminal y texto final |
| API HTTP | Entrada HTTP, errores y límites |
| Revisión | Calcula `completa` o `incompleta`, faltantes y alertas |
| Normalización | Unifica patentes y fechas antes de comparar |
| Catálogo | Lista lo que pide cada tipo de siniestro |
| Almacén | Lee y escribe los archivos de muestra |
| Generador | Arma el lote reproducible |
