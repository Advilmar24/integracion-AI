# Solo para correr el proyecto completo en local con docker compose.
# En Vercel el frontend NO usa este archivo.
FROM node:22-slim AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Solo URL (las ve el navegador, por eso apuntan a localhost y no a los nombres de Docker)
ARG VITE_API_URL=http://localhost:8000
ARG VITE_AGENT_URL=http://localhost:8001
ENV VITE_API_URL=$VITE_API_URL VITE_AGENT_URL=$VITE_AGENT_URL
RUN npm run build

FROM nginx:1.29-alpine
COPY --from=build /src/dist /usr/share/nginx/html
# Igual que vercel.json: cualquier ruta (/vender, /jarvis...) sirve index.html
RUN printf 'server {\n  listen 80;\n  root /usr/share/nginx/html;\n  location / { try_files $uri /index.html; }\n}\n' > /etc/nginx/conf.d/default.conf
EXPOSE 80
