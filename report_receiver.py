import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "received_reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


@app.route("/report", methods=["POST"])
def receive_report():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Invalid or missing JSON payload"}), 400

    received_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    build_number = data.get("build_number", "unknown")
    status = data.get("status", "UNKNOWN")
    record = {
        "received_at": received_at,
        "report": data,
    }

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"report_build_{build_number}_{status.lower()}_{timestamp}.json"
    filepath = os.path.join(REPORTS_DIR, filename)
    latest_path = os.path.join(REPORTS_DIR, "latest_report.json")

    with open(filepath, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=2)
    with open(latest_path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=2)

    print("=" * 60, flush=True)
    print(f"[Report Receiver] Received report at {received_at}", flush=True)
    print(f"  Job Name     : {data.get('job_name', 'N/A')}", flush=True)
    print(f"  Build Number : {build_number}", flush=True)
    print(f"  Agent Node   : {data.get('agent_node', 'N/A')}", flush=True)
    print(f"  Build Status : {status}", flush=True)
    print(
        f"  Tests        : total={data.get('total_tests', 0)}, "
        f"passed={data.get('passed_tests', 0)}, "
        f"failed={data.get('failed_tests', 0)}",
        flush=True,
    )
    print(f"  Saved To     : {filepath}", flush=True)
    print("=" * 60, flush=True)

    return jsonify({"message": "Report received successfully", "saved_file": filename}), 200


@app.route("/reports", methods=["GET"])
def list_reports():
    files = sorted(
        f for f in os.listdir(REPORTS_DIR)
        if f.endswith(".json") and f != "latest_report.json"
    )
    reports = []
    for fname in files:
        with open(os.path.join(REPORTS_DIR, fname), "r", encoding="utf-8") as fh:
            reports.append({"file": fname, "data": json.load(fh)})
    return jsonify({"count": len(reports), "reports": reports}), 200


@app.route("/", methods=["GET"])
def health():
    latest_path = os.path.join(REPORTS_DIR, "latest_report.json")
    latest = None
    if os.path.exists(latest_path):
        with open(latest_path, "r", encoding="utf-8") as fh:
            latest = json.load(fh)
    return jsonify({"service": "Local Jenkins Report Receiver", "port": 5001, "latest_report": latest}), 200


if __name__ == "__main__":
    print("Starting Local Flask Report Receiver on http://0.0.0.0:5001/report ...", flush=True)
    app.run(host="0.0.0.0", port=5001, debug=False)
