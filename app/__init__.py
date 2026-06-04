from flask import Flask

from app.config import get_settings
from app.routes import main_bp

SECRET_KEY_CONFIG = "SECRET_KEY"
JSON_SORT_KEYS_CONFIG = "JSON_SORT_KEYS"


def create_app() -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    settings = get_settings()
    app.config.from_mapping(settings.model_dump())
    app.config[SECRET_KEY_CONFIG] = settings.secret_key
    app.config[JSON_SORT_KEYS_CONFIG] = False
    app.register_blueprint(main_bp)
    return app
