# Imagen del frontend Astro — EMC Producciones
FROM node:22-alpine

WORKDIR /app

# Dependencias primero (mejor caché de capas)
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Build de producción
RUN npm run build

EXPOSE 4321

CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "4321"]
