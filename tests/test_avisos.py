"""Pruebas de la lógica que evita avisos repetidos. No abren Facebook.

Correr con:  python -m pytest -q tests
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main  # noqa: E402


class PaginaFalsa:
    def __init__(self, url):
        self.url = url


def test_url_sin_rdid_queda_igual_entre_corridas():
    a = main.limpiar_url_publicacion(
        "https://www.facebook.com/groups/boardgamesgt/permalink/3778687745613381/?rdid=AAA"
    )
    b = main.limpiar_url_publicacion(
        "https://www.facebook.com/groups/boardgamesgt/permalink/3778687745613381/?rdid=BBB"
    )
    assert a == b == "https://www.facebook.com/groups/boardgamesgt/permalink/3778687745613381/"


def test_url_conserva_story_fbid():
    url = main.limpiar_url_publicacion(
        "https://www.facebook.com/permalink.php?story_fbid=123&id=456&rdid=X"
    )
    assert "story_fbid=123" in url and "id=456" in url and "rdid" not in url


@pytest.mark.parametrize("url", [
    "https://www.facebook.com/checkpoint/828281030927956/?next=https%3A%2F%2Fwww.facebook.com%2F",
    "https://www.facebook.com/login/?next=x",
    "https://www.facebook.com/login.php",
])
def test_detecta_verificacion_y_login(url):
    with pytest.raises(main.SesionBloqueada):
        main.revisar_sesion(PaginaFalsa(url))


@pytest.mark.parametrize("url", [
    "https://www.facebook.com/groups/boardgamesgt/permalink/3778687745613381/",
    "https://www.facebook.com/marketplace/item/1094101693603788/",
])
def test_paginas_normales_pasan(url):
    main.revisar_sesion(PaginaFalsa(url))


def test_ya_visto_acepta_las_dos_formas_del_id():
    assert main.ya_visto({"GRUPO_123"}, "123")
    assert main.ya_visto({"123"}, "GRUPO_123")
    assert not main.ya_visto({"999"}, "123")


def test_reenvio_forzado_es_de_una_sola_vez(monkeypatch):
    monkeypatch.setattr(main, "FORZAR_REENVIO_IDS", ["3778687745613381"])
    vistos = {"3778687745613381"}

    # Primera corrida: se libera y, al reenviarse, queda la marca.
    liberados = main.olvidar_ids_forzados(vistos)
    assert liberados == ["3778687745613381"]
    assert "3778687745613381" not in vistos
    vistos.add("3778687745613381")  # el correo salió bien
    main.marcar_reenvios_hechos(vistos, liberados)
    assert "REENVIADO_3778687745613381" in vistos

    # Segunda corrida: ya no se libera aunque siga en la lista.
    assert main.olvidar_ids_forzados(vistos) == []
    assert "3778687745613381" in vistos


def test_reenvio_fallido_se_reintenta(monkeypatch):
    monkeypatch.setattr(main, "FORZAR_REENVIO_IDS", ["555"])
    vistos = {"555"}
    liberados = main.olvidar_ids_forzados(vistos)
    main.marcar_reenvios_hechos(vistos, liberados)  # no se volvió a enviar
    assert "REENVIADO_555" not in vistos


def test_limpieza_de_vistos_es_de_una_vez():
    vistos = {"share_1EtvvX7izt", "share_19yrhVsL8N", "otro"}
    main.aplicar_limpieza_vistos(vistos)
    assert "share_1EtvvX7izt" not in vistos and "3778687745613381" in vistos
    vistos.add("share_19yrhVsL8N")  # si vuelve a aparecer después, se respeta
    main.aplicar_limpieza_vistos(vistos)
    assert "share_19yrhVsL8N" in vistos
