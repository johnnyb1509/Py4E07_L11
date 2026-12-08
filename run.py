"""Start the dashboard with Waitress:  python run.py"""
from waitress import serve

from backend.app import create_app

if __name__ == "__main__":
    app = create_app()
    port = app.config["PORT"]
    print(f"Dashboard: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    # Listen on localhost only. ngrok runs on this machine, so it can still reach the app.
    serve(app, host="127.0.0.1", port=port)
