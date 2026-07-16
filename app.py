
import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash


app = Flask(__name__)

database_url = os.getenv("DATABASE_URL", "sqlite:///concurso.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion")

db = SQLAlchemy(app)

ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "cambiar123")
ADMIN_PASSWORD_HASH = generate_password_hash(ADMIN_PASSWORD)

PARTICIPANTES_INICIALES = [
    "Eduardo",
    "Edson",
    "Xiomar",
    "Jonathan",
    "Anyelo",
    "Luis Angel",
    "Jhostein",
    "Robin",
    "Jhunior",
    "Frank",
    "Luis S",
    "Juan",
    "Anthony",
]


class Configuracion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    semana = db.Column(db.Integer, nullable=False, default=1)
    tienda = db.Column(db.String(100), nullable=False, default="PH56")
    supervisor = db.Column(db.String(100), nullable=False, default="EDUARDO VEGA")


class Participante(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    puntos = db.Column(db.Integer, nullable=False, default=0)


class Movimiento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    participante = db.Column(db.String(100), nullable=False)
    cambio = db.Column(db.Integer, nullable=False)
    fecha = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Ganador(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    semana = db.Column(db.Integer, nullable=False)
    ganador = db.Column(db.String(255), nullable=False)
    puntos = db.Column(db.Integer, nullable=False)
    fecha_cierre = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


def inicializar_datos():
    db.create_all()

    if Configuracion.query.first() is None:
        db.session.add(
            Configuracion(
                semana=1,
                tienda=os.getenv("TIENDA", "PH56"),
                supervisor=os.getenv("SUPERVISOR", "EDUARDO VEGA"),
            )
        )

    if Participante.query.count() == 0:
        for nombre in PARTICIPANTES_INICIALES:
            db.session.add(Participante(nombre=nombre, puntos=0))

    db.session.commit()


with app.app_context():
    inicializar_datos()


def requiere_admin(funcion):
    @wraps(funcion)
    def decorada(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return funcion(*args, **kwargs)

    return decorada


def obtener_ranking():
    return Participante.query.order_by(
        Participante.puntos.desc(),
        Participante.nombre.asc(),
    ).all()


@app.get("/")
def publico():
    configuracion = Configuracion.query.first()
    ranking = obtener_ranking()
    ganadores = Ganador.query.order_by(Ganador.id.desc()).limit(8).all()

    return render_template(
        "publico.html",
        configuracion=configuracion,
        ranking=ranking,
        ganadores=ganadores,
    )


@app.get("/api/ranking")
def api_ranking():
    configuracion = Configuracion.query.first()
    ranking = obtener_ranking()

    return jsonify(
        {
            "semana": configuracion.semana,
            "tienda": configuracion.tienda,
            "supervisor": configuracion.supervisor,
            "actualizado": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "ranking": [
                {
                    "nombre": participante.nombre,
                    "puntos": participante.puntos,
                }
                for participante in ranking
            ],
        }
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        contrasena = request.form.get("contrasena", "")

        if usuario == ADMIN_USER and check_password_hash(
            ADMIN_PASSWORD_HASH,
            contrasena,
        ):
            session["admin"] = True
            return redirect(url_for("admin"))

        flash("Usuario o contraseña incorrectos.", "error")

    return render_template("login.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("publico"))


@app.get("/admin")
@requiere_admin
def admin():
    configuracion = Configuracion.query.first()
    ranking = obtener_ranking()
    movimientos = Movimiento.query.order_by(
        Movimiento.id.desc()
    ).limit(20).all()
    ganadores = Ganador.query.order_by(
        Ganador.id.desc()
    ).limit(10).all()

    return render_template(
        "admin.html",
        configuracion=configuracion,
        ranking=ranking,
        movimientos=movimientos,
        ganadores=ganadores,
    )


@app.post("/admin/puntos")
@requiere_admin
def cambiar_puntos():
    participante_id = request.form.get("participante_id", type=int)
    cambio = request.form.get("cambio", type=int)

    if participante_id is None or cambio not in {-1, 1, 5, 10}:
        flash("Solicitud de puntos inválida.", "error")
        return redirect(url_for("admin"))

    participante = db.session.get(Participante, participante_id)

    if participante is None:
        flash("No se encontró al participante.", "error")
        return redirect(url_for("admin"))

    puntos_anteriores = participante.puntos
    participante.puntos = max(0, participante.puntos + cambio)
    cambio_real = participante.puntos - puntos_anteriores

    if cambio_real != 0:
        db.session.add(
            Movimiento(
                participante=participante.nombre,
                cambio=cambio_real,
            )
        )

    db.session.commit()
    flash(f"Puntaje actualizado para {participante.nombre}.", "ok")
    return redirect(url_for("admin"))


@app.post("/admin/nueva-semana")
@requiere_admin
def nueva_semana():
    configuracion = Configuracion.query.first()
    ranking = obtener_ranking()

    if ranking:
        mayor_puntaje = ranking[0].puntos
        nombres = [
            participante.nombre
            for participante in ranking
            if participante.puntos == mayor_puntaje
        ]

        db.session.add(
            Ganador(
                semana=configuracion.semana,
                ganador=", ".join(nombres),
                puntos=mayor_puntaje,
            )
        )

    for participante in ranking:
        participante.puntos = 0

    configuracion.semana += 1
    db.session.commit()

    flash("Nueva semana iniciada correctamente.", "ok")
    return redirect(url_for("admin"))


@app.post("/admin/reiniciar")
@requiere_admin
def reiniciar():
    configuracion = Configuracion.query.first()

    for participante in Participante.query.all():
        participante.puntos = 0

    Movimiento.query.delete()
    Ganador.query.delete()
    configuracion.semana = 1

    db.session.commit()
    flash("El concurso volvió a la Semana 1.", "ok")
    return redirect(url_for("admin"))


@app.post("/admin/configuracion")
@requiere_admin
def actualizar_configuracion():
    configuracion = Configuracion.query.first()

    tienda = request.form.get("tienda", "").strip()
    supervisor = request.form.get("supervisor", "").strip()

    if tienda:
        configuracion.tienda = tienda

    if supervisor:
        configuracion.supervisor = supervisor

    db.session.commit()
    flash("Información de la tienda actualizada.", "ok")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)
