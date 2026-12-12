"""Un plan con errores típicos del modelo y lo que sale después de revisarlo.

    python -m ejemplos.plan_corregido
"""
import json

from motor.plan import Dicho, validar

FRASES = [(0.0, "¿Cuántas ventas te trajo cada anuncio?"), (3.0, "Te escriben, preguntan el precio y se enfrían."),
          (6.5, "El seguimiento les escribe a la hora y al día."), (10.0, "Regístrate y te contactamos hoy.")]

DEL_MODELO = {
    "acento": "verde",                                                                     # no es un color válido
    "claves": ["ventas", "precio", "dinosaurios"],                                         # la última no se dice
    "gancho": {"l1": "¿Cuántas ventas", "l2": "por anuncio?", "frase": "Cuantas ventas", "seg": 0},
    "golpes": [{"frase": "se enfrían", "seg": 1.0}],                                       # segundo inventado
    "elementos": [
        {"emoji": "speech balloon", "frase": "Te escriben", "seg": 3, "dur": 1.5, "entra": "pop", "sonido": "pop"},
        {"emoji": "rocket", "frase": "despega tu negocio", "seg": 5, "dur": 1.5, "entra": "pop", "sonido": "pop"},
        {"emoji": "alarm clock", "frase": "a la hora", "seg": 7.4, "dur": 9, "entra": "vuela", "sonido": "ui"}],
    "titulos": [{"l1": "Otra vez", "l2": "por anuncio?", "frase": "preguntan el precio", "seg": 4}],    # repite el gancho
    "cta": {"l1": "Regístrate", "l2": "HOY", "frase": "Regístrate", "seg": 10},
    "transiciones": [1, 7],                                                                # solo hay 2 tomas
}


def main():
    palabras = [{"p": p, "t": round(inicio + i * 0.3, 2), "f": round(inicio + i * 0.3 + 0.28, 2)}
                for inicio, frase in FRASES for i, p in enumerate(frase.split())]
    plan, avisos = validar(DEL_MODELO, Dicho(palabras, cortes=[0.0, 6.4]))
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    print("\nLo que se corrigió:")
    for aviso in avisos:
        print(" -", aviso)


if __name__ == "__main__":
    main()
