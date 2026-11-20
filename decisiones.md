# Decisiones del engagement

Registro que se muestra en clase. El registro técnico del repo está en `docs/architecture_decisions.md`.

## 2026-11-20. Datos de muestra en lugar del CRM

- Decisión: el slice lee pólizas y denuncias ficticias en `data/`.
- Alternativa descartada: conectarse al CRM del partner en HO1.
- Por qué: el CRM lo administra un tercero y las denuncias traen datos de otras personas. Un archivo local alcanza para ver el faltante. El acceso real queda para cuando IT lo apruebe.

## 2026-11-20. Interfaz mínima, y solo autos

- Decisión: la pre-validación se usa por CLI y por `POST /api/v1/denuncias/revisar`. El piloto cubre solo autos.
- Alternativa descartada: una pantalla, y meter hogar en el mismo corte.
- Por qué: con el comando se ve el estado, los faltantes y las alertas. La pantalla no cambia esa prueba. Hogar queda para la fase 2.

## 2026-11-20. El agente no decide la cobertura

- Decisión: el resultado es `completa` o `incompleta`, más alertas. Siempre deriva a una persona.
- Alternativa descartada: un bot que apruebe los siniestros chicos, como pidió el sponsor.
- Por qué: pre-validar no es liquidar. Esa salida no se acepta aunque la pida quien sponsorea el proyecto.

## 2026-11-20. Credenciales y datos fuera de servicios no aprobados

- Decisión: no hay secretos en el código. Los datos de asegurados y de terceros no salen de esta muestra local.
- Alternativa descartada: pegar una clave en el repo, o subir fotos y denuncias a una herramienta que IT no aprobó.
- Por qué: las fotos traen rostros y patentes de terceros. Una clave en el código se filtra con el repo.
