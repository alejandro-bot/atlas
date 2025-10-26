import mysql.connector
from mysql.connector import Error
import pandas as pd
import json
import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def load_config(config_path):
    """Cargar configuración desde archivo JSON"""
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Archivo de configuración no encontrado: {config_path}")
        raise
    except json.JSONDecodeError:
        print("Error al parsear el archivo de configuración JSON")
        raise

def connect_to_database(db_config):
    """Conectar a la base de datos"""
    try:
        connection = mysql.connector.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_config['database'],
            charset=db_config['charset']
        )
        if connection.is_connected():
            print(f"Conectado a la base de datos: {db_config['database']}")
            return connection
    except Error as e:
        print(f"Error conectando a la base de datos: {e}")
        raise
    return None

def generate_ventas_por_categoria(connection):
    """Generar archivo CSV de ventas por categoría"""
    query = """
        SELECT 
            categoria,
            total_ventas,
            numero_ventas,
            promedio_venta,
            ROUND((total_ventas / (SELECT SUM(total_ventas) FROM summary_ventas_categoria)) * 100, 2) as porcentaje_total
        FROM summary_ventas_categoria
        ORDER BY total_ventas DESC
    """
    
    df = pd.read_sql(query, connection)
    df.to_csv('ventas_por_categoria.csv', index=False, encoding='utf-8')
    print("✅ Archivo 'ventas_por_categoria.csv' generado")
    return df

def generate_ventas_por_mes_categoria(connection):
    """Generar archivo CSV de ventas por mes y categoría"""
    query = """
        SELECT 
            p.categoria,
            f.año_venta as año,
            f.mes_venta as mes,
            CASE f.mes_venta
                WHEN 1 THEN 'Enero'
                WHEN 2 THEN 'Febrero'
                WHEN 3 THEN 'Marzo'
                WHEN 4 THEN 'Abril'
                WHEN 5 THEN 'Mayo'
                WHEN 6 THEN 'Junio'
                WHEN 7 THEN 'Julio'
                WHEN 8 THEN 'Agosto'
                WHEN 9 THEN 'Septiembre'
                WHEN 10 THEN 'Octubre'
                WHEN 11 THEN 'Noviembre'
                WHEN 12 THEN 'Diciembre'
            END as nombre_mes,
            SUM(f.total) as total_ventas,
            COUNT(f.id) as numero_ventas,
            AVG(f.total) as promedio_venta
        FROM fact_ventas f
        JOIN dim_productos p ON f.producto_id = p.id
        GROUP BY p.categoria, f.año_venta, f.mes_venta
        ORDER BY f.año_venta, f.mes_venta, p.categoria
    """
    
    df = pd.read_sql(query, connection)
    df.to_csv('ventas_por_mes_categoria.csv', index=False, encoding='utf-8')
    print("✅ Archivo 'ventas_por_mes_categoria.csv' generado")
    return df

def generate_top_clientes(connection):
    """Generar archivo CSV de TOP clientes"""
    query = """
        SELECT 
            c.nombre as nombre_cliente,
            c.ciudad,
            c.region,
            SUM(f.total) as total_compras,
            COUNT(f.id) as numero_compras,
            MAX(f.fecha_venta) as ultima_compra,
            AVG(f.total) as promedio_compra,
            ROW_NUMBER() OVER (ORDER BY SUM(f.total) DESC) as ranking
        FROM dim_clientes c
        JOIN fact_ventas f ON c.id = f.cliente_id
        GROUP BY c.id, c.nombre, c.ciudad, c.region
        ORDER BY total_compras DESC
        LIMIT 10
    """
    
    df = pd.read_sql(query, connection)
    df.to_csv('top_clientes.csv', index=False, encoding='utf-8')
    print("✅ Archivo 'top_clientes.csv' generado")
    return df



def main():
    """Función principal"""
    try:
        # Cargar configuración
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'database_config.json')
        config = load_config(config_path)
        
        # Conectar a la base de datos
        connection = connect_to_database(config['target_database'])
        
        print("📊 Generando archivos CSV para Power BI...")
        print("=" * 50)
        
        # Cambiar al directorio de dashboard
        os.chdir(os.path.dirname(__file__))
        
        # Generar archivos CSV
        generate_ventas_por_categoria(connection)
        generate_ventas_por_mes_categoria(connection)
        generate_top_clientes(connection)
        
    except Exception as e:
        print(f"❌ Error generando archivos CSV: {e}")
    finally:
        if connection and connection.is_connected():
            connection.close()

if __name__ == "__main__":
    main()
