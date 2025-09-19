# Usa una imagen oficial de Nginx como base
FROM nginx:1.25.5-alpine

# Copia tu archivo de configuración completo y reemplaza el por defecto
# La ruta de destino es clave: debe ser /etc/nginx/nginx.conf
COPY nginx.conf /etc/nginx/nginx.conf

# Expone el puerto por defecto de Nginx
EXPOSE 80

# Comando para iniciar Nginx
CMD ["nginx", "-g", "daemon off;"]