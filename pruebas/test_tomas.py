from conftest import decir
from motor.tomas import elegir, misma_linea


def buena(texto, desde, isla, pr=0.95):
    return decir(texto, desde, isla=isla, pr=pr, db=-16, camara=True)


def por_texto(frases, estado="QUEDA"):
    return [f["texto"] for f in frases if f["estado"] == estado]


def test_gana_la_toma_completa_aunque_no_sea_la_ultima():
    ws = (buena("Te escriben por el anuncio y preguntan el precio.", 0, 0)
          + buena("Te escriben por el anuncio y", 10, 1, pr=0.6))
    assert por_texto(elegir(ws)) == ["Te escriben por el anuncio y preguntan el precio."]


def test_fuera_la_voz_de_quien_guia():
    guia = decir("Nadie les hace seguimiento y se enfrían.", 0, isla=0, pr=0.9, db=-34, camara=False)
    ws = guia + buena("Nadie les hace seguimiento y se enfrían.", 5, 1)
    frases = elegir(ws)
    assert frases[0]["motivo"] == "voz de quien guía"
    assert frases[1]["estado"] == "QUEDA"


def test_fuera_la_charla_de_rodaje():
    ws = buena("Espera, me equivoqué en esa parte.", 0, 0) + buena("Conectas tu pasarela de pago en minutos.", 5, 1)
    assert por_texto(elegir(ws)) == ["Conectas tu pasarela de pago en minutos."]


def test_empezar_igual_no_es_ser_la_misma_linea():
    a = buena("Si eres una persona desorganizada", 0, 0)
    b = buena("Si eres una persona pesimista", 5, 1)
    assert not misma_linea(a, b)
    assert misma_linea(buena("conectas tu pasalera de pago", 0, 0), buena("conectas tu pasarela de pago hoy", 5, 1))


def test_clip_sin_voz():
    assert elegir([]) == []


def test_la_primera_palabra_floja_no_se_pierde():
    """El «Si» sale bajito y con la boca aún cerrada, pero es de la misma persona."""
    ws = buena("Si no compran, el seguimiento les escribe a la hora.", 0, 0)
    ws[0].update(db=-40, camara=False)
    ws = decir("Ahora la de seguimiento, por favor.", -4, isla=9, pr=0.9, db=-34, camara=False) + ws
    assert por_texto(elegir(ws)) == ["Si no compran, el seguimiento les escribe a la hora."]


def test_la_cola_es_de_la_toma_siguiente():
    ws = buena("Le llega el precio por privado. Y si", 0, 0)
    assert por_texto(elegir(ws)) == ["Le llega el precio por privado."]
