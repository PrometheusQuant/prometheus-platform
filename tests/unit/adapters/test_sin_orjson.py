"""PQ-132: orjson se excluye del entorno; ccxt debe funcionar con el json estándar."""

import importlib.util
import json

import ccxt
from ccxt.base import exchange


def test_orjson_no_esta_instalado() -> None:
    assert importlib.util.find_spec("orjson") is None


def test_ccxt_usa_el_json_estandar() -> None:
    assert exchange.json_parser is json
    assert ccxt.binance().parse_json('{"a": 1}') == {"a": 1}
