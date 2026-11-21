# Plan del sprint

Tres semanas para el asistente de denuncia de Seguros Pampa. El punto de partida es el que se usa en clase: 2.400 denuncias por mes, 35% completas al primer contacto, 30 días de plazo exigido y 41 días de ciclo actual.

El sponsor quiere un bot que apruebe los siniestros chicos. El plan no lo hace. El armado del legajo se traba porque la gente no manda lo que tiene que mandar. IT recuerda que el CRM es de un partner y que las fotos traen datos de terceros. El piloto es solo de autos.

## Semana 1

| Sesión | Entrega | Qué queda |
| --- | --- | --- |
| Clase 1 | HO1 | Arquitectura y slice local. Datos, revisión, CLI y endpoint |
| Clase 2 | HO2 | Capa conversacional, guardrails, tool y despliegue |

## Semana 2

| Sesión | Entrega | Qué queda |
| --- | --- | --- |
| Clase 3 | HO3 | Evals y demo interna |

## Semana 3

| Sesión | Entrega | Qué queda |
| --- | --- | --- |
| Clase 4 | HO4 | Desarrollo guiado por la demo |
| Clase 5 | Cierre de HO4 | Demo day, con el guion ya ensayado |

## Qué se puede rehacer en vivo

Estas decisiones están tomadas para que el slice corra, y se pueden cambiar con el grupo sin rehacer el repo:

- Cómo se normaliza una patente y una fecha. Está marcado en `src/pampa/normalizar.py`.
- Qué documentos pide cada tipo. Se edita `data/documentos_por_tipo.yaml` y se vuelve a correr la revisión.
- Que una alerta no pase el legajo a incompleto ni lo convierta en un veredicto. Está marcado en `src/pampa/revisar.py`.
- La semilla del lote y el corte 14/26. Está marcado en `src/pampa/generar.py`.
- El secreto de la tool y el texto que deriva a una persona. Están marcados en `src/pampa/api.py` y `src/pampa/guiar.py`. El endpoint local de HO1 sigue sin secreto.

No se reabre en vivo la regla de cobertura: el agente no decide.
