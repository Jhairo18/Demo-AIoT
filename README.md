# Demo de monitoreo y riego

Demo en Python que simula lecturas de temperatura y humedad, las envía a AWS IoT Core y las consulta desde DynamoDB. La app de Streamlit permite visualizar las mediciones y hacer preguntas sobre el riego.

## Scripts

- `app.py` muestra las mediciones, los gráficos y el chat en Streamlit.
- `datos_simulados.py` genera lecturas simuladas y las publica por MQTT en AWS IoT Core.
- `datos_dynamo.py` lee las mediciones de DynamoDB y las organiza en un DataFrame de pandas.
- `lang.py` usa LangChain, OpenAI y Open-Meteo para responder consultas sobre las mediciones, el clima y el riego.

## Iniciar la app

Con las dependencias de Python instaladas, configura el acceso a DynamoDB y define `OPENAI_API_KEY` en tu archivo local `.env`.

```bash
streamlit run app.py
```

Consulta [arquitectura.md](arquitectura.md) para ver el flujo de datos.
