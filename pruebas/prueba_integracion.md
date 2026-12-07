# Pruebas de integración y API

Desde la raíz:

```powershell
node --experimental-strip-types --test web/tests/*.test.mjs
```

Resultado del equipo: **12 aprobadas**, 0 fallidas, 0 omitidas. Se verifica el ejecutor, llamada exclusiva a `main.py`, contrato JSON, errores 400/413/500, salidas inválidas y serialización de solicitudes.

## Casos funcionales de referencia

| Entrada | Perfil dominante | Primera carrera esperada |
|---|---|---|
| Certificado de prueba 1 | Tecnológico / Numérico (empate) | Economía (91,58 %) |
| Certificado de prueba 2 | Numérico (92 %) | Ciencia de Datos (87,95 %) |
| Nota 25 | No aplica | Rechazo |
| Solo dos materias | No aplica | Rechazo |

Los puntajes de certificados corresponden al informe de las pruebas funcionales anteriores; se conservaron fórmulas y reglas. El registro de desarrollo de la nueva versión confirma una ejecución real Python → Scala → Prolog con cinco recomendaciones. La ejecución visual de la versión final desde un entorno recién instalado debe comprobarse localmente.

## Total de pruebas automatizadas

Python 38 + Scala 5 + Prolog 8 + Web 12 = **63 aprobadas** según los registros de PowerShell del equipo.
