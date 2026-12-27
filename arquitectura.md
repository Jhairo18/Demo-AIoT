# Arquitectura del sistema

```mermaid
flowchart LR
    Sim["datos_simulados.py<br/>Genera lecturas de temperatura y humedad"]
    IoT["AWS IoT Core<br/>Recibe las lecturas por MQTT"]
    DB["DynamoDB · Demo_tabla<br/>Almacena las lecturas"]
    Datos["datos_dynamo.py<br/>Lee y convierte las lecturas en un DataFrame"]
    App["app.py · Streamlit<br/>Muestra datos, respuestas y gráficos"]
    Agente["lang.py<br/>Resuelve consultas sobre los datos y el riego"]

    Sim -->|MQTT| IoT
    IoT -.->|Ingesta configurada en AWS| DB
    DB --> Datos
    Datos --> App
    Datos --> Agente
    App -->|Consulta, ubicación y consumo base| Agente
    Agente -->|Texto o código del gráfico| App
```

## Flujo del agente en `lang.py`

```mermaid
flowchart TD
    Inicio["respuesta_agente()<br/>Recibe la consulta desde Streamlit"]
    Principal["Agente principal · LangChain<br/>Usa GPT-4.1 mini para elegir una herramienta"]
    Pandas["Agente de pandas<br/>Analiza el DataFrame o genera código Matplotlib"]
    Clima["Clima y riego"]
    Pronostico["Pronóstico de temperatura<br/>Consulta los próximos 5 días en Open-Meteo"]
    Ajuste["Ajuste de riego<br/>Usa el pronóstico y la humedad del suelo"]
    Consumo["Proyección de consumo<br/>Estima los litros de agua de la semana"]
    Anomalias["Detección de anomalías<br/>Compara las mediciones con rangos definidos"]
    Salida["Respuesta a Streamlit<br/>La app muestra el texto o ejecuta el código y dibuja el gráfico"]

    Inicio --> Principal
    Principal --> Pandas
    Principal --> Clima
    Principal --> Anomalias
    Clima --> Pronostico
    Clima --> Ajuste
    Clima --> Consumo
    Pandas --> Salida
    Pronostico --> Salida
    Ajuste --> Salida
    Consumo --> Salida
    Anomalias --> Salida
```
