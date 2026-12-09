# Agente Jarvis

La IA no calcula ni inventa: elige una herramienta, la herramienta consulta el backend y el modelo redacta con ese
resultado. Flujo: usuario → frontend → `POST /chat` (agent) → modelo elige herramienta → herramienta `GET` al backend →
resultado → modelo redacta → `{answer, tools_used}` → frontend lo muestra.

## Herramientas (nombres en español, solo lectura)
| Herramienta | Endpoint | Pregunta de ejemplo |
|---|---|---|
| `ventas_del_dia()` | `/api/summary/today` | ¿Cuánto hemos vendido hoy? |
| `productos_con_stock_bajo()` | `/api/products/low-stock` | ¿Qué se está agotando? |
| `consultar_stock(nombre)` | `/api/products?name=` | ¿Cuántas gaseosas quedan? |
| `productos_mas_vendidos(desde, hasta, limite)` | `/api/reports/top-products` | ¿Cuál es el más vendido? |

- La descripción de `consultar_stock` pide el nombre en singular (gaseosa, no gaseosas), con tildes.
- Búsqueda tolerante en el backend (sin mayúsculas, tildes ni «s»/«es» final): decisión 002-a; 006-a resuelta por
  002-a, 2026-12-08.
- Fechas en formato AAAA-MM-DD. Firmas exactas, docstrings y manejo de errores: `specs/006-agente-jarvis/plan.md`
  (006-d: 200 → JSON tal cual; 422 → `{"error": detail}` al modelo; otro código o red → 503).

## Instrucciones del sistema
```
Eres Jarvis, el asistente de una tienda en Colombia.
Responde en español, en máximo dos frases.
Para cualquier cifra usa una herramienta; nunca inventes datos.
Si no hay datos o la pregunta no es del negocio, dilo claramente.
Valores en pesos colombianos. Fecha de hoy: {fecha}.
Solo puedes consultar: no registras ventas ni modificas productos.
Escribe los valores con punto de miles, por ejemplo $86.400.
```
`{fecha}` con la fecha de Bogotá, calculada en cada petición: `martes 2026-12-08` (006-h). Las dos últimas líneas se
agregaron en la 006 (006-i).

## Código de referencia (`agent/app/`: `main.py`, `agent.py`, `tools.py`, `prompt.py`)
```python
@tool
async def ventas_del_dia() -> dict:
    """Total y número de ventas de hoy."""
    return await api_get("/api/summary/today")      # httpx + X-API-Key, 10 s

async def ask(question: str) -> dict:
    agent = create_agent(model=os.environ["LLM_MODEL"], tools=TOOLS,
                         system_prompt=build_prompt())   # fecha de Bogotá
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": question}]},
        {"recursion_limit": 10})
    return {"answer": result["messages"][-1].text,
            "tools_used": [m.name for m in result["messages"] if m.type == "tool"]}
```
Verificado el 2026-12-08 con langchain 1.5.2 / langchain-core 1.9.2: `create_agent(model, tools, *, system_prompt=...)`
acepta `"proveedor:modelo"`; `.text` es propiedad. Con `google_genai:` sin clave falla **al crear** el agente, por eso
se crea dentro de cada petición y dentro del `try` (todo error → 503). `tools_used` sin repetidos, en orden de uso.
Tiempo total 25 s (`asyncio.wait_for`), 10 s por llamada al backend.

## Contrato del servicio
```
POST /chat        X-API-Key: <clave>
{ "question": "¿cuánto hemos vendido hoy?" }        # 1 a 300 caracteres
200 → { "answer": "Hoy llevas $86.400 en 9 ventas.", "tools_used": ["ventas_del_dia"] }
401 clave · 422 pregunta inválida · 503 modelo o backend no disponible
401 → {"detail": "Falta la clave o es incorrecta"}
422 → {"detail": "Pregunta inválida: escribe entre 1 y 300 caracteres"}
503 → {"detail": "Jarvis no está disponible por ahora. Puedes seguir vendiendo con normalidad."}
GET /health → { "status": "ok" }
```
Cada pregunta es independiente (sin memoria). La redacción puede variar.

## Modelo (cambiar con `LLM_MODEL` y la clave; las herramientas no cambian)
| | Gemini (desarrollo) | Claude (presentación si hay saldo) |
|---|---|---|
| `LLM_MODEL` | `google_genai:gemini-3.1-flash-lite` | `anthropic:claude-haiku-5-5` |
| Clave | `GOOGLE_API_KEY` | `ANTHROPIC_API_KEY` |
| Nota | Nivel gratuito con cupo diario variable; en el nivel gratuito Google usa los datos | Pago por uso; requiere saldo en la Consola (el plan Pro no incluye la API) |

Cada pregunta con herramienta hace al menos 2 llamadas al modelo. Verificar nombres y precios antes de presentar.
Probar los dos modelos antes del día 9 (P13).

## Errores
Modelo sin saldo, sin cupo o caído → 503 con mensaje claro. Backend caído → 503, no inventa. Producto inexistente →
lo dice. Pregunta ajena → aclara su alcance.
