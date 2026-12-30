FROM node:24-bookworm-slim
WORKDIR /app
COPY index.html ./
COPY portal/public/ ./portal/public/
COPY portal/pages/*.js ./portal/pages/
COPY portal/server.mjs ./portal/
ENV HOST=0.0.0.0 PORT=8080
USER node
CMD ["node","portal/server.mjs"]
