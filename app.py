from flask import Flask, redirect, url_for
from flask_login import LoginManager
from config import Config
from database.db import init_db, get_db, User, oid


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Init MongoDB
    init_db(app)

    # Init Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        db = get_db()
        doc = db.users.find_one({'_id': oid(user_id)})
        return User(doc) if doc else None

    # Register blueprints
    from blueprints.auth import auth_bp
    from blueprints.dashboard import dashboard_bp
    from blueprints.patients import patients_bp
    from blueprints.doctors import doctors_bp
    from blueprints.appointments import appointments_bp
    from blueprints.billing import billing_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(patients_bp)
    app.register_blueprint(doctors_bp)
    app.register_blueprint(appointments_bp)
    app.register_blueprint(billing_bp)

    import datetime
    app.jinja_env.globals['now'] = datetime.datetime.utcnow

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
