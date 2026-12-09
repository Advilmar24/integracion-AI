# Implementation Plan: Agente Jarvis

**Branch**: `005-006-correos-jarvis` (compartida con la 005) | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)

**Estado**: Borrador con las opciones recomendadas (decisiones 006-b a 006-k). La persona pidió avanzar hoy con las
recomendaciones; falta la aprobación del otro integrante (T001).

## Summary

Servicio `agent/` (FastAPI) con `POST /chat`: crea un agente de LangChain (`create_agent`) con 4 herramientas de solo
lectura que hacen `GET` al backend con `X-API-Key`; devuelve `{answer, tools_used}`. En el frontend, un componente
propio `JarvisChat.jsx` que se monta en la página Jarvis. Pruebas automáticas **sin red ni clave de IA**: `httpx`
simulado para el backend y un modelo falso de LangChain para el agente. Las pruebas con modelo real (P11–P13) son
manuales y quedan para cuando la persona tenga `GOOGLE_API_KEY` o `ANTHROPIC_API_KEY`.

## Technical Context

- Python 3.12 (`agent/.python-version`), FastAPI 0.165.2, httpx 0.29.0, pytest 9.2.0 (ya instalados en la 001).
- **Nuevas** (verificadas hoy en un entorno aparte, 2026-12-08): `langchain==1.5.2` (trae `langgraph` 1.2.x y
  `langchain-core` 1.9.x), `langchain-anthropic==1.9.0`, `langchain-google-genai==4.6.0`. El programador las instala y
  fija las versiones que queden instaladas.
- Frontend: React 19 + Vite 8, sin framework de pruebas (verificación por `npm run build`, `npm run lint` y navegador).
- Sin base de datos en el agente: no recibe `DATABASE_URL` (principio IV).

## Constitution Check

| Principio | Cumple | Cómo |
|---|---|---|
| I Simplicidad | ✅ | 4 herramientas, sin memoria, sin streaming, sin historial guardado, un componente de chat |
| II Spec | ✅ | spec 006 con FR-001…FR-016 |
| III Contratos | ✅ | `/chat` copiado de `references/agente.md`; herramientas usan rutas reales del backend |
| IV Agente solo lee por API | ✅ | solo `httpx.get` a `BACKEND_URL`; prueba que exige `GET` en todas |
| V Secretos | ✅ | claves solo en `agent/.env` (ignorado) y Railway; `VITE_AGENT_URL` es solo URL |
| VI Pruebas | ✅ | `test_tools.py`, `test_prompt.py`, `test_chat.py` sin red |
| VII CLI | ✅ | despliegue preparado con Railway CLI y Vercel CLI (lo ejecuta la persona) |
| VIII Español | ✅ | mensajes 401/422/503, herramientas y prompt en español |

## Decisiones (2026-12-08, opción recomendada; la persona pidió avanzar con ellas)

- **006-a** Búsqueda tolerante (plurales, tildes, mayúsculas): **resuelta por 002-a, 2026-12-08**. `consultar_stock`
  pasa el nombre tal cual a `GET /api/products?name=`; el backend ignora mayúsculas, tildes y una «s»/«es» final.
- **006-b Modelo**: `create_agent(model=settings.llm_model, tools=TOOLS, system_prompt=...)` con el texto
  `"proveedor:modelo"` de `LLM_MODEL` (`google_genai:gemini-3.1-flash-lite` o `anthropic:claude-haiku-5-5`).
  **Verificado** con langchain 1.5.2: firma `create_agent(model: str | BaseChatModel, tools=None, *, system_prompt:
  str | SystemMessage | None = None, ...)`; el resultado de `ainvoke` tiene `result["messages"]`; `AIMessage.text` es
  **propiedad** (no método) y une bloques de texto. Con `google_genai:` y sin `GOOGLE_API_KEY`, `create_agent` lanza
  `ValidationError` **al crear**; con `anthropic:` sin clave lanza `TypeError` **al invocar**; un `LLM_MODEL` sin
  proveedor lanza `ValueError`. Por eso el agente se crea **dentro de cada petición y dentro del `try`** (nunca al
  importar).
- **006-c Errores → 503**: cualquier excepción al crear o ejecutar el agente (modelo sin clave/cupo/caído, backend
  caído, `GraphRecursionError`, tiempo agotado, respuesta vacía) → 503 con
  `{"detail": "Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad."}`. Se registra en el log
  solo el tipo de excepción, nunca la clave. Verificado: una excepción propia lanzada dentro de una herramienta **se
  propaga** fuera de `ainvoke` (el `ToolNode` de langchain 1.x solo convierte en mensaje los errores de argumentos).
- **006-d Errores del backend dentro de la herramienta**: 200 → se devuelve el JSON **sin alterarlo**; 422 → se
  devuelve `{"error": "<detail del backend>"}` al modelo (fecha mal formada, `limite` fuera de 1–50) para que lo diga;
  cualquier otro código (401, 404, 5xx) o error de red/tiempo (`httpx.HTTPError`) → `BackendUnavailable` → 503.
- **006-e Pregunta 1–300 → 422**: `question` con `strip_whitespace=True, min_length=1, max_length=300` (se cuenta
  después de quitar espacios de los extremos). Cualquier error de validación del cuerpo (vacía, solo espacios, > 300,
  falta el campo, no es texto, JSON inválido) → 422 `{"detail": "Pregunta inválida: escribe entre 1 y 300 caracteres"}`.
  La clave se valida antes: sin clave y con pregunta vacía → 401.
- **006-f Tiempo**: `httpx` con `timeout=10` por llamada al backend; `asyncio.wait_for(..., 25)` para toda la
  pregunta (agente + modelo + herramientas) → 503 si se agota. El frontend corta a los 30 s. `recursion_limit` 10.
- **006-g `tools_used`**: nombres de los `ToolMessage` (`m.type == "tool"`) del resultado, **sin repetidos y en el
  orden en que se usaron** (`list(dict.fromkeys(...))`). Pregunta ajena → `[]`.
- **006-h Fecha en el prompt**: `{fecha}` = día de la semana en español + fecha ISO de **America/Bogota**, por ejemplo
  `martes 2026-12-08`. Se calcula en cada petición (no al importar). Lista fija de días, sin `locale`.
- **006-i Prompt**: el texto de `references/agente.md` más dos líneas (solo consultar; formato `$86.400`), porque
  US5.2 y FR-005 lo exigen. Texto exacto abajo.
- **006-j Parámetros de herramientas**: sin `Optional` en las firmas (`desde: str = ""`), para que el esquema que ve el
  modelo sea simple; el texto vacío significa «no enviar el parámetro» (el backend usa hoy). `limite` siempre se envía
  (por defecto 5). `consultar_stock` con nombre vacío **no llama al backend** (el backend devolvería todo el catálogo)
  y responde `"Falta el nombre del producto."`.
- **006-k Frontend sin chocar con la 005**: el chat vive en `frontend/src/components/JarvisChat.jsx` y su petición en
  `frontend/src/api/agent.js` (archivo nuevo; **no** se toca `client.js`, que puede editar la 005). En `Jarvis.jsx`
  solo se agrega una línea de `import` y se reemplaza la línea `{/* Spec 006: chat con Jarvis aquí */}`. El otro
  programador hace lo mismo con `SendSummaryButton.jsx` y la línea `{/* Spec 005: ... */}`.

## Project Structure

```
agent/
  requirements.txt        (M) + langchain, langchain-anthropic, langchain-google-genai con versión fija
  .env.example            (M) solo comentarios; sin valores reales
  app/config.py           (sin cambios)
  app/security.py         (N) require_api_key (copia de backend/app/security.py)
  app/tools.py            (N) api_get + 4 herramientas + TOOLS
  app/prompt.py           (N) build_prompt(now=None)
  app/agent.py            (N) build_model, ask, AgentUnavailable
  app/main.py             (M) POST /chat + manejador 422
  tests/conftest.py       (N) configuración de prueba y backend simulado
  tests/test_tools.py     (N)
  tests/test_prompt.py    (N)
  tests/test_chat.py      (N)
frontend/src/
  api/agent.js                      (N) askJarvis
  components/JarvisChat.jsx         (N)
  components/JarvisChat.module.css  (N)
  pages/Jarvis.jsx                  (M) 1 import + 1 línea
```

## Contrato del servicio (copiado de `references/agente.md`)

```
POST /chat        X-API-Key: <clave>   Content-Type: application/json
{ "question": "¿cuánto hemos vendido hoy?" }        # 1 a 300 caracteres
200 → { "answer": "Hoy llevas $86.400 en 9 ventas.", "tools_used": ["ventas_del_dia"] }
401 → { "detail": "Falta la clave o es incorrecta" }
422 → { "detail": "Pregunta inválida: escribe entre 1 y 300 caracteres" }
503 → { "detail": "Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad." }
GET /health → { "status": "ok" }   (sin clave; ya existe)
```

## Endpoints del backend que usan las herramientas (código real, `backend/app/routers/`)

| Herramienta | Petición | Respuesta 200 (se devuelve tal cual) |
|---|---|---|
| `ventas_del_dia()` | `GET /api/summary/today` | `{"date","total","sales_count","low_stock_count","by_payment":{"efectivo","tarjeta","transferencia"}}` |
| `productos_con_stock_bajo()` | `GET /api/products/low-stock` | lista de `{"id","name","category","price","stock","min_stock","active"}` por `id`; `[]` si no hay |
| `consultar_stock(nombre)` | `GET /api/products?name=<nombre>` | misma lista de productos activos que coinciden; `[]` si ninguno |
| `productos_mas_vendidos(desde, hasta, limite)` | `GET /api/reports/top-products?from=&to=&limit=` | lista de `{"name","units","revenue"}`; `[]` si no hubo ventas |

Todas exigen `X-API-Key` (401 si falta o no coincide). `from`/`to` son días de Colombia `AAAA-MM-DD`, ambos incluidos,
cada uno por defecto hoy; fecha mala o rango invertido → 422 `"Datos inválidos: ..."`; `limit` 1–50 (por defecto 5),
fuera de rango → 422.

## Diseño por componente

### `agent/app/security.py` (N)
Copia literal de `backend/app/security.py`: `API_KEY_ERROR = "Falta la clave o es incorrecta"`,
`require_api_key(x_api_key: str | None = Header(default=None))` que lee `settings.api_key` **en cada llamada** y compara
con `secrets.compare_digest` sobre bytes UTF-8; si `settings.api_key` está vacío → 401.

### `agent/app/tools.py` (N)
```python
TIMEOUT_S = 10
_transport: httpx.AsyncBaseTransport | None = None   # solo las pruebas lo cambian
MISSING_NAME = "Falta el nombre del producto."

class BackendUnavailable(Exception): ...

async def api_get(path: str, params: dict | None = None):
    # httpx.AsyncClient(base_url=settings.backend_url, headers={"X-API-Key": settings.api_key or ""},
    #                   timeout=TIMEOUT_S, transport=_transport)  -> await client.get(path, params=params)
    # httpx.HTTPError -> raise BackendUnavailable(type(e).__name__) from e
    # 200 -> return response.json()
    # 422 -> return {"error": response.json().get("detail", "Datos inválidos")}
    # otro código -> raise BackendUnavailable(f"backend {status}")
```
- Leer `settings` y `_transport` **dentro** de `api_get` (no al importar), para que las pruebas los cambien.
- Solo `client.get`. Nada de `post/put/delete` en el archivo.
- Herramientas con `@tool` de `langchain_core.tools`, `async def`, nombres exactos y docstrings (son la descripción que
  lee el modelo; copiarlas tal cual):

```python
@tool
async def ventas_del_dia() -> dict:
    """Resumen de hoy (fecha de Colombia): total vendido en pesos (total), número de ventas (sales_count), productos en
    stock bajo (low_stock_count) y total por método de pago (by_payment). Úsala para preguntas sobre lo vendido hoy."""
    return await api_get("/api/summary/today")

@tool
async def productos_con_stock_bajo() -> list | dict:
    """Productos activos con stock igual o menor a su stock mínimo, con su stock actual. Úsala para saber qué se está
    agotando. Si la lista está vacía, ningún producto está por agotarse."""
    return await api_get("/api/products/low-stock")

@tool
async def consultar_stock(nombre: str) -> list | dict | str:
    """Busca productos activos por nombre y devuelve su stock. Pasa el nombre en singular y con tildes (por ejemplo
    «gaseosa», «café»). Si la lista está vacía, ese producto no está en el inventario. Si hay varias coincidencias,
    nómbralas todas con su stock."""
    if not nombre.strip():
        return MISSING_NAME
    return await api_get("/api/products", {"name": nombre.strip()})

@tool
async def productos_mas_vendidos(desde: str = "", hasta: str = "", limite: int = 5) -> list | dict:
    """Productos más vendidos por unidades (units) en un periodo. desde y hasta son fechas AAAA-MM-DD (días de
    Colombia, ambos incluidos); si se dejan vacías se usa hoy. limite es cuántos productos devolver (1 a 50, por
    defecto 5). Si la lista está vacía, no hubo ventas en ese periodo."""
    params = {"limit": limite}
    if desde.strip():
        params["from"] = desde.strip()
    if hasta.strip():
        params["to"] = hasta.strip()
    return await api_get("/api/reports/top-products", params)

TOOLS = [ventas_del_dia, productos_con_stock_bajo, consultar_stock, productos_mas_vendidos]
```

### `agent/app/prompt.py` (N)
```python
BOGOTA = ZoneInfo("America/Bogota")
WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
SYSTEM_PROMPT = """Eres Jarvis, el asistente de una tienda en Colombia.
Responde en español, en máximo dos frases.
Para cualquier cifra usa una herramienta; nunca inventes datos.
Si no hay datos o la pregunta no es del negocio, dilo claramente.
Valores en pesos colombianos. Fecha de hoy: {fecha}.
Solo puedes consultar: no registras ventas ni modificas productos.
Escribe los valores con punto de miles, por ejemplo $86.400."""

def today_label(now: datetime | None = None) -> str:
    now = now or datetime.now(BOGOTA)
    d = now.astimezone(BOGOTA).date()
    return f"{WEEKDAYS[d.weekday()]} {d.isoformat()}"     # "martes 2026-12-08"

def build_prompt(now: datetime | None = None) -> str:
    return SYSTEM_PROMPT.format(fecha=today_label(now))
```
`tzdata` ya está en `requirements.txt` (Windows lo necesita para `ZoneInfo`).

### `agent/app/agent.py` (N)
```python
logger = logging.getLogger(__name__)
TOTAL_TIMEOUT_S = 25
RECURSION_LIMIT = 10

class AgentUnavailable(Exception): ...

def build_model():
    """Lo que recibe create_agent; las pruebas lo reemplazan por un modelo falso."""
    if not settings.llm_model:
        raise AgentUnavailable("LLM_MODEL sin configurar")
    return settings.llm_model            # "proveedor:modelo"

async def _run(question: str) -> dict:
    agent = create_agent(model=build_model(), tools=TOOLS, system_prompt=build_prompt())
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]},
                                 {"recursion_limit": RECURSION_LIMIT})
    messages = result["messages"]
    answer = messages[-1].text.strip()           # .text es propiedad en langchain-core 1.x
    if not answer:
        raise AgentUnavailable("respuesta vacía")
    tools_used = list(dict.fromkeys(m.name for m in messages if m.type == "tool"))
    return {"answer": answer, "tools_used": tools_used}

async def ask(question: str) -> dict:
    try:
        return await asyncio.wait_for(_run(question), timeout=TOTAL_TIMEOUT_S)
    except Exception as e:                         # modelo, backend, recursión, tiempo, configuración
        logger.warning("Jarvis no disponible: %s", type(e).__name__)
        raise AgentUnavailable() from e
```
- `from langchain.agents import create_agent`. Usar `TOTAL_TIMEOUT_S` y `build_model` como globales del módulo
  (las pruebas los cambian con `monkeypatch.setattr(agent_module, ...)`).
- Sin memoria: cada llamada crea un agente nuevo, sin `checkpointer`.

### `agent/app/main.py` (M)
- Mantener `/health` y el CORS de la 001 (ya permite `POST` y los encabezados `Content-Type` y `X-API-Key`).
- `from app import agent as jarvis` (importar el **módulo**, para que las pruebas lo cambien).
- Esquemas en el mismo archivo:
  ```python
  Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
  class ChatIn(BaseModel):
      question: Question
  class ChatOut(BaseModel):
      answer: str
      tools_used: list[str]
  ```
- `INVALID_QUESTION = "Pregunta inválida: escribe entre 1 y 300 caracteres"`;
  `UNAVAILABLE = "Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad."`
- `app.add_exception_handler(RequestValidationError, ...)` → `JSONResponse(422, {"detail": INVALID_QUESTION})`.
- ```python
  @app.post("/chat", response_model=ChatOut, dependencies=[Depends(require_api_key)])
  async def chat(data: ChatIn):
      try:
          return await jarvis.ask(data.question)
      except jarvis.AgentUnavailable:
          raise HTTPException(status_code=503, detail=UNAVAILABLE)
  ```

### `agent/requirements.txt` y `.env.example` (M)
- Agregar `langchain==<instalada>`, `langchain-anthropic==<instalada>`, `langchain-google-genai==<instalada>` (hoy:
  1.5.2, 1.9.0, 4.6.0). No fijar a mano `langgraph` ni `langchain-core` (los trae `langchain`).
- `.env.example`: quitar «(se usa a partir de la spec 006)» y agregar el comentario
  `# Respaldo: LLM_MODEL=anthropic:claude-haiku-5-5 con ANTHROPIC_API_KEY`. Sin valores reales.

### `frontend/src/api/agent.js` (N)
```js
import { AGENT_URL, ApiError } from './client'
import { getKey, notifyUnauthorized } from './session'

export const CHAT_TIMEOUT_MS = 30000
export const JARVIS_UNAVAILABLE = 'Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad.'

// POST {AGENT_URL}/chat → { answer, tools_used }. Lanza ApiError con mensaje en español.
export async function askJarvis(question) { ... }
```
- Sin `AGENT_URL` → `ApiError(0, JARVIS_UNAVAILABLE)`.
- `fetch` con `method: 'POST'`, encabezados `X-API-Key: getKey() ?? ''` y `Content-Type: application/json`, cuerpo
  `JSON.stringify({ question })`, `AbortController` de 30 s. Error de red o tiempo → `ApiError(0, JARVIS_UNAVAILABLE)`.
- 200 → `await response.json()`. 401 → `notifyUnauthorized()` y `ApiError(401, detail)` (la app vuelve al acceso).
  422 → `ApiError(422, detail)`. Cualquier otro código (503 incluido) → `ApiError(status, JARVIS_UNAVAILABLE)`.

### `frontend/src/components/JarvisChat.jsx` + `JarvisChat.module.css` (N)
- Estado: `messages` (`[{ question, answer, tools }]`, la más reciente abajo), `text`, `pending`, `error`,
  `lastQuestion`.
- `<form>` con `<input>` `placeholder="Escribe tu pregunta..."`, `maxLength={300}`, `aria-label="Pregunta"`, y
  `<button type="submit">Enviar</button>` deshabilitado si `pending` o `text.trim() === ''`.
- Al enviar: `q = text.trim()`; si vacía no hace nada; `pending = true`, `error = null`, `lastQuestion = q`; llama
  `askJarvis(q)`; éxito → agrega `{question: q, answer, tools: tools_used}` y vacía el campo; error → `error =
  e.message` (el campo conserva el texto). `finally` → `pending = false`.
- Mientras `pending`: `<Loading text="Pensando..." />` (de `components/StatusMessage`).
- Error: `<ErrorBox message={error} onRetry={() => send(lastQuestion)} />`.
- Cada mensaje: la pregunta («Tú: …»), la respuesta («Jarvis: …») y, por cada nombre de `tools`, una línea
  `Herramienta: {nombre}` (letra más pequeña y gris). Si `tools` está vacía, no se muestra nada debajo.
- Sin historial vacío especial: mientras no hay mensajes, un texto de ayuda «Pregunta por las ventas de hoy, el stock o
  lo más vendido.».
- Letra ≥ 1.2rem (proyector); título `<h2>Pregúntale a Jarvis</h2>`.
- El componente no calcula cifras; muestra `answer` tal cual llega.

### `frontend/src/pages/Jarvis.jsx` (M, coordinado con la 005)
Solo dos cambios, con `Edit` sobre texto exacto y **releyendo el archivo justo antes** (el programador de la 005
edita la misma página hoy):
1. Agregar `import JarvisChat from '../components/JarvisChat'` inmediatamente **encima** de
   `import styles from './Jarvis.module.css'`.
2. Reemplazar `{/* Spec 006: chat con Jarvis aquí */}` por `<JarvisChat />`.
No tocar la línea `{/* Spec 005: ... */}`, ni el import de `SendSummaryButton`, ni `client.js`.

## Pruebas automáticas (sin red ni clave; `pytest -q` desde `agent/`)

### `tests/conftest.py`
- Fixture `autouse` `config(monkeypatch)`: `settings.api_key = "clave-test"`, `settings.backend_url =
  "http://backend.test"`, `settings.llm_model = None`, y `tools._transport` = un `httpx.MockTransport` que llama
  `pytest.fail("petición al backend no simulada")`. Así ninguna prueba sale a la red ni usa `agent/.env`.
- Fixture `backend(monkeypatch)` → función `set_backend(handler)` que pone `tools._transport =
  httpx.MockTransport(handler)` y devuelve una lista `requests` donde el handler envoltorio guarda cada `httpx.Request`.
- Constantes de datos (copiadas de `references/api.md` y `modelo-datos.md`): `SUMMARY = {"date": "2026-12-09",
  "total": 86400, "sales_count": 9, "low_stock_count": 2, "by_payment": {"efectivo": 48100, "tarjeta": 16100,
  "transferencia": 22200}}`; `LOW_STOCK = [Papas 45 g id 3 stock 6 min 8, Galletas id 5 stock 5 min 10]` (objetos
  completos con `category`, `price`, `active: true`); `GASEOSA = {"id": 1, "name": "Gaseosa 400 ml", "category":
  "Bebidas", "price": 2500, "stock": 24, "min_stock": 10, "active": true}`; `TOP3 = [{"name": "Gaseosa 400 ml",
  "units": 11, "revenue": 27500}, {"name": "Agua 600 ml", "units": 6, "revenue": 10800}, {"name": "Chocolatina",
  "units": 5, "revenue": 7500}]`.

### Modelo falso (en `tests/test_chat.py`, verificado con langchain-core 1.9.2)
`GenericFakeChatModel` y `FakeMessagesListChatModel` lanzan `NotImplementedError` en `bind_tools`, y `create_agent`
lo llama. Se usa una subclase:
```python
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

class ToolFake(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self

def call(name, args=None, id="c1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args or {}, "id": id}])

def use_model(monkeypatch, *messages):
    monkeypatch.setattr(agent_module, "build_model", lambda: ToolFake(messages=iter(messages)))
```
Herramientas asíncronas en pruebas: `asyncio.run(tools.ventas_del_dia.ainvoke({}))` (no hace falta pytest-asyncio).
`/chat` con `TestClient(app)` y encabezado `{"X-API-Key": "clave-test"}`.

### `tests/test_tools.py` (FR-002, FR-004, FR-016)
| Caso | Backend simulado | Se verifica |
|---|---|---|
| `ventas_del_dia` | 200 `SUMMARY` | 1 petición `GET http://backend.test/api/summary/today`, sin query, `X-API-Key: clave-test`; devuelve `== SUMMARY` |
| `productos_con_stock_bajo` | 200 `LOW_STOCK` | `GET /api/products/low-stock`; devuelve `== LOW_STOCK` (mismo orden) |
| stock bajo vacío | 200 `[]` | devuelve `[]` |
| `consultar_stock("gaseosas")` | 200 `[GASEOSA]` | `GET /api/products` con `params == {"name": "gaseosas"}`; devuelve `[GASEOSA]` |
| `consultar_stock("cerveza")` | 200 `[]` | devuelve `[]` |
| `consultar_stock("   ")` | (ninguno) | 0 peticiones; devuelve `"Falta el nombre del producto."` |
| `productos_mas_vendidos({})` | 200 `TOP3[:1]` | `GET /api/reports/top-products` con `params == {"limit": "5"}` |
| con fechas y límite | 200 `TOP3` | `{"desde": "2026-12-07", "hasta": "2026-12-08", "limite": 3}` → `params == {"from": "2026-12-07", "to": "2026-12-08", "limit": "3"}`; devuelve `== TOP3` |
| 422 del backend | 422 `{"detail": "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"}` | devuelve `{"error": "Datos inválidos: fecha inicial debe tener el formato AAAA-MM-DD"}` |
| errores (parametrizada) | 401, 404, 500, 503; `raise httpx.ConnectError`; `raise httpx.ReadTimeout` | `pytest.raises(tools.BackendUnavailable)` |
| timeout 10 s | 200 | `request.extensions["timeout"] == {"connect": 10, "read": 10, "write": 10, "pool": 10}` |
| solo lectura | — | todas las peticiones de este archivo tienen `method == "GET"`; `[t.name for t in tools.TOOLS] == ["ventas_del_dia", "productos_con_stock_bajo", "consultar_stock", "productos_mas_vendidos"]` |

### `tests/test_prompt.py` (FR-009)
- `today_label(datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc)) == "martes 2026-12-08"` (22:00 del 8 en Bogotá).
- `today_label(datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)) == "miércoles 2026-12-09"`.
- `build_prompt(datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc))` contiene `"Fecha de hoy: martes 2026-12-08."`,
  `"nunca inventes datos"`, `"máximo dos frases"` y `"$86.400"`.

### `tests/test_chat.py` (FR-007, FR-008, FR-010, FR-013, FR-014)
| Caso | Preparación | Esperado |
|---|---|---|
| una herramienta | modelo: `call("ventas_del_dia")`, `AIMessage("Hoy llevas $86.400 en 9 ventas.")`; backend 200 `SUMMARY` | 200 `{"answer": "Hoy llevas $86.400 en 9 ventas.", "tools_used": ["ventas_del_dia"]}`; 1 petición al backend |
| varias, sin repetir | `call("ventas_del_dia", id="a")`, `call("productos_con_stock_bajo", id="b")`, `call("ventas_del_dia", id="c")`, `AIMessage("Listo.")`; backend responde según la ruta | `tools_used == ["ventas_del_dia", "productos_con_stock_bajo"]` |
| pregunta ajena | `AIMessage("Solo respondo sobre ventas e inventario de la tienda.")` | 200 con `tools_used == []` |
| 300 caracteres | `"a" * 300`, modelo con un texto | 200 |
| 401 | sin encabezado; clave `"otra"`; `settings.api_key = None`; sin clave y `question: ""` | 401 `{"detail": "Falta la clave o es incorrecta"}` (el último prueba 401 antes de 422) |
| 422 (parametrizada) | `{"question": ""}`, `{"question": "   "}`, `{"question": "a" * 301}`, `{}`, `{"question": 5}`, cuerpo `"no es json"` | 422 `{"detail": "Pregunta inválida: escribe entre 1 y 300 caracteres"}` |
| 503 sin modelo | `settings.llm_model = None` (sin fake) | 503 con `UNAVAILABLE` |
| 503 proveedor sin clave | `settings.llm_model = "google_genai:gemini-3.1-flash-lite"`, `monkeypatch.delenv("GOOGLE_API_KEY", raising=False)` y lo mismo con `GEMINI_API_KEY` | 503 (falla al crear; sin red) |
| 503 backend caído | modelo `call("ventas_del_dia")`, `AIMessage("x")`; handler lanza `httpx.ConnectError` | 503 y el cuerpo no contiene `"x"` |
| 503 backend 401 | igual, backend 401 | 503 |
| 503 recursión | modelo: 12 × `call("ventas_del_dia", id=f"c{i}")`; backend 200 `SUMMARY` | 503 |
| 503 tiempo | `monkeypatch.setattr(agent_module, "TOTAL_TIMEOUT_S", 0.2)`; handler `async` con `await asyncio.sleep(2)` | 503 |
| 503 respuesta vacía | `AIMessage("   ")` | 503 |
| CORS | `OPTIONS /chat` con `Origin: settings.cors_origins[0]`, `Access-Control-Request-Method: POST`, `Access-Control-Request-Headers: content-type,x-api-key` | 200 y `access-control-allow-origin` igual al origen; con `Origin: http://otro.test` no aparece el encabezado |

Verificado hoy en un prototipo aparte: modelo falso + `MockTransport` + `TestClient` + `wait_for` funcionan juntos
(caso feliz, tiempo agotado y backend caído).

## Verificación sin clave contra el backend real (T010)
Con el backend local y `python seed.py --reset`, desde `agent/` con el entorno activado y `agent/.env` apuntando a
`http://localhost:8000` con la `API_KEY` del backend:
```
python -c "import asyncio; from app import tools; print(asyncio.run(tools.ventas_del_dia.ainvoke({})))"
```
Esperado: `total` 86400 y `sales_count` 9. Igual con `productos_con_stock_bajo` (Papas 45 g 6, Galletas 5),
`consultar_stock` con `{"nombre": "gaseosas"}` (Gaseosa 400 ml, 24) y `{"nombre": "cafe"}` (Café 250 g, 12), y
`productos_mas_vendidos` con `{"limite": 3}` (Gaseosa 11, Agua 6, Chocolatina 5). Esto prueba los contratos reales sin
modelo. Luego `uvicorn app.main:app --port 8001` sin clave de IA y `POST /chat` → 503 con el mensaje en español.

## Despliegue (preparado; lo ejecuta la persona, no un agente)
`agent/railway.json` ya existe (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`). Verificar la sintaxis con
`railway variable --help` antes de usarla. Desde la raíz:
```
railway variable set BACKEND_URL=<URL_BACKEND sin barra final, con https://> API_KEY=<la misma del backend> --service agent
railway variable set LLM_MODEL=google_genai:gemini-3.1-flash-lite GOOGLE_API_KEY=<clave> --service agent
railway variable set CORS_ORIGINS=<URL_WEB con https://, sin barra final> --service agent
railway up ./agent --path-as-root --service agent
railway domain --service agent                     # anotar URL_AGENT
```
Respaldo (P13): `railway variable set LLM_MODEL=anthropic:claude-haiku-5-5 ANTHROPIC_API_KEY=<clave> --service agent`.
Verificar en AI Studio / la Consola de Anthropic que esos nombres de modelo existen antes de presentar.
Frontend: si `VITE_AGENT_URL` de producción no apunta a `URL_AGENT`, `vercel env add VITE_AGENT_URL production` y
`vercel --prod` desde `frontend/` (Vite fija las variables al compilar). Anotar en `docs/despliegue.md` sin claves.

## Riesgos
- Cupo gratuito de Gemini: cada pregunta con herramienta gasta ≥ 2 llamadas; ensayar con pocas preguntas.
- Primer arranque de Railway dormido: puede pasar de 25 s → 503 y «Reintentar»; despertar `/health` antes.
- Dependencias pesadas (`langchain-google-genai` trae `google-genai`): el primer `railway up` tarda más.
