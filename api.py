from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
import re

app = Flask(__name__)
CORS(app)

DB = "pedidos.db"

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_pagou TEXT,
            numero_recebe TEXT,
            pacote TEXT,
            preco REAL
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return jsonify({"status": "API VendaFacil a funcionar"})

@app.route("/api/ultimo")
def ultimo():
    numero = request.args.get("numero", "")
    # só fica com os dígitos
    numero = re.sub(r"\D", "", numero)
    # se vier com 258, tira o 258
    if numero.startswith("258") and len(numero) == 12:
        numero = numero[3:]
    # se vier com 9 dígitos, usa assim
    m = re.search(r"(\d{9})", numero)
    if m:
        numero = m.group(1)

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute(
        "SELECT numero_recebe, pacote, preco FROM pedidos WHERE numero_pagou = ? ORDER BY id DESC LIMIT 1",
        (numero,)
    )
    row = c.fetchone()
    conn.close()

    if row:
        return jsonify({
            "numero_recebe": row[0],
            "pacote": row[1],
            "preco": row[2]
        })
    else:
        return jsonify({
            "numero_recebe": numero,
            "pacote": "",
            "preco": 0
        })

@app.route("/api/pedido", methods=["POST"])
def novo_pedido():
    data = request.get_json(force=True)
    numero_pagou = str(data.get("numero_pagou", ""))
    numero_recebe = str(data.get("numero_recebe", ""))
    pacote = str(data.get("pacote", ""))
    preco = data.get("preco", 0)

    numero_pagou = re.sub(r"\D", "", numero_pagou)
    numero_recebe = re.sub(r"\D", "", numero_recebe)

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute(
        "INSERT INTO pedidos (numero_pagou, numero_recebe, pacote, preco) VALUES (?, ?, ?, ?)",
        (numero_pagou, numero_recebe, pacote, preco)
    )
    conn.commit()
    conn.close()

    return jsonify({"ok": True})

@app.route("/api/pedidos")
def listar():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT numero_pagou, numero_recebe, pacote, preco FROM pedidos ORDER BY id DESC LIMIT 50")
    rows = c.fetchall()
    conn.close()
    lista = []
    for r in rows:
        lista.append({
            "numero_pagou": r[0],
            "numero_recebe": r[1],
            "pacote": r[2],
            "preco": r[3]
        })
    return jsonify(lista)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
