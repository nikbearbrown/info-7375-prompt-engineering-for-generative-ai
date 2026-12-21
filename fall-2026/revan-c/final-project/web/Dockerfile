# Reminx web (M6). Build static files with Node, serve them with Caddy.
# No Node process runs in production. NEXT_PUBLIC_API_URL is read at build
# time (Railway passes service variables as build arguments); it is not a secret.
FROM node:26-alpine AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG NEXT_PUBLIC_API_URL
RUN test -n "$NEXT_PUBLIC_API_URL" || (echo "NEXT_PUBLIC_API_URL is not set" >&2; exit 1)
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build

FROM caddy:2-alpine
# Caddy needs no state here (no admin API, no certificates: Railway ends TLS).
ENV XDG_CONFIG_HOME=/tmp/caddy-config XDG_DATA_HOME=/tmp/caddy-data PORT=8080
ARG NEXT_PUBLIC_API_URL
ENV API_ORIGIN=$NEXT_PUBLIC_API_URL
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/out /srv
RUN adduser -D -H -u 10001 web
USER web
EXPOSE 8080
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
