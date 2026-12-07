"""Lanzador de Scala compatible con sbt.bat en Windows."""

import os

from ._proceso import ejecutar, EjecucionError


def ejecutar_scala(base):
    comando = ["cmd.exe", "/d", "/s", "/c", "sbt", "--server", "--batch", "run"] if os.name == "nt" else ["sbt", "--server", "--batch", "run"]
    try:
        ejecutar(comando, base / "scala", 180)
    except (OSError, RuntimeError) as exc:
        raise EjecucionError('No se pudo completar Scala. Comprueba Java y sbt ejecutando "sbt run" en la carpeta scala. Detalle: ' + str(exc)[-2000:]) from exc
