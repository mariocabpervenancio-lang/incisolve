from flask import Flask, render_template_string, request, jsonify
import requests
import json
import os
import uuid
from datetime import datetime

app = Flask(__name__)

API_URL = "http://localhost:1234/v1/chat/completions"

DATA_FILE = "incidencias.json"
OPEN_FILE = "incidencias_abiertas.json"

# ----------------- ARCHIVOS -----------------
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump([], f)

if not os.path.exists(OPEN_FILE):
    with open(OPEN_FILE, "w") as f:
        json.dump([], f)

def cargar_datos():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def guardar_datos(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def guardar_abierta(inc):
    with open(OPEN_FILE, "r") as f:
        data = json.load(f)

    data.append(inc)

    with open(OPEN_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ----------------- FRONT -----------------
HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>INCISOLVE</title>

    <style>
        body { font-family: Arial; background:#0f172a; color:white; }

        .chat {
            max-width:700px;
            margin:30px auto;
        }

        .msg {
            padding:10px;
            margin:10px 0;
            border-radius:10px;
        }

        .user { background:#2563eb; text-align:right; }
        .bot { background:#1e293b; }

        input { width:70%; padding:10px; }
        button { padding:10px; margin-left:5px; }

        .actions { margin-top:10px; }

        /* TOAST NOTIFICATION */
        .toast {
            position: fixed;
            bottom: 30px;
            right: 30px;
            background: #22c55e;
            color: white;
            padding: 15px 20px;
            border-radius: 10px;
            opacity: 0;
            transform: translateY(20px);
            transition: all 0.4s ease;
            font-weight: bold;
            z-index: 9999;
        }

        .toast.show {
            opacity: 1;
            transform: translateY(0);
        }
    </style>
</head>

<body>

<div id="toast" class="toast"></div>

<div class="chat">
    <h2>💻 INCISOLVE</h2>

    <div id="chatBox"></div>

    <input id="input" placeholder="Describe tu incidencia...">
    <button onclick="send()">Enviar</button>

    <div class="actions">
        <button onclick="resuelto()">✅ Resuelto</button>
        <button onclick="noResuelta()">❌ No resuelta</button>
    </div>
</div>

<script>

let incidencia_id = null;

function addMessage(text, cls){
    let div = document.createElement("div");
    div.className = "msg " + cls;
    div.innerText = text;
    document.getElementById("chatBox").appendChild(div);
}

function showToast(message){
    let toast = document.getElementById("toast");
    toast.innerText = message;
    toast.classList.add("show");

    setTimeout(()=>{
        toast.classList.remove("show");
    }, 3000);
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
    .then(()=>{
        addMessage("✅ Incidencia cerrada", "bot");
        incidencia_id = null;
    });
}

function noResuelta(){
    fetch("/no_resuelta", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({id:incidencia_id})
    })
    .then(res=>res.json())
    .then(data=>{
        showToast(data.mensaje); 
        addMessage("📩 Ticket enviado al equipo técnico", "bot");
    });
}

</script>

</body>
</html>
"""
# ----------------- HOME -----------------
@app.route("/")
def home():
    return render_template_string(HTML)

# ----------------- IA -----------------
def generar_respuesta(inc):

    contexto = f"""
Incidencia: {inc.get('descripcion')}
Estado: {inc.get('estado')}
Historial: {inc.get('actualizaciones')[-5:]}

Eres técnico IT.
Clasifica: Redes, Hardware, Software o Impresoras.

Si no está resuelta:
- da siguiente paso
- pide información si falta
- no repitas soluciones

Responde corto.
"""

    payload = {
        "model": "mistral",
        "messages": [
            {"role": "user", "content": contexto}
        ],
        "temperature": 0.3,
        "max_tokens": 250
    }

    try:
        r = requests.post(API_URL, json=payload)
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Error API: {e}"

# ----------------- CHAT -----------------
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

# ----------------- RESUELTA -----------------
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

# ----------------- NO RESUELTA -----------------
@app.route("/no_resuelta", methods=["POST"])
def no_resuelta():
    d = request.json
    inc_id = d["id"]

    data = cargar_datos()

    inc = None
    for i in data:
        if i["id"] == inc_id:
            inc = i
            break

    if inc:
        inc["estado"] = "abierta"
        guardar_abierta(inc)
        guardar_datos(data)

    return jsonify({
        "mensaje": "Nuestros técnicos se pondrán en contacto contigo lo antes posible"
    })

@app.route("/dashboard")
def dashboard():
    data = cargar_datos()

    html = """
<!DOCTYPE html>
<html>
<head>
<title>Dashboard</title>

<style>
body {
    margin:0;
    font-family: Arial;
    background:#0b1220;
    color:white;
    display:flex;
}

/* SIDEBAR */
.sidebar {
    width:250px;
    background:#0f172a;
    height:100vh;
    padding:20px;
}

.sidebar h2 {
    color:#38bdf8;
}

.filter {
    margin-top:20px;
}

.filter button {
    width:100%;
    padding:10px;
    margin-top:10px;
    border:none;
    cursor:pointer;
    border-radius:8px;
    background:#1e293b;
    color:white;
}

/* MAIN */
.main {
    flex:1;
    padding:20px;
}

.ticket {
    background:#111827;
    padding:15px;
    margin-bottom:10px;
    border-radius:10px;
    cursor:pointer;
    border:1px solid #1f2937;
}

.ticket:hover {
    border:1px solid #38bdf8;
}

.badge {
    padding:3px 8px;
    border-radius:6px;
    font-size:12px;
}

.open { background:#f59e0b; }
.closed { background:#22c55e; }

/* DETAIL */
.detail {
    margin-top:20px;
    padding:15px;
    background:#0f172a;
    border-radius:10px;
    display:none;
}
</style>

</head>

<body>

<div class="sidebar">
    <h2>Zendesk Lite</h2>

    <div class="filter">
        <button onclick="filter('all')">Todos</button>
        <button onclick="filter('abierta')">Abiertas</button>
        <button onclick="filter('resuelta')">Resueltas</button>
    </div>
</div>

<div class="main">
    <h1>Incidencias</h1>

    <div id="tickets"></div>

    <div id="detail" class="detail"></div>
</div>

<script>

let data = """ + json.dumps(data) + """;
let currentFilter = "all";

function render(){
    let container = document.getElementById("tickets");
    container.innerHTML = "";

    data.forEach(t => {

        if(currentFilter !== "all" && t.estado !== currentFilter) return;

        let div = document.createElement("div");
        div.className = "ticket";

        div.innerHTML = `
            <b>${t.descripcion}</b><br>
            <span class="badge ${t.estado === 'resuelta' ? 'closed' : 'open'}">
                ${t.estado}
            </span>
        `;

        div.onclick = () => showDetail(t);

        container.appendChild(div);
    });
}

function filter(f){
    currentFilter = f;
    render();
}

function showDetail(t){
    let d = document.getElementById("detail");
    d.style.display = "block";

    d.innerHTML = `
        <h3>Detalle Ticket</h3>
        <p><b>ID:</b> ${t.id}</p>
        <p><b>Estado:</b> ${t.estado}</p>
        <p><b>Descripción:</b> ${t.descripcion}</p>
        <p><b>Actualizaciones:</b></p>
        <ul>
            ${(t.actualizaciones || []).map(a => `<li>${a.mensaje}</li>`).join("")}
        </ul>
    `;
}

render();

</script>

</body>
</html>
"""

    return html
# ----------------- RUN -----------------
if __name__ == "__main__":
    app.run(debug=True)
