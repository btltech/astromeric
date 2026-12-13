"""Soul Connection's text must describe its own score, not the Life Path one."""

from app.products.compatibility import build_compatibility

MINA = {"name": "Mina Example", "date_of_birth": "1995-08-20"}
TUNDE = {"name": "Tunde Example", "date_of_birth": "2000-12-12"}


def test_soul_connection_text_is_about_soul_urge_not_life_path():
    result = build_compatibility(MINA, TUNDE)
    dims = {d["name"]: d for d in result["dimensions"]}
    soul = dims["Soul Connection"]
    assert "Soul Urge" in soul["interpretation"]
    assert "Life Path" not in soul["interpretation"]
    assert "%" not in soul["interpretation"]
