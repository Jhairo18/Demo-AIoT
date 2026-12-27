import paho.mqtt.client as mqtt
import random
import json
import time
from pathlib import Path
from datetime import datetime


ahora = datetime.now()
texto_hora = ahora.strftime("%Y-%m-%d %H:%M:%S")


BASE_DIR = Path(__file__).resolve().parent

ENDPOINT = "a1i6yj1rmglkfn-ats.iot.us-east-1.amazonaws.com"
PORT = 8883
TOPIC = "sensor/pruebas"

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="SensorDHT22"
)

client.tls_set(
    ca_certs=str(BASE_DIR / "certificados"/"AmazonRootCA1.pem"),
    certfile=str(BASE_DIR /"certificados" /"certificate.pem.crt"),
    keyfile=str(BASE_DIR /"certificados"/"private.pem.key")
)

client.connect(ENDPOINT, PORT)
client.loop_start()

try:
    while True:
        ahora = datetime.now()
        texto_hora = ahora.strftime("%Y/%m/%d %H:%M:%S")
        data = {
            "timestamp": texto_hora,
            "temperatura": round(random.uniform(20, 35), 2),
            "humedad": round(random.uniform(40, 80), 2)
        }

        client.publish(TOPIC, json.dumps(data), qos=1)

        print(data)
        time.sleep(30)

except KeyboardInterrupt:
    client.disconnect()
    client.loop_stop()
