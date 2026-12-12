from motor.auditoria import Capa, Edicion, revisar

CARA = (0.25, 0.20, 0.75, 0.58)


def edicion(*extra, **cambios):
    base = dict(dura=10, caras=[(0, 10, CARA)], cortes=[5.0], sonidos=[(0.1, "whoosh"), (3.0, "pop")],
                capas=[Capa("texto", "NO SABES CUÁNTAS", 0.1, 2.5, (0.15, 0.62, 0.85, 0.72)),
                       Capa("escena", "chat", 5.0, 10.0), *extra])
    return Edicion(**{**base, **cambios})


def test_una_edicion_buena_pasa():
    assert revisar(edicion()) == ([], [])


def test_emoji_sobre_la_cara():
    errores, _ = revisar(edicion(Capa("grafico", "🤖", 3, 4, (0.4, 0.3, 0.5, 0.4))))
    assert errores == ["«🤖» tapa el rostro en 3.0 s"]


def test_lo_que_instagram_tapa():
    errores, _ = revisar(edicion(Capa("grafico", "💰", 3, 4, (0.1, 0.82, 0.2, 0.90))))
    assert errores == ["«💰» queda fuera de la zona visible (abajo)"]


def test_grafico_que_se_pasa_del_corte():
    errores, _ = revisar(edicion(Capa("grafico", "📅", 3, 5.5, (0.1, 0.70, 0.2, 0.78))))
    assert errores == ["«📅» sigue en pantalla después de un cambio de toma"]


def test_titulo_y_subtitulo_no_repiten():
    errores, _ = revisar(edicion(Capa("subtitulo", "no sabes cuántas", 1, 2, (0.2, 0.72, 0.8, 0.77))))
    assert "dicen lo mismo" in errores[0]


def test_pocos_apoyos_y_sin_gancho():
    errores, _ = revisar(edicion(capas=[]))
    assert len(errores) == 2


def test_avisa_si_algo_entra_callado():
    _, avisos = revisar(edicion(Capa("grafico", "⭐", 4, 4.8, (0.1, 0.70, 0.2, 0.78))))
    assert avisos == ["«⭐» entra sin sonido"]
