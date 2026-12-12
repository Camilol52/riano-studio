import pytest

from motor.plan import Dicho


def decir(texto, desde=0.0, **extra):
    """Palabras con tiempos a partir de un texto, a 0,3 s cada una."""
    return [dict(p=p, t=round(desde + i * 0.3, 2), f=round(desde + i * 0.3 + 0.28, 2), **extra)
            for i, p in enumerate(texto.split())]


@pytest.fixture
def dicho():
    frases = [(0.0, "¿Sabías que muchos negocios pierden clientes?"), (3.1, "Porque nadie les responde rápido."),
              (5.4, "Con mi bot respondes en segundos y vendes más."), (9.0, "Escríbeme y te lo instalo hoy.")]
    palabras = [w for desde, frase in frases for w in decir(frase, desde)]
    return Dicho(palabras, cortes=[0.0, 5.2])


@pytest.fixture
def plan():
    return dict(acento="#18B850", claves=["clientes", "segundos"],
                gancho=dict(l1="¿Pierdes", l2="clientes?", frase="Sabías que", seg=0),
                golpes=[dict(frase="vendes más", seg=7.5)],
                elementos=[dict(emoji="robot", frase="mi bot", seg=5.7, dur=1.5, entra="pop", sonido="ui")],
                titulos=[], cta=dict(l1="Escríbeme", l2="HOY", frase="Escríbeme", seg=9), transiciones=[1])
