import json
import os
from datetime import datetime, timezone
from urllib.parse import urlparse
from flask import Flask, jsonify, redirect, render_template, request, url_for


def create_app(storage_path=None):
    app = Flask(__name__)
    default_storage = os.path.join(os.path.dirname(os.path.abspath(__file__)), "submissions.json")
    app.config["STORAGE_PATH"] = storage_path or os.environ.get("SUBMISSIONS_FILE", default_storage)

    def load_submissions():
        path = app.config["STORAGE_PATH"]
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save_submissions(submissions):
        path = app.config["STORAGE_PATH"]
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(submissions, fh, indent=2)

    def validate_submission(student_name, reg_number, assignment_title, submission_url):
        errors = []
        if not student_name or not student_name.strip():
            errors.append("Student name is required.")
        if not reg_number or not reg_number.strip():
            errors.append("Registration number is required.")
        if not assignment_title or not assignment_title.strip():
            errors.append("Assignment title is required.")
        if not submission_url or not submission_url.strip():
            errors.append("Submission URL is required.")
        else:
            parsed = urlparse(submission_url.strip())
            if parsed.scheme not in ("http", "https") or not parsed.netloc or "." not in parsed.netloc:
                errors.append("Submission URL must be a valid http or https URL.")
        return errors

    @app.route("/", methods=["GET"])
    def index():
        submissions = load_submissions()
        return render_template("index.html", submissions=submissions, errors=[], form_data={})

    @app.route("/submit", methods=["POST"])
    def submit():
        is_json = request.is_json
        payload = request.get_json(silent=True) if is_json else request.form

        student_name = (payload.get("student_name") or "").strip()
        reg_number = (payload.get("reg_number") or "").strip()
        assignment_title = (payload.get("assignment_title") or "").strip()
        submission_url = (payload.get("submission_url") or "").strip()

        errors = validate_submission(student_name, reg_number, assignment_title, submission_url)
        if errors:
            if is_json:
                return jsonify({"status": "rejected", "errors": errors}), 400
            submissions = load_submissions()
            return (
                render_template(
                    "index.html",
                    submissions=submissions,
                    errors=errors,
                    form_data={
                        "student_name": student_name,
                        "reg_number": reg_number,
                        "assignment_title": assignment_title,
                        "submission_url": submission_url,
                    },
                ),
                400,
            )

        record = {
            "id": len(load_submissions()) + 1,
            "student_name": student_name,
            "reg_number": reg_number,
            "assignment_title": assignment_title,
            "submission_url": submission_url,
            "submitted_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        }
        submissions = load_submissions()
        submissions.append(record)
        save_submissions(submissions)

        if is_json:
            return jsonify({"status": "saved", "submission": record}), 201
        return redirect(url_for("index"))

    @app.route("/api/submissions", methods=["GET"])
    def list_submissions():
        return jsonify({"submissions": load_submissions()}), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
