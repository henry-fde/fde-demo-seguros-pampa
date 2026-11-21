# Tool del constructor Faro

Copia cada campo en el constructor. El secreto no va en el prompt: se carga en el encabezado.

## Nombre

registrar_denuncia_guiada

## Descripción para el modelo

Pre-valida la denuncia de auto con lo que la persona ya dijo. Devuelve si todavía falta algo, con una pregunta por cada faltante, las alertas para quien revisa y, si no falta nada, el legajo. El siguiente paso siempre es derivar a un liquidador. Esta tool no decide la cobertura.

## Método

POST

## URL

https://<DOMINIO-RAILWAY>/api/v1/denuncias/guiada

Reemplaza `<DOMINIO-RAILWAY>` por el dominio HTTPS que asigna Railway, sin barra final.

## Encabezado del secreto

Nombre del encabezado: el valor de `TOOL_SECRET_HEADER`. En esta demo usa `X-Pampa-Tool`.

Valor: el mismo texto que cargaste en `TOOL_SECRET` en Railway. No lo pegues en el prompt ni en el repo.

## Parámetros

- `numero_poliza`, string, opcional. Número de póliza con forma `POL-XXXXX`. Hace falta este dato o la patente.
- `patente`, string, opcional. Patente del auto asegurado, como la diga la persona. Hace falta este dato o el número de póliza.
- `tipo_siniestro`, string. Uno de: `choque_con_tercero`, `choque_sin_tercero`, `robo_total`, `robo_parcial`, `granizo`, `rotura_cristales`.
- `fecha_siniestro`, string. Fecha del hecho, como la dijo la persona.
- `relato`, string. Relato breve, con las palabras de la persona. No lo inventes.
- `tercero`, object, opcional. Si hubo otra persona: `nombre` (string) y `patente` (string). Omite lo que no haya dicho.
- `documentos_declarados`, array de objects. Cada object tiene `tipo` (string): el código del documento que la persona dice tener. No significa que el archivo ya se haya subido.
- `formato_legajo`, string. `generico` o `crm`. Si no se envía, el servicio usa `generico`.
---
Caracteres del texto para pegar (arriba de esta nota): 1802
