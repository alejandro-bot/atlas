# Prueba Técnica - Ingeniero de Desarrollo de Software

## Entregables

### 1. Base de Datos
- `database/schema.sql` - Estructura de tablas y datos
- `database/queries.sql` - Consultas SQL requeridas

### 2. ETL
- `etl/etl_process.py` - Proceso ETL en Python
- `config/database_config.json` - Configuración de conexiones

### 3. API
- `api/app.py` - API REST con Flask
- `api/test_api.py` - Script de pruebas

### 4. Dashboard
- `dashboard/powerbi_instructions.md` - Instrucciones para Power BI
- `dashboard/generate_csv_data.py` - Generador de archivos CSV
- Archivos CSV generados automáticamente

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

1. Crear base de datos:
```bash
mysql -u root < database/schema.sql
```

2. Ejecutar ETL:
```bash
python etl/etl_process.py
```

3. Iniciar API:
```bash
python api/app.py
```

4. Generar datos para Power BI:
```bash
python dashboard/generate_csv_data.py
```

## Endpoints de la API

- `GET /api/ventas/categoria` - Ventas por categoría (principal)
- `GET /api/ventas/detalle` - Ventas detalladas por mes
- `GET /api/clientes/top` - TOP 5 clientes


## Activar entorno virtual e iniciar API ##

## source venv/bin/activate && python api/app.py ##

## encender mysql por brew ##

## brew services start mysql ##

## para ejecutar el etl primero abrir consola ##

## source venv/bin/activate ##

## despues en la consola correr ##

## python etl/etl_process.py ##