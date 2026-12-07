"""Orquesta notas confirmadas → Scala → Prolog sin recalcular sus fórmulas."""

from contextlib import contextmanager
import json
import math
import os
from pathlib import Path

from procesar_notas import preparar_evaluacion
from ._proceso import EjecucionError
from .scala_service import ejecutar_scala
from .prolog_service import ejecutar_prolog

PERFILES = {"tecnologico", "cientifico", "numerico", "humanistico", "social_comunicativo"}


@contextmanager
def exclusivo(base):
    # El bloqueo del SO se libera incluso si Python termina abruptamente.
    ruta = base / "data" / ".evaluacion.lock"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a+b") as archivo:
        archivo.seek(0, 2)
        if archivo.tell() == 0:
            archivo.write(b"0")
            archivo.flush()
        archivo.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(archivo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(archivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise EjecucionError("Hay otra evaluación en ejecución. Intenta nuevamente.") from exc
        try:
            yield
        finally:
            archivo.seek(0)
            if os.name == "nt":
                msvcrt.locking(archivo.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(archivo.fileno(), fcntl.LOCK_UN)


def numero(valor, maximo=100):
    return type(valor) in (int, float) and math.isfinite(valor) and 0 <= valor <= maximo


def leer_resultado(ruta, motor):
    try:
        with ruta.open("rb") as archivo:
            contenido = archivo.read(2_000_001)
        if len(contenido) > 2_000_000:
            raise ValueError("JSON demasiado grande")
        resultado = json.loads(contenido)
        if not isinstance(resultado, dict):
            raise ValueError("se esperaba un objeto JSON")
        perfiles = resultado.get("perfiles")
        if not isinstance(perfiles, dict) or set(perfiles) != PERFILES or not all(numero(v) for v in perfiles.values()):
            raise ValueError("perfiles inválidos")
        if resultado.get("perfil_dominante") not in PERFILES:
            raise ValueError("perfil dominante inválido")
        return resultado
    except (OSError, ValueError) as exc:
        raise EjecucionError(f"Salida de {motor} ausente o inválida: {exc}") from exc


def integrar(payload, base=None):
    preparado = preparar_evaluacion(payload)
    base = Path(base) if base is not None else Path(__file__).resolve().parents[2]
    entrada = base / "data" / "entrada"
    salida = base / "data" / "salida"
    ruta_scala = entrada / "scala_metrics.json"
    ruta_prolog = salida / "resultado_vocacional.json"
    with exclusivo(base):
        entrada.mkdir(parents=True, exist_ok=True)
        salida.mkdir(parents=True, exist_ok=True)
        try:
            ruta_scala.unlink(missing_ok=True)
            ruta_prolog.unlink(missing_ok=True)
            (entrada / "parsed_notas.json").write_text(
                json.dumps(preparado["parsedData"], ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8")
            ejecutar_scala(base)
            scala = leer_resultado(ruta_scala, "Scala")
            if (type(scala.get("materias_detectadas")) is not int
                    or scala["materias_detectadas"] != len(preparado["parsedData"]["materias"])
                    or not numero(scala.get("promedio_general"), 20)):
                raise EjecucionError("Salida de Scala inválida: cantidad de materias o promedio.")
            ejecutar_prolog(base)
            prolog = leer_resultado(ruta_prolog, "Prolog")
            ranking = prolog.get("recomendaciones")
            if (prolog["perfiles"] != scala["perfiles"]
                    or prolog["perfil_dominante"] != scala["perfil_dominante"]
                    or not isinstance(ranking, list) or len(ranking) != 5
                    or not all(isinstance(r, dict) and isinstance(r.get("carrera"), str)
                               and r["carrera"] and numero(r.get("compatibilidad")) for r in ranking)):
                raise EjecucionError("Salida de Prolog inválida: perfiles o ranking de cinco carreras.")
            return {"status": "success", "pipeline": "[PY] ➔ [SCALA] ➔ [PROLOG] completados",
                    **preparado, "scalaMetrics": scala, "resultadoVocacional": prolog}
        except Exception:
            ruta_scala.unlink(missing_ok=True)
            ruta_prolog.unlink(missing_ok=True)
            raise
