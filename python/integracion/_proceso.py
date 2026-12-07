"""Ejecución acotada; los mensajes de los motores nunca contaminan stdout JSON."""

import os
import signal
import subprocess
import tempfile
import time


class EjecucionError(RuntimeError):
    pass


def ejecutar(comando, cwd, timeout):
    opciones = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    with tempfile.TemporaryFile() as salida, tempfile.TemporaryFile() as errores:
        with subprocess.Popen(comando, cwd=cwd, stdin=subprocess.DEVNULL,
                              stdout=salida, stderr=errores, shell=False, **opciones) as proceso:
            inicio = time.monotonic()
            try:
                while True:
                    codigo = proceso.poll()
                    if max(os.fstat(salida.fileno()).st_size, os.fstat(errores.fileno()).st_size) > 2_000_000:
                        raise EjecucionError("La salida del proceso excede el tamaño permitido.")
                    if codigo is not None:
                        break
                    if time.monotonic() - inicio >= timeout:
                        raise EjecucionError("El proceso excedió el tiempo de ejecución.")
                    time.sleep(0.05)
                if codigo != 0:
                    errores.seek(max(0, os.fstat(errores.fileno()).st_size - 2000))
                    detalle = errores.read().decode("utf-8", errors="replace")
                    raise EjecucionError(detalle or f"El proceso finalizó con código {codigo}.")
            finally:
                if proceso.poll() is None:
                    try:
                        if os.name == "nt":
                            subprocess.run(["taskkill", "/pid", str(proceso.pid), "/t", "/f"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=5)
                        else:
                            os.killpg(proceso.pid, signal.SIGKILL)
                    finally:
                        proceso.kill()
                        proceso.wait()
