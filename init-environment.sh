#!/bin/zsh

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "${YELLOW}Iniciando verificación de configuración...${NC}"

# Verificar directorios necesarios
directories=(
    "config/nginx/production"
    "config/nginx/staging"
    "config/nginx/ssl"
    "config/postgres"
    "config/redis"
    "config/prometheus"
    "secrets"
    "static"
    "media"
    "logs"
)

for dir in "${directories[@]}"; do
    if [ ! -d "$dir" ]; then
        echo "${YELLOW}Creando directorio $dir${NC}"
        mkdir -p "$dir"
    fi
done

# Verificar secrets
secrets=(
    "django_secret.txt"
    "db_password.txt"
    "db_replica_password.txt"
    "redis_password.txt"
    "elastic_password.txt"
    "grafana_password.txt"
    "aws_access_key.txt"
    "aws_secret_key.txt"
)

for secret in "${secrets[@]}"; do
    if [ ! -f "secrets/$secret" ]; then
        echo "${RED}ERROR: Falta el archivo secret: $secret${NC}"
        echo "${YELLOW}Creando archivo de ejemplo (CAMBIAR EN PRODUCCIÓN)${NC}"
        echo "change-this-in-production-$(date +%s)" > "secrets/$secret"
    fi
done

# Verificar archivos de configuración
config_files=(
    "config/postgres/postgresql.conf"
    "config/postgres/analytics.conf"
    "config/redis/master.conf"
    "config/redis/replica.conf"
    "config/redis/users.acl"
    "config/prometheus/prometheus.yml"
)

for config in "${config_files[@]}"; do
    if [ ! -f "$config" ]; then
        echo "${RED}ERROR: Falta archivo de configuración: $config${NC}"
    fi
done

# Verificar permisos de los directorios
echo "${YELLOW}Configurando permisos...${NC}"
chmod 600 secrets/*
chmod 755 config/nginx/ssl
chmod 755 static media

# Verificar docker-compose files
compose_files=(
    "docker-compose.yml"
    "docker-compose.override.yml"
    "docker-compose.staging.yml"
    "docker-compose.prod.yml"
    "docker-compose.analytics.yml"
)

for compose in "${compose_files[@]}"; do
    if [ ! -f "$compose" ]; then
        echo "${RED}ERROR: Falta archivo docker-compose: $compose${NC}"
    fi
done

# Verificar Dockerfiles
docker_files=(
    "Dockerfile"
    "Dockerfile.dev"
    "Dockerfile.prod"
)

for dockerfile in "${docker_files[@]}"; do
    if [ ! -f "$dockerfile" ]; then
        echo "${RED}ERROR: Falta Dockerfile: $dockerfile${NC}"
    fi
done

echo "${GREEN}Verificación completada${NC}"

# Mostrar instrucciones de uso
echo """
${YELLOW}Instrucciones de uso:${NC}

1. Desarrollo local:
   docker compose up

2. Staging:
   docker compose -f docker-compose.yml -f docker-compose.staging.yml up -d

3. Producción:
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

4. Analítica:
   docker compose -f docker-compose.yml -f docker-compose.analytics.yml up -d

${RED}IMPORTANTE:${NC} Asegúrate de cambiar todos los valores en /secrets antes de desplegar en producción.
"""
