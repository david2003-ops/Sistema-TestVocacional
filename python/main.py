"""Entrada JSON del integrador. Código 2: validación; código 1: ejecución."""

import json
import sys

from integracion.integrador import integrar
from validador import ValidacionError


def main():
    try:
        texto = sys.stdin.read(40_001)
        if len(texto) > 40_000:
            raise ValidacionError("La evaluación supera el tamaño permitido.")
        try:
            payload = json.loads(texto)
        except ValueError as exc:
            raise ValidacionError("Los datos enviados no son JSON válido.") from exc
        resultado = integrar(payload)
        print(json.dumps(resultado, ensure_ascii=False, allow_nan=False))
        return 0
    except ValidacionError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Falló la evaluación: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
