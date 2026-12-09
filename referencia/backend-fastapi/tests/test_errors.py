import pytest

from app.errors import validation_message

CASES = [
    ([{"type": "json_invalid", "loc": ("body", 9)}],
     "Datos inválidos: el cuerpo no es un JSON válido"),
    ([{"type": "model_attributes_type", "loc": ("body",)}],
     "Datos inválidos: el cuerpo debe ser un objeto JSON"),
    ([{"type": "missing", "loc": ("body", "name")}],
     "Datos inválidos: nombre es obligatorio"),
    ([{"type": "greater_than", "loc": ("body", "price"), "ctx": {"gt": 0}}],
     "Datos inválidos: precio debe ser mayor que 0"),
    ([{"type": "string_too_long", "loc": ("body", "category"), "ctx": {"max_length": 40}}],
     "Datos inválidos: categoría admite máximo 40 caracteres"),
    ([{"type": "int_parsing", "loc": ("path", "product_id")}],
     "Datos inválidos: id debe ser un número entero"),
    ([{"type": "otro", "loc": ("body", "campo_x")}],
     "Datos inválidos: campo_x tiene un valor inválido"),
    ([{"type": "missing", "loc": ("body", "name")},
      {"type": "greater_than", "loc": ("body", "price"), "ctx": {"gt": 0}}],
     "Datos inválidos: nombre es obligatorio"),
    ([{"type": "too_short", "loc": ("body", "items"), "ctx": {"min_length": 1}}],
     "Datos inválidos: carrito no puede estar vacío"),
    ([{"type": "greater_than", "loc": ("body", "items", 0, "quantity"), "ctx": {"gt": 0}}],
     "Datos inválidos: cantidad debe ser mayor que 0"),
    ([{"type": "literal_error", "loc": ("body", "payment_method")}],
     "Datos inválidos: método de pago debe ser efectivo, tarjeta o transferencia"),
    ([{"type": "int_type", "loc": ("body", "items", 1, "product_id")}],
     "Datos inválidos: producto debe ser un número entero"),
    ([{"type": "greater_than_equal", "loc": ("query", "limit"), "ctx": {"ge": 1}}],
     "Datos inválidos: límite debe ser mayor o igual que 1"),
    ([{"type": "list_type", "loc": ("body", "items")}],
     "Datos inválidos: carrito debe ser una lista"),
    ([{"type": "int_parsing", "loc": ("path", "product_id")}],
     "Datos inválidos: id debe ser un número entero"),
]


@pytest.mark.parametrize("errors,expected", CASES)
def test_validation_message(errors, expected):
    assert validation_message(errors) == expected
