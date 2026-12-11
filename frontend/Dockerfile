FROM node:24-alpine AS base
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM base AS dev
RUN apk add --no-cache git make \
    && git config --system --add safe.directory /repo
COPY . .
EXPOSE 5173
CMD ["make", "dev"]

FROM base AS build
ARG VITE_API_URL=http://localhost:8000
ARG VITE_API_MOCKS=false
ARG VITE_DEMO_CONTENT=false
ARG VITE_SIMULATED_PROCESSING=false
ENV VITE_API_URL=$VITE_API_URL \
    VITE_API_MOCKS=$VITE_API_MOCKS \
    VITE_DEMO_CONTENT=$VITE_DEMO_CONTENT \
    VITE_SIMULATED_PROCESSING=$VITE_SIMULATED_PROCESSING
COPY . .
RUN npm run build

FROM nginx:1.27-alpine AS prod
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 8080
