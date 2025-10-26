import requests
import json
import time

def test_api_endpoints():
    base_url = "http://localhost:5001"
    
    print("Probando API REST...")
    print("=" * 50)
    
    print("\n1. Probando Health Check...")
    try:
        response = requests.get(f"{base_url}/api/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n2. Probando Ventas por Categoría...")
    try:
        response = requests.get(f"{base_url}/api/ventas/categoria")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n3. Probando Ventas Detalladas...")
    try:
        response = requests.get(f"{base_url}/api/ventas/detalle")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n4. Probando TOP Clientes...")
    try:
        response = requests.get(f"{base_url}/api/clientes/top")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except Exception as e:
        print(f"Error: {e}")
    
    print("\n" + "=" * 50)
    print("Pruebas completadas")

if __name__ == "__main__":
    print("Esperando 3 segundos para que la API esté lista...")
    time.sleep(3)
    test_api_endpoints()