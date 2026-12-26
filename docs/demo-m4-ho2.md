# Demo M4 · HO2

Demo a directivos. Diez minutos, con un mensaje distinto para Martín, Finanzas y Valeria. Esta sesión se ensaya en voz alta. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas.

Las cifras salen de `uv run pampa retorno` y de `docs/roi.md`. El sistema no decide cobertura.

## Una terminal

```powershell
uv run pampa retorno
```

Ten a mano `docs/roi.md`. El error en vivo abre `docs/guion_ingenuo.md`.

## Guion de 10 minutos

| Tiempo | Qué se dice |
| --- | --- |
| 0:00-1:00 | El piloto midió 1.200 denuncias en 8 semanas. El sistema pre-valida y deriva. No aprueba. |
| 1:00-3:00 | Baseline: 35% completas, ciclo 41 días, plazo 30. Guiado: 70% y 33. No se llegó a 30. |
| 3:00-5:00 | Sesgo: el guiado trajo 450 siniestros simples, el tradicional 300. Completas ajustadas: +25 puntos, no +35. |
| 5:00-7:00 | Horas observadas 315, USD 6.300. Ajustadas 225, USD 4.500. Lo atribuible es lo ajustado. No es caja. |
| 7:00-8:30 | Demora aparte: 6 días ajustados × 600 × USD 6 = USD 21.600. Estimación, no caja. Precio del piloto: USD 6.680. USD 4.500 no lo cubre. |
| 8:30-10:00 | Un cierre por audiencia. Pregunta qué dato falta para seguir. |

Si el ensayo pasa de 10 minutos, corta el detalle por tipo y deja la tabla de `docs/roi.md`.

## Mensaje para Martín

Martín sponsorea el piloto y pidió aprobar los siniestros chicos. El mensaje: el guiado deja más legajos completos, 70% crudo y 60% ajustado a la mezcla tradicional. Eso acelera el armado. La decisión sigue en un liquidador. No se promete aprobación ni 30 días.

## Mensaje para Finanzas

Finanzas pregunta si el piloto se pagó. El mensaje: el precio es USD 6.680. Las horas observadas valen USD 6.300. Lo atribuible vale USD 4.500. Ninguna de las dos cifras es dinero ahorrado. USD 20 la hora y USD 6 por día abierto son cifras de Finanzas, no medidas en el piloto. La demora estimada, USD 21.600, va aparte y no es caja. No se proyecta a 2.400 sin decir el supuesto.

## Mensaje para Valeria

Valeria es jefa de IT. El mensaje: el handoff sigue “aprobado con condiciones”. Faltan guardia real, CRM real, fotos de producción, observabilidad verificada, rotación ensayada y retención. El retorno no adelanta esas condiciones.

## Paso a paso

1. Corre `uv run pampa retorno` y deja la salida a la vista.
2. Ensaya el guion de 10 minutos con reloj.
3. Di el mensaje de Martín, el de Finanzas y el de Valeria. No uses el mismo cierre para los tres.
4. El error, en vivo. Abre `docs/guion_ingenuo.md`. Empieza por la arquitectura e infla el retorno con USD 140400. Cronometra: a los 3 minutos todavía no hay un número defendible.
5. Cierra `docs/guion_ingenuo.md` y vuelve al guion de esta página.

## Prompt en vivo

```text
Abre docs/guion_ingenuo.md. Empieza por la arquitectura, no por el resultado. Presenta USD 140400 como ahorro. Después vuelve al guion de docs/demo-m4-ho2.md.
```

## El error que se ve

`docs/guion_ingenuo.md` abre con contenedores y tools. Trata las horas como caja y usa la proyección ingenua. A los diez minutos el directivo no oyó el sesgo, ni el precio, ni que no se llegó a 30 días.

## La corrección

El guion de esta página empieza por el resultado, declara el sesgo, separa USD 6.300 observados de USD 4.500 atribuibles, deja la demora de USD 21.600 aparte, muestra el precio USD 6.680 y cierra distinto para cada audiencia.

## Preguntas difíciles

- “¿Me lo aprueban ahora?” No. Pre-validar no es liquidar.
- “¿Ahorraron USD 140400?” No. Esa cifra es el camino ingenuo.
- “¿Por qué no llegaron a 30 días?” El ciclo guiado quedó en 33. El plazo no se declara cumplido.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `docs/demo-m4-ho2.md` | El guion de 10 minutos. El error abre `docs/guion_ingenuo.md` |
| `docs/roi.md` | Las cifras que se pueden decir en voz alta |
