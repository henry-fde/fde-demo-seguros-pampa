# Demo M3 · HO4

Producción y handoff. El servicio de denuncias pasa a IT de Seguros Pampa (Valeria). Las trazas operativas se ven en el log local y, con `LANGFUSE_*`, en Langfuse por OpenTelemetry. Esta sesión se repite con la línea de comandos y con pytest. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas.

El handoff que se entrega a Valeria está en `docs/handoff.md`: no habla del curso. Lo logístico de la clase va acá.

## Tres terminales

Terminal 1, el CRM:

```powershell
uv run uvicorn pampa.crm:app --host 127.0.0.1 --port 8001
```

Terminal 2, la API. Carga `.env` en esa ventana, sin imprimir valores:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
```

Los comandos van en una tercera terminal. Ahí también cargas `CRM_BASE_URL` si vas a registrar.

## Paso a paso

En Windows PowerShell 5.1, un 401 o un 403 corta `Invoke-RestMethod`. El estado sale en el error.

1. Un registro sano. Deja el CRM arriba y corre:

```powershell
$env:CRM_BASE_URL = "http://127.0.0.1:8001"
uv run pampa registrar docs/agente/ejemplo-denuncia.json
```

Dice “Registro: registrado”. En el stderr de esa corrida, o en el de la API si usas la tool, hay una traza `registro_crm` con `estado: registrado` y `duracion_ms`. No trae patente.

2. El incidente de las 3 AM. Corta la terminal 1 (el CRM). Vuelve a registrar. Queda `no_registrado`, tres intentos. La traza `registro_crm` trae `codigo: timeout` o `codigo: conexion` (en esta máquina, Windows, fue `timeout`). Abre `docs/runbook_ingenuo.md`: no dice quién atiende.

3. La corrección. Abre `docs/runbook.md`, sección “¿Quién atiende a las 3 AM?”. Guardia Nora Quispe, escalamiento Valeria Ortiz, tiempos de acuse. Levanta otra vez el CRM. El siguiente registro vuelve a `registrado`.

4. Fallas cortas, con el CRM otra vez arriba:

- En `data/crm_simulado.yaml` pon `tope_pedidos: 0`, registra, mira `codigo: tope`, y deja `tope_pedidos: 30`.
- Un `GET` de foto con `exp=1` responde 401. La traza es `foto_enlace_rechazado` con `motivo: vencido`.
- Un `POST` a la tool con un secreto que no está en el YAML responde 401. La traza es `secreto_rechazado`.
- Un `GET` de legajo sin token responde 401. La traza es `identidad_rechazada`.

5. Langfuse. No imprimas `.env`. Un registro o una tool dispara `emitir`, que manda OTLP JSON a `POST /api/public/otel/v1/traces` con `x-langfuse-ingestion-version: 4`. En `GET /api/public/v2/observations` aparecen `registro_crm`, `denuncia_guiada` y `latencia_pedido`. Un `relato` con `QQ002ZZ`, `ABC123` y `Titular ficticio 11` llega como `[patente]` y `[nombre]`. Si Langfuse falla, el log local deja `traza_langfuse_local` y la tool no se corta.

6. El error, en vivo: durante el paso 2 se opera con `docs/runbook_ingenuo.md`. Nadie sabe a quién llamar. Después se deja `docs/runbook.md`.

7. Cierre. El YAML de fábrica otra vez (`exigir_ademas: []`, `tope_pedidos: 30`). Procesos detenidos. `docs/handoff.md` queda “aprobado con condiciones”: guardia real, CRM real, fotos de producción, observabilidad con enmascarado verificado, rotación del secreto ensayada, y retención de cada denuncia.

Esta sesión no lleva imprevisto.

## Prompt en vivo

```text
Abre docs/runbook_ingenuo.md con el CRM caído. No hay quién atiende a las 3 AM. Después deja docs/runbook.md, con guardia, escalamiento y tiempos de respuesta.
```

## El error que se ve

El runbook ingenuo describe logs y un reinicio. No nombra guardia, canal ni tiempo de respuesta. Con el CRM abajo, el registro falla y el documento no dice a quién despertar.

## La corrección

`docs/runbook.md` tiene detección por traza, qué hacer, cómo volver atrás y “¿Quién atiende a las 3 AM?”. Los contactos del piloto son ficticios. Valeria pide los reales antes de producción.

`emitir` cubre `registro_crm`, `secreto_rechazado`, `identidad_rechazada`, `foto_enlace_rechazado`, `latencia_pedido` y `denuncia_guiada`. Con las variables, POST OTLP a Langfuse. Si falla, el log local basta.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `docs/runbook.md` | La guardia. El error en vivo abre `docs/runbook_ingenuo.md` |
