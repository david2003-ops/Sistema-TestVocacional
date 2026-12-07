# Arquitectura final: sistema experto multilenguaje

## Responsabilidades

| Componente | Función |
|---|---|
| Next.js / TypeScript | Interfaz, carga de PDF, revisión de notas, API y presentación. |
| Python | Extracción, validación, análisis y coordinación principal de Scala y Prolog. |
| Scala | Cálculo funcional de cinco perfiles académicos con case classes, Seq, Map, filter, map y pattern matching. |
| SWI-Prolog | Base de 19 carreras, reglas de compatibilidad e inferencia del Top 5. |

## Flujo

```mermaid
flowchart TD
  A[Usuario / Next.js] --> B[Python main.py]
  B --> C[Validación y parsed_notas.json]
  C --> D[Scala: cálculo de perfiles]
  D --> E[Python: valida scala_metrics.json]
  E --> F[Prolog: inferencia de carreras]
  F --> G[Python: verifica resultado_vocacional.json]
  G --> H[Respuesta JSON a Next.js]
```

`POST /api/extraer` invoca `python/parser.py` por cada PDF y agrupa las materias repetidas en la ruta web. `POST /api/evaluar` ejecuta únicamente `python/main.py`, que recibe las notas confirmadas por stdin y devuelve JSON por stdout.

- `python/integracion/integrador.py`: coordina el flujo, limpia resultados anteriores, protege archivos compartidos y valida salidas.
- `scala_service.py`: ejecuta sbt run con argumentos fijos, límite de 180 segundos.
- `prolog_service.py`: ejecuta SWI-Prolog con el objetivo guardar_resultado, límite de 30 segundos.
- `_proceso.py`: ejecución acotada de procesos y control de errores.
- `data/entrada/parsed_notas.json`: materias y promedio.
- `data/entrada/scala_metrics.json`: cinco perfiles, promedio, cantidad de materias y perfil dominante.
- `data/salida/resultado_vocacional.json`: perfiles y cinco recomendaciones.

La API distingue validación (HTTP 400), tamaño excesivo (413) y fallo de ejecución (500). La cola local de Next.js y el bloqueo de archivo de Python impiden evaluaciones simultáneas sobre las rutas compartidas. El sistema es un prototipo local y no sustituye la evaluación vocacional profesional.
