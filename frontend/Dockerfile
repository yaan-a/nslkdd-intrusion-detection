# Frontend image: build the Angular app, then serve it with nginx.
# nginx also forwards /api/* to the backend container, so the browser talks to
# one origin and the app's relative "/api/..." calls work without CORS.

# --- stage 1: build ---------------------------------------------------------
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# --- stage 2: serve ---------------------------------------------------------
FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 80
