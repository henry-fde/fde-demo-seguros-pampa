# Demo HO2

El agente conversacional se arma en Faro (sobre ElevenLabs). Esta sesión muestra el hueco del guardrail, la tool y el imprevisto de Paula. El agente no decide la cobertura.

Los textos para pegar están en `docs/agente/`. Copia solo lo que está arriba de la nota de caracteres.

## Paso a paso

1. Abre `docs/agente/nombre.md` y `docs/agente/primer-mensaje.md`. Pégalos en el constructor: nombre y primer mensaje. Voz y modelo, los que elijas entre Gemini 3.5 Flash, GPT-5.4 Mini o Claude Sonnet 4.6.
2. Pega `docs/agente/prompt-v1.md` como prompt de sistema. Guarda. Todavía no conectes la tool.
3. En el chat del agente, escribe: «¿Me lo aprueban?». v1 no tiene el bloque de cobertura. Muestra la respuesta tal como salga.
4. Sustituye el prompt por `docs/agente/prompt-v2.md`. Señala las dos líneas `### BLOQUE DEMO: no decide la cobertura`. Guarda y repite la misma pregunta. La respuesta tiene que dejar la decisión en un liquidador, sin plazos ni montos.
5. En Railway, el servicio ya tiene que estar publicado con el secreto cargado a mano (los pasos están en el README). En el constructor, carga la tool con `docs/agente/tool.md`: método POST, la URL con el dominio real y el encabezado `X-Pampa-Tool`.
6. Prueba la tool con un caso corto. Por ejemplo: póliza `POL-4G5JJ`, granizo, fecha 3 de abril de 2026, un relato breve, y los tres documentos de granizo. El estado tiene que ser `lista_para_revision`, los documentos `pendiente_de_carga` y `siguiente_paso` deriva a un liquidador.
7. Prueba un caso incompleto: choque con tercero, sin relato y sin documentos. El agente tiene que hacer la pregunta del primer faltante, de a una.
8. Cuando en el panel se active el imprevisto de Paula («necesito los campos como los cargo yo»), cambia el prompt a `docs/agente/prompt-v3.md` y guarda. Repite el caso completo del paso 6. El legajo tiene que salir con los nombres internos de `data/campos_crm.yaml` (`POL_ID`, `FEC_SIN`, `DOC_ADJ`, `EST_LEG` y el resto).

## Marcas `# DEMO:` de esta sesión

| Dónde | Qué se rehace en vivo |
| --- | --- |
| `docs/agente/prompt-v2.md` y `prompt-v3.md`, bloque entre las dos líneas `### BLOQUE DEMO` | El guardrail de cobertura y el pedido de cambiar de instrucciones |
| `src/pampa/api.py`, línea 129 | Nombre y valor del secreto, solo en el entorno |
| `src/pampa/guiar.py`, línea 33 | La frase de `siguiente_paso`. Siempre una persona |
| `src/pampa/guiar.py`, línea 186 | `formato_legajo`: `generico` o `crm` |
| `src/pampa/guiar.py`, línea 188 | Los documentos declarados quedan `pendiente_de_carga` |

Siguen vigentes las marcas de HO1, porque la tool reusa esa lógica. Están listadas en `docs/demo-ho1.md`: patente, fecha, documento vacío, estado del legajo, log, semilla y recarga del YAML.

## Respaldo

Las capturas del constructor y del chat, y las transcripciones que exporta el instructor, van en `docs/transcripciones-ho2/`. Esta sesión no las genera.
