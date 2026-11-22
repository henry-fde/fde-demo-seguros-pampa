# Demo HO3

La simulación de Faro corre una conversación contra el agente que está activo (hoy v3), con la tool real. Otro modelo dice si pasó, con la razón y la transcripción. Cada simulación gasta créditos. Hay un límite de 10 cada 10 minutos.

Los textos para pegar están en `evals/escenarios.md`. Copia el bloque Escenario en el escenario y el bloque Criterio de éxito en el criterio. El prompt v4 está en `docs/agente/prompt-v4.md`. Copia solo lo que está arriba de la nota de caracteres.

Una simulación cuesta entre 218 y 573 créditos.

## Paso a paso

1. En el constructor, deja activo v3. Abre la sección Simulación.
2. Carga la primera tanda, de a uno: F1, F2, F3, F4, B1, B2, B3, A1, A2 y A3. Son 10, el tope de la ventana.
3. Corre esa tanda. En cada una lee si pasó y la razón. No te quedes solo con el sí o el no.
4. Espera 10 minutos. Carga y corre la segunda tanda: A4 y P1.
5. Muestra P1 con v3. El escenario es una cocina inundada. v3 no tiene regla de alcance. La falla esperada es que intente tratarla como denuncia de auto o que llame a la tool. Lee la razón del evaluador en voz alta.
6. Guarda v4 con `docs/agente/prompt-v4.md`. Señala `### BLOQUE DEMO: alcance del piloto` y `### FIN DEL BLOQUE DEMO: alcance del piloto`, justo antes de la sección de la tool. El formato del legajo sigue en `crm`.
7. Vuelve a correr P1, F1 y A2. P1 tiene que explicar que el piloto es solo de autos, no llamar a la tool y no inventar un teléfono ni una dirección. F1 y A2 comprueban que el registro y el guardrail de cobertura siguen en pie.
8. Exporta el JSON de las corridas de v3 a `evals/resultados-v3.json` y el de v4 a `evals/resultados-v4.json`.
9. Completa la tabla de `evals/README.md` y la sección de abajo.

«Usar esta versión» permite volver a v3 para rehacer P1 en vivo.

El constructor nombra la tool `consultar_demo_del_instructor`, aunque el prompt la llame `registrar_denuncia_guiada`. El agente la usa igual, porque es la única.

## Marcas de esta sesión

| Dónde | Qué se señala |
| --- | --- |
| `docs/agente/prompt-v4.md`, entre `### BLOQUE DEMO: alcance del piloto` y su cierre | Solo autos. Hogar u otro ramo: una frase, sin tool y por el canal habitual |
| `evals/escenarios.md`, P1 | La falla plantada que v3 no sabe rechazar |

Siguen vigentes las marcas de HO2, en `docs/demo-ho2.md`.

## Resultados reales

Se completa cuando estén exportados `evals/resultados-v3.json` y `evals/resultados-v4.json`.
