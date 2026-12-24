import threading
import time
import requests
from flask import Flask, jsonify, render_template
from random import choice

app = Flask(__name__)

API_URL = "https://safechat-14mq.onrender.com"  # Replace with your API endpoint

REQUEST_TIMEOUT_SECONDS = 10

state_lock = threading.Lock()
shared_state = {
    "data": None,
    "last_success": None,
    "last_error": None,
}

def poll_api(stop_event: threading.Event) -> None:
    session = requests.Session()
    try:
        while not stop_event.is_set():
            try:
                response = session.get(API_URL, timeout=REQUEST_TIMEOUT_SECONDS, headers={"Accept": "application/json", "User-Agent": "SafeChat-API-Poller/1.0"})
                response.raise_for_status()
                payload = response.json()
                
                # print(f"Successfully fetched data: {payload}")
                
                with state_lock:
                    shared_state["data"] = payload
                    shared_state["last_success"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    shared_state["last_error"] = None
            except requests.RequestException as exc:
                # Keep the previous good data and record the failure
                with state_lock:
                    shared_state["last_error"] = str(exc)

            stop_event.wait(choice([i for i in range(15, 50)]))  # Randomized wait to avoid thundering herd
    finally:
        session.close()

@app.route("/status")
def status():
    return render_template("index.html")

@app.route("/")
def index():
    with state_lock:
        snapshot = dict(shared_state)
    return jsonify(snapshot)


if __name__ == "__main__":
    stop_event = threading.Event()
    worker = threading.Thread(
        target=poll_api,
        args=(stop_event,),
        daemon=True,
    )
    worker.start()

    try:
        app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
    finally:
        stop_event.set()
        worker.join(timeout=2)
