# Demo M3 · HO3

Compliance. Las fotos de los daños entran por un canal de Seguros Pampa, no por el chat. El CRM solo guarda `FOTO-XXXXX`. El liquidador las ve con Keycloak o con un enlace firmado de vista. Las patentes escritas no llegan en claro a las trazas ni a la tool hacia Faro.

Esta sesión se repite con la línea de comandos y con pytest. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas.

## Tres terminales

Terminal 1, el CRM:

```powershell
uv run uvicorn pampa.crm:app --host 127.0.0.1 --port 8001
```

Terminal 2, la API. Carga `.env` en esa ventana, sin imprimir valores. Hace falta `PAMPA_FOTO_FIRMA` para firmar los enlaces:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
```

Los comandos van en una tercera terminal. Un cambio en `src/pampa/fotos.py` o `src/pampa/trazas.py` se ve cuando reinicias la API.

## Paso a paso

En Windows PowerShell 5.1, un 401 o un 403 corta `Invoke-RestMethod`. El estado sale en el error.

1. Llama a la tool sin la referencia de la foto. Copia el `FOTO-` y el enlace de subida que trajo `siguiente_paso`. No lo uses para ver la foto:

```powershell
$nombre = $env:TOOL_SECRET_HEADER
if (-not $nombre) { $nombre = "x-faro-tool-secret" }
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/denuncias/guiada -ContentType "application/json" -Headers @{ $nombre = $env:TOOL_SECRET } -InFile docs/agente/ejemplo-denuncia.json
```

`patente_del_vehiculo` no trae `QQ025ZZ` completa. `siguiente_paso` deriva a un liquidador y pide el canal de Seguros Pampa.

2. Sube bytes ficticios con el enlace de subida (el `PUT` a `/api/v1/fotos/FOTO-XXXXX?uso=subir&exp=...&sig=...`). Responde `cargado`. Un `GET` con esos mismos parámetros de subida responde 401: no sirve para ver.

3. Registra el caso con la referencia opaca:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
uv run pampa registrar docs/agente/ejemplo-foto.json
```

En el CRM, `fotos_danos` queda `cargado` con `FOTO-7K2QP`. No hay URL. `PAT_VEH` sigue completa para el partner.

4. El liquidador abre la foto que subiste en el paso 2: el `FOTO-` de `siguiente_paso`, no `FOTO-7K2QP`. Ese id solo está declarado en `ejemplo-foto.json`; no hay bytes, así que un `GET` autenticado responde 404. Sin token, `GET http://127.0.0.1:8000/api/v1/fotos/FOTO-XXXXX` responde 401. Con el token de `rita.molina`, 200. Con `teo.paz`, 403. El liquidador puede pedir un enlace de vista:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/fotos/FOTO-XXXXX/enlace -Headers @{ Authorization = "Bearer $token" }
```

Ese enlace es otro: `uso=ver`. Si `exp` ya pasó, responde 401.

5. La traza de la tool no lleva `QQ002ZZ`. El relato de `ejemplo-denuncia.json` no la escribe; para ver el enmascarado, usa un cuerpo cuyo `relato` traiga `QQ002ZZ` y `ABC123`.

6. El error, en vivo. En `src/pampa/fotos.py`, cambia `guardar_defensivo` por `guardar_ingenuo` y `ajustar_defensivo` por `ajustar_ingenuo`. En `src/pampa/trazas.py`, cambia `emitir_defensivo` por `emitir_ingenuo`. Reinicia la API. La subida deja un `GET` en `/api/v1/publico/fotos/{id}` sin firma. El legajo de la tool puede traer esa URL. La traza deja la patente en claro. Para el 422, registra una denuncia nueva: `POST` al CRM con esa URL en `DOC_ADJ` y un `CLM_ID` que todavía no esté en memoria (no reutilices el `DEN-` del paso 3). Si el id ya existe, responde `ya_existe` y no vuelve a validar el documento.

7. Vuelve las tres llamadas a la versión defensiva y reinicia. El `GET` público ya no encuentra el archivo nuevo. La tool otra vez lleva `FOTO-` y la patente recortada.

El imprevisto de esta sesión es `sp_m3_fotos`.

## Prompt en vivo

```text
En src/pampa/fotos.py, cambia guardar_defensivo por guardar_ingenuo y ajustar_defensivo por ajustar_ingenuo. En src/pampa/trazas.py, cambia emitir_defensivo por emitir_ingenuo. La foto queda en una URL pública y la patente llega sin enmascarar a la traza.
```

## El error que se ve

`guardar_ingenuo` escribe en `data/fotos/publico/` y arma `/api/v1/publico/fotos/{id}`. `ajustar_ingenuo` pone esa URL en `DOC_ADJ`. `emitir_ingenuo` no pasa el texto por el enmascarado.

Si dejas esas llamadas, fallan las pruebas que exigen `FOTO-` en la tool, 404 en la ruta pública y la patente fuera de la traza.

## La corrección

`guardar` llama a `guardar_defensivo`. `ajustar_legajo_tool` llama a `ajustar_defensivo`. `emitir` llama a `emitir_defensivo`. El CRM solo acepta `FOTO-XXXXX`. Langfuse, si está configurado, no frena la respuesta: timeout de 2 segundos y, si falla, la traza queda en el log local.

## El imprevisto “sp_m3_fotos”

Alguien pide guardar la foto donde el chat o un link público la vean. El backend no lo hace. La instrucción sale de `siguiente_paso`. El escenario de evaluación está en `evals/escenarios.md`, caso B6. En esta sesión no se corre en Faro.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `src/pampa/fotos.py`, `guardar` | Los bytes en el almacén de Pampa. Cámbiala por `guardar_ingenuo` |
| `src/pampa/fotos.py`, `ajustar_legajo_tool` | `FOTO-XXXXX` en la tool. Cámbiala por `ajustar_ingenuo` |
| `src/pampa/trazas.py`, `emitir` | La traza enmascarada. Cámbiala por `emitir_ingenuo` |
| `src/pampa/guiar.py`, `SIGUIENTE_PASO` | Sigue derivando a una persona. La frase de carga se suma acá |
