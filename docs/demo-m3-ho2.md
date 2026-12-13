# Demo M3 · HO2

Identidad y secretos. Un liquidador autenticado ve el legajo. El secreto de la tool se rota: durante la rotación entran el valor viejo y el nuevo, y al dejar solo el nuevo la llamada siguiente con el viejo ya no entra.

El secreto de la tool es la credencial de la máquina, la que Faro manda en el encabezado. El client secret de Keycloak es otra credencial: con ella el liquidador pide su token. No se sustituyen.

Pedir el token con usuario y contraseña (Direct Access Grants) es un atajo de la demo. Un SSO real usa el flujo del navegador. En el cliente `pampa-liquidadores` ese flujo está apagado, así que la clase usa el atajo.

Esta sesión se repite con la línea de comandos y con pytest. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas. El servicio que Faro usa hoy sigue siendo el de `main`: en la clase no cambies el `TOOL_SECRET` de ese servicio.

La configuración de Keycloak vive en el repo `fde-energia-litoral` (en esta máquina, la carpeta `kit-energia-del-litoral`), rama `m3`. Esa carga es una tarea aparte. Este guion usa el realm `seguros-pampa` y el cliente `pampa-liquidadores`. Los clientes `fde-c1-equipo-1` a `fde-c1-equipo-4` van en el realm `energia-litoral`.

## Keycloak

Cuando ese servicio ya está publicado, el issuer es `https://<host>/realms/seguros-pampa`. La clave de administrador queda en las variables del servicio de Keycloak. No la escribas en el repo ni en pantalla.

En el realm hay dos usuarios ficticios. `rita.molina` tiene el rol `liquidador`. `teo.paz` no lo tiene. En el panel, la clave de la primera es `KC_PAMPA_CLAVE_CON_ROL` y la de la segunda es `KC_PAMPA_CLAVE_SIN_ROL`. El client secret del cliente es `KC_PAMPA_LIQUIDADORES_SECRET`. Esas tres se copian a la terminal, en `LIQUIDADOR_DEMO_PASSWORD`, `CONSULTA_DEMO_PASSWORD` y `PAMPA_OIDC_CLIENT_SECRET`. La API no lee las dos contraseñas.

## Tres terminales

El CRM y la API van en dos terminales de PowerShell. `uvicorn` se queda al frente.

Terminal 1, el CRM:

```powershell
uv run uvicorn pampa.crm:app --host 127.0.0.1 --port 8001
```

Terminal 2, la API. Las variables viven solo en esa ventana. El issuer, el cliente y el client secret los copias del panel, sin pegarlos en el repo:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
$env:PAMPA_OIDC_ISSUER = "https://<host>/realms/seguros-pampa"
$env:PAMPA_OIDC_CLIENT_ID = "pampa-liquidadores"
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
```

`PAMPA_OIDC_CLIENT_SECRET` se carga en esa misma ventana, con el valor del panel. No lo dejes escrito en el comando ni en el repo.

Si `PAMPA_OIDC_CLIENT_ID` no está, el proceso usa `pampa-liquidadores`. Si falta el issuer o el client secret, la consulta del legajo responde 401.

Los comandos van en una tercera terminal. Ahí también cargas `CRM_BASE_URL` si vas a registrar, y el issuer si vas a pedir un token. Un cambio en `src/pampa/identidad.py` se ve cuando reinicias la API. Un cambio en `data/secretos_tool.yaml` se ve en la llamada siguiente, sin reiniciar.

## Paso a paso

En Windows PowerShell 5.1, un 401 o un 403 corta `Invoke-RestMethod`. El estado sale en el error. Es el resultado que tiene que verse.

1. Registra un legajo para tener un `DEN-` que mirar:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
uv run pampa registrar docs/agente/ejemplo-denuncia.json
```

Copia el `DEN-` que imprimió.

2. Sin token, la API no muestra el legajo:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/legajos/DEN-XXXXX
```

Responde 401, “No autorizado.”. El `GET` del puerto 8001 sigue siendo el partner simulado de HO1.

3. Pide el token del liquidador y guárdalo en `$token`. No lo imprimas. Este pedido con usuario y contraseña es el atajo: un SSO real abre el navegador.

```powershell
$pedido = @{
  grant_type = "password"
  client_id = "pampa-liquidadores"
  client_secret = $env:PAMPA_OIDC_CLIENT_SECRET
  username = "rita.molina"
  password = $env:LIQUIDADOR_DEMO_PASSWORD
}
$respuesta = Invoke-RestMethod -Method Post -Uri "$($env:PAMPA_OIDC_ISSUER)/protocol/openid-connect/token" -ContentType "application/x-www-form-urlencoded" -Body $pedido
$token = $respuesta.access_token
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/legajos/DEN-XXXXX -Headers @{ Authorization = "Bearer $token" }
```

Ahí está el legajo, con su `id_crm`. Cualquier usuario con el rol `liquidador` ve cualquier legajo de la muestra.

4. Repite el pedido con `teo.paz` y `CONSULTA_DEMO_PASSWORD`. El `GET` con ese token responde 403, “No tienes permiso para ver este legajo.”.

5. La rotación local del secreto de la tool. Abre `data/secretos_tool.yaml`. En `activos` están `secreto-demo-alfa` y `secreto-demo-beta`. Con el mismo cuerpo de `docs/agente/ejemplo-denuncia.json`, las dos llamadas entran:

```powershell
$nombre = $env:TOOL_SECRET_HEADER
if (-not $nombre) { $nombre = "x-faro-tool-secret" }
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/denuncias/guiada -ContentType "application/json" -Headers @{ $nombre = "secreto-demo-alfa" } -InFile docs/agente/ejemplo-denuncia.json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/denuncias/guiada -ContentType "application/json" -Headers @{ $nombre = "secreto-demo-beta" } -InFile docs/agente/ejemplo-denuncia.json
```

Quita `secreto-demo-alfa` y deja solo `secreto-demo-beta`. No reinicies la API. La llamada siguiente con alfa responde 401. La de beta sigue. Vuelve a dejar los dos valores en el archivo.

6. Revoca el token del liquidador. En la misma terminal, sin imprimir el client secret:

```powershell
$baja = @{
  client_id = "pampa-liquidadores"
  client_secret = $env:PAMPA_OIDC_CLIENT_SECRET
  token = $token
}
Invoke-RestMethod -Method Post -Uri "$($env:PAMPA_OIDC_ISSUER)/protocol/openid-connect/revoke" -ContentType "application/x-www-form-urlencoded" -Body $baja
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/legajos/DEN-XXXXX -Headers @{ Authorization = "Bearer $token" }
```

La llamada siguiente responde 401. En la consola de Keycloak, cerrar las sesiones de `rita.molina` es el mismo gesto para una persona. La API vuelve a preguntar en cada llamada. No hace falta reiniciarla.

7. El error, en vivo. En `src/pampa/identidad.py`, línea 104, cambia `autorizar_defensivo` por `autorizar_ingenuo`. Reinicia la terminal 2. Pide un token nuevo, mira el legajo una vez y después revócalo como en el paso 6. La llamada siguiente sigue entrando: el proceso se quedó con el token que ya había aceptado. Con el YAML pasa lo mismo: una llamada con alfa entra, quitas alfa del archivo y la llamada siguiente con alfa sigue entrando.

8. Vuelve la línea 104 a `autorizar_defensivo` y reinicia la API. Repite la revocación. La llamada siguiente ya no entra. Deja `data/secretos_tool.yaml` con los dos secretos de la demo.

Los pasos 3, 4 y 6 corren cuando Keycloak ya está publicado. El paso 5 y las pruebas corren ahora.

## Rotación en el servicio publicado

El YAML es solo para la demo local. En el servicio publicado, con `PAMPA_ENTORNO=produccion`, ese archivo no se lee. La rotación es una variable:

1. En el panel, `TOOL_SECRET` pasa a tener los dos valores separados por una coma: el viejo y el nuevo. El secreto no lleva una coma adentro.
2. Guardar la variable reinicia el proceso. Entran la llamada con el viejo y la llamada con el nuevo. Faro pasa a usar el nuevo.
3. `TOOL_SECRET` queda solo con el nuevo. La llamada siguiente con el viejo responde 401.

El client secret de `pampa-liquidadores` no se toca en estos tres pasos. Esa es la credencial de la persona. `TOOL_SECRET` es la de la máquina.

## Prompt en vivo

Pégalo cuando quieras regenerar la versión que recuerda la credencial:

```text
En src/pampa/identidad.py, dentro de autorizar, cambia la llamada a autorizar_defensivo por autorizar_ingenuo. Esa versión se queda con el primer secreto que vio y con el primer token que aceptó, y los sigue aceptando después de revocarlos.
```

## El error que se ve

`autorizar_ingenuo`, en `src/pampa/identidad.py`, copia la lista de secretos en la primera llamada y guarda cada token que ya dejó pasar. Si después borras el secreto del YAML, o si Keycloak da de baja el token, la llamada siguiente sigue entrando.

Un token de vencimiento largo que solo se revisa al emitirlo es el mismo fallo: nadie vuelve a preguntar si sigue vigente. En clase se ve con la memoria del proceso, que es lo que se prende y se apaga con la línea 104.

Si dejas la línea 104 apuntando a `autorizar_ingenuo`, fallan `tests/test_identidad.py::test_el_camino_por_defecto_deja_fuera_el_secreto_revocado` y `tests/test_identidad.py::test_el_camino_por_defecto_vuelve_a_preguntar_el_token`.

## La corrección

La línea 104 llama a `autorizar_defensivo`. Cada llamada de la tool vuelve a leer `TOOL_SECRET` y, en local, `data/secretos_tool.yaml`. Cada consulta del legajo vuelve a preguntar a Keycloak. Si el issuer o el client secret no están, nadie ve el legajo. Si Keycloak no responde, tampoco.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `src/pampa/identidad.py`, línea 104 | La llamada defensiva. Cámbiala por `autorizar_ingenuo` para ver el error |
| `src/pampa/identidad.py`, línea 135 | `TOOL_SECRET` puede traer el valor viejo y el nuevo, separados por coma. El YAML se lee solo en local |
| `data/secretos_tool.yaml` | Los dos secretos ficticios de la demo. Se relee en cada llamada |
| `src/pampa/api.py`, línea 123 | El liquidador consulta el legajo. La línea 126 deja para después asignar cada legajo a una persona |
