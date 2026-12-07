# Pruebas Prolog

Desde la raíz:

```powershell
swipl -q -g "consult('prolog/test_reglas.pl'),consult('prolog/test_recomendador.pl'),(run_tests->halt(0);halt(1))"
```

Resultado registrado: **8 aprobadas**. Archivos: `prolog/test_reglas.pl` y `prolog/test_recomendador.pl`.

Se comprueban catálogo, reglas, ranking, y generación de archivos JSON.
