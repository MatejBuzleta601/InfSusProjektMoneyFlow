from flask import Flask, request, jsonify
from pony.orm import Database, Required, db_session, commit
from datetime import datetime

app = Flask(__name__)

db = Database()
db.bind(provider='sqlite', filename='db.sqlite', create_db=True)

class Transakcija(db.Entity):
    vrsta = Required(str)
    iznos = Required(float)
    opis = Required(str)
    datum = Required(datetime)
    datum_kreiranja = Required(datetime, default=lambda: datetime.now())
    datum_promjene = Required(datetime, default=lambda: datetime.now())

db.generate_mapping(create_tables=True)

@app.route('/')
def home():
    return "MoneyFlow backend radi!"

@app.route('/transakcije', methods=['POST'])
@db_session
def add_transakcija():
    data = request.json

    required_fields = ['vrsta', 'iznos', 'opis', 'datum']
    for f in required_fields:
        if f not in data:
            return jsonify({"error": f"Nedostaje polje: {f}"}), 400

    try:
        datum_obj = datetime.fromisoformat(data['datum'])
    except ValueError:
        return jsonify({"error": "Datum nije u ISO formatu, npr. 2025-08-19T12:00:00"}), 400

    nova = Transakcija(
        vrsta=data['vrsta'],
        iznos=data['iznos'],
        opis=data['opis'],
        datum=datum_obj
    )
    commit()
    return jsonify({"id": nova.id})

@app.route('/transakcije', methods=['GET'])
@db_session
def get_transakcije():
    vrsta = request.args.get('vrsta')  # npr. 'prihod' ili 'trošak'
    sort_by = request.args.get('sort_by')  # npr. 'iznos' ili 'datum'
    order = request.args.get('order', 'asc')  # 'asc' ili 'desc', default asc

    query = Transakcija.select(lambda t: t.vrsta == vrsta) if vrsta else Transakcija.select()

    lista = list(query)

    if sort_by:
        reverse = True if order == 'desc' else False
        if sort_by == 'iznos':
            lista.sort(key=lambda t: t.iznos, reverse=reverse)
        elif sort_by == 'datum':
            lista.sort(key=lambda t: t.datum, reverse=reverse)

    rezultat = []
    for t in lista:
        rezultat.append({
            "id": t.id,
            "vrsta": t.vrsta,
            "iznos": t.iznos,
            "opis": t.opis,
            "datum": t.datum.isoformat(),
            "datum_kreiranja": t.datum_kreiranja.isoformat(),
            "datum_promjene": t.datum_promjene.isoformat()
        })
    return jsonify(rezultat)

@app.route('/transakcije/<int:transakcija_id>', methods=['PUT'])
@db_session
def update_transakcija(transakcija_id):
    t = Transakcija.get(id=transakcija_id)
    if not t:
        return jsonify({"error": "Transakcija nije pronađena"}), 404

    data = request.json or {}

    if "vrsta" in data:
        if data["vrsta"] not in ("prihod", "trošak"):
            return jsonify({"error": "vrsta mora biti 'prihod' ili 'trošak'"}), 400
        t.vrsta = data["vrsta"]

    if "iznos" in data:
        try:
            t.iznos = float(data["iznos"])
        except (TypeError, ValueError):
            return jsonify({"error": "iznos mora biti broj"}), 400

    if "opis" in data:
        t.opis = data["opis"]

    if "datum" in data:
        try:
            t.datum = datetime.fromisoformat(data["datum"])
        except ValueError:
            return jsonify({"error": "Datum nije u ISO formatu, npr. 2025-08-19T12:00:00"}), 400

    t.datum_promjene = datetime.now()
    commit()

    return jsonify({
        "id": t.id,
        "vrsta": t.vrsta,
        "iznos": t.iznos,
        "opis": t.opis,
        "datum": t.datum.isoformat(),
        "datum_kreiranja": t.datum_kreiranja.isoformat(),
        "datum_promjene": t.datum_promjene.isoformat()
    })

@app.route('/transakcije/<int:transakcija_id>', methods=['DELETE'])
@db_session
def delete_transakcija(transakcija_id):
    t = Transakcija.get(id=transakcija_id)
    if not t:
        return jsonify({"error": "Transakcija nije pronađena"}), 404

    t.delete()
    commit()
    return jsonify({"message": f"Transakcija {transakcija_id} obrisana"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
