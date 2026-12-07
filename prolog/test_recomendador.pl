:- ensure_loaded('recomendador.pl').

:- begin_tests(recomendador).

crear_metricas(Ruta) :-
    tmp_file_stream(utf8, Ruta, Stream),
    setup_call_cleanup(
        true,
        json_write_dict(Stream, _{
            perfil_dominante: "numerico",
            perfiles: _{tecnologico: 86, cientifico: 83, numerico: 92,
                        humanistico: 67.5, social_comunicativo: 65}
        }),
        close(Stream)
    ).

test(resultado_contiene_cinco_recomendaciones,
     [setup(crear_metricas(Ruta)), cleanup(delete_file(Ruta))]) :-
    resultado_vocacional_desde(Ruta, Resultado),
    length(Resultado.recomendaciones, 5).

test(resultado_contiene_perfil_dominante,
     [setup(crear_metricas(Ruta)), cleanup(delete_file(Ruta))]) :-
    resultado_vocacional_desde(Ruta, Resultado),
    assertion(Resultado.perfil_dominante == "numerico").

test(genera_archivo_resultado_json,
     [setup(crear_metricas(Ruta)), cleanup(delete_file(Ruta))]) :-
    resultado_vocacional_desde(Ruta, Resultado),
    tmp_file_stream(utf8, Salida, Stream),
    close(Stream),
    setup_call_cleanup(
        true,
        (guardar_resultado_en(Salida, Resultado),
         setup_call_cleanup(open(Salida, read, Lectura, [encoding(utf8)]),
                            json_read_dict(Lectura, Guardado), close(Lectura)),
         length(Guardado.recomendaciones, 5),
         assertion(Guardado.perfil_dominante == "numerico")),
        delete_file(Salida)
    ).

:- end_tests(recomendador).
