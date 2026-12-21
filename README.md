
# InvoiceAI – Invoice Intelligence and Verification System

## Project Overview

InvoiceAI is a Flask-based web application designed to simplify invoice verification by extracting important invoice information, checking financial consistency, identifying duplicate invoices, and supporting human review.

The system helps accounts-payable teams identify potentially incorrect or repeated invoices before payment processing.

## Key Features

- PDF invoice upload (maximum 10 MB).
- PDF text extraction using PyMuPDF.
- Extraction of vendor name, invoice number, invoice date, due date, subtotal, GST and total.
- Financial validation to check whether subtotal plus GST matches the total.
- Duplicate invoice detection using vendor and invoice number.
- Fallback duplicate detection when the invoice number is missing.
- Human review with Accept and Reject decisions.
- Protection against accepting invoices with validation issues.
- SQLite database for invoice history and review decisions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| PyMuPDF | PDF text extraction |
| SQLite | Database |
| HTML | Web page structure |
| CSS | User interface styling |
| JavaScript | Frontend interactions |
| Regular Expressions | Invoice information extraction |

## Project Structure

```text
AI-Invoice-Verification-System/
│
├── app.py
├── database.py
├── requirements.txt
├── README.md
│
├── templates/
│   └── index.html
│
├── static/
│   ├── style.css
│   └── script.js
│
└── uploads/
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/nexxxo32/AI-Invoice-Verification-System.git
cd AI-Invoice-Verification-System

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

## Verification Workflow

1. Upload a PDF invoice.
2. Extract invoice text.
3. Identify important invoice fields.
4. Validate required information.
5. Check subtotal, GST and total consistency.
6. Identify potential duplicate invoices.
7. Display the verification result.
8. Record human review decisions.

## Testing Summary

| Test Scenario | Expected Result | Observed Result |
|---|---|---|
| Valid invoice | Safe to Review | Passed |
| Repeated invoice | Duplicate | Passed |
| Incorrect invoice total | Needs Human Review | Passed |
| Missing invoice number | Needs Human Review | Passed |
| Repeated invoice without number | Duplicate | Passed |
| Reject invoice | Rejected | Passed |
| Accept invoice with validation issues | Acceptance blocked | Passed |

## Important Assumptions and Limitations

- The current implementation supports text-based PDF invoices.
- Scanned PDF OCR is not implemented.
- Invoice extraction uses regular expressions and depends on supported invoice text formats.
- Duplicate detection uses vendor and invoice number, or vendor, invoice date and total when the invoice number is missing.
- The system performs preliminary automated checks; final payment approval requires human verification.
- It is a prototype and is not connected to a real payment system.

## Future Improvements

- OCR support for scanned invoices.
- AI-based invoice field extraction.
- Improved line-item extraction.
- More advanced duplicate and fraud detection.
- Secure authentication and role-based access.
- Cloud deployment and automated testing.

## Author

Developed as a practical invoice-verification project using Python and Flask.
