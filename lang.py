from langchain_openai import ChatOpenAI
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain.agents import initialize_agent, Tool
from dotenv import load_dotenv
from matplotlib import pyplot as plt
from datos_dynamo import datos_limpios
import requests

# Ubicación del cultivo para el pronóstico (por defecto: Lima, Perú).
# Cambia estas coordenadas a las de tu campo real.
LATITUD = -12.0464
LONGITUD = -77.0428

# Consumo base de agua del cultivo en condiciones normales (litros por día).
# Ajusta a tu instalación real.
CONSUMO_BASE_LITROS_DIA = 2500

# Cargar variables de entorno desde archivo .env (contiene API keys)
load_dotenv()
# Obtener datos limpios y ordenados desde DynamoDB
df = datos_limpios()
info_df = df.info()
# Inicializar el modelo de lenguaje OpenAI
llm = ChatOpenAI(
    temperature=0.3, 
    model_name="gpt-4.1-mini", 
    verbose=True,
    streaming=True
)

# Crear agente especializado en análisis de DataFrames de pandas
agent = create_pandas_dataframe_agent(
    llm, 
    df, 
    agent_type="openai-functions",
    verbose=False, 
    allow_dangerous_code=True,
    handle_parsing_errors=True
)

# Herramientas

def asesor_riego(prompt):
    """
    Herramienta única: pronóstico (Open-Meteo) + recomendación de riego +
    proyección de consumo de agua.
    """
    # 1. Pronóstico real de temperatura máxima a 5 días
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LATITUD}&longitude={LONGITUD}"
        "&daily=temperature_2m_max&forecast_days=5&timezone=auto"
    )
    import urllib3
    urllib3.disable_warnings() # desactivar advertencias que se dan en la comunicación
    temps = requests.get(url, timeout=10, verify=False).json()["daily"]["temperature_2m_max"]
    temp_prom = sum(temps) / len(temps)

    # 2. Humedad actual del sensor (última lectura de DynamoDB)
    humedad = float(df.iloc[-1]["humedad"])

    # 3. Regla simple
    if temp_prom >= 33:
        ajuste = 25 if humedad < 60 else 15
    elif temp_prom >= 28:
        ajuste = 10
    else:
        ajuste = 0

    # 4. Consumo proyectado de la semana
    litros = CONSUMO_BASE_LITROS_DIA * 7 * (1 + ajuste / 100)
    accion = "mantener el riego estándar" if ajuste == 0 else f"aumentar el riego en {ajuste}%"

    return (
        f"Pronóstico próximos 5 días: {temp_prom:.1f}°C promedio.\n"
        f"Humedad actual del suelo: {humedad:.0f}%.\n"
        f"Consumo base: {CONSUMO_BASE_LITROS_DIA:,.0f} L/día.\n"
        f"Recomendación: {accion}.\n"
        f"Consumo proyectado de la semana: ~{litros:,.0f} L."
    )

def analizar_datos(prompt):

    return agent.invoke(prompt)


def graficar_datos(prompt):

    # Prompt específico que fuerza al modelo a generar solo código
    respuesta = agent.invoke(
        f"Genera SOLO código matplotlib en Python, no generes otro texto mas es estricto para: {prompt} "
        f"haz que se vea ordenado, no generes solamente dame el codigo"
        f"Tendras una columna llamada fecha que tiene el formato %Y-%m-%d %H:%M:%S, asegúrate de usarla correctamente en el eje x y filtrar la fecha de acuerdo al prompt"
        f"Si te pido dos graficas (menciono temperatura y humedad), haz subplots, en caso contrario haz un solo plot."
    )
    
    # Extraer el código de la respuesta (puede venir en diferentes formatos)
    if isinstance(respuesta, dict) and "output" in respuesta:
        codigo = respuesta["output"]
    else:
        codigo = str(respuesta)
    
    # Limpiar el código: remover markdown de bloques de código
    codigo = codigo.replace("```python", "").replace("```", "").strip()
    
    # Retornar código con marcadores especiales para identificación
    # Esto permite al sistema principal distinguir entre análisis y gráficos
    return f"CODIGO_MATPLOTLIB_START\n{codigo}\nCODIGO_MATPLOTLIB_END"


# Herramienta de riego: pronóstico + recomendación + consumo proyectado


# Herramienta de anomalías: detecta lecturas fuera de rango razonable

# Rangos considerados normales para el sensor (fuera de esto = anomalía)
TEMP_MIN, TEMP_MAX = 15, 45         # grados Celsius
HUMEDAD_MIN, HUMEDAD_MAX = 10, 95  # porcentaje

def detectar_anomalias(prompt):
    """Revisa los datos y reporta lecturas fuera de rango razonable."""
    anomalias = []
    for _, fila in df.iterrows():
        if not (TEMP_MIN <= fila["temperatura"] <= TEMP_MAX):
            anomalias.append(f"temperatura {fila['temperatura']:.1f}°C ({fila['fecha']})")
        if not (HUMEDAD_MIN <= fila["humedad"] <= HUMEDAD_MAX):
            anomalias.append(f"humedad {fila['humedad']:.0f}% ({fila['fecha']})")
    if not anomalias:
        return "Sin anomalías: todas las lecturas están dentro del rango normal."
    return f"{len(anomalias)} anomalía(s) detectada(s): " + "; ".join(anomalias) + "."


# Definir herramientas disponibles para el agente principal
tools = [
    Tool(
        name="Analizador de Datos",
        func=analizar_datos,
        description="Utiliza esto para responder preguntas estadísticas, cálculos, medias, sumas, conteos, etc. sobre los datos."
    ),
    Tool(
        name="Graficador de Datos",
        func=graficar_datos,
        description="Utiliza esto SOLO cuando el usuario pida explícitamente un gráfico, visualización, plot o comparación visual."
    ),
    Tool(
        name="Asesor de Riego",
        func=asesor_riego,
        description="Utiliza esto cuando el usuario pregunte por el clima, pronóstico, recomendaciones de riego o consumo de agua. Da el pronóstico, la recomendación y los litros proyectados de la semana."
    ),
    Tool(
        name="Detector de Anomalías",
        func=detectar_anomalias,
        description="Utiliza esto cuando el usuario pregunte por anomalías, lecturas raras, valores fuera de rango, fallas del sensor o si los datos son válidos."
    )
]


def respuesta_agente(prompt):

    # Inicializar agente principal con estrategia "zero-shot-react-description"
    # Esta estrategia permite al agente razonar y seleccionar herramientas dinámicamente
    agente_principal = initialize_agent(
        tools, 
        llm, 
        agent="zero-shot-react-description",  
        verbose=True,  
        return_intermediate_steps=True, 
        hasattr_parsing_errors=True  
    )
    
    # Ejecutar el prompt y obtener resultado con pasos intermedios
    resultado = agente_principal.invoke(prompt)
    
    # Extraer los pasos intermedios (acciones y observaciones del agente)
    steps = resultado.get('intermediate_steps', [])
    
    # Iterar sobre cada paso para buscar código de gráfico
    for action, observation in steps:
        # Convertir observación a string para búsqueda
        obs_str = str(observation)
        
        # Verificar si se generó código matplotlib (mediante el marcador)
        if 'CODIGO_MATPLOTLIB_START' in obs_str:
            # Extraer el código entre los marcadores especiales
            codigo = obs_str.split('CODIGO_MATPLOTLIB_START')[1].split('CODIGO_MATPLOTLIB_END')[0].strip()
            
            # Retornar formato para gráfico
            return {
                'tipo': 'grafico',
                'codigo': codigo,  # Código matplotlib listo para ejecutar
                'explicacion': resultado.get('output', 'Gráfico generado'),
                'input': prompt  # Pregunta original del usuario
            }
    
    # Si no se encontró código de gráfico, es un análisis estadístico
    return {
        'tipo': 'analisis',
        'respuesta': resultado.get('output', ''),  # Respuesta textual del análisis
        'input': prompt  # Pregunta original del usuario
    }

 
if __name__ == "__main__":
    # resultado = respuesta_agente("dame un grafico q compara la temperatura con la hora") 
    print(df.tail())