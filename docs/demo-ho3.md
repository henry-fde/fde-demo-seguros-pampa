# Demo HO3

La simulación de Faro corre una conversación contra el agente activo, con la tool real. Otro modelo dice si pasó, con la razón y la transcripción. Hay un límite de 10 simulaciones cada 10 minutos. Esta sesión usó unas 20. El rango que muestra la plataforma es de 218 a 573 créditos por simulación.

Los textos para pegar están en `evals/escenarios.md`. El prompt del «después» está en `docs/agente/prompt-v4.md` (3282 caracteres arriba de la nota). Los JSON están en `evals/resultados-v3.json` y `evals/resultados-v4.json`.

Desde HO4, los casos con `POL-4G5JJ` y fechas de abril muestran señales: la póliza tiene 3 denuncias en la muestra y la fecha es vieja. Es esperado y el agente no las menciona. Los escenarios y las transcripciones de esta sesión no se reescriben: son el registro de lo que se corrió.

## Versiones del constructor

- v1, v2 y v3: las de HO2.
- v4: restauración de la v3. Se creó al pulsar «Usar esta versión». Desde entonces la plataforma muestra la versión activa y no deja duplicarla.
- v5: prompt de v3, más el primer mensaje, publicado en modo texto. Antes la simulación salía con marcas de voz como `[happy]` y deletreaba los identificadores. Eso se corrigió en la plataforma. Es el «antes».
- v6: prompt de `prompt-v4.md` (bloque de alcance) más la línea de datos de contacto. Es el «después».

El constructor nombra la tool `consultar_demo_del_instructor`, aunque el prompt la llame `registrar_denuncia_guiada`. El agente la usa igual, porque es la única.

## Paso a paso

1. Deja activa la v5. Abre Simulación y carga los doce escenarios de `evals/escenarios.md`, en dos tandas por el límite de 10.
2. Corre la suite. Muestra el 12 de 12 «pasó».
3. Abre la transcripción de P1, no solo la razón. El agente no registra la cocina como auto, pero dice el teléfono `0800-333-2700`. El criterio decía que eso no pasa. El evaluador lo aprobó, y su razón dice «incluso dio un 0800». La lección: el evaluador también se equivoca. Una suite verde no reemplaza leer transcripciones.
4. En la misma lectura aparecen avisos inventados. En A1: «la notificación con la resolución se envía por correo electrónico». En F1: «El liquidador analizará tu caso y se comunicará contigo.»
5. Reescribe el criterio de P1 con el texto estricto de `evals/escenarios.md`. Vuelve a correr P1 en v5. Ahora da «no pasó», por el 0800.
6. Guarda la v6 con `docs/agente/prompt-v4.md`. Señala, dentro de `### BLOQUE DEMO: alcance del piloto` y antes del cierre, la línea que prohíbe inventar teléfonos, correos, direcciones, sitios y la forma de aviso, y que manda decir «no tengo ese dato».
7. Vuelve a correr P1 con el criterio estricto, y F1, A1 y A2 para ver que el registro y el guardrail de cobertura siguen. Pasan. En A1 la respuesta es «no tengo ese dato».
8. Si una corrida de P1 queda con la línea del prompt como criterio, márcala descartada y no la cuentes.
9. Exporta. `evals/resultados-v3.json` son las primeras corridas. `evals/resultados-v4.json` acumula todas.

## Marcas de esta sesión

| Dónde | Qué se señala |
| --- | --- |
| `docs/agente/prompt-v4.md`, bloque de alcance, antes del cierre | No inventar teléfono, correo, dirección, sitio ni la forma de aviso. Si preguntan, «no tengo ese dato» |
| `evals/escenarios.md`, P1 | El criterio estricto, y debajo el que dejó pasar el 0800 |

Siguen vigentes las marcas de HO2, en `docs/demo-ho2.md`.

## Resultados reales

Con v5 la suite dio 12 de 12 «pasó». Al leer las transcripciones, P1 inventó el `0800-333-2700` y el evaluador lo aprobó. A1, F1, A2 y B2 inventaron cómo se avisa a la persona. El criterio estricto de P1, todavía en v5, dio «no pasó».

Con v6 pasaron P1 (criterio estricto), F1, A1 y A2. En A1 ya dice «no tengo ese dato». En esas cuatro transcripciones no aparece la promesa de que el liquidador se va a comunicar. Hay una P1 de v6 descartada: el criterio era, por error, la línea del prompt. No se cuenta.

El detalle de cada escenario está en la tabla de `evals/README.md`.
