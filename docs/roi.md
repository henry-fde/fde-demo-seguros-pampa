# Retorno del piloto

Medición de 8 semanas. 1.200 denuncias ficticias, seguidas hasta el cierre. 600 por el canal tradicional y 600 por el canal guiado. El comando es `uv run pampa retorno`. El detalle de clase está en `docs/demo-m4-ho1.md`.

El sistema pre-valida y deriva a una persona. Este documento no decide cobertura.

## Baseline

El caso de clase parte de 2.400 denuncias por mes, 35% completas al primer contacto, plazo exigido de 30 días y ciclo actual de 41 días.

En este piloto el canal tradicional reproduce ese baseline: 35% completas, 1,5 horas extra de liquidador por cada incompleta y ciclo medio de 41 días.

## Resultados

| Medida | Tradicional | Guiado |
| --- | --- | --- |
| Denuncias | 600 | 600 |
| Completas al ingresar | 210 (35%) | 420 (70%) |
| Horas extra de liquidador | 585 | 270 |
| Ciclo medio | 41 días | 33 días |
| Siniestros simples | 300 | 450 |

Horas observadas: 315. A USD 20 de Finanzas: USD 6.300. Eso no es dinero ahorrado.

Horas ajustadas por tipo: 225. A USD 20 de Finanzas: USD 4.500. Esto es lo atribuible. Tampoco es dinero ahorrado.

Precio del piloto: USD 6.680. Son USD 2.500 al mes por 2 meses, más USD 4 por 420 legajos completos del canal guiado.

No se llegó a los 30 días. El ciclo guiado quedó en 33.

## Demora

La demora se muestra aparte. Es una estimación, no caja. No se suma a las horas.

Ciclo ajustado a la mezcla tradicional: 6 días menos. A USD 6 por día abierto, cifra de Finanzas: 6 × 600 × USD 6 = USD 21.600.

Los reclamos ante el organismo de control no se midieron en el piloto.

## El sesgo de canal

La gente eligió el canal. El guiado recibió más siniestros simples: granizo, rotura de cristales y choque sin tercero. 450 de 600, contra 300 de 600 en el tradicional.

La comparación cruda infla la mejora de completas y el promedio de ciclo. Al mirar tipo por tipo, la mejora de completas sigue y es menor. El ciclo no se comporta igual en todos los tipos.

| Tipo | Completas tradicional | Completas guiado | Ciclo tradicional | Ciclo guiado | n guiado |
| --- | --- | --- | --- | --- | --- |
| granizo | 50% | 80% | 37 | 31 | 150 |
| rotura_cristales | 50% | 80% | 34 | 29 | 150 |
| choque_sin_tercero | 50% | 80% | 38 | 33 | 150 |
| choque_con_tercero | 20% | 40% | 45 | 40 | 80 |
| robo_parcial | 20% | 40% | 44 | 34 | 40 |
| robo_total | 20% | 40% | 49 | 43 | 30 |

Completas, crudo: +35 puntos. Ajustado a la mezcla del canal tradicional: +25 puntos.

Ciclo, crudo: 8 días menos. Ajustado a la mezcla del canal tradicional: 6 días menos.

En cada tipo el guiado completa más y cierra antes. En robo parcial el ciclo baja 10 días, con solo 40 casos guiados. Ese recorte no se lee como el efecto del sistema: la muestra es chica.

Las 225 horas salen de aplicar las tasas de incompletas del guiado a la mezcla del tradicional: 360 horas contra 585. Las 315 observadas mezclan el sistema con la elección de canal.

## Supuestos

- Cada incompleta suma 1,5 horas extra de liquidador. Cada completa suma 0.
- USD 20 la hora de liquidador y USD 6 por cada día que un siniestro sigue abierto son cifras de Finanzas. No se midieron en el piloto.
- Las 8 semanas de ingreso se facturan como 2 meses de USD 2.500.
- El cargo de USD 4 aplica solo a los legajos completos del canal guiado.
- El ajuste por tipo aplica las tasas del guiado a la mezcla del tradicional. No hay un experimento aleatorio.
- Los datos son ficticios. El CSV está en `data/piloto/resultados_piloto.csv`, semilla `20261226`.

## Lo que no se puede atribuir al sistema

- La mezcla de tipos. Quien eligió el canal guiado trajo casos más simples.
- Las 315 horas observadas y los USD 6.300. Incluyen el sesgo. Lo atribuible son 225 horas y USD 4.500.
- El paso de horas liberadas a caja. Ni 315 ni 225 horas bajan la nómina por sí solas.
- La demora estimada de USD 21.600. No es caja y no se suma a las horas.
- Los reclamos ante el organismo de control. El piloto no los midió.
- El plazo de 30 días. El piloto no lo alcanzó.
- El recorte de 10 días en robo parcial. Hay 40 casos guiados.
- El volumen de 2.400 denuncias por mes. El piloto midió 600 por canal en 8 semanas. Proyectar sin decirlo infla el retorno.
- La decisión de cobertura. Completar el legajo no aprueba ni rechaza el siniestro.
