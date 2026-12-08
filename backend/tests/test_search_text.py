import pytest

from app.services.products import matches, normalize_text, search_variants


def test_normalize_espacios_y_mayusculas():
    assert normalize_text("  Café   250 G ") == "cafe 250 g"


@pytest.mark.parametrize("value,expected", [("CAFÉ", "cafe"), ("Ñame", "name")])
def test_normalize_tildes_y_enie(value, expected):
    assert normalize_text(value) == expected


@pytest.mark.parametrize(
    "term,expected",
    [
        ("gaseosas", ["gaseosas", "gaseosa"]),
        ("limones", ["limones", "limon", "limone"]),
        ("gas", ["gas"]),
        ("", []),
        ("   ", []),
    ],
)
def test_search_variants(term, expected):
    assert search_variants(term) == expected


def test_cafes_encuentra_cafe():
    assert matches("Café 250 g", search_variants("cafes")) is True


def test_gas_no_encuentra_galletas():
    assert matches("Galletas", search_variants("gas")) is False
