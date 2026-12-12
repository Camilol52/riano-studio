import copy

import pytest

from motor import director, llm
from motor.plan import validar


@pytest.fixture
def plan(plan, dicho):
    return validar(plan, dicho)[0]      # el chat siempre parte de un plan ya revisado


def test_si_piden_el_color_no_cambia_el_gancho(plan, dicho, monkeypatch):
    del_modelo = copy.deepcopy(plan)
    del_modelo["acento"] = "#1E64C8"
    del_modelo["gancho"]["l1"] = "Otra cosa"
    del_modelo["elementos"] = []
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"plan": del_modelo, "preferencia": "usar siempre azul"})
    nuevo, respuesta, regla = director.conversar(plan, dicho, "pon el color azul")
    assert nuevo["acento"] == "#1E64C8"
    assert nuevo["gancho"]["l1"] == "¿Pierdes"
    assert [e["emoji"] for e in nuevo["elementos"]] == ["robot"]
    assert respuesta.startswith("Listo: color #1E64C8")
    assert regla is None      # el modelo propuso una regla permanente que nadie pidió


def test_la_respuesta_no_repite_lo_que_el_modelo_dice(plan, dicho, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"plan": copy.deepcopy(plan), "preferencia": "",
                                                    "respuesta": "¡Listo, quedó increíble!"})
    _, respuesta, _ = director.conversar(plan, dicho, "quita el cohete")
    assert respuesta == "No cambié nada en el plan."


def test_guarda_la_regla_cuando_si_la_piden(plan, dicho, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"plan": copy.deepcopy(plan), "preferencia": "Sin emojis de fuego"})
    _, _, regla = director.conversar(plan, dicho, "nunca uses emojis de fuego")
    assert regla == "Sin emojis de fuego"


def test_sin_ollama_igual_hay_plan(dicho, monkeypatch):
    monkeypatch.setattr(llm, "disponible", lambda: False)
    plan, _ = director.proponer(dicho)
    assert plan["gancho"] and plan["cta"]
    assert {"busts in silhouette", "robot"} <= {e["emoji"] for e in plan["elementos"]}


def test_un_color_pedido_se_aplica_aunque_el_modelo_lo_ignore(plan, dicho, monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: {"plan": copy.deepcopy(plan), "preferencia": ""})
    nuevo, respuesta, _ = director.conversar(plan, dicho, "cambia el color verde por azul")
    assert nuevo["acento"] == "#1E64C8"
    assert respuesta == "Listo: color #1E64C8"
