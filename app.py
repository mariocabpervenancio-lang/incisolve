from flask import Flask, render_template_string, request, jsonify
import requests

app = Flask(__name__)

API_URL = "http://localhost:1234/v1/chat/completions"

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Soporte Técnico AI</title>
    <style>
        body { font-family: Arial; background:#0f172a; color:white; }
        .chat { max-width:600px; margin:50px auto; }
        .msg { padding:10px; margin:10px 0; border-radius:10px; }
        .user { background:#2563eb; text-align:right; }
        .bot { background:#1e293b; }
        input { width:80%; padding:10px; }
        button { padding:10px; }
    </style>
</head>
<body>
<div class="chat">
    <h2>💻 Soporte Técnico</h2>
    <div id="chatBox"></div>
    <input id="input" placeholder="Describe tu incidencia...">
    <button onclick="send()">Enviar</button>
</div>

<script>
let historial = [];
let contexto = "";

function addMessage(text, cls){
    let div = document.createElement("div");
    div.className = "msg " + cls;
    div.innerText = text;
    document.getElementById("chatBox").appendChild(div);
}

function send(){
    let input = document.getElementById("input");
    let text = input.value;
    if(!text) return;

    addMessage(text, "user");
    input.value = "";

    fetch("/chat", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({mensaje:text, historial:historial, contexto:contexto})
    })
    .then(res=>res.json())
    .then(data=>{
        addMessage(data.respuesta, "bot");
        historial.push(data.respuesta);
    });
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    mensaje = data["mensaje"]
    historial = data.get("historial", [])
    contexto = data.get("contexto", "")

    prompt = (
        "Eres un técnico de sistemas experto.\n"
        "Clasifica la incidencia en: Redes, Hardware, Software o Impresoras.\n"
        "Da una solución clara y diferente a las anteriores.\n\n"
        f"Incidencia: {mensaje}\n"
        f"Información adicional: {contexto}\n"
        f"Soluciones ya probadas: {historial}\n"
    )

    payload = {
        "model": "mistralai/mistral-7b-instruct-v0.3",
        "messages": [{"role":"user","content":prompt}]
    }

    try:
        r = requests.post(API_URL, json=payload)
        respuesta = r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        respuesta = "Error en la API"

    return jsonify({"respuesta":respuesta})

if __name__ == "__main__":
    app.run(debug=True)
