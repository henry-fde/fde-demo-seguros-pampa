# HANDOFF

## Objetivo de la sesión

Cerrar el POC de Seguros Pampa en HO4: señales para revisión humana (imprevisto de Fraude), prompt v5, escenario F5 y la defensa de 3 minutos ante Martín. El agente no decide la cobertura. Sin commit, sin etiqueta y sin créditos de Faro.

## Estado actual

HO4 está escrito en el árbol de trabajo y no está commiteado. HEAD es `cae39be` (cierre de HO3). Etiquetas existentes: `ho1`, `ho2`, `ho3`. No existe `ho4`.

Verificado en esta sesión: `uv run ruff check .`, `uv run mypy src tests` y `uv run pytest` (75 pruebas). `denuncias.json` no cambió. `data/polizas.csv` suma una fila: `POL-N3W15`.

`uv run pampa legajo docs/agente/ejemplo-senales.json --comparar` mostró estado `lista_para_revision` y tres señales (`denuncia_tardia` 233 días, `siniestro_cerca_del_inicio`, `robo_total_poliza_nueva`). El identificador del legajo cambia en cada corrida (en esa corrida fue `DEN-6TLMP`). La fecha de denuncia salió `2026-11-22` (día de Argentina).

F5 no se corrió en Faro. Railway no se republicó: el servicio publicado sigue siendo el de HO2, sin el campo nuevo.

## Decisiones clave

- Señales fuera del legajo y de `data/campos_crm.yaml`. No cambian `estado` ni `siguiente_paso`. Dicen «revisar», no «fraude». Implementada en `src/pampa/senales.py` y `calcular_senales`, llamada desde `_cerrar` en `src/pampa/guiar.py`. Registro en `decisiones.md` (2026-11-22) y en `docs/architecture_decisions.md`, sección HO4.
- Umbrales de diseño, no cifras del caso: 60 días (denuncia tardía), 7 (cerca del inicio), 15 (póliza nueva en robo total), 2 denuncias de la misma póliza en la muestra. Marcados con `# DEMO:` y `# ponytail:` en `src/pampa/senales.py`.
- No había un caso fácil con dos señales sin mover el corte 14/26. Se agregó `POL-N3W15` después de consumir la semilla `20261120` (`src/pampa/generar.py`). Titular ficticio 31, patente `QQ 880 ZZ`, vigencia desde `2026-04-01`. El robo de la demo es el `2026-04-03`. Alternativa descartada: sumar denuncias al lote de 40.
- El asistente no menciona `senales_para_revision`. Eso vive en `docs/agente/prompt-v5.md` (3654 caracteres arriba de la nota). En el constructor esa versión es la v7. Por confirmar que ya se haya guardado en Faro: en el repo solo está el texto para pegar.
- Mapa ya cerrado: v1–v3 HO2; v4 restauración de v3; v5 «antes» (prompt v3, modo texto, suite 12/12); v6 «después» (prompt v4). HO3 commiteado. El evaluador aprobó el teléfono `0800-333-2700` en P1.

## Archivos relevantes

- `src/pampa/senales.py`: los cinco códigos y los umbrales. Nuevo, sin seguimiento.
- `src/pampa/guiar.py`: `_cerrar` arma las señales fuera de `_legajo`. El log solo guarda el conteo.
- `src/pampa/modelos.py`: `SenalRevision` y `senales_para_revision` en `ResultadoGuiado`.
- `src/pampa/generar.py`: `POLIZA_SENALES = "POL-N3W15"`, función `_poliza_senales`.
- `src/pampa/cli.py`: `_senales` en `pampa legajo --comparar`.
- `tests/test_senales.py`, `tests/test_cli.py`, `tests/test_conteo.py`: cada señal, el CRM intacto, 31 pólizas y 40 denuncias.
- `docs/agente/prompt-v5.md`, `docs/agente/ejemplo-senales.json`.
- `evals/escenarios.md`: F5 al final. `evals/README.md` dice que F5 no tiene resultado.
- `docs/demo-ho4.md`, `docs/demo-ho4-guion-3min.md`.
- `docs/demo-ho2.md`: solo se actualizaron números de línea del `# DEMO:` (60, 202, 404, 406).
- `README.md`, `backlog.md`, `decisiones.md`, `docs/architecture_c4.md`, `docs/architecture_decisions.md`, `docs/changelog_backend.md`, `docs/index.md`, `data/README.md`.

## Comandos útiles

```powershell
uv run pytest
uv run ruff check .
uv run mypy src tests
uv run pampa legajo docs/agente/ejemplo-senales.json --comparar
uv run pampa revisar --todas
```

Mensaje de commit ya redactado, no ejecutado: «Agrega señales de revisión fuera del CRM y el guion de la defensa de HO4.»

Etiqueta, tampoco ejecutada, después del commit:

```powershell
git tag ho4
git push origin ho4
```

## Errores y bloqueos

Ninguno abierto. Durante HO4, ruff marcó el import de `senales` desordenado en `src/pampa/guiar.py` y mypy marcó `_catalogo` sin retorno en `tests/test_senales.py`. Los dos quedaron corregidos; la corrida final pasó.

`HANDOFF.md` no está en `.gitignore` (verificado: no hay coincidencias). No se modificó `.gitignore`.

## Próximos pasos

1. No rehacer HO4. Si se retoma el código, correr `uv run pytest` y `uv run pampa legajo docs/agente/ejemplo-senales.json --comparar` y esperar tres señales y `lista_para_revision`.
2. El usuario commitea con el mensaje de arriba y crea la etiqueta `ho4`. El agente no ejecuta git de escritura.
3. En clase, seguir `docs/demo-ho4.md`: imprevisto `sp_m2_fraude`, mostrar señales, guardar v7 con `prompt-v5.md`, correr F5, ensayar el guion. No gastar créditos de Faro salvo pedido explícito.

## Pendientes y preguntas abiertas

- Republicar Railway para que la tool en producción devuelva `senales_para_revision`. Por confirmar cuándo lo hace el instructor.
- F5 no tiene corrida en Faro. El resultado no se inventa.
- Si agregan `HANDOFF.md` al `.gitignore`, lo hace el usuario.

## Restricciones y preferencias

- El agente nunca decide la cobertura. Estado de la tool: `incompleta` o `lista_para_revision`. Legajo interno: `completa` o `incompleta`.
- Español neutro, de tú. Datos ficticios. Patentes `QQ` y `RR`. Sin DNI, direcciones ni nombres reales.
- PowerShell. Sin `print` fuera de la salida de la CLI. Log JSON a stderr, sin relato, nombres ni patentes.
- No git de escritura. No créditos de ElevenLabs ni de Faro salvo pedido explícito.
- Secretos solo por entorno: `TOOL_SECRET_HEADER` y `TOOL_SECRET`. No copiarlos aquí.
- Documentación viva: `README.md`, `docs/` de la lista blanca, `decisiones.md`, `backlog.md`. Este archivo no se enlaza ni se versiona.
