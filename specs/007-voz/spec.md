# Feature Specification: Voz (opcional)

**Feature Branch**: `007-voz`

**Created**: 2026-12-07

**Status**: Aprobada el 2026-12-09

**Input**: User description: "Permitir hacer la pregunta a Jarvis por voz y escuchar la respuesta, conservando la
opción de escribir."

**Responsables**: B · **Depende de**: 006 desplegada

**Implementación**: 🟡 En curso (2026-12-09), solo en el frontend.

Excepción aprobada por el equipo el 2026-12-09: se implementa antes de desplegar 001 a 006 porque no cambia el backend ni el asistente, no agrega dependencias ni claves, y cabe en el tiempo de la entrega.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preguntar hablando (Priority: P1)

En la pantalla de Jarvis, el administrador pulsa el botón de micrófono, dice «¿Cuánto hemos vendido hoy?» y ve el
texto que entendió el sistema en el campo de la pregunta, que luego se envía a Jarvis como si lo hubiera escrito.

**Why this priority**: Es el objetivo de la spec; sin dictado no hay voz.

**Independent Test**: Desde la URL pública en un navegador compatible, se dicta la pregunta de ejemplo y se recibe la
misma respuesta que al escribirla ($86.400 en 9 ventas con los datos de prueba).

**Acceptance Scenarios**:

1. **Given** la pantalla de Jarvis abierta en un navegador compatible desde la URL pública, **When** se pulsa el botón
   de micrófono por primera vez, **Then** el navegador pide permiso para usar el micrófono.
2. **Given** el permiso concedido, **When** se pulsa el micrófono, **Then** el botón indica claramente que está
   escuchando (por ejemplo «Escuchando...») hasta que la persona deja de hablar o lo vuelve a pulsar.
3. **Given** que se dijo «¿Cuánto hemos vendido hoy?», **When** termina la escucha, **Then** el texto transcrito
   aparece visible en el campo de la pregunta.
4. **Given** el texto transcrito y los datos de prueba cargados, **When** se envía la pregunta, **Then** la respuesta
   dice $86.400 en 9 ventas con «Herramienta: ventas_del_dia» debajo, igual que si se hubiera escrito.
5. **Given** el reconocimiento configurado en español de Colombia, **When** se dictan las cuatro preguntas de ejemplo
   de la spec 006, **Then** la transcripción es lo bastante fiel para que Jarvis responda la consulta correcta.

---

### User Story 2 - Escuchar la respuesta (Priority: P2)

Cuando la pregunta se hizo por voz, el navegador lee en voz alta la respuesta de Jarvis en español, además de
mostrarla en pantalla.

**Why this priority**: Completa la experiencia por voz, pero la respuesta escrita ya cumple la función.

**Independent Test**: Se dicta una pregunta y se escucha la respuesta por los parlantes, en español.

**Acceptance Scenarios**:

1. **Given** una pregunta hecha por voz, **When** llega la respuesta, **Then** se muestra en el chat y se lee en voz
   alta en español.
2. **Given** una pregunta escrita, **When** llega la respuesta, **Then** solo se muestra en el chat, sin lectura en voz
   alta.
3. **Given** una respuesta que se está leyendo, **When** se pulsa de nuevo el micrófono o se envía otra pregunta,
   **Then** la lectura se detiene.
4. **Given** un mensaje de error o de «no disponible», **When** aparece, **Then** se muestra en pantalla (no es
   necesario leerlo).

---

### User Story 3 - Escribir siempre es posible (Priority: P1)

Si el navegador no tiene reconocimiento de voz, si la persona niega el permiso del micrófono o si el dictado falla, el
campo de texto y el botón «Enviar» siguen funcionando como en la spec 006.

**Why this priority**: La voz es un extra; nunca puede romper el chat ni la demostración.

**Independent Test**: Se niega el permiso del micrófono y se hace la pregunta escribiéndola; la respuesta llega
normalmente.

**Acceptance Scenarios**:

1. **Given** un navegador sin reconocimiento de voz, **When** se abre la pantalla de Jarvis, **Then** el botón de
   micrófono no aparece o aparece deshabilitado con el aviso «La voz no está disponible en este navegador; escribe tu
   pregunta», y el campo de texto funciona.
2. **Given** que la persona niega el permiso del micrófono, **When** pulsa el micrófono, **Then** ve un mensaje en
   español que explica que debe permitir el micrófono o escribir la pregunta, y el campo de texto sigue disponible.
3. **Given** que el dictado no entiende nada o falla (sin sonido, sin conexión, error del reconocimiento), **When**
   termina la escucha, **Then** se muestra un mensaje breve en español y el campo de texto queda listo para escribir.
4. **Given** una transcripción con errores, **When** aparece en el campo, **Then** la persona puede corregirla a mano
   antes de enviarla.

### Edge Cases

- La página se abre por una dirección sin conexión segura: el navegador no permite el micrófono; se aplica la historia
  3 (la URL pública es segura).
- La transcripción supera 300 caracteres: se recorta o se avisa, igual que el límite del campo escrito de la spec 006.
- La persona habla mientras Jarvis está «Pensando...»: el micrófono está deshabilitado hasta que llega la respuesta.
- El navegador no tiene voz en español para leer: la respuesta se muestra en pantalla sin lectura y sin error.
- Silencio prolongado: la escucha se detiene sola y el botón vuelve a su estado normal.
- Pulsar el micrófono dos veces seguidas: la segunda pulsación detiene la escucha, no abre otra.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: La pantalla de Jarvis MUST mostrar un botón de micrófono junto al campo de la pregunta en los navegadores
  compatibles.
- **FR-002**: El dictado MUST usar el reconocimiento de voz del navegador en español de Colombia (es-CO).
- **FR-003**: El texto transcrito MUST quedar visible y editable en el campo de la pregunta.
- **FR-004**: La pregunta dictada MUST enviarse a Jarvis por el mismo camino que la escrita (mismo servicio, mismo
  límite de 1 a 300 caracteres, mismas consultas y misma presentación de «Herramienta: ...»).
  Decisión (2026-12-09): la pregunta dictada se envía sola al terminar de hablar; el texto queda visible en el chat como
  si se hubiera escrito.
- **FR-005**: El botón de micrófono MUST indicar visiblemente cuándo está escuchando y permitir detener la escucha.
- **FR-006**: Si la pregunta se hizo por voz, la respuesta MUST leerse en voz alta en español con la síntesis de voz
  del navegador, además de mostrarse en pantalla; una nueva pregunta o pulsación del micrófono MUST detener la lectura.
- **FR-007**: El campo de texto y el botón «Enviar» MUST estar siempre disponibles, con o sin voz.
- **FR-008**: Si el navegador no es compatible, se niega el permiso o el dictado falla, el sistema MUST mostrar un
  mensaje en español y no bloquear el chat.
- **FR-009**: La voz MUST funcionar desde la URL pública de la aplicación en Chrome o Edge de escritorio.
- **FR-010**: Esta spec MUST NOT cambiar el servicio del asistente ni el backend: todo ocurre en la pantalla del
  navegador, y la voz no se graba ni se guarda.
  *Excepción aprobada (2026-12-09): se añade la ruta POST /voz al servicio del asistente para la voz de Gemini; el
  backend no cambia y el audio no se guarda.*

### Key Entities

No aplica: la voz no crea ni guarda datos. La transcripción es solo el texto de la pregunta de la spec 006.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: En Chrome o Edge desde la URL pública, al menos 3 de las 4 preguntas de ejemplo de la spec 006 dichas en
  voz normal producen la respuesta correcta al primer intento.
- **SC-002**: Con el permiso del micrófono negado, la pregunta escrita se responde normalmente en el 100 % de los
  intentos.
- **SC-003**: La respuesta a una pregunta dictada empieza a escucharse en menos de 2 segundos después de aparecer en
  pantalla.
- **SC-004**: La spec 006 sigue cumpliendo todos sus criterios (P11 a P13) después de agregar la voz.

## Assumptions

- La spec 006 está desplegada y cumple sus criterios; esta spec solo agrega voz a su pantalla.
- Navegadores compatibles: Chrome y Edge de escritorio. En otros (por ejemplo Firefox) se aplica la historia 3.
- El reconocimiento de voz del navegador puede enviar el audio a un servicio del fabricante del navegador; es aceptable
  para una demostración académica con datos ficticios.
- La presentación se hace en un equipo con micrófono y parlantes funcionando; se prueba el día anterior.
- Si al cierre del lunes 7 de diciembre las specs 001 a 006 no están desplegadas, esta spec se cancela y la pantalla
  de Jarvis queda solo con texto.

## Decisiones de implementación (2026-12-09)

- Dictado con el reconocimiento de voz del navegador en es-CO; se envía solo al terminar de hablar.
- Lectura con la síntesis de voz del navegador: voz en español grave y pausada (tono 0,82, velocidad 0,96), con
  preferencia por voces masculinas del sistema.
- Selector «Voz de Jarvis» con las voces en español del equipo; la elección se guarda solo como el nombre de la voz en
  el navegador (no es un dato sensible).
- No se imita la voz de ninguna persona real ni de ningún personaje: el estilo «mayordomo» se logra con tono y
  velocidad.
- Botones «Escuchar» por respuesta y «Silenciar» mientras habla; el orbe de la pantalla refleja escuchando, pensando y
  hablando.
- Archivos: frontend/src/hooks/useVoice.js y frontend/src/components/JarvisChat.jsx.
- La lectura en voz alta usa Gemini TTS (modelo gemini-3.8-flash-tts, voz prebuilt «Charon», elegida por el
  equipo) mediante la ruta POST /voz del agente (agent/app/tts.py), que devuelve el audio WAV sin guardarlo.
- La clave GOOGLE_API_KEY queda solo en el servidor del agente; el navegador nunca la recibe.
- Si la voz de Gemini falla o tarda (503 de POST /voz), el navegador usa su propia voz como respaldo.
- Cambio (2026-12-09, tarde): Gemini TTS falló por ratos (peticiones colgadas en varios modelos). Por decisión del equipo,
  la voz por defecto vuelve a ser la del navegador (voces de Microsoft en Windows/Edge) y «Charon · Gemini
  (experimental)» queda como opción manual en el selector. Si Gemini no entrega audio en 6 s, se usa la voz del
  navegador. Los montos se leen en pesos en palabras («ciento quince mil ochocientos pesos») con ambas voces.
- Reversión (2026-12-09): por decisión del equipo se retiró por completo la voz de Gemini (rutas POST /voz y
  /voz/stream, app/tts.py, sus pruebas y la dependencia google-genai explícita). La lectura usa solo la síntesis de voz
  del navegador, como en el diseño original de esta spec; FR-010 vuelve a cumplirse sin excepción (el asistente no
  cambia). Se conserva la lectura de montos en pesos en palabras.
