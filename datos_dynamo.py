from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
import boto3

load_dotenv()

# Crear recurso de DynamoDB para interactuar con AWS
dynamodb = boto3.resource(
    'dynamodb',
    region_name='us-east-1'  # Región de AWS donde está la tabla (ajustar según necesidad)
)

# Obtener referencia a la tabla de DynamoDB
table = dynamodb.Table('Demo_tabla')  # Nombre de la tabla en DynamoDB


def obtener_datos():

    response = table.scan()
    return response["Items"]


def datos_limpios():

    # Obtener datos crudos de DynamoDB
    data = obtener_datos()
    
    # Limpiar y estructurar los datos en una lista de diccionarios
    data_limpia = [
        {
            "fecha": d["timestamp"],  # El id contiene la fecha en formato string
            "temperatura": float(d["temperatura"]),  # Convertir a float
            "humedad": float(d["humedad"])  # Convertir a float
        }
        for d in data
    ]
    
    # Crear DataFrame de pandas
    df = pd.DataFrame(data_limpia)
    # Convertir columna 'fecha' de string a datetime
    # format: especifica el formato de entrada
    # errors='coerce': convierte valores inválidos a NaT (Not a Time)
    df["fecha"] = pd.to_datetime(
        df["fecha"],
        format="%Y/%m/%d %H:%M:%S",
        errors="coerce"
    )
    # Restar 5 horas a la fecha (Lambda se ejecutó en otra región)
    df["fecha"] = df["fecha"] - pd.Timedelta(hours=5)
    # Ordenar DataFrame por fecha de forma ascendente y resetear el índice
    df = df.sort_values(by="fecha").reset_index(drop=True)
    return df


# Bloque que se ejecuta solo cuando el script corre directamente (no al importar)
if __name__ == "__main__":
    # Obtener datos limpios y ordenados
    df = datos_limpios()
    # df.to_csv("datos_limpios.csv", index=False)
    # Mostrar los últimos 5 registros para verificación
    print(df.tail())
