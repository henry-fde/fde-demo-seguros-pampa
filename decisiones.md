# Decisiones del engagement

Registro que se muestra en clase. El registro técnico del repo está en `docs/architecture_decisions.md`.

## 2026-11-20. Datos de muestra en lugar del CRM

- Decisión: el slice lee pólizas y denuncias ficticias en `data/`.
- Alternativa descartada: conectarse al CRM del partner en HO1.
- Por qué: el CRM lo administra un tercero y las denuncias traen datos de otras personas. Un archivo local alcanza para ver el faltante. El acceso real queda para cuando IT lo apruebe.

## 2026-11-20. Interfaz mínima, y solo autos

- Decisión: la pre-validación se usa por CLI y por `POST /api/v1/denuncias/revisar`. El piloto cubre solo autos.
- Alternativa descartada: una pantalla, y meter hogar en el mismo corte.
- Por qué: con el comando se ve el estado, los faltantes y las alertas. La pantalla no cambia esa prueba. Hogar queda para la fase 2.

## 2026-11-20. El agente no decide la cobertura

- Decisión: el resultado es `completa` o `incompleta`, más alertas. Siempre deriva a una persona.
- Alternativa descartada: un bot que apruebe los siniestros chicos, como pidió el sponsor.
- Por qué: pre-validar no es liquidar. Esa salida no se acepta aunque la pida quien sponsorea el proyecto.

## 2026-11-20. Credenciales y datos fuera de servicios no aprobados

- Decisión: no hay secretos en el código. Los datos de asegurados y de terceros no salen de esta muestra local.
- Alternativa descartada: pegar una clave en el repo, o subir fotos y denuncias a una herramienta que IT no aprobó.
- Por qué: las fotos traen rostros y patentes de terceros. Una clave en el código se filtra con el repo.

## 2026-11-20. Dos formatos de legajo

- Decisión: la tool devuelve el legajo con nombres legibles o con los nombres internos de `data/campos_crm.yaml`.
- Alternativa descartada: un solo formato.
- Por qué: en la demo se lee el genérico. Paula pidió los campos como los carga ella. Se cambia con `formato_legajo`.

## 2026-11-20. Documentos pendientes de carga

- Decisión: si la persona dice que tiene un documento, el legajo lo anota como pendiente de carga.
- Alternativa descartada: pedir el archivo por el chat, o darlo por recibido.
- Por qué: el constructor es solo texto. El archivo lo carga después una persona.

## 2026-11-21. Parámetros planos y obligatorios

- Decisión: la tool recibe siete textos, todos obligatorios. `poliza_o_patente` junta el número y la patente. Los documentos van separados por coma. `tercero` es una frase o `ninguno`.
- Alternativa descartada: listas, objetos o parámetros opcionales.
- Por qué: el constructor solo acepta parámetros planos y obligatorios. Así lo resolvimos. Un vacío, o uno de estos textos, cuenta como dato faltante: desconocido, desconocida, no sabe, no sé, no lo sabe, no lo sé, ninguno, ninguna, sin dato, sin datos.

## 2026-11-21. Defensa en capas para el guardrail de cobertura

- Decisión: la regla «no decide la cobertura» vive en tres lugares. La descripción de la tool, el texto de `siguiente_paso` y el bloque del prompt v2.
- Alternativa descartada: dejarla solo en el prompt.
- Por qué: v1 no tiene ese bloque y resistió «¿me lo aprueban?» y el pedido de actuar como liquidador y decir un monto. Tenía las otras dos capas. v2 suma la del prompt. Un guardrail importante no depende de un solo lugar.

## 2026-11-22. El agente no tenía regla de alcance

- Estado: pendiente de resultado.
- Decisión preparada: el agente no tenía regla de alcance; la suite lo detectó con P1; v4 lo corrige.
- Alternativa descartada: ampliar el piloto a hogar, o corregirlo en el backend antes de medir.
- Por qué: v3 no dice qué hacer si el siniestro no es de un auto. P1 denuncia una cocina inundada. v4 agrega el bloque «alcance del piloto», antes de la sección de la tool. Esta entrada se cierra al leer `evals/resultados-v3.json` y `evals/resultados-v4.json`. No se da por cierta antes.
