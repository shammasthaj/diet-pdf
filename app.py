#!/usr/bin/env python3
"""Mobile-friendly web app for luxury diet PDF generation."""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request, send_from_directory

from excel_io import create_sample_excel, create_template_bytes, export_excel, parse_excel, validate_plan_data
from pdf_generator import BASE_DIR, generate_pdf_bytes

app = Flask(
    __name__,
    static_folder="static",
    template_folder="templates",
)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB for Excel uploads


def _local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/manifest.json")
def manifest():
    return send_from_directory(app.static_folder, "manifest.json", mimetype="application/manifest+json")


@app.route("/sw.js")
def service_worker():
    return send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")


@app.route("/api/sample")
def sample_data():
    sample_path = BASE_DIR / "data" / "sample_client.json"
    return jsonify(json.loads(sample_path.read_text(encoding="utf-8")))


@app.route("/api/template.xlsx")
def download_template():
    return Response(
        create_template_bytes(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="diet_plan_template.xlsx"'},
    )


@app.route("/api/sample.xlsx")
def download_sample():
    sample_path = BASE_DIR / "data" / "sample_client.xlsx"
    if not sample_path.exists():
        create_sample_excel(sample_path)
    return send_from_directory(
        sample_path.parent,
        sample_path.name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="sample_client.xlsx",
    )


@app.route("/api/import-excel", methods=["POST"])
def import_excel():
    try:
        file = request.files.get("file")
        if not file:
            return jsonify({"error": "No file uploaded"}), 400
        if not file.filename.lower().endswith((".xlsx", ".xlsm")):
            return jsonify({"error": "Please upload an .xlsx file"}), 400

        data = parse_excel(file.read())
        return jsonify(data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Could not read Excel file: {exc}"}), 500


@app.route("/api/export-excel", methods=["POST"])
def export_excel_route():
    try:
        data = request.get_json(force=True)
        validate_plan_data(data)
        xlsx_bytes = export_excel(data)
        client_name = data["client"]["name"].strip().replace(" ", "_") or "diet_plan"
        return Response(
            xlsx_bytes,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{client_name}.xlsx"'},
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/generate", methods=["POST"])
def generate():
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "No data provided"}), 400
        validate_plan_data(data)

        pdf_bytes = generate_pdf_bytes(data)
        client_name = data["client"]["name"].strip().replace(" ", "_")
        filename = f"{client_name}_diet_plan.pdf"

        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(pdf_bytes)),
            },
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/generate-excel", methods=["POST"])
def generate_from_excel():
    """Upload Excel file and get PDF directly — one-step workflow."""
    try:
        file = request.files.get("file")
        if not file:
            return jsonify({"error": "No file uploaded"}), 400
        if not file.filename.lower().endswith((".xlsx", ".xlsm")):
            return jsonify({"error": "Please upload an .xlsx file"}), 400

        data = parse_excel(file.read())
        pdf_bytes = generate_pdf_bytes(data)
        client_name = data["client"]["name"].strip().replace(" ", "_")
        filename = f"{client_name}_diet_plan.pdf"

        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(pdf_bytes)),
            },
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "local_ip": _local_ip(),
        "cloud": bool(os.environ.get("RENDER") or os.environ.get("RAILWAY_ENVIRONMENT")),
    })


if __name__ == "__main__":
    ip = _local_ip()
    port = int(os.environ.get("PORT", 5050))
    print("\n  Diet PDF Studio")
    print("  ─────────────────────────────────")
    print(f"  On this device:  http://127.0.0.1:{port}")
    print(f"  On your phone:   http://{ip}:{port}")
    print("  (Phone must be on the same Wi-Fi network)\n")
    app.run(host="0.0.0.0", port=port, debug=False)