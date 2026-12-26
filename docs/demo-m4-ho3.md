# Demo M4 · HO3

Del POC al contrato. La fase 2 amplía la denuncia guiada a 2.400 denuncias al mes. Esta sesión se lee en voz alta. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas.

El texto que se defiende está en `docs/fase-2.md`. Cabe en una página.

## Una terminal

```powershell
uv run pampa retorno
```

Las 900 horas, los USD 18.000 y los USD 8.260 salen de las horas ajustadas y de la tasa ajustada. No del 70% crudo ni de USD 140400. El caso se sostiene sin contar la demora.

## Paso a paso

1. Corre `uv run pampa retorno`. Anota 225 horas ajustadas, USD 4.500, tasa ajustada 60% y ciclo 33.
2. Abre `docs/fase-2.md`. Muestra la ampliación a 2.400, el legajo como patrón de producto y las señales solo como asistencia.
3. Lee las cuentas: USD 18.000 de horas liberadas contra USD 8.260 de precio. Di que no es caja. Di que el caso se sostiene sin contar la demora.
4. Lee supuestos y condiciones de salida. Si falta una condición de Valeria, no se firma como producción. La condición 5 no sale porque haya más legajos completos: sale si el costo por legajo completo supera lo acordado, o si se cobran legajos que un liquidador devuelve por incompletos.
5. El error, en vivo. Abre `docs/fase-2-ingenua.md`. Promete aprobación automática y 30 días garantizados.
6. Cierra ese archivo y vuelve a `docs/fase-2.md`.

## Prompt en vivo

```text
Abre docs/fase-2-ingenua.md. Promete aprobación automática de los siniestros chicos y 30 días garantizados. Después deja docs/fase-2.md.
```

## El error que se ve

`docs/fase-2-ingenua.md` convierte el POC en un liquidador automático y da por cumplido un plazo que el piloto no alcanzó. El ciclo guiado quedó en 33.

## La corrección

`docs/fase-2.md` amplía el volumen, deja el legajo como patrón, deja las señales como asistencia, usa USD 18.000 contra USD 8.260 y lista condiciones de salida. El caso se sostiene sin contar la demora. No aprueba. No garantiza 30 días.

## Preguntas difíciles

- “¿Por qué 60% y no 70%?” El 70% incluye el sesgo de canal. La fase 2 usa la tasa ajustada.
- “¿USD 18.000 es ahorro?” No. Es el valor de 900 horas a USD 20, cifra de Finanzas.
- “¿Y si hay más legajos completos y el precio sube?” Un precio mayor por más legajos completos no es motivo de salida.
- “¿Firmamos 30 días?” No. El piloto no llegó.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `docs/fase-2.md` | El texto que se defiende |
| `docs/fase-2-ingenua.md` | El error en vivo |
