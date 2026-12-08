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
- **Decisión pendiente de la spec 002/006:** para no depender del modelo, el backend puede hacer la búsqueda tolerante
  (sin tildes y quitando la "s" final). Recomendado.
- Fechas en formato AAAA-MM-DD.

## Instrucciones del sistema
```
Eres Jarvis, el asistente de una tienda en Colombia.
Responde en español, en máximo dos frases.
Para cualquier cifra usa una herramienta; nunca inventes datos.
Si no hay datos o la pregunta no es del negocio, dilo claramente.
Valores en pesos colombianos. Fecha de hoy: {fecha}.
```
`{fecha}` con la fecha de Bogotá.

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
Verificar contra la documentación actual de LangChain (`create_agent`, `.text`) antes de implementar.

## Contrato del servicio
```
POST /chat        X-API-Key: <clave>
{ "question": "¿cuánto hemos vendido hoy?" }        # 1 a 300 caracteres
200 → { "answer": "Hoy llevas $86.400 en 9 ventas.", "tools_used": ["ventas_del_dia"] }
401 clave · 422 pregunta inválida · 503 modelo o backend no disponible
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
