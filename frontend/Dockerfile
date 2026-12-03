# Stage 1: build the static files
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
# Empty = same origin (the nginx gateway forwards /api), so one image works on any domain.
# Vite bakes this into the JavaScript at build time.
ARG VITE_API_URL=""
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# Stage 2: nginx serves the files and acts as the gateway. No Node, no source code.
FROM nginx:1.27-alpine
ENV NGINX_RESOLVER=127.0.0.11 BACKEND_UPSTREAM=http://backend:8000
ENV API_ORIGIN="" WS_API_ORIGIN=""
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
