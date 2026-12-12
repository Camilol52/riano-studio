from motor.guion import alinear

GUION = """Si pagas publicidad y no sabes cuántas ventas te trajo, estás quemando plata.
Regístrate y te contactamos en cinco minutos."""


def frase(n, texto, puntaje=0.8, **extra):
    return dict(n=n, texto=texto, puntaje=puntaje, **{"estado": "QUEDA", "motivo": "", **extra})


def test_saca_lo_que_no_esta_escrito():
    clip = [frase(1, "¿Miro para allá o para la cámara?"),
            frase(2, "Si pagas publicidad y no sabes cuántas ventas te trajo, estás quemando plata.")]
    quedan, _ = alinear([clip], GUION)
    assert quedan == [[2]]


def test_una_linea_dicha_en_dos_partes_es_una_toma():
    clip = [frase(1, "Si pagas publicidad y no sabes"), frase(2, "cuántas ventas te trajo, estás quemando plata.")]
    assert alinear([clip], GUION)[0] == [[1, 2]]


def test_entre_dos_tomas_completas_gana_el_puntaje():
    linea = "Regístrate y te contactamos en cinco minutos."
    quedan, informe = alinear([[frase(1, linea, 0.9)], [frase(1, linea, 0.7)]], GUION)
    assert quedan == [[1], []]
    assert informe[-1] == "líneas que no se dijeron: 1"


def test_la_voz_de_quien_guia_no_vuelve():
    clip = [frase(1, "Regístrate y te contactamos en cinco minutos.", estado="QUITA", motivo="voz de quien guía")]
    assert alinear([clip], GUION)[0] == [[]]
