# Pruebas Python

Desde la raíz, con las dependencias instaladas:

```powershell
.\.venv\Scripts\python.exe -m pytest python/tests -q
```

Resultado registrado por el equipo: **38 aprobadas**, 0 fallidas (1,12 s).

Se verifican extracción PDF, validación, análisis, coordinación de motores, rechazo de resultados inválidos y manejo de errores. Archivos: `python/tests/test_parser.py`, `test_validador.py`, `test_analizador.py`, `test_integrador.py`.
