# Decisiones técnicas

## Excepción aprobada por el usuario: entregables del curso

Este repo es material de clase. Además de la lista blanca de `AGENTS.md`, se versionan estos entregables:

- `CLAUDE.md`
- `decisiones.md`
- `backlog.md`
- `docs/plan-sprint.md`
- `docs/demo-ho1.md` y los `docs/demo-hoN.md` de las sesiones que sigan
- `data/README.md`
- `evals/README.md`

`README.md` incluye, además de instalación y comandos, qué es el POC y el estado por sesión.

Se puede mantener `.gitignore` con `.env`, `.venv`, cachés y artefactos de Python.

El resto de la sección 1 se cumple: este archivo, `docs/architecture_c4.md`, `docs/changelog_backend.md` y `docs/index.md`.

## Decisiones del engagement

Atajos de datos e interfaz, alcance de autos, veredicto prohibido y secreto fuera del código: ver `decisiones.md`. No se repiten acá.

## Implementación de HO1

- No hay base de datos. La muestra son archivos, así que no hay `.dbml` ni migraciones. El CRM del partner sigue afuera.
- El log JSON usa la librería `logging` de la biblioteca estándar. Alcanza para un handler y un formato, sin otra dependencia.
- El tope de pedidos vive en memoria del proceso. Sirve para el endpoint local. En el despliegue de HO2 pasa a la puerta de entrada.
- Una alerta no cambia `completa` o `incompleta`. Se puede rehacer en el cálculo de estado marcado con `# DEMO:`.
- No se publica la interfaz de Swagger. La CSP queda en `default-src 'none'` y el esquema se lee en `/openapi.json`.
- PyYAML (MIT) lee el catálogo. `types-PyYAML` (Apache-2.0) es solo para el typecheck.
- Las pruebas usan `httpx` con `TestClient`. Starlette avisa que prefiere `httpx2`. Ese aviso se filtra en pytest: no se suma el paquete nuevo sin mirar la licencia.
