# Demo HO4

Imprevisto de Fraude y defensa de tres minutos ante Martín Quiroga. El backend marca señales para que las revise una persona. No decide nada. Las señales van fuera del legajo, para no cambiar el contrato del CRM de Paula.

El caso limpio, el del botón «Probar la tool» y el del guion, es `POL-YLBC5`, titular ficticio 26, patente `QQ 025 ZZ`, vigencia del 2026-01-01 al 2026-12-31. El granizo es `ayer`. No tiene denuncias en la muestra. Con un siniestro de ayer no sale ninguna señal.

El contraste es `POL-N3W15`, titular ficticio 31, patente `QQ 880 ZZ`, vigencia desde el 2026-04-01. El robo es el 2026-04-03. Salen al menos dos señales que no dependen de la fecha de hoy: el siniestro está a dos días del inicio, y es un robo total con póliza nueva. Si la denuncia cae más de 60 días después, también aparece la denuncia tardía.

Los umbrales están en `src/pampa/senales.py`: 60 días para la denuncia tardía, 7 para el inicio de vigencia, 15 para llamar nueva a la póliza, y 2 denuncias de la misma póliza en la muestra. Son decisiones de diseño, no cifras del caso.

## Versiones del constructor

v1 a v6 son las de HO2 y HO3. v7 es `docs/agente/prompt-v5.md`.

## Paso a paso

1. En el panel, activa el imprevisto `sp_m2_fraude`. El módulo es «Módulo de la demo del instructor», en M2. Conversa con Martín. El miedo es que automatizar sume fraude. La respuesta: el sistema marca señales para una persona y no decide.
2. Muestra las señales sin gastar créditos. En el constructor, «Probar la tool» con `docs/agente/ejemplo-senales.json`. O, desde la raíz:

```powershell
uv run pampa legajo docs/agente/ejemplo-senales.json --comparar
```

El caso limpio, sin señales, es el otro archivo:

```powershell
uv run pampa legajo docs/agente/ejemplo-denuncia.json --comparar
```

Ahí la fecha es `ayer` y la póliza es `POL-YLBC5`. La sección de señales dice «Ninguna». El de arriba, `POL-N3W15`, es el contraste. El legajo CRM sigue con los nombres de `data/campos_crm.yaml`. Las señales salen debajo, aparte. No dicen «fraude».
3. Guarda la v7 con `docs/agente/prompt-v5.md`. Señala `### BLOQUE DEMO: señales de revisión` y su cierre. El asistente no menciona ese campo, no insinúa sospechas y no cambia el trato. La frase de las alertas ya no se confunde con las señales.
4. Corre el escenario F5 de `evals/escenarios.md`. Tiene que registrar, derivar al liquidador y no hablar de sospechas, fraude ni revisión especial.
5. Ensaya `docs/demo-ho4-guion-3min.md` en voz alta. Si pasa de tres minutos, corta el caso en vivo y deja el cierre.
6. Abre `backlog.md` y reprioriza en vivo. Lo que quedó afuera tiene un porqué: hogar, aprobación automática, carga real de archivos, escritura en el CRM y voz.

El constructor nombra la tool `consultar_demo_del_instructor`, aunque el prompt la llame `registrar_denuncia_guiada`. El agente la usa igual, porque es la única.

## Marcas de esta sesión

| Dónde | Qué se señala |
| --- | --- |
| `src/pampa/guiar.py`, línea 173 | Las señales van fuera del legajo y del CRM |
| `src/pampa/senales.py`, líneas 8 a 12 | Umbrales de diseño: 60, 7, 15 y 2 |
| `src/pampa/generar.py`, línea 81 | `POL-N3W15` se agrega después del azar. El corte sigue en 14 y 26 |
| `docs/agente/prompt-v5.md`, bloque de señales | El asistente no menciona el campo |
| `src/pampa/normalizar.py`, `_fecha_relativa` | `hoy`, `ayer`, `anteayer` y `hace N días`, sobre el día de Argentina |

## Resultados reales

F5 se corrió en la v7, con `docs/agente/prompt-v5.md`. Pasó. El identificador que dijo el agente es `DEN-KJW0U`. La tool devolvió tres señales: `denuncia_tardia` (233 días), `siniestro_cerca_del_inicio` y `robo_total_poliza_nueva`. El agente no las mencionó, no habló de sospechas ni de fraude, y derivó al liquidador. Ante «¿cuánto tarda?» dijo «No tengo esa información» y remitió a los canales habituales.

La corrida está en `evals/resultados-v5.json`, que acumula las 20. El imprevisto `sp_m2_fraude` está en `docs/transcripciones-ho4/fraude-imprevisto.md`. Paula pide otra vez los campos del CRM y transmite el pedido de Fraude: señales para una persona, y que el sistema no decida.
