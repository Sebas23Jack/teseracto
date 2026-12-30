FROM node:24-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends apksigner default-jre-headless && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN mkdir /data && chown node:node /data
COPY server.mjs ./
COPY public ./public
ENV DATA_DIR=/data HOST=0.0.0.0 PORT=8080
USER node
CMD ["node","server.mjs"]
