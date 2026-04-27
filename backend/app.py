import os
from flask import Flask, redirect, url_for, current_app
from flask_login import LoginManager, current_user
from backend.config import Config
from backend.database import db, User
from backend.auth import auth_bp
from backend.admin import admin_bp
from backend.company import company_bp
from backend.student import student_bp

login_manager = LoginManager()
login_manager.login_view = "auth.login"


def create_app():
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "..", "templates"),
        static_folder=os.path.join(BASE_DIR, "..", "static"),
        instance_relative_config=True,   # 🔥 IMPORTANT
    )

    # ---------- CONFIG ----------
    app.config.from_object(Config)

    # ---------- INSTANCE FOLDER ----------
    os.makedirs(app.instance_path, exist_ok=True)

    DB_PATH = os.path.join(app.instance_path, "placement.db")

    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ---------- INIT ----------
    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        db.create_all()
        create_default_admin()

    # ---------- BLUEPRINTS ----------
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(company_bp)
    app.register_blueprint(student_bp)

    return app


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def create_default_admin():
    admin = User.query.filter_by(email="admin@college.com").first()
    if not admin:
        admin = User(
            name="Admin",
            email="admin@college.com",
            password="admin123",
            role="admin",
            status="active",
        )
        db.session.add(admin)
        db.session.commit()