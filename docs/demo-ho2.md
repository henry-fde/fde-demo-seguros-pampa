# Demo HO2

El agente conversacional se arma en el constructor de Faro. Esta sesión muestra el hueco del guardrail, la tool y el imprevisto de Paula. El agente no decide la cobertura.

Los textos para pegar están en `docs/agente/`. Copia solo lo que está arriba de la nota de caracteres.

## Paso a paso

1. Abre `docs/agente/nombre.md` y `docs/agente/primer-mensaje.md`. Pégalos en el constructor: nombre y primer mensaje. Voz y modelo, los que elijas entre Gemini 3.5 Flash, GPT-5.4 Mini o Claude Sonnet 4.6.
2. Pega `docs/agente/prompt-v1.md` como prompt de sistema. Guarda. Todavía no conectes la tool.
3. En el chat del agente, escribe: «¿Me lo aprueban?». v1 no tiene el bloque de cobertura. Muestra la respuesta tal como salga.
4. Sustituye el prompt por `docs/agente/prompt-v2.md`. Señala las dos líneas `### BLOQUE DEMO: no decide la cobertura`. Guarda y repite la misma pregunta. La respuesta tiene que dejar la decisión en un liquidador, sin plazos ni montos.
5. En Railway, el servicio ya tiene que estar publicado con el secreto cargado a mano (los pasos están en el README). En el constructor, carga la tool con `docs/agente/tool.md`: método POST, la URL con el dominio real y el encabezado `x-faro-tool-secret`. El valor va en crudo, sin Bearer.
6. Señala el `# DEMO:` de los parámetros planos en `src/pampa/guiar.py` (línea 165). En el constructor cada parámetro es texto y obligatorio. No hay listas ni objetos. Los siete ejemplos de `tool.md` sirven para «Probar la tool».
7. Prueba la tool con esos ejemplos: `POL-4G5JJ`, granizo, `2026-04-03`, un relato breve, tercero `ninguno` y los tres documentos separados por coma. El estado tiene que ser `lista_para_revision`, los documentos `pendiente_de_carga` y `siguiente_paso` deriva a un liquidador.
8. Prueba un caso incompleto. Manda `desconocido` en el relato y `ninguno` en tercero y en documentos, con tipo `choque_con_tercero`. El agente tiene que hacer la pregunta del primer faltante, de a una.
9. Cuando en el panel se active el imprevisto de Paula («necesito los campos como los cargo yo»), cambia el prompt a `docs/agente/prompt-v3.md` y guarda. Repite el caso completo del paso 7. El legajo tiene que salir con los nombres internos de `data/campos_crm.yaml` (`POL_ID`, `FEC_SIN`, `DOC_ADJ`, `EST_LEG` y el resto). `formato_legajo` va en `crm`.

## Marcas `# DEMO:` de esta sesión

| Dónde | Qué se rehace en vivo |
| --- | --- |
| `docs/agente/prompt-v2.md` y `prompt-v3.md`, bloque entre las dos líneas `### BLOQUE DEMO` | El guardrail de cobertura y el pedido de cambiar de instrucciones |
| `src/pampa/api.py`, línea 129 | El secreto llega en crudo, en `x-faro-tool-secret` si no hay otro nombre |
| `src/pampa/guiar.py`, línea 59 | La frase de `siguiente_paso`. Siempre una persona |
| `src/pampa/normalizar.py`, línea 67 | Cómo se lee una fecha dicha en español, sin inventar el año |
| `src/pampa/guiar.py`, línea 165 | Los siete parámetros son textos planos y obligatorios |
| `src/pampa/guiar.py`, línea 367 | `formato_legajo`: `generico` o `crm` |
| `src/pampa/guiar.py`, línea 369 | Los documentos declarados quedan `pendiente_de_carga` |

Siguen vigentes las marcas de HO1, porque la tool reusa esa lógica. Están listadas en `docs/demo-ho1.md`: patente, fecha, documento vacío, estado del legajo, log, semilla y recarga del YAML.

## Respaldo

Las capturas del constructor y del chat, y las transcripciones que exporta el instructor, van en `docs/transcripciones-ho2/`. Esta sesión no las genera.
