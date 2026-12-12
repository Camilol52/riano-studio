import pytest

from conftest import decir
from motor.vocabulario import corregir


@pytest.mark.parametrize("oido, escrito", [
    ("Abre auroa, ahora", "Abre Aurora, ahora"),
    ("Abre auro ra, ahora", "Abre Aurora, ahora"),
    ("no sabes cuantas ventas", "no sabes cuántas ventas"),
    ("si estas pagando publicidad", "si estás pagando publicidad"),
    ("estas ventas son tuyas", "estas ventas son tuyas"),
    ("lo que traventas hoy", "lo que trae ventas hoy"),
])
def test_corregir(oido, escrito):
    palabras, _ = corregir(decir(oido), ["Aurora"], {"traventas": "trae ventas"})
    assert " ".join(w["p"] for w in palabras) == escrito
