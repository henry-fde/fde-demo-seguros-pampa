# Banco de objeciones

Cada ficha trae respuesta, dato y límite reconocido. Las cifras coinciden con `uv run pampa retorno`. El sistema no decide cobertura.

## Negocio

**“Aprueben los siniestros chicos.”**
Respuesta: no. Pre-validar no es liquidar.
Dato: el guiado deja 70% completas en crudo y 60% ajustado. El legajo sigue yendo a un liquidador.
Límite: no medimos el tiempo de decisión humana después del legajo.

**“El 70% prueba que el agente funciona.”**
Respuesta: prueba que el canal guiado recibió otra mezcla.
Dato: 450 siniestros simples en guiado, 300 en tradicional. Completas ajustadas: +25 puntos.
Límite: no hay asignación aleatoria.

**“Llegamos a 30 días.”**
Respuesta: no.
Dato: ciclo guiado 33, tradicional 41.
Límite: el plazo exigido sigue abierto.

## IT

**“Pasemos ya a producción.”**
Respuesta: el handoff está aprobado con condiciones.
Dato: faltan guardia real, CRM real, fotos de producción, observabilidad verificada, rotación ensayada y retención.
Límite: este repo no opera el CRM del partner ni Keycloak.

**“Las horas ya están en Langfuse, alcanza.”**
Respuesta: las trazas no miden retorno.
Dato: el retorno sale de `data/piloto/resultados_piloto.csv` y de `pampa retorno`.
Límite: sin `LANGFUSE_*` solo queda el log local.

**“Publiquen m4 y listo.”**
Respuesta: Faro sigue en el servicio de `main`. Publicar es decisión de Valeria.
Dato: el CRM simulado no está publicado.
Límite: un segundo servicio hace falta cuando el agente use este backend.

## Finanzas

**“¿El piloto se pagó solo?”**
Respuesta: no, con los supuestos declarados.
Dato: precio USD 6.680. Horas observadas 315, USD 6.300. Ajustadas 225, USD 4.500. Ciclo guiado 33.
Límite: USD 20 la hora es cifra de Finanzas, no medida en el piloto. Las horas no son caja.

**“Sumen la demora y cierren el caso.”**
Respuesta: la demora va aparte. Es estimación, no caja.
Dato: 6 días ajustados × 600 denuncias × USD 6 = USD 21.600. No se suma a las horas.
Límite: los reclamos ante el organismo de control no se midieron en el piloto.

**“Proyecten a 2.400 y cierren el business case.”**
Respuesta: la fase 2 proyecta con la tasa ajustada, no con el camino ingenuo. El caso se sostiene sin contar la demora.
Dato: USD 18.000 de horas liberadas contra USD 8.260 de precio. 900 horas. 1.440 legajos al 60%.
Límite: no es caja. El ciclo no está garantizado en 30 días.

**“Los USD 140400 cierran el año.”**
Respuesta: esa cifra es el error en vivo.
Dato: USD 25200 de horas más USD 115200 de demora, con 8 días crudos y 2.400 denuncias.
Límite: el camino ingenuo suma la demora como ahorro e ignora el sesgo de canal.

**“Si hay más legajos completos, el precio sube y salimos.”**
Respuesta: no. Un precio mayor por más legajos completos no es motivo de salida.
Dato: el cargo es USD 4 por legajo completo. Con 60% de 2.400: 1.440, precio USD 8.260.
Límite: se sale si el costo por legajo completo supera lo acordado, o si se cobran legajos que un liquidador devuelve por incompletos.
