
import os
import hmac
import time
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)

GPS_API_KEY = os.environ.get("GPS_API_KEY", "")
GPS_TIMEOUT = 15

# ---------- PROJECT DIRECTORIES ----------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
ICONS_DIR = os.path.join(FRONTEND_DIR, "icons")

# ---------- LATEST GPS DATA ----------
latest_location = {
    "latitude": None,
    "longitude": None,
    "speed": None,
    "course": None,
    "updated_at": None
}


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/gps", methods=["POST"])
def receive_gps():
    if not GPS_API_KEY:
        return jsonify({"error": "Server API key is not configured"}), 503

    supplied_key = request.headers.get("X-API-Key", "")

    if not hmac.compare_digest(supplied_key, GPS_API_KEY):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    try:
        lat = float(data["latitude"])
        lon = float(data["longitude"])
        speed = float(data["speed"])

        course_value = data.get("course")
        course = float(course_value) if course_value is not None else None

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid coordinates")

        if not (0 <= speed <= 1000):
            raise ValueError("Invalid speed")

        if course is not None and not (0 <= course <= 360):
            raise ValueError("Invalid course")

        latest_location["latitude"] = lat
        latest_location["longitude"] = lon
        latest_location["speed"] = speed
        latest_location["course"] = course
        latest_location["updated_at"] = int(time.time())

        print(
            f"GPS received: {lat}, {lon}, "
            f"Speed: {speed} km/h, Course: {course}"
        )

        return jsonify({"success": True})

    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid GPS data"}), 400


@app.route("/location")
def get_location():
    updated_at = latest_location["updated_at"]

    if updated_at is None:
        age_seconds = None
        is_online = False
    else:
        age_seconds = max(0, int(time.time()) - updated_at)
        is_online = age_seconds <= GPS_TIMEOUT

    return jsonify({
        "latitude": latest_location["latitude"],
        "longitude": latest_location["longitude"],
        "speed": latest_location["speed"],
        "course": latest_location["course"],
        "updated_at": updated_at,
        "age_seconds": age_seconds,
        "is_online": is_online
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/manifest.webmanifest")
def manifest():
    response = send_from_directory(
        FRONTEND_DIR,
        "manifest.webmanifest",
        mimetype="application/manifest+json"
    )
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.route("/sw.js")
def service_worker():
    response = send_from_directory(
        FRONTEND_DIR,
        "sw.js",
        mimetype="application/javascript"
    )
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.route("/icons/<path:filename>")
def app_icons(filename):
    return send_from_directory(ICONS_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
