from flask import Flask, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import json
import os
import sys
import logging
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, config_path):
        self.config = self.load_config(config_path)
        self.connection = None
    
    def load_config(self, config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            logger.error(f"Archivo de configuración no encontrado: {config_path}")
            raise
        except json.JSONDecodeError:
            logger.error("Error al parsear el archivo de configuración JSON")
            raise
    
    def get_connection(self):
        try:
            if not self.connection or not self.connection.is_connected():
                self.connection = mysql.connector.connect(
                    host=self.config['target_database']['host'],
                    port=self.config['target_database']['port'],
                    user=self.config['target_database']['user'],
                    password=self.config['target_database']['password'],
                    database=self.config['target_database']['database'],
                    charset=self.config['target_database']['charset']
                )
            return self.connection
        except Error as e:
            logger.error(f"Error conectando a la base de datos: {e}")
            raise
    
    def close_connection(self):
        if self.connection and self.connection.is_connected():
            self.connection.close()

config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'database_config.json')
db_manager = DatabaseManager(config_path)

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'message': 'API funcionando correctamente'
    })

@app.route('/api/ventas/categoria', methods=['GET'])
def get_ventas_por_categoria():
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
            SELECT 
                categoria,
                total_ventas,
                numero_ventas,
                promedio_venta,
                ultima_actualizacion
            FROM summary_ventas_categoria
            ORDER BY total_ventas DESC
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        ventas_por_categoria = []
        total_general = 0
        
        for row in results:
            ventas_por_categoria.append({
                'categoria': row['categoria'],
                'total_ventas': float(row['total_ventas']),
                'numero_ventas': row['numero_ventas'],
                'promedio_venta': float(row['promedio_venta']),
                'ultima_actualizacion': row['ultima_actualizacion'].isoformat() if row['ultima_actualizacion'] else None
            })
            total_general += float(row['total_ventas'])
        
        response = {
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'data': {
                'ventas_por_categoria': ventas_por_categoria,
                'resumen': {
                    'total_general': total_general,
                    'categorias_totales': len(ventas_por_categoria),
                    'promedio_por_categoria': total_general / len(ventas_por_categoria) if ventas_por_categoria else 0
                }
            }
        }
        
        cursor.close()
        return jsonify(response)
        
    except Error as e:
        logger.error(f"Error en consulta de base de datos: {e}")
        return jsonify({
            'success': False,
            'error': 'Error interno del servidor',
            'message': str(e)
        }), 500
    
    except Exception as e:
        logger.error(f"Error inesperado: {e}")
        return jsonify({
            'success': False,
            'error': 'Error interno del servidor',
            'message': 'Error inesperado en el servidor'
        }), 500

@app.route('/api/ventas/detalle', methods=['GET'])
def get_ventas_detalle():
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
            SELECT 
                p.categoria,
                f.año_venta,
                f.mes_venta,
                SUM(f.total) as total_ventas,
                COUNT(f.id) as numero_ventas,
                AVG(f.total) as promedio_venta
            FROM fact_ventas f
            JOIN dim_productos p ON f.producto_id = p.id
            GROUP BY p.categoria, f.año_venta, f.mes_venta
            ORDER BY p.categoria, f.año_venta, f.mes_venta
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        ventas_detalle = []
        for row in results:
            ventas_detalle.append({
                'categoria': row['categoria'],
                'año': row['año_venta'],
                'mes': row['mes_venta'],
                'total_ventas': float(row['total_ventas']),
                'numero_ventas': row['numero_ventas'],
                'promedio_venta': float(row['promedio_venta'])
            })
        
        response = {
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'data': {
                'ventas_detalle': ventas_detalle
            }
        }
        
        cursor.close()
        return jsonify(response)
        
    except Error as e:
        logger.error(f"Error en consulta de base de datos: {e}")
        return jsonify({
            'success': False,
            'error': 'Error interno del servidor',
            'message': str(e)
        }), 500

@app.route('/api/clientes/top', methods=['GET'])
def get_top_clientes():
    try:
        connection = db_manager.get_connection()
        cursor = connection.cursor(dictionary=True)
        
        query = """
            SELECT 
                c.nombre,
                c.ciudad,
                c.region,
                SUM(f.total) as total_compras,
                COUNT(f.id) as numero_compras,
                MAX(f.fecha_venta) as ultima_compra
            FROM dim_clientes c
            JOIN fact_ventas f ON c.id = f.cliente_id
            GROUP BY c.id, c.nombre, c.ciudad, c.region
            ORDER BY total_compras DESC
            LIMIT 5
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        top_clientes = []
        for row in results:
            top_clientes.append({
                'nombre': row['nombre'],
                'ciudad': row['ciudad'],
                'region': row['region'],
                'total_compras': float(row['total_compras']),
                'numero_compras': row['numero_compras'],
                'ultima_compra': row['ultima_compra'].isoformat() if row['ultima_compra'] else None
            })
        
        response = {
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'data': {
                'top_clientes': top_clientes
            }
        }
        
        cursor.close()
        return jsonify(response)
        
    except Error as e:
        logger.error(f"Error en consulta de base de datos: {e}")
        return jsonify({
            'success': False,
            'error': 'Error interno del servidor',
            'message': str(e)
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Endpoint no encontrado',
        'message': 'La ruta solicitada no existe'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Error interno del servidor',
        'message': 'Ha ocurrido un error inesperado'
    }), 500

if __name__ == '__main__':
    try:
        connection = db_manager.get_connection()
        if connection.is_connected():
            logger.info("API iniciada correctamente")
            logger.info("Endpoints disponibles:")
            logger.info("  GET /api/health - Verificación de salud")
            logger.info("  GET /api/ventas/categoria - Ventas por categoría (principal)")
            logger.info("  GET /api/ventas/detalle - Ventas detalladas por mes")
            logger.info("  GET /api/clientes/top - TOP 5 clientes")
            
            app.run(host='0.0.0.0', port=5001, debug=True)
        else:
            logger.error("No se pudo conectar a la base de datos")
    except Exception as e:
        logger.error(f"Error iniciando la API: {e}")
    finally:
        db_manager.close_connection()