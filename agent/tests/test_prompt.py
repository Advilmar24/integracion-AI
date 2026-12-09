from datetime import datetime, timezone

from app.prompt import build_prompt, today_label


def test_etiqueta_noche_en_bogota():
    assert today_label(datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc)) == "martes 2026-12-08"


def test_etiqueta_dia_siguiente():
    assert today_label(datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)) == "miércoles 2026-12-09"


def test_prompt_contiene_reglas():
    text = build_prompt(datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc))
    assert "Fecha de hoy: martes 2026-12-08." in text
    assert "nunca inventes datos" in text
    assert "máximo cuatro frases" in text
    assert "listar_productos" in text
    assert "$86.400" in text
