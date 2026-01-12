from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from pathlib import Path
import json
import csv

app = Flask(__name__)
CORS(app)  # autorise le frontend (http.server) à appeler l’API

BASE_DIR = Path(__file__).parent
SUBMISSIONS_DIR = BASE_DIR / "submissions"
SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)

CSV_FILE = SUBMISSIONS_DIR / "submissions.csv"


def now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def save_json(payload: dict) -> str:
    ts = now_stamp()
    fp = SUBMISSIONS_DIR / f"submission_{ts}.json"
    fp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(fp)


def flatten_for_csv(payload: dict) -> dict:
    """Transforme la soumission JSON en ligne CSV simple."""
    profile = payload.get("profile", {})
    tools = payload.get("tools_likert", {})
    skills = payload.get("skills", [])
    free_text = payload.get("free_text", "")

    return {
        "submitted_at": payload.get("meta", {}).get("submitted_at", ""),
        "received_at": payload.get("meta", {}).get("received_at", ""),
        "status": profile.get("status", ""),
        "sector": profile.get("sector", ""),
        "role_or_goal": profile.get("role_or_goal", ""),
        "skills": "; ".join(skills) if isinstance(skills, list) else str(skills),
        "sql_level": tools.get("sql", ""),
        "python_level": tools.get("python", ""),
        "excel_level": tools.get("excel", ""),
        "bi_level": tools.get("bi", ""),
        "ml_level": tools.get("ml", ""),
        "free_text": free_text,
    }


def append_csv_row(row: dict) -> None:
    """Ajoute une ligne à submissions.csv (crée le fichier si besoin)."""
    file_exists = CSV_FILE.exists()
    with CSV_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/submit")
def submit():
    try:
        payload = request.get_json(force=True)
        if not payload:
            return jsonify({"ok": False, "error": "Empty payload"}), 400

        # Validation minimale de la structure attendue depuis ton frontend
        required_top = ["profile", "skills", "tools_likert", "free_text"]
        for k in required_top:
            if k not in payload:
                return jsonify({"ok": False, "error": f"Missing key: {k}"}), 400

        profile = payload.get("profile", {})
        if not profile.get("status") or not profile.get("sector") or not profile.get("role_or_goal"):
            return jsonify({"ok": False, "error": "Missing required profile fields"}), 400

        if not isinstance(payload.get("skills"), list) or len(payload["skills"]) == 0:
            return jsonify({"ok": False, "error": "skills must be a non-empty list"}), 400

        if not str(payload.get("free_text", "")).strip():
            return jsonify({"ok": False, "error": "free_text is required"}), 400

        # Ajout metadata réception
        payload["meta"] = payload.get("meta", {})
        payload["meta"]["received_at"] = datetime.now().isoformat(timespec="seconds")

        # Sauvegarde JSON
        saved_json_path = save_json(payload)

        # (Optionnel) Sauvegarde CSV
        row = flatten_for_csv(payload)
        append_csv_row(row)

        return jsonify({
            "ok": True,
            "saved_json_path": saved_json_path,
            "saved_csv_path": str(CSV_FILE),
        })

    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


if __name__ == "__main__":
    # http://127.0.0.1:8000
    app.run(host="127.0.0.1", port=8000, debug=True)
