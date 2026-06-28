FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_API_BASE
ARG VITE_DEMO_MODE
ENV VITE_API_BASE=$VITE_API_BASE
ENV VITE_DEMO_MODE=$VITE_DEMO_MODE
RUN npm run build

FROM lipanski/docker-static-website:latest
COPY --from=build /app/build .
