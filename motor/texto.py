"""Normalizar texto hablado y reconocer lo que no es guion (charla de rodaje, muletillas)."""
import re
import unicodedata

MULETILLAS = {"eh", "ehh", "em", "emm", "mmm", "mm", "este", "ah", "ahh", "eeh", "eem"}

# sueltas al principio o al final de una frase
CHARLA_BORDE = {"listo", "ok", "okay", "vale", "perfecto", "dale", "bueno", "accion"}

# si aparecen, la frase entera es rodaje
CHARLA_FRASE = ("guion", "toma", "tomas", "grabamos", "grabando", "corte", "bateria", "camara", "selfie", "selfies",
                "repetimos", "repito", "otra vez", "desde arriba", "no entiendo", "que pasa", "me equivoque", "me trabe",
                "espera", "perdon", "de nuevo", "no me sale", "se me olvido", "como era", "le voy a decir", "eso no lo digo")


def sin_tildes(texto):
    descompuesto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def palabras(texto):
    """«¿Cuánto cuesta?» → ["cuanto", "cuesta"]"""
    return re.sub(r"[^a-z0-9ñ ]", " ", sin_tildes(texto)).split()


def norm(texto):
    return " ".join(palabras(texto))
