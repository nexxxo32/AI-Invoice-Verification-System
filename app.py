
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename
import fitz
import os
import re
import sqlite3
import uuid
from datetime import datetime

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
DATABASE = "invoices.db"

ALLOWED_EXTENSIONS = {"pdf"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------- DATABASE ----------------

def init_db():
    with sqlite3.connect(DATABASE) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT,
                vendor TEXT,
                invoice_number TEXT,
                invoice_date TEXT,
                due_date TEXT,
                subtotal REAL,
                gst REAL,
                total REAL,
                status TEXT,
                review_decision TEXT DEFAULT 'Pending',
                reviewed_at TEXT
            )
        """)

        columns = [
            row[1] for row in conn.execute(
                "PRAGMA table_info(invoices)"
            ).fetchall()
        ]

        if "review_decision" not in columns:
            conn.execute("""
                ALTER TABLE invoices
                ADD COLUMN review_decision TEXT DEFAULT 'Pending'
            """)

        if "reviewed_at" not in columns:
            conn.execute("""
                ALTER TABLE invoices
                ADD COLUMN reviewed_at TEXT
            """)


# ---------------- FILE VALIDATION ----------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ---------------- PDF TEXT EXTRACTION ----------------

def extract_pdf_text(filepath):
    text = ""

    with fitz.open(filepath) as pdf:
        for page in pdf:
            text += page.get_text() + "\n"

    return text


# ---------------- INVOICE DETAIL EXTRACTION ----------------

def find_value(pattern, text):
    match = re.search(
        pattern,
        text,
        re.IGNORECASE | re.MULTILINE
    )

    return match.group(1).strip() if match else "Not found"


def extract_invoice_details(text):
    details = {
        "vendor": find_value(
            r"Vendor:\s*([^\n]+)", text
        ),

        "invoice_number": find_value(
            r"Invoice Number:\s*([^\n]+)", text
        ),

        "invoice_date": find_value(
            r"Invoice Date:\s*([^\n]+)", text
        ),

        "due_date": find_value(
            r"Due Date:\s*([^\n]+)", text
        ),

        "subtotal": find_value(
            r"Subtotal\s*([\d,]+\.\d{2})", text
        ),

        "gst": find_value(
            r"GST\s*\([^)]*\)\s*([\d,]+\.\d{2})", text
        ),

        "total": find_value(
            r"Total Due\s*([\d,]+\.\d{2})", text
        )
    }

    return details


# ---------------- AMOUNT CONVERSION ----------------

def amount(value):
    try:
        return float(value.replace(",", ""))
    except (ValueError, AttributeError):
        return None


# ---------------- VALIDATION ----------------

def verify_invoice(details):
    issues = []

    required_fields = [
        "vendor",
        "invoice_number",
        "invoice_date",
        "subtotal",
        "gst",
        "total"
    ]

    for field in required_fields:
        if details[field] == "Not found":
            issues.append(
                f"Missing {field.replace('_', ' ')}"
            )

    subtotal = amount(details["subtotal"])
    gst = amount(details["gst"])
    total = amount(details["total"])

    if subtotal is None or gst is None or total is None:
        issues.append("Unable to verify invoice amounts")

    elif abs((subtotal + gst) - total) > 0.01:
        issues.append(
            "Subtotal plus GST does not match total"
        )

    return issues


# ---------------- DUPLICATE CHECK ----------------

def check_duplicate(vendor, invoice_number, invoice_date, total):

    if vendor == "Not found":
        return False

    with sqlite3.connect(DATABASE) as conn:

        # Normal duplicate check using invoice number
        if invoice_number != "Not found":

            result = conn.execute("""
                SELECT id
                FROM invoices
                WHERE LOWER(TRIM(vendor)) = LOWER(TRIM(?))
                AND LOWER(TRIM(invoice_number)) = LOWER(TRIM(?))
            """, (
                vendor,
                invoice_number
            )).fetchone()

        # Fallback duplicate check when invoice number is missing
        else:

            if invoice_date == "Not found" or amount(total) is None:
                return False

            result = conn.execute("""
                SELECT id
                FROM invoices
                WHERE LOWER(TRIM(vendor)) = LOWER(TRIM(?))
                AND invoice_date = ?
                AND ABS(total - ?) < 0.01
            """, (
                vendor,
                invoice_date,
                amount(total)
            )).fetchone()

    return result is not None


# ---------------- SAVE INVOICE ----------------

def save_invoice(filename, details, status):

    with sqlite3.connect(DATABASE) as conn:

        conn.execute("""
            INSERT INTO invoices
            (
                filename,
                vendor,
                invoice_number,
                invoice_date,
                due_date,
                subtotal,
                gst,
                total,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            filename,
            details["vendor"],
            details["invoice_number"],
            details["invoice_date"],
            details["due_date"],
            amount(details["subtotal"]),
            amount(details["gst"]),
            amount(details["total"]),
            status
        ))


# ---------------- DASHBOARD ----------------

@app.route("/")
def index():

    with sqlite3.connect(DATABASE) as conn:

        conn.row_factory = sqlite3.Row

        invoices = conn.execute("""
            SELECT *
            FROM invoices
            ORDER BY id DESC
        """).fetchall()

    return render_template(
        "index.html",
        invoices=invoices,
        message=request.args.get("message")
    )


# ---------------- HUMAN REVIEW ----------------

@app.route("/review/<int:invoice_id>", methods=["POST"])

def review_invoice(invoice_id):

    decision = request.form.get("decision")

    if decision not in ["Accepted", "Rejected"]:
        return redirect(url_for(
            "index",
            message="Invalid review decision."
        ))

    with sqlite3.connect(DATABASE) as conn:

        conn.row_factory = sqlite3.Row

        invoice = conn.execute("""
            SELECT *
            FROM invoices
            WHERE id = ?
        """, (invoice_id,)).fetchone()

        if invoice is None:
            return redirect(url_for(
                "index",
                message="Invoice record not found."
            ))

        if invoice["status"] == "Duplicate":
            return redirect(url_for(
                "index",
                message="Duplicate invoices cannot be reviewed."
            ))

        if decision == "Accepted" and invoice["status"] != "Safe to Review":
            return redirect(url_for(
                "index",
                message="Invoice has validation issues and cannot be accepted."
            ))

        reviewed_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        conn.execute("""
            UPDATE invoices
            SET review_decision = ?,
                reviewed_at = ?
            WHERE id = ?
        """, (
            decision,
            reviewed_at,
            invoice_id
        ))

    return redirect(url_for(
        "index",
        message=f"Invoice review decision saved: {decision}"
    ))


# ---------------- UPLOAD INVOICE ----------------

@app.route("/upload", methods=["POST"])

def upload():

    if "invoice" not in request.files:
        return redirect(url_for(
            "index",
            message="No file selected."
        ))

    file = request.files["invoice"]

    if file.filename == "":
        return redirect(url_for(
            "index",
            message="Please select a file."
        ))

    if not allowed_file(file.filename):
        return redirect(url_for(
            "index",
            message="Only PDF files are currently supported."
        ))

    original_filename = secure_filename(file.filename)

    if not original_filename:
        return redirect(url_for(
            "index",
            message="Invalid filename."
        ))

    filename = f"{uuid.uuid4().hex}_{original_filename}"

    filepath = os.path.join(
        UPLOAD_FOLDER,
        filename
    )

    file.save(filepath)

    try:

        extracted_text = extract_pdf_text(filepath)

        if not extracted_text.strip():
            return render_template(
                "index.html",
                message="No readable text found. This PDF may be scanned.",
                filename=original_filename
            )

        invoice_data = extract_invoice_details(extracted_text)

        issues = verify_invoice(invoice_data)

        duplicate = check_duplicate(
            invoice_data["vendor"],
            invoice_data["invoice_number"],
            invoice_data["invoice_date"],
            invoice_data["total"]
        )

        if duplicate:

            status = "Duplicate"

            issues.append(
                "An invoice with this vendor and identifying details already exists"
            )

        elif issues:

            status = "Needs Human Review"

        else:

            status = "Safe to Review"

        if not duplicate:
            save_invoice(
                original_filename,
                invoice_data,
                status
            )

        with sqlite3.connect(DATABASE) as conn:

            conn.row_factory = sqlite3.Row

            invoices = conn.execute("""
                SELECT *
                FROM invoices
                ORDER BY id DESC
            """).fetchall()

        return render_template(
            "index.html",
            message="Invoice uploaded and processed successfully!",
            filename=original_filename,
            extracted_text=extracted_text,
            invoice_data=invoice_data,
            issues=issues,
            status=status,
            invoices=invoices
        )

    except Exception:

        app.logger.exception(
            "Invoice processing failed"
        )

        return redirect(url_for(
            "index",
            message="Could not process the PDF. Please check the file."
        ))


# ---------------- ERROR HANDLING ----------------

@app.errorhandler(413)

def file_too_large(error):

    return redirect(url_for(
        "index",
        message="File is too large. Maximum allowed size is 10 MB."
    )), 413


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    init_db()

    app.run(debug=True)
