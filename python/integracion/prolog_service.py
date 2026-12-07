"""Lanzador de SWI-Prolog; respeta PROLOG_BIN."""

import os

from ._proceso import ejecutar, EjecucionError


def ejecutar_prolog(base):
    try:
        ejecutar([os.environ.get("PROLOG_BIN") or "swipl", "-q", "-s", "recomendador.pl",
                  "-g", "guardar_resultado,halt", "-t", "halt(1)"], base / "prolog", 30)
    except (OSError, RuntimeError) as exc:
        raise EjecucionError('No se pudo completar Prolog. Comprueba SWI-Prolog y el PATH (o configura PROLOG_BIN). Detalle: ' + str(exc)[-2000:]) from exc
