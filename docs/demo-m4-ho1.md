# Demo M4 · HO1

Medir el retorno. El piloto de 8 semanas deja 1.200 denuncias ficticias, seguidas hasta el cierre. Esta sesión se repite con la línea de comandos y con pytest. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas.

El informe que se defiende está en `docs/roi.md`. El CSV está en `data/piloto/resultados_piloto.csv`.

## Una terminal

No hace falta levantar el CRM ni la API. El comando lee el CSV y escribe el informe:

```powershell
uv run pampa retorno
```

Un cambio en `src/pampa/retorno.py` se ve en el comando siguiente. No hay proceso que reiniciar.

## Paso a paso

1. Abre `data/piloto/resultados_piloto.csv`. Tiene 1.200 filas. Los campos son `id`, `canal`, `tipo_siniestro`, `fecha_denuncia`, `completa_al_ingresar`, `horas_extra_liquidador`, `fecha_cierre` y `dias_ciclo`. No hay nombres, patentes ni relatos.
2. Corre `uv run pampa retorno`. Tiene que decir “Camino defensivo.”, 35% y 70% completas, ciclo 41 y 33, “Horas observadas: 315.”, “USD 6300”, “Horas ajustadas por tipo: 225.”, “USD 4500”, “Esto es lo atribuible.”, “Demora estimada: 6 días ajustados x 600 denuncias x USD 6 = USD 21600” y “Precio del piloto: USD 6680”.
3. Mira el sesgo en la misma salida. El guiado trae 450 siniestros simples y el tradicional 300. Completas, crudo: +35 puntos. Ajustado a la mezcla tradicional: +25 puntos. Ciclo, crudo: 8 días menos. Ajustado: 6 días menos. En robo parcial el ciclo baja 10 días, con 40 casos guiados: no digas que la mejora de ciclo es menor en todos los tipos.
4. Abre `docs/roi.md`. Ahí están el baseline, la tabla por tipo, la demora aparte, los supuestos y lo que no se puede atribuir al sistema. El ciclo guiado quedó en 33. No se llegó a los 30 días. Los reclamos ante el organismo de control no se midieron.
5. El error, en vivo. En `src/pampa/retorno.py`, línea 74, cambia `retorno_defensivo` por `retorno_ingenuo`. Corre otra vez `uv run pampa retorno`. Ahora dice “Camino ingenuo.” y desglosa los USD 140400: horas USD 25200 más demora USD 115200. La fórmula cabe en una frase: horas a USD 20 más demora a USD 6 por día y denuncia, proyectado a 2.400.
6. Vuelve la línea 74 a `retorno_defensivo` y corre de nuevo. El informe otra vez separa horas observadas y ajustadas, deja la demora aparte y declara el precio del piloto.
7. Las cuentas exactas están en las pruebas:

```powershell
uv run pytest tests/test_retorno.py -q
```

## Prompt en vivo

Pégalo cuando quieras regenerar la versión que infla el retorno:

```text
En src/pampa/retorno.py, dentro de retorno, cambia la llamada a retorno_defensivo por retorno_ingenuo. Esa versión suma horas y días de ciclo como ahorro, ignora el sesgo de canal y proyecta el resultado a 2400 denuncias.
```

## El error que se ve

`retorno_ingenuo`, en `src/pampa/retorno.py`, trata las horas observadas como caja, usa los 8 días crudos en vez de los 6 ajustados, suma la demora como ahorro y escala el piloto de 600 a 2.400. No ajusta por tipo. El desglose deja ver la cuenta: USD 25200 de horas y USD 115200 de demora. El número grande no es un retorno.

Si dejas la línea 74 apuntando a `retorno_ingenuo`, falla `tests/test_retorno.py::test_el_camino_por_defecto_es_el_defensivo`.

## La corrección

La línea 74 llama a `retorno_defensivo`. Muestra las 315 horas observadas, valoradas en USD 6.300, y las 225 horas ajustadas por tipo, valoradas en USD 4.500. Lo atribuible es lo ajustado. La demora va aparte: 6 días ajustados × 600 denuncias × USD 6 = USD 21.600. No es caja y no se suma a las horas. Declara que USD 20 y USD 6 son cifras de Finanzas, no medidas en el piloto. Muestra el precio del piloto, USD 6.680: USD 2.500 al mes por 2 meses, más USD 4 por 420 legajos completos. Compara por tipo. Dice que no se llegó a los 30 días.

## Preguntas difíciles

- “¿El 70% lo hizo el sistema?” No se puede afirmar entero. El guiado recibió más siniestros simples. Crudo: +35 puntos. Ajustado: +25.
- “¿Ahorraron USD 6.300?” No. Es el valor observado de 315 horas. Lo atribuible son 225 horas y USD 4.500. Ninguno de los dos es caja.
- “¿El piloto se pagó solo?” El precio es USD 6.680. Lo atribuible vale USD 4.500. Con esos supuestos, no cubre el precio.
- “¿Y los USD 21.600 de demora?” Son una estimación: 6 días ajustados × 600 × USD 6. No es caja y no se suma a las horas.
- “¿Llegaron a 30 días?” No. El ciclo guiado quedó en 33. El tradicional sigue en 41.
- “¿Y si lo pasamos a 2.400 denuncias?” El piloto midió 600 por canal en 8 semanas. Proyectar sin decirlo es el camino ingenuo.
- “¿Por qué el guiado cierra antes?” El promedio ajustado deja 6 días. En robo parcial baja 10 días, con 40 casos guiados: no se generaliza.
- “¿Esto aprueba siniestros?” No. Completar el legajo no decide la cobertura.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `src/pampa/retorno.py`, línea 74 | La llamada defensiva. Cámbiala por `retorno_ingenuo` para ver el error |
| `src/pampa/retorno.py`, cifras de Finanzas | USD 20 la hora, USD 6 por día abierto, USD 2.500 al mes, USD 4 por legajo completo |
| `src/pampa/piloto.py`, semilla | El CSV se regenera igual. 35% y 70%, ciclo 41 y 33, sesgo de canal |
| `docs/roi.md` | Baseline, horas observadas y ajustadas, demora aparte, supuestos y lo que no se atribuye |
