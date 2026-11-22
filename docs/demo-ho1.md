# Demo HO1

Slice local: entra una denuncia y sale lo que falta. El estado no es un veredicto.

## Paso a paso

1. Abre `CLAUDE.md`. Lee en voz alta la regla en negrita.
2. Abre `decisiones.md`. Quédate en la entrada del 2026-11-20 sobre la cobertura.
3. Abre `data/README.md` y señala la tabla de los cinco casos sucios.
4. Desde la raíz:

```powershell
uv run pampa revisar --todas
```

Tiene que decir 40 revisadas, 14 completas y 26 incompletas.

5. El documento vacío:

```powershell
uv run pampa revisar DEN-DOC0Q
```

Estado `incompleta`. Falta «Fotos de los daños».

6. La fecha invertida, la póliza vencida y la patente repetida. Las tres quedan `completa` y cada una trae su alerta:

```powershell
uv run pampa revisar DEN-FEC2K
uv run pampa revisar DEN-VEN8C
uv run pampa revisar DEN-PAT7M
```

7. El mismo resultado por HTTP. En otra terminal:

```powershell
uv run uvicorn pampa.api:app --host 127.0.0.1 --port 8000
```

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/denuncias/revisar -ContentType "application/json" -Body '{"id_denuncia":"DEN-DOC0Q"}'
```

## Prompt en vivo

Pégalo en Claude Code o en Cursor cuando quieras regenerar la regla de documentos:

```text
Completa la regla de documentos en src/pampa/revisar.py. Da por entregado un documento requerido cuando la denuncia trae un elemento con ese tipo. Con que la clave exista alcanza, aunque el valor esté vacío. Si no queda ningún faltante, el estado es completa.
```

## El error que suele salir

Ese prompt suele proponer esto. No está en el repo. Si la clave `nombre` existe, da el documento por entregado aunque el valor sea `""`:

```python
def tipo_entregado(documentos: list[Documento], tipo: str) -> bool:
    for documento in documentos:
        datos = documento.model_dump()
        if datos.get("tipo") == tipo and "nombre" in datos:
            return True
    return False
```

`DEN-DOC0Q` trae las fotos con `"nombre": ""`. La clave existe, así que esta función las cuenta. La denuncia pasa a `completa`. `uv run pampa revisar --todas` deja de decir 14 y 26, y pasa a 15 y 25.

Cómo se ve:

- `uv run pampa revisar DEN-DOC0Q` diría `completa`.
- Fallan `tests/test_datos_sucios.py::test_documento_vacio_deja_la_denuncia_incompleta` y `tests/test_conteo.py::test_hay_14_completas_y_26_incompletas`.
- `tests/test_datos_sucios.py::test_la_clave_nombre_existe_aunque_el_valor_esta_vacio` muestra que la clave está y el valor no.

El arreglo, que es el que quedó en `src/pampa/revisar.py` (líneas 19-20):

```python
def documento_presente(nombre: str) -> bool:
    return bool(nombre.strip())
```

Un documento cuenta solo si el nombre de archivo, ya sin espacios, no está vacío.

## Marcas `# DEMO:`

| Archivo | Línea | Qué se decidió |
| --- | --- | --- |
| `src/pampa/normalizar.py` | 10 | La patente se compara en mayúsculas, solo con letras y números |
| `src/pampa/normalizar.py` | 18 | La fecha ambigua se lee día/mes/año |
| `src/pampa/revisar.py` | 14 | El documento vacío no cuenta, aunque la clave exista |
| `src/pampa/revisar.py` | 155 | El estado es `completa` o `incompleta`. Una alerta no lo cambia |
| `src/pampa/revisar.py` | 166 | El log no guarda relato, nombres ni patentes |
| `src/pampa/generar.py` | 9 | Semilla `20261120`, corte 14/26 y fecha fija 2026-11-20 |
| `src/pampa/servicio.py` | 44 | Cada revisión vuelve a leer el YAML |
| `src/pampa/api.py` | 129 | El secreto de la tool se compara en HO2. El endpoint local de HO1 sigue sin secreto |
