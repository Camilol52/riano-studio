from motor.plan import validar


def test_un_plan_bueno_no_se_toca(plan, dicho):
    nuevo, avisos = validar(plan, dicho)
    assert avisos == []
    assert [e["emoji"] for e in nuevo["elementos"]] == ["robot"]
    assert nuevo["cta"]["seg"] == 9.0


def test_quita_lo_que_nadie_dijo(plan, dicho):
    plan["elementos"].append(dict(emoji="rocket", frase="despegamos juntos", seg=4, dur=1))
    nuevo, avisos = validar(plan, dicho)
    assert len(nuevo["elementos"]) == 1
    assert "no se dice en el video" in avisos[0]


def test_corrige_el_segundo_inventado(plan, dicho):
    plan["golpes"] = [dict(frase="vendes mas", seg=1.0)]
    nuevo, _ = validar(plan, dicho)
    assert nuevo["golpes"][0]["seg"] == 7.5
    assert nuevo["golpes"][0]["frase"] == "vendes más."


def test_nunca_abre_sin_gancho(plan, dicho):
    plan["gancho"] = None
    nuevo, _ = validar(plan, dicho)
    assert nuevo["gancho"]["l1"] == "¿Sabías que muchos"


def test_maximo_dos_elementos_a_la_vez(plan, dicho):
    plan["elementos"] = [dict(emoji=e, frase=f, seg=s, dur=3) for e, f, s in
                         [("robot", "mi bot", 5.7), ("stopwatch", "segundos", 6.9), ("star", "vendes", 7.5)]]
    nuevo, avisos = validar(plan, dicho)
    assert [e["emoji"] for e in nuevo["elementos"]] == ["robot", "stopwatch"]
    assert "ya había 2" in avisos[0]


def test_color_y_emoji_invalidos(plan, dicho):
    plan["acento"] = "verde"
    plan["elementos"][0]["emoji"] = "dinosaurio"
    nuevo, avisos = validar(plan, dicho)
    assert nuevo["acento"] == "#F2E21A"
    assert nuevo["elementos"] == []
    assert len(avisos) == 2


def test_no_modifica_el_plan_original(plan, dicho):
    plan["acento"] = "verde"
    validar(plan, dicho)
    assert plan["acento"] == "verde"


def test_un_titulo_largo_no_se_corta_a_mitad_de_palabra(plan, dicho):
    plan["gancho"]["l1"] = "¿Quieres seguir tu publicidad de cerca?"
    nuevo, _ = validar(plan, dicho)
    assert nuevo["gancho"]["l1"] == "¿Quieres seguir tu"
