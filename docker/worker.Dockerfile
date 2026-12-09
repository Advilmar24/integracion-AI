# Solo para correr el proyecto completo en local con docker compose (perfil "correo").
# En Cloudflare el Worker se publica con `npx wrangler deploy`, no con este archivo.
FROM node:22-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
EXPOSE 8787
# Los secretos llegan como variables de entorno desde docker compose y se pasan a wrangler en .dev.vars
CMD ["sh", "-c", "printf 'WEBHOOK_SECRET=%s\\nRESEND_API_KEY=%s\\nNOTIFY_TO=%s\\n' \"$WEBHOOK_SECRET\" \"$RESEND_API_KEY\" \"$NOTIFY_TO\" > .dev.vars && npx wrangler dev --ip 0.0.0.0 --port 8787"]
