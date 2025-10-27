# app.py
import os
from flask import Flask, jsonify
from flask_cors import CORS
from db import db
from routes import bp as api_bp
from models import Expense  # ensure model is imported so table exists
from dotenv import load_dotenv

load_dotenv()  # optional: read .env

def create_app():
    app = Flask(__name__)
    CORS(app)

    # Prefer environment variable, fallback to local config
    database_url = os.environ.get("DATABASE_URL") or \
        "postgresql://postgres:0000@127.0.0.1:5432/expensewise"
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    app.register_blueprint(api_bp)

    # create tables once at startup in app context
    with app.app_context():
        db.create_all()

    @app.get("/")
    def index():
        return jsonify({"message": "ExpenseWise API is running"})

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
