#!/usr/bin/env python3
"""
Proceso ETL para la prueba técnica
Extrae datos de la base de datos fuente y los carga en la base de datos de analytics
"""

import json
import logging
import mysql.connector
from mysql.connector import Error
import pandas as pd
from datetime import datetime
import os
import sys

# Agregar el directorio padre al path para importar config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class ETLProcess:
    def __init__(self, config_path):
        """Inicializar el proceso ETL con configuración"""
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.source_conn = None
        self.target_conn = None
        
    def load_config(self, config_path):
        """Cargar configuración desde archivo JSON"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            logging.error(f"Archivo de configuración no encontrado: {config_path}")
            raise
        except json.JSONDecodeError:
            logging.error("Error al parsear el archivo de configuración JSON")
            raise
    
    def setup_logging(self):
        """Configurar logging"""
        log_level = getattr(logging, self.config['etl_settings']['log_level'])
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('etl.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def connect_to_database(self, db_config):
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
                self.logger.info(f"Conectado a la base de datos: {db_config['database']}")
                return connection
        except Error as e:
            self.logger.error(f"Error conectando a la base de datos: {e}")
            raise
        return None
    
    def create_target_database(self):
        """Crear la base de datos de destino si no existe"""
        try:
            # Conectar sin especificar base de datos
            temp_config = self.config['target_database'].copy()
            temp_config.pop('database')
            
            temp_conn = mysql.connector.connect(**temp_config)
            cursor = temp_conn.cursor()
            
            # Crear base de datos
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.config['target_database']['database']}")
            self.logger.info(f"Base de datos {self.config['target_database']['database']} creada/verificada")
            
            cursor.close()
            temp_conn.close()
            
        except Error as e:
            self.logger.error(f"Error creando base de datos destino: {e}")
            raise
    
    def create_target_tables(self):
        """Crear tablas en la base de datos de destino"""
        try:
            cursor = self.target_conn.cursor()
            
            # Tabla de clientes con campos adicionales para analytics
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dim_clientes (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nombre VARCHAR(100) NOT NULL,
                    ciudad VARCHAR(50) NOT NULL,
                    fecha_registro DATE NOT NULL,
                    region VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            
            # Tabla de productos con campos adicionales
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dim_productos (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    categoria VARCHAR(50) NOT NULL,
                    precio DECIMAL(10,2) NOT NULL,
                    rango_precio VARCHAR(20),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            
            # Tabla de hechos de ventas
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fact_ventas (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    cliente_id INT NOT NULL,
                    producto_id INT NOT NULL,
                    fecha_venta DATE NOT NULL,
                    cantidad INT NOT NULL,
                    total DECIMAL(10,2) NOT NULL,
                    mes_venta INT,
                    año_venta INT,
                    trimestre_venta INT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (cliente_id) REFERENCES dim_clientes(id),
                    FOREIGN KEY (producto_id) REFERENCES dim_productos(id)
                )
            """)
            
            # Tabla de resumen por categoría (para el API)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS summary_ventas_categoria (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    categoria VARCHAR(50) NOT NULL,
                    total_ventas DECIMAL(15,2) NOT NULL,
                    numero_ventas INT NOT NULL,
                    promedio_venta DECIMAL(10,2) NOT NULL,
                    ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_categoria (categoria)
                )
            """)
            
            self.target_conn.commit()
            cursor.close()
            self.logger.info("Tablas de destino creadas exitosamente")
            
        except Error as e:
            self.logger.error(f"Error creando tablas destino: {e}")
            raise
    
    def extract_data(self):
        """Extraer datos de la base de datos fuente"""
        try:
            cursor = self.source_conn.cursor()
            
            # Extraer clientes
            clientes_query = "SELECT id_cliente, nombre, ciudad, fecha_registro FROM clientes"
            clientes_df = pd.read_sql(clientes_query, self.source_conn)
            
            # Extraer productos
            productos_query = "SELECT id_producto, categoria, precio FROM productos"
            productos_df = pd.read_sql(productos_query, self.source_conn)
            
            # Extraer ventas
            ventas_query = """
                SELECT v.id_venta, v.id_cliente, v.id_producto, v.fecha_venta, 
                       v.cantidad
                FROM ventas v
            """
            ventas_df = pd.read_sql(ventas_query, self.source_conn)
            
            cursor.close()
            
            self.logger.info(f"Datos extraídos - Clientes: {len(clientes_df)}, Productos: {len(productos_df)}, Ventas: {len(ventas_df)}")
            
            return clientes_df, productos_df, ventas_df
            
        except Error as e:
            self.logger.error(f"Error extrayendo datos: {e}")
            raise
    
    def transform_data(self, clientes_df, productos_df, ventas_df):
        """Transformar datos para analytics"""
        try:
            # Transformar clientes - agregar región
            def asignar_region(ciudad):
                regiones = {
                    'Bogotá': 'Centro',
                    'Medellín': 'Antioquia',
                    'Cali': 'Valle del Cauca',
                    'Barranquilla': 'Caribe'
                }
                return regiones.get(ciudad, 'Otra')
            
            clientes_df['region'] = clientes_df['ciudad'].apply(asignar_region)
            
            # Transformar productos - agregar rango de precio
            def asignar_rango_precio(precio):
                if precio < 300:
                    return 'Bajo'
                elif precio < 1000:
                    return 'Medio'
                else:
                    return 'Alto'
            
            productos_df['rango_precio'] = productos_df['precio'].apply(asignar_rango_precio)
            
            # Transformar ventas - agregar campos de tiempo y calcular total
            ventas_df['mes_venta'] = pd.to_datetime(ventas_df['fecha_venta']).dt.month
            ventas_df['año_venta'] = pd.to_datetime(ventas_df['fecha_venta']).dt.year
            ventas_df['trimestre_venta'] = pd.to_datetime(ventas_df['fecha_venta']).dt.quarter
            
            # Calcular total de venta (cantidad * precio)
            ventas_df = ventas_df.merge(productos_df[['id_producto', 'precio']], 
                                      left_on='id_producto', right_on='id_producto', how='left')
            ventas_df['total'] = ventas_df['cantidad'] * ventas_df['precio']
            
            self.logger.info("Datos transformados exitosamente")
            
            return clientes_df, productos_df, ventas_df
            
        except Exception as e:
            self.logger.error(f"Error transformando datos: {e}")
            raise
    
    def load_data(self, clientes_df, productos_df, ventas_df):
        """Cargar datos en la base de datos de destino"""
        try:
            cursor = self.target_conn.cursor()
            
            # Limpiar tablas existentes
            cursor.execute("DELETE FROM fact_ventas")
            cursor.execute("DELETE FROM dim_productos")
            cursor.execute("DELETE FROM dim_clientes")
            
            # Cargar clientes
            for _, row in clientes_df.iterrows():
                cursor.execute("""
                    INSERT INTO dim_clientes (id, nombre, ciudad, fecha_registro, region)
                    VALUES (%s, %s, %s, %s, %s)
                """, (row['id_cliente'], row['nombre'], row['ciudad'], row['fecha_registro'], row['region']))
            
            # Cargar productos
            for _, row in productos_df.iterrows():
                cursor.execute("""
                    INSERT INTO dim_productos (id, categoria, precio, rango_precio)
                    VALUES (%s, %s, %s, %s)
                """, (row['id_producto'], row['categoria'], row['precio'], row['rango_precio']))
            
            # Cargar ventas
            for _, row in ventas_df.iterrows():
                cursor.execute("""
                    INSERT INTO fact_ventas (id, cliente_id, producto_id, fecha_venta, 
                                           cantidad, total, mes_venta, año_venta, trimestre_venta)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (row['id_venta'], row['id_cliente'], row['id_producto'], row['fecha_venta'],
                      row['cantidad'], row['total'], row['mes_venta'], row['año_venta'], row['trimestre_venta']))
            
            # Crear resumen de ventas por categoría
            self.create_sales_summary()
            
            self.target_conn.commit()
            cursor.close()
            
            self.logger.info("Datos cargados exitosamente en la base de datos de destino")
            
        except Error as e:
            self.logger.error(f"Error cargando datos: {e}")
            raise
    
    def create_sales_summary(self):
        """Crear resumen de ventas por categoría para el API"""
        try:
            cursor = self.target_conn.cursor()
            
            # Limpiar tabla de resumen
            cursor.execute("DELETE FROM summary_ventas_categoria")
            
            # Crear resumen
            cursor.execute("""
                INSERT INTO summary_ventas_categoria (categoria, total_ventas, numero_ventas, promedio_venta)
                SELECT 
                    p.categoria,
                    SUM(f.total) as total_ventas,
                    COUNT(f.id) as numero_ventas,
                    AVG(f.total) as promedio_venta
                FROM fact_ventas f
                JOIN dim_productos p ON f.producto_id = p.id
                GROUP BY p.categoria
            """)
            
            self.logger.info("Resumen de ventas por categoría creado")
            
        except Error as e:
            self.logger.error(f"Error creando resumen de ventas: {e}")
            raise
    
    def run_etl(self):
        """Ejecutar el proceso ETL completo"""
        try:
            self.logger.info("Iniciando proceso ETL")
            
            # Crear base de datos de destino
            self.create_target_database()
            
            # Conectar a las bases de datos
            self.source_conn = self.connect_to_database(self.config['source_database'])
            self.target_conn = self.connect_to_database(self.config['target_database'])
            
            # Crear tablas de destino
            self.create_target_tables()
            
            # Extraer datos
            clientes_df, productos_df, ventas_df = self.extract_data()
            
            # Transformar datos
            clientes_df, productos_df, ventas_df = self.transform_data(clientes_df, productos_df, ventas_df)
            
            # Cargar datos
            self.load_data(clientes_df, productos_df, ventas_df)
            
            self.logger.info("Proceso ETL completado exitosamente")
            
        except Exception as e:
            self.logger.error(f"Error en el proceso ETL: {e}")
            raise
        finally:
            # Cerrar conexiones
            if self.source_conn and self.source_conn.is_connected():
                self.source_conn.close()
            if self.target_conn and self.target_conn.is_connected():
                self.target_conn.close()

def main():
    """Función principal"""
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'database_config.json')
    etl = ETLProcess(config_path)
    etl.run_etl()

if __name__ == "__main__":
    main()
