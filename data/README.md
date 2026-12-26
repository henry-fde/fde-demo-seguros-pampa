# Datos de muestra

Todo es ficticio. Titulares «Titular ficticio NN», terceros «Tercero ficticio NN», patentes de las series `QQ` y `RR`. No hay DNI ni direcciones.

`uv run pampa datos` regenera `polizas.csv` y `denuncias.json` con la semilla `20261120`. Los YAML no se regeneran: son el catálogo que la revisión lee.

Si editas el CSV o el JSON a mano, ese comando los vuelve a la semilla.

## Archivos

- `polizas.csv`: 31 pólizas de auto. Número, titular, vigencia, patente y cobertura contratada (responsabilidad civil, terceros completo o todo riesgo). `POL-N3W15` se agrega después de la semilla, para el caso de señales de HO4. No suma denuncias.
- `denuncias.json`: 40 denuncias. 14 completas y 26 incompletas.
- `documentos_por_tipo.yaml`: documentos y datos que pide cada tipo de auto.
- `campos_crm.yaml`: campos del legajo en el CRM del partner. HO1 no los lee. HO2 los usa para pedirlos como los carga el armado del legajo. En M3 es el contrato documentado.
- `crm_simulado.yaml`: tope, fallos transitorios, espera y campos extra que exige el CRM simulado. Cada pedido lo vuelve a leer. El imprevisto `sp_m3_campos_obligatorios` agrega `CANAL_AVISO` en `exigir_ademas`.
- `secretos_tool.yaml`: secretos ficticios de la demo local de M3 HO2. Cada llamada de la tool lo vuelve a leer. Con `PAMPA_ENTORNO=produccion` no se lee. La rotación del servicio publicado vive en `TOOL_SECRET`.
- `fotos/`: bytes de `FOTO-XXXXX` en local. No se versiona. El imprevisto `sp_m3_fotos` es guardar ahí en claro o publicar una URL.
- `piloto/resultados_piloto.csv`: 1.200 denuncias ficticias del piloto de 8 semanas. 600 por canal. Semilla `20261226`. Cierra 35% y 70% completas, 1,5 horas por incompleta y ciclo 41 y 33. El guiado trae más siniestros simples. Lo lee `uv run pampa retorno`.

## Suciedad a propósito

Los formatos conviven en todo el lote. Estos cinco casos están fijos para la demo:

| Id | Qué tiene de sucio | Con el código correcto |
| --- | --- | --- |
| `DEN-DOC0Q` | La clave `nombre` de las fotos existe y el valor está vacío | Incompleta. Falta el documento de fotos |
| `DEN-FEC2K` | El siniestro es posterior a la denuncia | Completa, con alerta de fechas |
| `DEN-VEN8C` | La póliza `POL-V3NCQ` ya no regía en la fecha del siniestro | Completa, con alerta de vigencia |
| `DEN-PAT7M` | La patente del tercero, en otro formato, es la del asegurado | Completa, con alerta de patente |
| `DEN-FEC0X` | La fecha del siniestro es `32/13/2026` | Incompleta. La fecha no se puede leer |

Las patentes aparecen como `QQ 000 ZZ`, `qq001zz`, `QQ002ZZ`, `QQ-003-ZZ` y `QQQ 105`. Las fechas aparecen como `2026-03-12`, `10/03/2026`, `20-08-2026` y `2026/06/05`.
