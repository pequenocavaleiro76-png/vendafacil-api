from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3, datetime, os, re

app = Flask(__name__)
CORS(app)
DB = "vendafacil.db"

NUMERO_MPESA = "851445655"
NUMERO_EMOLA = "875810690"

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS pedidos
                 (id INTEGER PRIMARY KEY, numero_pagou TEXT, numero_recebe TEXT, pacote TEXT, preco REAL, status TEXT, data TEXT)''')
    conn.commit()
    conn.close()
init_db()

PRECOS = {"400MB Diario": 10, "560MB Diario": 14, "600MB Diario": 15, "800MB Diario": 20, "920MB Diario": 23, "1024MB Diario": 25, "1250MB Diario": 30, "1400MB Diario": 35, "1630MB Diario": 40, "1800MB Diario": 46, "2048MB Diario": 50, "2200MB Diario": 55, "2400MB Diario": 60, "2600MB Diario": 65, "2800MB Diario": 70, "3072MB Diario": 75, "3200MB Diario": 80, "3400MB Diario": 85, "3600MB Diario": 90, "3800MB Diario": 96, "4096MB Diario": 100, "4500MB Diario": 110, "5120MB Diario": 125, "5300MB Diario": 130, "5700MB Diario": 140, "6140MB Diario": 150, "6500MB Diario": 160, "6900MB Diario": 170, "7300MB Diario": 180, "7700MB Diario": 190, "8200MB Diario": 200, "8600MB Diario": 210, "9000MB Diario": 220, "9430MB Diario": 230, "9800MB Diario": 240, "10240MB Diario": 250, "600MB Semanal": 18, "1.5GB Semanal": 47, "3.2GB Semanal": 95, "6.5GB Semanal": 190, "3GB Mensal": 95, "6.2GB Mensal": 190, "16.2GB Mensal": 470, "32.5GB Mensal": 960, "49.8GB Mensal": 1440, "66.6GB Mensal": 1920, "100GB Mensal": 2880}

@app.route('/')
def home():
    return jsonify({"status": "API VendaFacil online!", "mpesa": NUMERO_MPESA, "emola": NUMERO_EMOLA})

@app.route('/api/precos')
def precos():
    return jsonify(PRECOS)

@app.route('/api/criar-pedido', methods=['POST'])
def criar_pedido():
    d = request.json
    numero_pagou = d.get("numero_pagou")
    numero_recebe = d.get("numero_recebe")
    pacote = d.get("pacote")
    preco = PRECOS.get(pacote, 0)
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO pedidos (numero_pagou, numero_recebe, pacote, preco, status, data) VALUES (?,?,?,?,?,?)",
              (numero_pagou, numero_recebe, pacote, preco, "PENDENTE", str(datetime.datetime.now())))
    conn.commit()
    conn.close()
    return jsonify({"status": "sucesso", "mensagem": "Pedido criado", "pacote": pacote, "preco": preco})

@app.route('/api/sms', methods=['POST'])
def receber_sms():
    d = request.json
    texto = str(d.get("mensagem", "")) + " " + str(d.get("text", "")) + " " + str(d.get("message", ""))
    m_valor = re.search(r'(\d+)\s*MT', texto)
    m_num = re.search(r'8[4567]\d{7}', texto)
    if not m_valor or not m_num:
        return jsonify({"status": "ignorado", "texto": texto})
    valor = float(m_valor.group(1))
    numero = m_num.group(0)
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id, numero_recebe, pacote FROM pedidos WHERE numero_pagou=? AND preco=? AND status='PENDENTE' ORDER BY id DESC LIMIT 1", (numero, valor))
    r = c.fetchone()
    if r:
        c.execute("UPDATE pedidos SET status='PAGO - ENVIAR MB' WHERE id=?", (r[0],))
        conn.commit()
        conn.close()
        return jsonify({"status": "sucesso", "acao": f"Enviar {r[2]} para {r[1]}"})
    conn.close()
    return jsonify({"status": "sem_pedido", "valor": valor, "numero": numero})

@app.route('/api/pedidos')
def ver_pedidos():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM pedidos ORDER BY id DESC LIMIT 20")
    rows = c.fetchall()
    conn.close()
    return jsonify(rows)

@app.route('/api/ultimo')
def ultimo():
    numero = request.args.get("numero", "")
    if numero.startswith("+258"):
        numero = numero[4:]
    elif numero.startswith("258"):
        numero = numero[3:]
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT numero_recebe, pacote, preco FROM pedidos WHERE numero_pagou=? ORDER BY id DESC LIMIT 1", (numero,))
    r = c.fetchone()
    conn.close()
    if r:
        return jsonify({"numero_recebe": r[0], "pacote": r[1], "preco": r[2]})
    return jsonify({"numero_recebe": numero, "pacote": "", "preco": 0})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
