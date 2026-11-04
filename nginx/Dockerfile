FROM node:20-alpine AS build
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
COPY frontend/shared ./shared
COPY frontend/shell ./shell
COPY frontend/mfe-catalog ./mfe-catalog
COPY frontend/mfe-tracker ./mfe-tracker
COPY frontend/mfe-insights ./mfe-insights
RUN npm ci
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/dist /usr/share/nginx/html
