import requests

url = "http://localhost:1234/v1/chat/completions"

while True:
    incidencia = input("\nIntroduce una incidencia (o escribe 'salir'): ")

    if incidencia.lower() == "salir":
        break

    data = {
        "model": "mistralai/mistral-7b-instruct-v0.3",
        "messages": [
            {
                "role": "user",
                "content": (
                    "Eres un técnico de sistemas experto. "
                    "Clasifica la incidencia en: Redes, Hardware, Software o Impresoras. "
                    "Luego da una solución clara.\n\n"
                    f"Incidencia: {incidencia}"
                )
            }
        ]
    }

    response = requests.post(url, json=data)

    print("\nRespuesta:")
    print(response.json()["choices"][0]["message"]["content"])