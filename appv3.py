from flask import Flask, render_template_string, request, jsonify
import requests
import json
import os
import uuid
import re
from datetime import datetime

app = Flask(__name__)

API_URL = "http://localhost:1234/v1/chat/completions"
MODELS_URL = "http://localhost:1234/v1/models"
DATA_FILE = "incidencias.json"

# ----------------- DB -----------------
def cargar_datos():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def guardar_datos(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

if not os.path.exists(DATA_FILE):
    guardar_datos([])

# ----------------- FRONT -----------------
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
    </style>
</head>
<body>

<div class="chat">
    <h2>💻 INCISOLVE</h2>

    <div id="chatBox"></div>

    <input id="input" placeholder="Describe tu incidencia...">
    <button onclick="send()">Enviar</button>
    <button onclick="resuelto()">✅ Resuelto</button>
</div>

<script>
let incidencia_id = null;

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
        body:JSON.stringify({
            mensaje:text,
            incidencia_id:incidencia_id
        })
    })
    .then(res=>res.json())
    .then(data=>{
        incidencia_id = data.id;
        addMessage(data.respuesta, "bot");
    });
}

function resuelto(){
    fetch("/resolver", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({id:incidencia_id})
    })
    .then(res=>res.json())
    .then(data=>{
        addMessage("✅ Incidencia cerrada", "bot");
        incidencia_id = null;
    });
}
</script>

</body>
</html>
"""

# ----------------- UTIL -----------------
def limpiar(texto):
    if not texto:
        return "No se pudo generar respuesta."
    return re.sub(r"\[control_\d+\]", "", texto).strip()

def verificar_api():
    """Comprueba si el servidor de IA está vivo"""
    try:
        r = requests.get(MODELS_URL, timeout=3)
        return r.status_code == 200
    except:
        return False

def generar_respuesta(inc):

    if not verificar_api():
        return "⚠️ IA no disponible. Revisa LM Studio / servidor local."

    contexto = f"""
Incidencia: {inc.get('descripcion')}
Estado: {inc.get('estado')}
Historial: {inc.get('actualizaciones')[-5:]}

Eres técnico IT.
Responde corto, claro y sin símbolos raros.
"""

    payload = {
        "model": "mistral",  # 🔴 IMPORTANTE: cámbialo si tu modelo tiene otro nombre
        "messages": [
            {
                "role": "user",
                "content": contexto
            }
        ],
        "temperature": 0.3,
        "max_tokens": 250
    }

    try:
        r = requests.post(API_URL, json=payload, timeout=10)

        # 🔴 SI FALLA EL SERVIDOR
        if r.status_code != 200:
            return f"⚠️ Error IA ({r.status_code})"

        data = r.json()

        # 🔴 PROTECCIÓN SI VIENE MAL FORMADO
        if "choices" not in data:
            return "⚠️ Respuesta inválida del modelo"

        respuesta = data["choices"][0]["message"]["content"]

        return limpiar(respuesta)

    except Exception:
        return "⚠️ Error de conexión con la IA (Channel Error / servidor caído)"

# ----------------- RUTAS -----------------
@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    d = request.json
    mensaje = d["mensaje"]
    inc_id = d.get("incidencia_id")

    data = cargar_datos()

    if not inc_id:
        inc = {
            "id": str(uuid.uuid4()),
            "descripcion": mensaje,
            "actualizaciones": [],
            "estado": "abierta",
            "fecha": str(datetime.now())
        }
        data.append(inc)
    else:
        inc = next((i for i in data if i["id"] == inc_id), None)

        if not inc:
            inc = {
                "id": str(uuid.uuid4()),
                "descripcion": mensaje,
                "actualizaciones": [],
                "estado": "abierta",
                "fecha": str(datetime.now())
            }
            data.append(inc)
        else:
            inc["actualizaciones"].append({
                "mensaje": mensaje,
                "fecha": str(datetime.now())
            })

    guardar_datos(data)

    respuesta = generar_respuesta(inc)

    return jsonify({
        "respuesta": respuesta,
        "id": inc["id"]
    })

@app.route("/resolver", methods=["POST"])
def resolver():
    d = request.json
    inc_id = d["id"]

    data = cargar_datos()

    for i in data:
        if i["id"] == inc_id:
            i["estado"] = "resuelta"

    guardar_datos(data)

    return jsonify({"ok": True})

# ----------------- RUN -----------------
if __name__ == "__main__":
    app.run(debug=True)