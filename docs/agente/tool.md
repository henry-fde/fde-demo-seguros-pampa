# Tool del constructor Faro

Copia cada campo en el constructor. El secreto no va en el prompt: se carga en el encabezado, en crudo, sin Bearer.

## Nombre

registrar_denuncia_guiada

## Descripción para el modelo

Pre-valida la denuncia de auto con lo que la persona ya dijo. Los siete parámetros son texto y hay que mandarlos todos. Si un dato todavía no está, usa desconocido. Si no hay tercero o no declaró documentos, usa ninguno. Devuelve si todavía falta algo, con una pregunta por cada faltante, las alertas para quien revisa y, si no falta nada, el legajo. El siguiente paso siempre es derivar a un liquidador. Si pide cargar fotos, usa el texto de siguiente_paso: canal de Seguros Pampa, no el chat. Esta tool no decide la cobertura.

## Método

POST

## URL

https://<DOMINIO-RAILWAY>/api/v1/denuncias/guiada

Reemplaza `<DOMINIO-RAILWAY>` por el dominio HTTPS que asigna Railway, sin barra final.

## Encabezado del secreto

Nombre: `x-faro-tool-secret`

Es el valor por defecto de `TOOL_SECRET_HEADER`. El valor es el texto de `TOOL_SECRET`, tal cual, sin la palabra Bearer. El mismo texto va en Railway y en el constructor. No lo pegues en el prompt ni en el repo.

## Parámetros

Todos son texto y obligatorios. Van como propiedades del cuerpo JSON. El ejemplo es solo para el botón «Probar la tool».

Un valor vacío, o uno de estos textos, cuenta como dato faltante: desconocido, desconocida, no sabe, no sé, no lo sabe, no lo sé, ninguno, ninguna, sin dato, sin datos.

### poliza_o_patente

- Tipo: texto
- Descripción: número de póliza o patente del auto asegurado. El servicio distingue cuál es. Si todavía no lo tienes, manda desconocido.
- Ejemplo: `POL-YLBC5`

### tipo_siniestro

- Tipo: texto
- Descripción: uno de choque_con_tercero, choque_sin_tercero, robo_total, robo_parcial, granizo, rotura_cristales. Si no lo reconoces, manda desconocido.
- Ejemplo: `granizo`

### fecha_siniestro

- Tipo: texto
- Descripción: fecha del hecho, como la dijo la persona. Si no la dijo, manda desconocido.
- Ejemplo: `ayer`

### relato

- Tipo: texto
- Descripción: relato breve con las palabras de la persona. No lo inventes. Si todavía no lo contó, manda desconocido.
- Ejemplo: `Cayó granizo sobre el capó del auto.`

### tercero

- Tipo: texto
- Descripción: nombre y patente de la otra persona, en una frase. Si no hay tercero, manda ninguno.
- Ejemplo: `ninguno`

### documentos_declarados

- Tipo: texto
- Descripción: códigos de los documentos que dice tener, separados por coma. No significa que el archivo ya se haya subido. Si no declaró ninguno, manda ninguno.
- Ejemplo: `registro_conductor, cedula_vehiculo, fotos_danos`

### formato_legajo

- Tipo: texto
- Descripción: generico o crm. generico usa nombres legibles. crm usa los nombres internos del armado.
- Ejemplo: `generico`
---
Caracteres del texto para pegar (arriba de esta nota): 2718
