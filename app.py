from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    session,
    send_from_directory
)
from datetime import datetime
from dotenv import load_dotenv
from functools import wraps
import csv
import io
import os
import shutil
import sqlite3
import hmac

import database
import face_utils
from aws_s3 import upload_bytes
from aws_dynamodb import save_student, save_attendance
from aws_lambda import invoke_attendance_summary


load_dotenv()

app = Flask(__name__)

SECRET_KEY = os.environ.get("SECRET_KEY")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

if not SECRET_KEY or not ADMIN_PASSWORD:
    raise RuntimeError(
        "SECRET_KEY and ADMIN_PASSWORD must be set in .env"
    )

app.secret_key = SECRET_KEY

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(
        os.environ.get("SESSION_COOKIE_SECURE", "true").lower()
        == "true"
    )
)

database.init_db()


# ---------- SECURITY HELPERS ----------

def is_admin():
    return session.get("is_admin", False)


def admin_required(view_function):
    @wraps(view_function)
    def wrapped(*args, **kwargs):
        if not is_admin():
            return jsonify({
                "success": False,
                "message": "Please log in as admin first."
            }), 403

        return view_function(*args, **kwargs)

    return wrapped


@app.before_request
def protect_face_dataset_files():
    if (
        request.path.startswith("/static/dataset/")
        and not is_admin()
    ):
        return jsonify({
            "success": False,
            "message": "Admin login required."
        }), 403


@app.after_request
def prevent_response_caching(response):
    response.headers["Cache-Control"] = "no-store"
    return response


# ---------- PAGES ----------

@app.route("/")
def dashboard():
    stats = database.get_dashboard_stats()
    return render_template("dashboard.html", stats=stats)


@app.route("/register")
def register_page():
    return render_template("register.html")


@app.route("/attendance")
def attendance_page():
    return render_template("attendance.html")


@app.route("/records")
def records_page():
    admin_logged_in = is_admin()

    users = (
        database.get_all_users()
        if admin_logged_in else []
    )

    return render_template(
        "records.html",
        users=users,
        admin_logged_in=admin_logged_in
    )


# ---------- ADMIN ----------

@app.route("/admin/login", methods=["POST"])
def admin_login():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")

    if (
        isinstance(password, str)
        and hmac.compare_digest(password, ADMIN_PASSWORD)
    ):
        session.clear()
        session["is_admin"] = True

        return jsonify({"success": True}), 200

    return jsonify({
        "success": False,
        "message": "Incorrect admin password. Please try again."
    }), 401


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/admin/status")
def admin_status():
    return jsonify({"is_admin": is_admin()})


# ---------- CLEAR ALL DATA ----------

@app.route("/api/clear_all", methods=["POST"])
@admin_required
def api_clear_all():
    database.clear_all()

    if os.path.exists(face_utils.DATASET_DIR):
        shutil.rmtree(face_utils.DATASET_DIR)
        os.makedirs(face_utils.DATASET_DIR, exist_ok=True)

    if os.path.exists(face_utils.TRAINER_PATH):
        os.remove(face_utils.TRAINER_PATH)

    face_utils.reload_recognizer()

    return jsonify({"success": True})


# ---------- REGISTRATION ----------

@app.route("/api/check_duplicate_face", methods=["POST"])
@admin_required
def api_check_duplicate_face():
    data = request.get_json(silent=True) or {}
    image_data = data.get("image")

    if not image_data:
        return jsonify({
            "success": False,
            "message": "No image received."
        }), 400

    img = face_utils.decode_base64_image(image_data)
    face, box = face_utils.detect_largest_face(img)

    if face is None:
        return jsonify({
            "success": True,
            "face_found": False
        })

    user_id, confidence = face_utils.recognize_face(
        face,
        threshold=50
    )

    if user_id is None:
        return jsonify({
            "success": True,
            "face_found": True,
            "duplicate": False
        })

    user = database.get_user(user_id)

    return jsonify({
        "success": True,
        "face_found": True,
        "duplicate": True,
        "user": user
    })


@app.route("/api/register_user", methods=["POST"])
@admin_required
def api_register_user():
    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    reg_no = (data.get("reg_no") or "").strip()
    department = (data.get("department") or "").strip()

    if not name or not reg_no:
        return jsonify({
            "success": False,
            "message": "Please fill in both name and ID."
        }), 400

    try:
        user_id = database.add_user(
            name,
            reg_no,
            department
        )

    except sqlite3.IntegrityError:
        return jsonify({
            "success": False,
            "message": f'ID "{reg_no}" is already taken.'
        }), 400

    except Exception as error:
        print("REGISTRATION ERROR:", error)

        return jsonify({
            "success": False,
            "message": "Unable to save registration."
        }), 500

    # Synchronize the registered student with DynamoDB.
    try:
        student = database.get_user(user_id)

        if student:
            synced = save_student(
                user_id=student["id"],
                name=student["name"],
                reg_no=student["reg_no"],
                department=student["department"] or "",
                created_at=student["created_at"]
            )

            if synced:
                print(
                    f"Student {user_id} synchronized with DynamoDB."
                )
            else:
                print("WARNING: Student cloud synchronization failed.")

    except Exception as error:
        print("DYNAMODB STUDENT SYNC ERROR:", error)

    return jsonify({
        "success": True,
        "user_id": user_id
    })


# ---------- FACE CAPTURE ----------

@app.route("/api/capture_face", methods=["POST"])
@admin_required
def api_capture_face():
    data = request.get_json(silent=True) or {}

    user_id = data.get("user_id")
    index = data.get("index", 0)
    image_data = data.get("image")

    if not user_id or not image_data:
        return jsonify({
            "success": False,
            "message": "Missing user ID or image."
        }), 400

    img = face_utils.decode_base64_image(image_data)
    face, box = face_utils.detect_largest_face(img)

    if face is None:
        return jsonify({
            "success": False,
            "message": "Face not detected clearly."
        }), 400

    face_utils.save_face_sample(user_id, face, index)

    return jsonify({
        "success": True,
        "box": box
    })


@app.route("/api/train_model", methods=["POST"])
@admin_required
def api_train_model():
    people, samples = face_utils.train_model()
    face_utils.reload_recognizer()

    return jsonify({
        "success": True,
        "people": people,
        "samples": samples
    })


# ---------- USERS ----------

@app.route("/api/users", methods=["GET"])
@admin_required
def api_get_users():
    return jsonify(database.get_all_users())


@app.route("/api/user_photo/<int:user_id>")
@admin_required
def api_user_photo(user_id):
    path = os.path.join(
        "static",
        "dataset",
        str(user_id)
    )

    if os.path.exists(
        os.path.join(path, "reference.jpg")
    ):
        return send_from_directory(path, "reference.jpg")

    return "", 404


@app.route("/api/users/<int:user_id>", methods=["DELETE"])
@admin_required
def api_delete_user(user_id):
    database.delete_user(user_id)

    user_dataset_dir = os.path.join(
        "static",
        "dataset",
        str(user_id)
    )

    if os.path.exists(user_dataset_dir):
        shutil.rmtree(user_dataset_dir)

    face_utils.train_model()
    face_utils.reload_recognizer()

    return jsonify({"success": True})


# ---------- LIVE ATTENDANCE ----------

@app.route("/api/recognize", methods=["POST"])
@admin_required
def api_recognize():
    data = request.get_json(silent=True) or {}
    image_data = data.get("image")

    if not image_data:
        return jsonify({
            "success": False,
            "message": "No image received."
        }), 400

    img = face_utils.decode_base64_image(image_data)
    face, box = face_utils.detect_largest_face(img)

    if face is None:
        return jsonify({
            "success": True,
            "face_found": False
        })

    user_id, confidence = face_utils.recognize_face(face)

    if user_id is None:
        return jsonify({
            "success": True,
            "face_found": True,
            "box": box,
            "recognized": False,
            "confidence": confidence
        })

    user = database.get_user(user_id)

    today = datetime.now().strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M:%S")

    already_marked = database.has_marked_today(
        user_id,
        today
    )

    status = "already_marked"

    if not already_marked:
        # Save locally first.
        database.mark_attendance(
            user_id,
            today,
            now_time,
            confidence
        )

        status = "marked"

        # Then synchronize with DynamoDB.
        try:
            if user:
                synced = save_attendance(
                    user_id=user_id,
                    name=user["name"],
                    reg_no=user["reg_no"],
                    department=user["department"] or "",
                    date=today,
                    time=now_time,
                    confidence=confidence
                )

                if synced:
                    print(
                        f"Attendance for student {user_id} "
                        "synchronized with DynamoDB."
                    )
                else:
                    print("WARNING: Attendance cloud sync failed.")

        except Exception as error:
            print("DYNAMODB ATTENDANCE SYNC ERROR:", error)

    return jsonify({
        "success": True,
        "face_found": True,
        "box": box,
        "recognized": True,
        "user": user,
        "status": status,
        "confidence": confidence,
        "time": now_time
    })


# ---------- ATTENDANCE RECORDS ----------

@app.route("/api/records", methods=["GET"])
@admin_required
def api_records():
    date_filter = request.args.get("date")
    search = request.args.get("search")

    records = database.get_records(
        date_filter=date_filter,
        search=search
    )

    return jsonify(records)


# ---------- CSV EXPORT AND S3 ----------

@app.route("/api/export")
@admin_required
def api_export():
    date_filter = request.args.get("date")
    search = request.args.get("search")

    records = database.get_records(
        date_filter=date_filter,
        search=search
    )

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Name",
        "ID",
        "Department",
        "Date",
        "Time",
        "Confidence"
    ])

    for record in records:
        writer.writerow([
            record["name"],
            record["reg_no"],
            record["department"],
            record["date"],
            record["time"],
            record["confidence"]
        ])

    csv_content = output.getvalue()

    s3_status = "not_requested"

    if request.args.get("upload_to_s3") == "1":
        timestamp = datetime.now().strftime(
            "%Y%m%dT%H%M%S%f"
        )

        object_key = (
            f"attendance-exports/"
            f"attendance_records_{timestamp}.csv"
        )

        uploaded = upload_bytes(
            csv_content.encode("utf-8-sig"),
            object_key
        )

        s3_status = "success" if uploaded else "failed"

        if uploaded:
            print(
                f"Attendance report uploaded to S3: {object_key}"
            )
        else:
            print("WARNING: Attendance report S3 upload failed.")

    return Response(
        csv_content,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                "attachment;filename=attendance_records.csv",
            "X-S3-Upload-Status": s3_status
        }
    )


# ---------- AWS CLOUD SUMMARY ----------

@app.route("/api/cloud_summary", methods=["GET"])
@admin_required
def api_cloud_summary():
    try:
        summary = invoke_attendance_summary()
        return jsonify(summary), 200

    except Exception as error:
        print("AWS LAMBDA ERROR:", error)

        return jsonify({
            "success": False,
            "message": "Unable to retrieve AWS cloud summary."
        }), 500


# ---------- LOCAL STATISTICS ----------

@app.route("/api/stats")
def api_stats():
    return jsonify(database.get_dashboard_stats())


# ---------- APPLICATION ENTRY POINT ----------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )