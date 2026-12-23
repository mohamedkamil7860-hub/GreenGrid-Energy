import json
import os
import time
import logging
import uuid
 
from pathlib import Path
from flask import Flask, jsonify, render_template, request, g
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
 
app = Flask(__name__)
 
logging.basicConfig(level=logging.INFO)
 
APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")
 
DATA_FILE = Path(__file__).parent / "data" / "facilities.json"
 
REQUEST_COUNT = Counter(
    "greengrid_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)
 
REQUEST_LATENCY = Histogram(
    "greengrid_http_request_duration_seconds",
    "HTTP request duration",
    ["endpoint"]
)
 
 
def load_facilities():
    with open(DATA_FILE, "r") as file:
        return json.load(file)
 
 
@app.before_request
def before_request():
    g.start_time = time.time()
    g.request_id = str(uuid.uuid4())
 
 
@app.after_request
def after_request(response):
    duration = time.time() - g.start_time
 
    if request.path != "/metrics":
        REQUEST_COUNT.labels(
            request.method,
            request.path,
            str(response.status_code)
        ).inc()
 
        REQUEST_LATENCY.labels(
            request.path
        ).observe(duration)
 
    app.logger.info(
        "Request ID: %s | Method: %s | Path: %s | Status: %s | Duration: %.4f",
        g.request_id,
        request.method,
        request.path,
        response.status_code,
        duration
    )
 
    response.headers["X-Request-ID"] = g.request_id
 
    return response
 
 
@app.route("/")
def dashboard():
    facilities = load_facilities()
 
    total_generation = sum(
        facility["generation"] for facility in facilities
    )
 
    offline_count = sum(
        1 for facility in facilities
        if facility["status"] == "Offline"
    )
 
    return render_template(
        "index.html",
        facilities=facilities,
        total_facilities=len(facilities),
        total_generation=total_generation,
        offline_count=offline_count,
        version=APP_VERSION
    )
 
 
@app.route("/api/facilities")
def get_facilities():
    return jsonify(load_facilities())
 
 
@app.route("/health")
def health():
    if os.getenv("SIMULATE_FAILURE", "false").lower() == "true":
        app.logger.error("Simulated application failure")
        return jsonify({
            "status": "unhealthy",
            "version": APP_VERSION
        }), 503
 
    return jsonify({
        "status": "healthy",
        "version": APP_VERSION
    }), 200
 
 
@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {
        "Content-Type": CONTENT_TYPE_LATEST
    }
 
 
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
 