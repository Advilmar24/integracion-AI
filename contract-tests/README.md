# Pruebas de contrato (caja negra)

Batería `pytest` + `httpx` que habla **solo HTTP** con el backend (`BASE_URL`) y usa SQL únicamente sobre la base
`pos_contract` para reiniciar datos y comprobar efectos. Sirve igual contra el FastAPI de referencia y contra Spring Boot.
Contrato: `specs/008-backend-springboot/plan.md` (inventario del contrato HTTP).

## Preparación (una vez)

```powershell
docker exec pos-db createdb -U postgres pos_contract
cd contract-tests
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Cómo se corre

Nunca las dos corridas (FastAPI y Spring) a la vez: comparten `pos_contract` y el puerto 8799 del notificador falso.

```powershell
# Terminal 1 — referencia FastAPI en 8010
cd referencia\backend-fastapi
$env:DATABASE_URL="postgresql://postgres:pos@localhost:5432/pos_contract"; $env:API_KEY="clave-contrato"
$env:NOTIFIER_URL="http://127.0.0.1:8799/"; $env:WEBHOOK_SECRET="secreto-contrato"; $env:CORS_ORIGINS="http://localhost:5173"
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8010

# Terminal 2 — la batería
cd contract-tests
$env:BASE_URL="http://127.0.0.1:8010"
$env:SEED_CMD=".venv\Scripts\python.exe seed.py --reset"; $env:SEED_CWD="..\referencia\backend-fastapi"
.venv\Scripts\python.exe -m pytest -q
```

Contra Spring: mismas variables en la terminal 1, luego
`cd backend ; mvn -q -DskipTests package ; java -jar target\pos-backend.jar --server.port=8020`; en la terminal 2
`$env:BASE_URL="http://127.0.0.1:8020"`, `$env:SEED_CMD="java -jar target\pos-backend.jar --seed --reset"`,
`$env:SEED_CWD="..\backend"`.

Sin `SEED_CMD`, `test_seed_command.py` se omite (la corrida completa exige que no haya omitidas).

## Variables (valores por defecto)

| Variable | Defecto |
|---|---|
| `BASE_URL` | `http://127.0.0.1:8010` |
| `API_KEY` | `clave-contrato` (debe ser la del servidor) |
| `WEBHOOK_SECRET` | `secreto-contrato` (debe ser el del servidor) |
| `NOTIFIER_PORT` | `8799` |
| `CONTRACT_DATABASE_URL` | `postgresql://postgres:pos@localhost:5432/pos_contract` (debe ser local y terminar en `_contract`) |
| `SEED_CMD`, `SEED_CWD` | sin definir |

## Notas

- Cada prueba reinicia la base por SQL (6 productos y 9 ventas de hoy, hora de Bogotá). No se congela el reloj.
- Una corrida completa tarda unos minutos (reinicio de datos por prueba y el caso «Worker lento», ~12 s).
- Diferencia detectada entre el plan y el FastAPI de referencia en el cuerpo de `POST /api/products`: con solo
  espacios y `application/json` FastAPI responde «el cuerpo no es un JSON válido» (el plan dice «debe ser un objeto
  JSON»), y con `Content-Type: text/plain` no lee el cuerpo (el plan dice que se lee igual). La batería no fija esos
  dos casos.
