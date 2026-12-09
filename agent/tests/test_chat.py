import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app import agent as agent_module
from app.config import settings
from app.main import app
from tests.conftest import LOW_STOCK, SUMMARY

client = TestClient(app)
HEADERS = {"X-API-Key": "clave-test"}
UNAVAILABLE = "Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad."
INVALID = "Pregunta inválida: escribe entre 1 y 300 caracteres"


class ToolFake(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def call(name, args=None, id="c1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args or {}, "id": id}])


def use_model(monkeypatch, *messages):
    monkeypatch.setattr(agent_module, "build_model", lambda: ToolFake(messages=iter(messages)))


def post(question="¿cuánto hemos vendido hoy?"):
    return client.post("/chat", json={"question": question}, headers=HEADERS)


def by_route(request):
    if request.url.path == "/api/summary/today":
        return httpx.Response(200, json=SUMMARY)
    return httpx.Response(200, json=LOW_STOCK)


def test_una_herramienta(monkeypatch, backend):
    requests = backend(lambda r: httpx.Response(200, json=SUMMARY))
    use_model(monkeypatch, call("ventas_del_dia"), AIMessage("Hoy llevas $86.400 en 9 ventas."))
    r = post()
    assert r.status_code == 200
    assert r.json() == {"answer": "Hoy llevas $86.400 en 9 ventas.", "tools_used": ["ventas_del_dia"]}
    assert len(requests) == 1


def test_varias_sin_repetir(monkeypatch, backend):
    backend(by_route)
    use_model(
        monkeypatch,
        call("ventas_del_dia", id="a"),
        call("productos_con_stock_bajo", id="b"),
        call("ventas_del_dia", id="c"),
        AIMessage("Listo."),
    )
    r = post()
    assert r.status_code == 200
    assert r.json()["tools_used"] == ["ventas_del_dia", "productos_con_stock_bajo"]


def test_pregunta_ajena(monkeypatch):
    use_model(monkeypatch, AIMessage("Solo respondo sobre ventas e inventario de la tienda."))
    r = post("¿Quién ganó el partido?")
    assert r.status_code == 200
    assert r.json()["tools_used"] == []


def test_300_caracteres(monkeypatch):
    use_model(monkeypatch, AIMessage("ok"))
    assert post("a" * 300).status_code == 200


def test_401_sin_encabezado():
    r = client.post("/chat", json={"question": "hola"})
    assert r.status_code == 401
    assert r.json() == {"detail": "Falta la clave o es incorrecta"}


def test_401_clave_incorrecta():
    r = client.post("/chat", json={"question": "hola"}, headers={"X-API-Key": "otra"})
    assert r.status_code == 401


def test_401_sin_clave_configurada(monkeypatch):
    monkeypatch.setattr(settings, "api_key", None)
    r = client.post("/chat", json={"question": "hola"}, headers=HEADERS)
    assert r.status_code == 401


def test_401_antes_que_422():
    r = client.post("/chat", json={"question": ""})
    assert r.status_code == 401
    assert r.json() == {"detail": "Falta la clave o es incorrecta"}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"json": {"question": ""}},
        {"json": {"question": "   "}},
        {"json": {"question": "a" * 301}},
        {"json": {}},
        {"json": {"question": 5}},
        {"content": '"no es json"', "headers": {"Content-Type": "application/json"}},
    ],
)
def test_422(kwargs):
    headers = {**HEADERS, **kwargs.pop("headers", {})}
    r = client.post("/chat", headers=headers, **kwargs)
    assert r.status_code == 422
    assert r.json() == {"detail": INVALID}


def test_503_sin_modelo():
    r = post()
    assert r.status_code == 503
    assert r.json() == {"detail": UNAVAILABLE}


def test_503_proveedor_sin_clave(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "google_genai:gemini-3.1-flash-lite")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = post()
    assert r.status_code == 503
    assert r.json() == {"detail": UNAVAILABLE}


def _raise_connect(request):
    raise httpx.ConnectError("caído")


def test_503_backend_caido(monkeypatch, backend):
    backend(_raise_connect)
    use_model(monkeypatch, call("ventas_del_dia"), AIMessage("x"))
    r = post()
    assert r.status_code == 503
    assert r.json() == {"detail": UNAVAILABLE}


def test_503_backend_401(monkeypatch, backend):
    backend(lambda r: httpx.Response(401, json={"detail": "x"}))
    use_model(monkeypatch, call("ventas_del_dia"), AIMessage("x"))
    assert post().status_code == 503


def test_503_recursion(monkeypatch, backend):
    backend(lambda r: httpx.Response(200, json=SUMMARY))
    use_model(monkeypatch, *[call("ventas_del_dia", id=f"c{i}") for i in range(12)])
    assert post().status_code == 503


def test_503_tiempo(monkeypatch, backend):
    async def slow(request):
        await asyncio.sleep(2)
        return httpx.Response(200, json=SUMMARY)

    backend(slow)
    monkeypatch.setattr(agent_module, "TOTAL_TIMEOUT_S", 0.2)
    use_model(monkeypatch, call("ventas_del_dia"), AIMessage("x"))
    assert post().status_code == 503


def test_503_respuesta_vacia(monkeypatch):
    use_model(monkeypatch, AIMessage("   "))
    assert post().status_code == 503


def test_cors():
    origin = settings.cors_origins[0]
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,x-api-key",
    }
    r = client.options("/chat", headers=headers)
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == origin
    r = client.options("/chat", headers={**headers, "Origin": "http://otro.test"})
    assert "access-control-allow-origin" not in r.headers


class SlowFake(ToolFake):
    slow_calls: int = 1

    async def _agenerate(self, *args, **kwargs):
        if self.slow_calls > 0:
            self.slow_calls -= 1
            await asyncio.sleep(1)
        return await super()._agenerate(*args, **kwargs)


def test_reintenta_llm_lento(monkeypatch, backend):
    backend(lambda r: httpx.Response(200, json=SUMMARY))
    monkeypatch.setattr(agent_module, "LLM_ATTEMPT_TIMEOUT_S", 0.2)
    model = SlowFake(messages=iter([call("ventas_del_dia"), AIMessage("Hoy llevas $86.400.")]))
    monkeypatch.setattr(agent_module, "build_model", lambda: model)
    r = post()
    assert r.status_code == 200
    assert r.json()["answer"] == "Hoy llevas $86.400."


def test_503_llm_siempre_lento(monkeypatch):
    monkeypatch.setattr(agent_module, "LLM_ATTEMPT_TIMEOUT_S", 0.2)
    model = SlowFake(messages=iter([AIMessage("x"), AIMessage("y")]), slow_calls=5)
    monkeypatch.setattr(agent_module, "build_model", lambda: model)
    assert post().status_code == 503
