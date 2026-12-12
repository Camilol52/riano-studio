"""Cliente de Ollama. Solo HTTP a localhost, sin librerías."""
import json
import os
import urllib.request

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODELO = os.environ.get("DIRECTOR_MODELO", "qwen2.5:7b")


def disponible():
    try:
        with urllib.request.urlopen(URL + "/api/tags", timeout=2) as r:
            return MODELO in [m["name"] for m in json.load(r).get("models", [])]
    except OSError:
        return False


def chat(mensajes, esquema=None, temperatura=0.3, maximo=1500):
    """Con esquema, Ollama obliga al modelo a responder un JSON con esa forma.

    El tope de salida no es opcional: sin él, con un crudo de 2,5 minutos el modelo se quedó más de 5 minutos
    repitiendo el mismo arreglo hasta llenar el contexto.
    """
    cuerpo = {"model": MODELO, "messages": mensajes, "stream": False,
              "options": {"temperature": temperatura, "num_ctx": 8192, "num_predict": maximo, "repeat_penalty": 1.1}}
    if esquema:
        cuerpo["format"] = esquema
    pedido = urllib.request.Request(URL + "/api/chat", json.dumps(cuerpo).encode(),
                                    {"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=240) as r:
        texto = json.load(r)["message"]["content"]
    return json.loads(texto) if esquema else texto
