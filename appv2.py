from flask import Flask, render_template_string, request, jsonify
import requests
import json
import os
from datetime import datetime

app = Flask(__name__)

API_URL = "http://localhost:1234/v1/chat/completions"
DATA_FILE = "incidencias.json"

# Crear archivo si no existe
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump([], f)

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>INCISOLVE</title>
    <style>
        body { font-family: Arial; background:#0f172a; color:white; }
        .chat { max-width:700px; margin:30px auto; }
        .msg { padding:10px; margin:10px 0; border-radius:10px; }
        .user { background:#2563eb; text-align:right; }
        .bot { background:#1e293b; }
        input { width:70%; padding:10px; }
        button { padding:10px; margin-left:5px; }
        .actions { margin-top:10px; }
    </style>
</head>
<body>
<div class="chat">
    <h2>💻 INCISOLVE</h2>
    <div id="chatBox"></div>
    <input id="input" placeholder="Describe tu incidencia...">
    <button onclick="send()">Enviar</button>
    <div class="actions">
        <button onclick="resuelto(true)">✅ Resuelto</button>
        <button onclick="resuelto(false)">❌ No funciona</button>
    </div>
</div>

<script>
let historial = [];
let incidencia_actual = "";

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

    incidencia_actual = text;
    addMessage(text, "user");
    input.value = "";

    fetch("/chat", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({mensaje:text, historial:historial})
    })
    .then(res=>res.json())
    .then(data=>{
        addMessage(data.respuesta, "bot");
        historial.push(data.respuesta);
        if(historial.length > 3) historial.shift(); // 🔥 límite tokens
    });
}

function resuelto(ok){
    if(ok){
        fetch("/guardar", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({incidencia:incidencia_actual, estado:"resuelto"})
        });
        addMessage("✅ Incidencia marcada como resuelta", "bot");
        historial = [];
    } else {
        let extra = prompt("¿Qué ha cambiado?");
        fetch("/reintentar", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({mensaje:incidencia_actual, historial:historial, extra:extra})
        })
        .then(res=>res.json())
        .then(data=>{
            addMessage(data.respuesta, "bot");
            historial.push(data.respuesta);
            if(historial.length > 3) historial.shift();
        });
    }
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

# 🔥 FUNCIÓN OPTIMIZADA Y SEGURA
def generar_respuesta(mensaje, historial, extra=""):

    historial = historial[-3:]

    prompt = (
        "Eres un técnico de sistemas.\n"
        "Clasifica: Redes, Hardware, Software o Impresoras.\n"
        "Responde corto y sin repetir soluciones.\n\n"
        f"Incidencia: {mensaje}\n"
        f"Extra: {extra}\n"
        f"Historial: {historial}"
    )

    payload = {
        "model": "mistral",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3,
        "max_tokens": 300
    }

    try:
        r = requests.post(API_URL, json=payload)
        print(r.text)

        data = r.json()

        return data["choices"][0]["message"]["content"]

    except Exception as e:
        return f"Error API: {e}"

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    respuesta = generar_respuesta(data["mensaje"], data.get("historial", []))
    return jsonify({"respuesta": respuesta})

@app.route("/reintentar", methods=["POST"])
def reintentar():
    data = request.json
    respuesta = generar_respuesta(
        data["mensaje"],
        data.get("historial", []),
        data.get("extra", "")
    )
    return jsonify({"respuesta": respuesta})

@app.route("/guardar", methods=["POST"])
def guardar():
    data = request.json

    with open(DATA_FILE, "r") as f:
        incidencias = json.load(f)

    incidencias.append({
        "incidencia": data["incidencia"],
        "estado": data["estado"],
        "fecha": str(datetime.now())
    })

    with open(DATA_FILE, "w") as f:
        json.dump(incidencias, f)

    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(debug=True)