# Demo M3 · HO1

Integración defensiva. El backend arma el legajo y lo registra en un CRM simulado del partner. Si el CRM no lo guarda, el resultado queda `no_registrado`. Esta sesión se repite con la línea de comandos y con pytest. No usa Faro y no gasta créditos.

El servicio publicado desde `main` no se toca. El CRM simulado no se publica en esta sesión.

## Dos terminales

El CRM y la API van en dos terminales de PowerShell distintas. `uvicorn` se queda al frente y ocupa esa ventana.

Terminal 1, el CRM:

```powershell
uv run uvicorn pampa.crm:app --host 127.0.0.1 --port 8001
```

Terminal 2, la API. La variable vive solo en esa ventana:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
```

Los comandos de abajo van en una tercera terminal de PowerShell, porque las dos primeras quedan ocupadas. Ahí también cargas la variable:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
```

El CRM relee `data/crm_simulado.yaml` en cada pedido. No hace falta reiniciarlo para cambiar una regla. El contador de pedidos sí se queda en la memoria de la terminal 1. Si llegas al tope antes de tiempo, corta esa terminal y vuelve a levantarla.

`pampa registrar` arranca de nuevo en cada corrida. Un cambio en `src/pampa/crm_cliente.py` se ve en el comando siguiente. La API de la terminal 2 sigue con el código que tenía al arrancar, hasta que la reinicies.

## Paso a paso

1. Abre `data/campos_crm.yaml`. Ese es el contrato documentado. Abre `data/crm_simulado.yaml`. `exigir_ademas` está vacío, `fallos_antes_de_aceptar` está en 0 y `tope_pedidos` está en 30.
2. Deja las tres terminales como arriba. En la tercera:

```powershell
uv run pampa registrar docs/agente/ejemplo-denuncia.json
```

El caso es `POL-YLBC5` con fecha `ayer`. Tiene que decir “Registro: registrado”, “Intentos: 1” y un id del CRM. Copia el `DEN-` que imprimió y consúltalo:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8001/api/v1/legajos/DEN-XXXXX
```

Ahí está el legajo, una sola vez.

3. En el YAML pon `fallos_antes_de_aceptar: 1`. Si quieres ver la pausa, sube `espera_demo_ms` a 800. Vuelve a correr el mismo comando. `Intentos: 2` y, al consultar el nuevo `DEN-`, un solo legajo. Deja otra vez `fallos_antes_de_aceptar: 0` y `espera_demo_ms: 200`.
4. Pon `tope_pedidos: 0`. El CRM responde 429 con `Retry-After` (el valor de `reintento_despues_s`, 1 segundo). El comando espera ese segundo entre intentos y dice “Registro: no_registrado”, “Código: tope” e “Intentos: 3”. La consulta del `DEN-` no encuentra el legajo. Vuelve a dejar `tope_pedidos: 30`.
5. El error, en vivo. En `src/pampa/crm_cliente.py`, línea 70, cambia `registrar_defensivo` por `registrar_ingenuo`. En el YAML deja así el final:

```yaml
exigir_ademas:
  - CANAL_AVISO
```

Corre otra vez `pampa registrar`. Ahora dice “Registro: registrado” y no trae id. La consulta de ese `DEN-` responde que no existe: el CRM no lo guardó.
6. Vuelve la línea 70 a `registrar_defensivo` y corre de nuevo, con `CANAL_AVISO` todavía exigido. Dice “Registro: no_registrado”, “Código: campos_obligatorios”, “Campos: CANAL_AVISO” y “Fuera del contrato documentado: CANAL_AVISO”. Un solo intento. La consulta tampoco encuentra el legajo. Quita `CANAL_AVISO` y deja `exigir_ademas: []`.
7. La foto, para la demo de HO3:

```powershell
uv run pampa registrar docs/agente/ejemplo-foto.json
```

En la consulta, `fotos_danos` queda `cargado` con la referencia `FOTO-7K2QP`. El registro de conductor y la cédula siguen `pendiente_de_carga`.

8. La respuesta que se pierde, y que la espera del 429 es la del encabezado, están en las pruebas. No hace falta tirar un paquete a mano:

```powershell
uv run pytest tests/test_crm.py::test_el_timeout_despues_de_guardar_no_duplica tests/test_crm.py::test_un_429_espera_el_retry_after_y_no_la_espera_propia -q
```

Si el secreto de la tool ya está en el entorno de la tercera terminal, y no lo escribes en pantalla, el mismo caso se ve en la tool. El campo `registro` sale al lado del legajo:

```powershell
$nombre = $env:TOOL_SECRET_HEADER
if (-not $nombre) { $nombre = "x-faro-tool-secret" }
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/denuncias/guiada -ContentType "application/json" -Headers @{ $nombre = $env:TOOL_SECRET } -InFile docs/agente/ejemplo-denuncia.json
```

`estado` sigue en `lista_para_revision` y `siguiente_paso` sigue derivando a un liquidador. Registrar no es un veredicto.

## Prompt en vivo

Pégalo cuando quieras regenerar la versión que miente:

```text
En src/pampa/crm_cliente.py, dentro de registrar_legajo, cambia la llamada a registrar_defensivo por registrar_ingenuo. Esa versión da por registrado el legajo cuando el CRM responde, aunque el estado sea 422 y el CRM no lo haya guardado.
```

Otro prompt suele proponer un `while True` que reintenta también el 422. Ese bucle no está en el repo: cuelga la demo. El tope quedó en 3, en la línea 22.

## El error que se ve

`registrar_ingenuo`, en `src/pampa/crm_cliente.py`, cuenta como éxito cualquier respuesta que haya llegado. El retorno está en la línea 87:

```python
try:
    enviar(cuerpo)
except ErrorDeRed as exc:
    return _cerrar("no_registrado", 1, exc.codigo, True)
return RegistroCrm(estado="registrado", intentos=1)
```

Con `CANAL_AVISO` exigido, el CRM responde 422 y no guarda nada. Esta función igual dice `registrado`. La consulta del `DEN-` no lo encuentra.

Si dejas la línea 70 apuntando a `registrar_ingenuo`, falla `tests/test_crm.py::test_el_camino_por_defecto_informa_el_rechazo`: el resultado dice “registrado” y el almacén sigue vacío.

## La corrección

La línea 70 llama a `registrar_defensivo`. Solo cuenta como registrado un 201, o un 200 o un 409, si el cuerpo trae el mismo `CLM_ID`. Un 422 se informa una vez y no se reintenta. Un 429, un 503, un timeout o una caída de conexión se reintentan hasta 3, con espera entre intentos. Si el 429 trae `Retry-After`, se espera ese tiempo, con un máximo de 5 segundos (`_TOPE_ESPERA_S`, línea 24). Si el encabezado no viene, se usa `espera_demo_ms`.

Si el CRM ya tenía ese `CLM_ID`, responde 200 con `ya_existe`, el mismo legajo y el mismo id. El backend lo toma como registrado. Por eso un timeout después de guardar, seguido de un reintento, deja un solo legajo.

## El imprevisto “sp_m3_campos_obligatorios”

El partner empieza a exigir `CANAL_AVISO`, que no está en `data/campos_crm.yaml`. Se activa agregando el nombre en `exigir_ademas`, sin cambiar código. El backend repite el nombre, dice que está fuera del contrato documentado y no inventa un teléfono, un correo ni un canal. El cuerpo que sale no trae esa clave.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `src/pampa/crm_cliente.py`, línea 70 | La llamada defensiva. Cámbiala por `registrar_ingenuo` para ver el error |
| `src/pampa/crm_cliente.py`, línea 22 | Tope de 3 intentos. Ahí no va un `while True` |
| `src/pampa/crm_cliente.py`, línea 24 | Máximo de 5 segundos para `Retry-After` |
| `src/pampa/guiar.py`, línea 374 | `fotos_danos:FOTO-XXXXX` pasa a cargado. El resto sigue pendiente |
| `data/crm_simulado.yaml` | Tope, fallos, espera y `exigir_ademas`. Se relee en cada pedido |
| `src/pampa/crm.py`, línea 44 | Publicar este proceso como segundo servicio queda para cuando M3 conecte el agente |
