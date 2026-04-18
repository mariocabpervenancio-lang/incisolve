import requests

url = "http://localhost:1234/v1/chat/completions"

while True:
    incidencia = input("\nIntroduce una incidencia (o escribe 'salir'): ")

    if incidencia.lower() == "salir":
        break

    historial_soluciones = []
    contexto_extra = ""

    while True:
        prompt = (
            "Eres un técnico de sistemas experto.\n"
            "Clasifica la incidencia en: Redes, Hardware, Software o Impresoras.\n"
            "Da una solución clara y diferente a las anteriores.\n\n"
            f"Incidencia: {incidencia}\n"
            f"Información adicional: {contexto_extra}\n"
            f"Soluciones ya probadas: {historial_soluciones}\n"
        )

        data = {
            "model": "mistralai/mistral-7b-instruct-v0.3",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }

        response = requests.post(url, json=data)

        try:
            solucion = response.json()["choices"][0]["message"]["content"]
        except:
            print("❌ Error en la API:")
            print(response.text)
            break

        print("\n🔧 Posible solución:")
        print(solucion)

        historial_soluciones.append(solucion)

        # Preguntar si se solucionó
        resuelto = input("\n¿Se ha solucionado la incidencia? (si/no): ").lower()

        if resuelto == "si":
            print("✅ Incidencia resuelta.")
            break
        else:
            contexto_extra = input("\nDescribe qué ha pasado o si ha cambiado algo: ")