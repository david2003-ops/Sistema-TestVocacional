import io
import json
import os
from unittest.mock import Mock

import pytest

import main
from integracion import integrador as i
from integracion import scala_service, prolog_service
from integracion._proceso import ejecutar, EjecucionError
from validador import ValidacionError


@pytest.fixture
def motores(tmp_path, monkeypatch):
    payload = {"materias": [{"nombre": n, "nota": 16} for n in ("Matemática", "Comunicación", "Inglés")]}
    scala = {"perfiles": dict.fromkeys(i.PERFILES, 80), "perfil_dominante": "numerico",
             "promedio_general": 16, "materias_detectadas": 3}
    prolog = {"perfiles": scala["perfiles"], "perfil_dominante": "numerico",
              "recomendaciones": [{"carrera": f"carrera_{n}", "compatibilidad": 80} for n in range(5)]}
    ruta_scala = tmp_path / "data/entrada/scala_metrics.json"
    ruta_prolog = tmp_path / "data/salida/resultado_vocacional.json"

    def escribir_scala(base):
        assert base == tmp_path
        assert not ruta_scala.exists() and not ruta_prolog.exists()
        parsed = json.loads((base / "data/entrada/parsed_notas.json").read_text(encoding="utf-8"))
        assert parsed["materias"] == payload["materias"]
        ruta_scala.write_text(json.dumps(scala), encoding="utf-8")

    def escribir_prolog(base):
        assert ruta_scala.exists()
        ruta_prolog.write_text(json.dumps(prolog), encoding="utf-8")

    llamadas = Mock()
    llamadas.scala.side_effect = escribir_scala
    llamadas.prolog.side_effect = escribir_prolog
    monkeypatch.setattr(i, "ejecutar_scala", llamadas.scala)
    monkeypatch.setattr(i, "ejecutar_prolog", llamadas.prolog)
    return payload, scala, prolog, llamadas, ruta_scala, ruta_prolog


def test_secuencia_contrato_y_eliminacion_obsoletos(tmp_path, motores):
    payload, scala, prolog, llamadas, rs, rp = motores
    for ruta in (rs, rp):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text('{"viejo": true}')
    resultado = i.integrar(payload, tmp_path)
    assert [c[0] for c in llamadas.mock_calls] == ["scala", "prolog"]
    assert set(resultado) == {"status", "pipeline", "parsedData", "analisis", "advertencias", "scalaMetrics", "resultadoVocacional"}
    assert resultado["scalaMetrics"] == scala
    assert resultado["resultadoVocacional"] == prolog


def test_validacion_no_ejecuta_motores(tmp_path, motores):
    with pytest.raises(ValidacionError):
        i.integrar({"materias": []}, tmp_path)
    assert not motores[3].mock_calls


@pytest.mark.parametrize("motor", ["scala", "prolog"])
def test_fallo_detiene_y_limpia(tmp_path, motores, motor):
    payload, _, _, llamadas, rs, rp = motores
    getattr(llamadas, motor).side_effect = EjecucionError("fallo simulado")
    with pytest.raises(EjecucionError, match="fallo simulado"):
        i.integrar(payload, tmp_path)
    assert not rs.exists() and not rp.exists()
    if motor == "scala":
        llamadas.prolog.assert_not_called()


@pytest.mark.parametrize("contenido", [None, "{", "[]", '{"perfiles": {}}'])
def test_scala_exito_sin_json_valido_no_inicia_prolog(tmp_path, motores, contenido):
    payload, _, _, llamadas, rs, _ = motores
    llamadas.scala.side_effect = lambda base: rs.write_text(contenido) if contenido is not None else None
    with pytest.raises(EjecucionError, match="Scala"):
        i.integrar(payload, tmp_path)
    llamadas.prolog.assert_not_called()


@pytest.mark.parametrize("cambio", ["ranking", "perfiles", "nan", "cantidad"])
def test_rechaza_resultados_incoherentes(tmp_path, motores, cambio):
    payload, scala, prolog, _, _, _ = motores
    if cambio == "ranking":
        prolog["recomendaciones"].pop()
    elif cambio == "perfiles":
        prolog["perfiles"] = dict.fromkeys(i.PERFILES, 10)
    elif cambio == "nan":
        scala["perfiles"]["numerico"] = float("nan")
    else:
        scala["materias_detectadas"] = 100
    with pytest.raises(EjecucionError):
        i.integrar(payload, tmp_path)


def test_bloqueo_se_libera_incluso_tras_fallo(tmp_path):
    with pytest.raises(RuntimeError, match="simulado"):
        with i.exclusivo(tmp_path):
            with pytest.raises(EjecucionError, match="otra evaluación"):
                with i.exclusivo(tmp_path):
                    pytest.fail("Acceso concurrente")
            raise RuntimeError("simulado")
    with i.exclusivo(tmp_path):
        pass


@pytest.mark.parametrize("entrada,codigo", [("{", 2), ('{"materias": []}', 2), (" " * 40001, 2)])
def test_cli_validacion(monkeypatch, capsys, entrada, codigo):
    monkeypatch.setattr("sys.stdin", io.StringIO(entrada))
    assert main.main() == codigo
    capturado = capsys.readouterr()
    assert not capturado.out and capturado.err


def test_cli_ejecucion_y_json(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO('{}'))
    mock = Mock(side_effect=OSError("motor ausente"))
    monkeypatch.setattr(main, "integrar", mock)
    assert main.main() == 1
    assert "motor ausente" in capsys.readouterr().err
    mock.side_effect = None
    mock.return_value = {"status": "success", "texto": "Matemática"}
    monkeypatch.setattr("sys.stdin", io.StringIO('{}'))
    assert main.main() == 0
    assert json.loads(capsys.readouterr().out) == mock.return_value


def test_comandos_y_limites(monkeypatch, tmp_path):
    scala = Mock()
    prolog = Mock()
    monkeypatch.setattr(scala_service, "ejecutar", scala)
    monkeypatch.setattr(prolog_service, "ejecutar", prolog)
    monkeypatch.setenv("PROLOG_BIN", "C:/Program Files/swipl/bin/swipl.exe")
    scala_service.ejecutar_scala(tmp_path)
    prolog_service.ejecutar_prolog(tmp_path)
    esperado = ["cmd.exe", "/d", "/s", "/c", "sbt", "--server", "--batch", "run"] if os.name == "nt" else ["sbt", "--server", "--batch", "run"]
    scala.assert_called_once_with(esperado, tmp_path / "scala", 180)
    prolog.assert_called_once_with(["C:/Program Files/swipl/bin/swipl.exe", "-q", "-s", "recomendador.pl",
                                   "-g", "guardar_resultado,halt", "-t", "halt(1)"], tmp_path / "prolog", 30)


def test_subprocess_fallo_y_timeout(tmp_path):
    import sys
    with pytest.raises(EjecucionError, match="fallo"):
        ejecutar([sys.executable, "-c", "import sys; sys.exit('fallo')"], tmp_path, 5)
    with pytest.raises(EjecucionError, match="tiempo"):
        ejecutar([sys.executable, "-c", "import time; time.sleep(10)"], tmp_path, 0.1)


def test_subprocess_limita_salida(tmp_path):
    import sys
    with pytest.raises(EjecucionError, match="tamaño"):
        ejecutar([sys.executable, "-c", "print('x' * 2000001)"], tmp_path, 5)
