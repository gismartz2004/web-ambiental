from flask import Flask, render_template, request
import os
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

DB_FILE = os.path.join(BASE_DIR, "database.json")

# -----------------------
# BASE DE DATOS
# -----------------------

def load_db():
    if not os.path.exists(DB_FILE):
        default_data = {
            "user": {
                "points": 0,
                "level": 1,
                "xp": 0,
                "xp_next_level": 500,
                "history": []
            }
        }
        save_db(default_data)
        return default_data

    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# -----------------------
# GAMIFICACIÓN
# -----------------------

def calcular_puntos_rapido(agua_mensual_litros, luz_mensual_kwh):
    puntos = 0

    if agua_mensual_litros < 3000:
        puntos += 200
    elif agua_mensual_litros < 6000:
        puntos += 100
    else:
        puntos -= 20

    if luz_mensual_kwh < 100:
        puntos += 200
    elif luz_mensual_kwh < 250:
        puntos += 100
    else:
        puntos -= 20

    return puntos


def calcular_puntos_agua(agua_mensual_litros):
    # Puntuación simple para proyecto escolar (solo agua)
    if agua_mensual_litros <= 6000:
        return 200
    if agua_mensual_litros <= 12000:
        return 120
    return 60


def update_progression(db, puntos_ganados):
    user = db["user"]
    user["points"] += puntos_ganados
    user["xp"] += puntos_ganados

    while user["xp"] >= user["xp_next_level"]:
        user["xp"] -= user["xp_next_level"]
        user["level"] += 1
        user["xp_next_level"] = int(user["xp_next_level"] * 1.5)

    return user["level"]


# -----------------------
# CONSTANTES (RÁPIDO)
# -----------------------

LITROS_POR_MIN_DUCHA = 12
LITROS_POR_LAVADO_MANOS = 4
KWH_POR_HORA_TV = 0.1
KWH_POR_HORA_PC = 0.06
KWH_POR_HORA_CELULAR = 0.005
KWH_POR_HORA_AIRE = 1.2
KWH_POR_HORA_LUZ = 0.01


# -----------------------
# CÁLCULOS RÁPIDO
# -----------------------

def calcular_recursos_rapido(actividades):
    agua = (
        actividades.get("ducha", 0) * LITROS_POR_MIN_DUCHA +
        actividades.get("manos", 0) * LITROS_POR_LAVADO_MANOS
    )

    luz = (
        actividades.get("tv", 0) * KWH_POR_HORA_TV +
        actividades.get("pc", 0) * KWH_POR_HORA_PC +
        actividades.get("celular", 0) * KWH_POR_HORA_CELULAR +
        actividades.get("aire", 0) * KWH_POR_HORA_AIRE +
        actividades.get("focos", 0) * KWH_POR_HORA_LUZ
    )

    return round(agua, 2), round(luz, 4)


def analizar_consumo_rapido(agua, luz):
    resultado = {
        "agua": {"nivel": "", "consejo": ""},
        "luz": {"nivel": "", "consejo": ""}
    }

    if agua < 100:
        resultado["agua"] = {"nivel": "Eco-Amigable", "consejo": "¡Excelente! Estás ahorrando agua como un experto."}
    elif agua < 250:
        resultado["agua"] = {"nivel": "Normal", "consejo": "Buen balance. Intenta acortar tu ducha 1 minuto más."}
    else:
        resultado["agua"] = {"nivel": "Elevado", "consejo": "¡Atención! Tu huella hídrica está subiendo. Reutiliza agua."}

    if luz < 0.5:
        resultado["luz"] = {"nivel": "Bajo Impacto", "consejo": "¡Genial! Tu huella de carbono es mínima hoy."}
    elif luz < 1.5:
        resultado["luz"] = {"nivel": "Moderado", "consejo": "Considera apagar los dispositivos en modo stand-by."}
    else:
        resultado["luz"] = {"nivel": "Alto", "consejo": "Consumo alto. Aprovecha más la luz natural y desconecta."}

    return resultado


def comparar_ods_rapido(agua, luz, personas=1):
    agua_rec = 100 * personas
    luz_rec = 2.5 * personas
    return {
        "agua": {"real": agua, "recomendado": agua_rec, "diferencia": round(agua - agua_rec, 2)},
        "luz": {"real": luz, "recomendado": luz_rec, "diferencia": round(luz - luz_rec, 2)}
    }


# -----------------------
# CONSTANTES (AGUA - ESCOLAR)
# -----------------------

LITROS_POR_CARGA_LAVADORA = 70
LITROS_POR_MIN_LLAVE_COCINA = 6
LITROS_MANGUERA_POR_MIN = 15
LITROS_BALDE = 10

LITROS_DESCARGA_ANTIGUO = 12
LITROS_DESCARGA_MODERNO = 6
LITROS_DESCARGA_DEFAULT = 9

LITROS_FUGA_LEVE_DIA = 20
LITROS_FUGA_MEDIA_DIA = 60


def nivel_agua_por_persona(litros_por_persona_dia):
    if litros_por_persona_dia <= 120:
        return ("Eco", "¡Excelente! Estás dentro de un consumo recomendado.")
    if litros_por_persona_dia <= 180:
        return ("Moderado", "Vas bien, pero aún puedes reducir ducha o mejorar hábitos.")
    return ("Alto", "Consumo alto. Revisa duchas, lavadora, manguera o posibles fugas.")


def comparar_meta_agua(agua_litros_dia, personas=1):
    recomendado = 120 * personas
    return {
        "real": round(agua_litros_dia, 2),
        "recomendado": round(recomendado, 2),
        "diferencia": round(agua_litros_dia - recomendado, 2)
    }


def calcular_agua_escolar(payload):
    personas = int(payload.get("personas", 1))

    ducha_min = int(payload.get("ducha_min", 8))
    duchas_dia = int(payload.get("duchas_dia", max(personas, 1)))

    tipo_inodoro = payload.get("tipo_inodoro", "nose")
    if tipo_inodoro == "antiguo":
        litros_descarga = LITROS_DESCARGA_ANTIGUO
    elif tipo_inodoro == "moderno":
        litros_descarga = LITROS_DESCARGA_MODERNO
    else:
        litros_descarga = LITROS_DESCARGA_DEFAULT

    descargas_dia = personas * 5

    lavadora_sem = int(payload.get("lavadora_sem", 3))
    lavadora_dia = lavadora_sem / 7.0

    platos = payload.get("platos", "llave_abierta")
    if platos == "llave_abierta":
        litros_platos_dia = LITROS_POR_MIN_LLAVE_COCINA * 10
    elif platos == "recipiente":
        litros_platos_dia = 25
    else:
        litros_platos_dia = 15

    exterior = payload.get("exterior", "no_aplica")
    if exterior == "manguera":
        litros_exterior_sem = LITROS_MANGUERA_POR_MIN * 10
    elif exterior == "balde":
        litros_exterior_sem = LITROS_BALDE * 5
    else:
        litros_exterior_sem = 0
    litros_exterior_dia = litros_exterior_sem / 7.0

    fuga = payload.get("fuga", "no")
    if fuga == "si":
        litros_fugas_dia = LITROS_FUGA_MEDIA_DIA
    elif fuga == "nose":
        litros_fugas_dia = LITROS_FUGA_LEVE_DIA
    else:
        litros_fugas_dia = 0

    litros_ducha_dia = ducha_min * LITROS_POR_MIN_DUCHA * duchas_dia
    litros_inodoro_dia = descargas_dia * litros_descarga
    litros_lavadora_dia = lavadora_dia * LITROS_POR_CARGA_LAVADORA

    detalle = {
        "ducha": round(litros_ducha_dia, 2),
        "inodoro": round(litros_inodoro_dia, 2),
        "lavadora": round(litros_lavadora_dia, 2),
        "platos": round(litros_platos_dia, 2),
        "exterior": round(litros_exterior_dia, 2),
        "fugas": round(litros_fugas_dia, 2),
    }

    agua_dia = round(sum(detalle.values()), 2)
    agua_mes = round(agua_dia * 30, 2)
    lppd = round(agua_dia / max(personas, 1), 2)

    return {
        "personas": personas,
        "agua_dia": agua_dia,
        "agua_mes": agua_mes,
        "litros_por_persona_dia": lppd,
        "detalle": detalle
    }


def calcular_porcentajes(detalle: dict):
    total = sum(detalle.values()) if detalle else 0
    if total <= 0:
        porcentajes = {k: 0 for k in detalle.keys()}
        top_key = None
    else:
        porcentajes = {k: round((v / total) * 100, 1) for k, v in detalle.items()}
        top_key = max(detalle, key=detalle.get)

    top_info = {
        "categoria": top_key,
        "litros": round(detalle.get(top_key, 0), 2) if top_key else 0,
        "pct": porcentajes.get(top_key, 0) if top_key else 0
    }
    return porcentajes, top_info


def recomendacion_por_top(top_categoria: str):
    recomendaciones = {
        "ducha": "Reduce 2 minutos la ducha: podrías ahorrar ~24 litros por persona al día (aprox.).",
        "inodoro": "Si el inodoro es antiguo, considera ahorro/doble descarga o revisa si hay fugas internas.",
        "lavadora": "Usa la lavadora con carga completa y modo eco. Evita lavados con poca ropa.",
        "platos": "Cierra la llave mientras enjabonas o usa un recipiente/balde para lavar.",
        "exterior": "Evita la manguera. Un balde reduce muchísimo el consumo en patios o autos.",
        "fugas": "Si hay goteos, repáralos. Una fuga pequeña puede desperdiciar muchos litros al mes."
    }
    return recomendaciones.get(top_categoria, "Pequeños cambios diarios generan grandes ahorros de agua.")


# -----------------------
# RUTA PRINCIPAL
# -----------------------

@app.route("/", methods=["GET", "POST"])
def inicio():
    db = load_db()

    data = None
    resultado = None
    comparacion = None
    ultimo_log = None
    error = None

    if request.method == "POST":
        try:
            modo = request.form.get("modo", "rapido")

            # ======================
            # MODO RÁPIDO
            # ======================
            if modo == "rapido":
                actividades = {
                    "ducha": float(request.form.get("ducha", 0) or 0),
                    "manos": float(request.form.get("manos", 0) or 0),
                    "tv": float(request.form.get("tv", 0) or 0),
                    "pc": float(request.form.get("pc", 0) or 0),
                    "celular": float(request.form.get("celular", 0) or 0),
                    "aire": float(request.form.get("aire", 0) or 0),
                    "focos": float(request.form.get("focos", 0) or 0)
                }

                agua, luz = calcular_recursos_rapido(actividades)

                data = {"modo": "rapido", "agua": agua, "luz": luz, "actividades": actividades}
                resultado = analizar_consumo_rapido(agua, luz)
                comparacion = comparar_ods_rapido(agua, luz, personas=1)

                puntos = calcular_puntos_rapido(agua * 30, luz * 30)
                old_level = db["user"]["level"]
                new_level = update_progression(db, puntos)

                db["user"]["history"].append({
                    "fecha": datetime.now().strftime("%d/%m %H:%M"),
                    "agua": agua,
                    "luz": luz,
                    "puntos": puntos,
                    "modo": "rapido"
                })

                if len(db["user"]["history"]) > 10:
                    db["user"]["history"].pop(0)

                save_db(db)
                ultimo_log = {"puntos": puntos, "subio_nivel": new_level > old_level}

            # ======================
            # MODO AGUA (10 preguntas)
            # ======================
            elif modo == "escolar":
                payload = {
                    "personas": request.form.get("personas", 1),
                    "ducha_min": request.form.get("ducha_min", 8),
                    "duchas_dia": request.form.get("duchas_dia", 1),
                    "tipo_inodoro": request.form.get("tipo_inodoro", "nose"),
                    "lavadora_sem": request.form.get("lavadora_sem", 3),
                    "platos": request.form.get("platos", "llave_abierta"),
                    "exterior": request.form.get("exterior", "no_aplica"),
                    "fuga": request.form.get("fuga", "no"),
                    "factura": request.form.get("factura", ""),
                    "compromiso": (request.form.get("compromiso", "") or "").strip(),
                }

                calc = calcular_agua_escolar(payload)
                porcentajes, top_info = calcular_porcentajes(calc["detalle"])

                nivel, consejo_base = nivel_agua_por_persona(calc["litros_por_persona_dia"])
                consejo_top = recomendacion_por_top(top_info["categoria"]) if top_info["categoria"] else ""

                recomendacion_principal = consejo_top
                consejo_final = f"{consejo_base} {consejo_top}".strip()

                data = {
                    "modo": "escolar",
                    "personas": calc["personas"],
                    "agua_dia": calc["agua_dia"],
                    "agua_mes": calc["agua_mes"],
                    "litros_por_persona_dia": calc["litros_por_persona_dia"],
                    "detalle": calc["detalle"],
                    "porcentajes": porcentajes,
                    "top_info": top_info,
                    "factura": payload["factura"],
                    "compromiso": payload["compromiso"],
                    "recomendacion_principal": recomendacion_principal
                }

                resultado = {
                    "agua": {"nivel": nivel, "consejo": consejo_final},
                    "luz": {"nivel": "", "consejo": ""}
                }

                comparacion = {"agua": comparar_meta_agua(calc["agua_dia"], calc["personas"]), "luz": None}

                puntos = calcular_puntos_agua(calc["agua_mes"])
                old_level = db["user"]["level"]
                new_level = update_progression(db, puntos)

                # Historial: guardamos agua diaria y luz = 0 para no romper gráfica
                db["user"]["history"].append({
                    "fecha": datetime.now().strftime("%d/%m %H:%M"),
                    "agua": calc["agua_dia"],
                    "luz": 0,
                    "puntos": puntos,
                    "modo": "escolar"
                })

                if len(db["user"]["history"]) > 10:
                    db["user"]["history"].pop(0)

                save_db(db)
                ultimo_log = {"puntos": puntos, "subio_nivel": new_level > old_level}

            else:
                error = "Modo no soportado."

        except ValueError:
            error = "Por favor, ingresa solo números válidos."

    return render_template(
        "index.html",
        resultado=resultado,
        data=data,
        comparacion=comparacion,
        error=error,
        user=db["user"],
        ultimo_log=ultimo_log
    )


if __name__ == "__main__":
    app.run(debug=True)
