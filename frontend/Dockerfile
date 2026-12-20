# Frontend image: build the Angular app, then serve it with nginx.

# --- stage 1: build ---------------------------------------------------------
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# --- stage 2: serve ---------------------------------------------------------
FROM nginx:stable-alpine
# The nginx image fills in ${BACKEND_UPSTREAM} when the container starts.
ENV NGINX_ENVSUBST_FILTER="^BACKEND_UPSTREAM$" \
    BACKEND_UPSTREAM="http://backend-php:80" \
    API_URL="/api"
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY docker/40-app-config.sh /docker-entrypoint.d/40-app-config.sh
RUN chmod +x /docker-entrypoint.d/40-app-config.sh
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=6 \
    CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
