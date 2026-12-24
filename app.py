
from flask import Flask, jsonify, render_template
import threading
import time
import requests
from random import choice

app = Flask(__name__)

API_URL = "https://safechat-14mq.onrender.com"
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
                response = session.get(
                    API_URL,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                    headers={"Accept": "application/json"}
                )

                response.raise_for_status()
                payload = response.json()

                with state_lock:
                    shared_state["data"] = payload
                    shared_state["last_success"] = time.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                    shared_state["last_error"] = None

            except requests.RequestException as exc:
                with state_lock:
                    shared_state["last_error"] = str(exc)

            stop_event.wait(choice(range(15, 50)))

    finally:
        session.close()


@app.route("/status")
def status():
    return render_template("index.html")


@app.route("/")
def index():
    with state_lock:
        return jsonify(dict(shared_state))


stop_event = threading.Event()

worker = threading.Thread(
    target=poll_api,
    args=(stop_event,),
    daemon=False,
    name="API-Polling-Thread"
)


if __name__ == "__main__":
    worker.start()

    try:
        app.run(
            host="127.0.0.1",
            port=5000,
            debug=False,
            use_reloader=False,
            threaded=True
        )

    finally:
        stop_event.set()
        worker.join()
