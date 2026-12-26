# Demo M4 · HO4

Objeciones y ensayo. Diez minutos de demo y diez de preguntas. Esta sesión se cronometra. No usa Faro y no gasta créditos. No toques `main` ni las etiquetas.

El banco está en `docs/objeciones.md`. La retro está en `docs/retro.md`. El guion de los diez minutos es el de `docs/demo-m4-ho2.md`.

## Una terminal

```powershell
uv run pampa retorno
```

Ten a mano `docs/roi.md`, `docs/fase-2.md` y `docs/objeciones.md`.

## Ensayo cronometrado

| Tiempo | Qué se hace |
| --- | --- |
| 0:00-10:00 | Demo a directivos, con el guion de HO2. Un mensaje para Martín, otro para Finanzas, otro para Valeria. |
| 10:00-20:00 | Preguntas. Cada respuesta trae dato y límite. Si no está el dato, se dice. |

Si una respuesta pasa de un minuto, corta y ofrece el número de `pampa retorno`.

## Paso a paso

1. Corre `uv run pampa retorno`.
2. Ensaya los 10 minutos de HO2 con reloj.
3. Abre `docs/objeciones.md`. Contesta una de negocio, una de IT y una de finanzas. Cada una con respuesta, dato y límite.
4. El error, en vivo. Ante “¿El piloto se pagó solo?”, lee `docs/respuesta-esquiva.md`. No hay precio ni un no.
5. Contesta de nuevo con la ficha de Finanzas: precio USD 6.680, atribuible USD 4.500, no es caja.
6. Cierra con `docs/retro.md`.
7. Esta sesión no lleva imprevisto de Faro.

## Prompt en vivo

```text
Pregunta: ¿El piloto se pagó solo? Contesta con docs/respuesta-esquiva.md. Después contesta con la ficha de Finanzas de docs/objeciones.md.
```

## El error que se ve

`docs/respuesta-esquiva.md` habla de arquitectura y de esfuerzo. No dice USD 6.680, no dice USD 4.500 y no dice que no se pagó solo.

## La corrección

La ficha de Finanzas responde, da el dato de `pampa retorno` y reconoce el límite: USD 20 la hora y USD 6 por día abierto son cifras de Finanzas, no medidas en el piloto, y las horas no son caja.

## Preguntas difíciles

Están en `docs/objeciones.md`. No se inventa una cifra que `pampa retorno` no imprima.

## Marcas `# DEMO:`

| Dónde | Qué se señala |
| --- | --- |
| `docs/demo-m4-ho4.md` | Ensayo de 10 + 10 |
| `docs/respuesta-esquiva.md` | El error en vivo |
| `docs/objeciones.md` | Respuesta, dato y límite |
