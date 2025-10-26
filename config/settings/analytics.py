# ---------------------------- #
#  CONFIGURACIÓN ANALÍTICA   #
# ---------------------------- #

from .production import *

# Conexión a Data Warehouse
DATABASES['analytics'] = {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': os.getenv('ANALYTICS_DB_NAME'),
    'USER': os.getenv('ANALYTICS_DB_USER'),
    'PASSWORD': os.getenv('ANALYTICS_DB_PASSWORD'),
    'HOST': os.getenv('ANALYTICS_DB_HOST'),
    'PORT': os.getenv('ANALYTICS_DB_PORT', '5432'),
}

# Apache Spark configuración
SPARK_CONF = {
    'spark.app.name': 'MySound Analytics',
    'spark.master': os.getenv('SPARK_MASTER_URL'),
    'spark.executor.memory': '4g',
    'spark.driver.memory': '2g',
    'spark.sql.warehouse.dir': os.getenv('SPARK_WAREHOUSE_DIR'),
}

# Apache Airflow configuración
AIRFLOW_CONF = {
    'core': {
        'dags_folder': '/opt/airflow/dags',
        'load_examples': False,
        'executor': 'CeleryExecutor',
    },
    'api': {
        'auth_backend': 'airflow.api.auth.backend.basic_auth',
    },
}

# BigQuery configuración
BIGQUERY_CONF = {
    'project_id': os.getenv('BIGQUERY_PROJECT_ID'),
    'dataset_id': os.getenv('BIGQUERY_DATASET_ID'),
    'credentials_path': os.getenv('GOOGLE_APPLICATION_CREDENTIALS'),
}

# Kafka configuración
KAFKA_CONF = {
    'bootstrap_servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS').split(','),
    'security_protocol': 'SASL_SSL',
    'sasl_mechanism': 'PLAIN',
    'sasl_plain_username': os.getenv('KAFKA_USERNAME'),
    'sasl_plain_password': os.getenv('KAFKA_PASSWORD'),
}

# Elasticsearch para búsqueda y análisis
ELASTICSEARCH_DSL = {
    'default': {
        'hosts': os.getenv('ELASTICSEARCH_HOSTS').split(','),
        'http_auth': (
            os.getenv('ELASTICSEARCH_USER'),
            os.getenv('ELASTICSEARCH_PASSWORD')
        ),
    }
}

# Configuración de exportación de logs
LOGGING['handlers']['analytics'] = {
    'level': 'INFO',
    'class': 'logging.handlers.RotatingFileHandler',
    'filename': '/var/log/mysound/analytics.log',
    'maxBytes': 1024 * 1024 * 100,  # 100 MB
    'backupCount': 20,
    'formatter': 'verbose',
}

LOGGING['loggers']['analytics'] = {
    'handlers': ['analytics', 'sentry'],
    'level': 'INFO',
    'propagate': True,
}

# Métricas y monitoreo
PROMETHEUS_CONF = {
    'endpoint': '/metrics',
    'buckets': (0.1, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0),
}

GRAFANA_CONF = {
    'api_url': os.getenv('GRAFANA_API_URL'),
    'api_key': os.getenv('GRAFANA_API_KEY'),
}

# Data Lake configuración
DATA_LAKE_CONF = {
    'raw_zone': f"s3://{os.getenv('DATA_LAKE_BUCKET')}/raw/",
    'processed_zone': f"s3://{os.getenv('DATA_LAKE_BUCKET')}/processed/",
    'curated_zone': f"s3://{os.getenv('DATA_LAKE_BUCKET')}/curated/",
}

print("📊 Cargando configuración de ANALÍTICA (analytics.py)")
