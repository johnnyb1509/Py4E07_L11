"""Serve the dashboard and its read-only JSON API through Flask."""
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from .analytics import HORIZONS, prepare, summarize
from .config import load_config
from .data import PRODUCTS, WAREHOUSES, build_database, weekly_groups

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


def create_app():
    app = Flask(__name__, template_folder=str(FRONTEND / "templates"),
                static_folder=str(FRONTEND / "static"))
    app.config.update(load_config())
    db = build_database()
    try:
        series = prepare(weekly_groups(db))
    finally:
        db.close()
    products = [(row[0], row[1]) for row in PRODUCTS]
    warehouses = [(row[0], row[1]) for row in WAREHOUSES]

    @app.get("/")
    def dashboard():
        return render_template("index.html", products=products, warehouses=warehouses, horizons=HORIZONS,
                               team_name=app.config["TEAM_NAME"])

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/config")
    def config():
        # Public URL: report that a secret exists, never its value.
        return jsonify(team=app.config["TEAM_NAME"], secret_configured=bool(app.config["SECRET_KEY"]))

    @app.get("/api/dashboard")
    def api_dashboard():
        args = request.args
        sku = args.get("sku", "all")
        warehouse = args.get("warehouse", "all")
        try:
            horizon = int(args.get("horizon", "8"))
            uplift = int(args.get("uplift", "0"))
        except ValueError:
            return jsonify(error="Kỳ dự báo và kịch bản phải là số nguyên."), 400
        if (sku not in {"all", *(key for key, _ in products)}
                or warehouse not in {"all", *(key for key, _ in warehouses)}
                or horizon not in HORIZONS or not -20 <= uplift <= 30):
            return jsonify(error="Bộ lọc hoặc kịch bản nằm ngoài phạm vi hỗ trợ."), 400
        return jsonify(summarize(series, sku, warehouse, horizon, uplift))

    return app
