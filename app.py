import ast
import os
import re
from datetime import datetime

from flask import Flask, jsonify, render_template, request

try:
    import mysql.connector
except ImportError:
    mysql.connector = None

app = Flask(__name__)


def get_db_connection():
    if mysql.connector is None:
        return None

    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "bug_finder"),
        )
    except mysql.connector.Error:
        return None


def save_analysis(language, code, findings):
    connection = get_db_connection()
    if connection is None:
        return

    try:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO analyses (language, code_text, findings_count, findings_json) VALUES (%s, %s, %s, %s)",
            (language, code, len(findings), __import__("json").dumps(findings)),
        )
        connection.commit()
        cursor.close()
    finally:
        connection.close()


def analyze_python(code):
    findings = []
    try:
        ast.parse(code)
    except SyntaxError as error:
        findings.append({
            "severity": "error",
            "line": error.lineno or 1,
            "title": "Python syntax error",
            "message": error.msg,
            "suggestion": "Check brackets, quotes, indentation, and colons near this line.",
        })

    for number, line in enumerate(code.splitlines(), 1):
        stripped = line.strip()
        if re.search(r"\bprint\s*$", stripped):
            findings.append({
                "severity": "warning",
                "line": number,
                "title": "Incomplete print statement",
                "message": "A print call appears to be missing parentheses or arguments.",
                "suggestion": "Use print(value) or print() instead.",
            })
        if re.search(r"\b(None|True|False)\s*==\s*\w", stripped):
            findings.append({
                "severity": "info",
                "line": number,
                "title": "Identity comparison",
                "message": "A singleton value may be compared using equality operators.",
                "suggestion": "Prefer is or is not for None, True, and False.",
            })
        if re.search(r"==\s*None\b", stripped):
            findings.append({
                "severity": "warning",
                "line": number,
                "title": "Incorrect None comparison",
                "message": "Equality should not be used to compare values with None.",
                "suggestion": "Use value is None or value is not None.",
            })
    return findings


def analyze_javascript(code):
    findings = []
    lines = code.splitlines()

    if code.count("{") != code.count("}"):
        findings.append({
            "severity": "error",
            "line": 1,
            "title": "Unbalanced braces",
            "message": "The number of opening and closing braces does not match.",
            "suggestion": "Check each { and } pair.",
        })
    if code.count("(") != code.count(")"):
        findings.append({
            "severity": "error",
            "line": 1,
            "title": "Unbalanced parentheses",
            "message": "The number of opening and closing parentheses does not match.",
            "suggestion": "Check function calls and conditionals.",
        })

    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if re.search(r"[^=!]==[^=]", line):
            findings.append({
                "severity": "warning",
                "line": number,
                "title": "Loose equality",
                "message": "== or != may perform unintended type coercion.",
                "suggestion": "Use === or !== for strict comparisons.",
            })
        if re.search(r"\b(var|let|const)\s+([A-Za-z_$][\w$]*)\b", stripped):
            pass
        if "console.log" in line:
            findings.append({
                "severity": "info",
                "line": number,
                "title": "Debug statement",
                "message": "A console.log debug statement was found.",
                "suggestion": "Remove debug output before production deployment.",
            })
    return findings


def analyze_sql(code):
    findings = []
    compact = " ".join(code.upper().split())
    dangerous = re.findall(r"\b(DROP|TRUNCATE|DELETE)\b", compact)
    if dangerous:
        findings.append({
            "severity": "warning",
            "line": 1,
            "title": "Destructive SQL operation",
            "message": f"Detected: {', '.join(sorted(set(dangerous)))}.",
            "suggestion": "Back up data and add a WHERE clause or transaction when appropriate.",
        })
    if re.search(r"\bDELETE\b(?!.*\bWHERE\b)", compact):
        findings.append({
            "severity": "error",
            "line": 1,
            "title": "DELETE may affect every row",
            "message": "A DELETE statement without WHERE was detected.",
            "suggestion": "Add a specific WHERE condition.",
        })
    if re.search(r"\bSELECT\s+\*\b", compact):
        findings.append({
            "severity": "info",
            "line": 1,
            "title": "Broad SELECT query",
            "message": "SELECT * reads every column.",
            "suggestion": "Select only the columns the application needs.",
        })
    return findings


def analyze_generic(code):
    findings = []
    if code.count("{") != code.count("}"):
        findings.append({
            "severity": "warning",
            "line": 1,
            "title": "Unbalanced curly braces",
            "message": "The number of opening and closing braces may be incorrect.",
            "suggestion": "Review matching braces.",
        })
    if code.count("(") != code.count(")"):
        findings.append({
            "severity": "warning",
            "line": 1,
            "title": "Unbalanced parentheses",
            "message": "The number of opening and closing parentheses may be incorrect.",
            "suggestion": "Review matching parentheses.",
        })
    return findings


def analyze_code(language, code):
    if language == "python":
        return analyze_python(code)
    if language == "javascript":
        return analyze_javascript(code)
    if language == "sql":
        return analyze_sql(code)
    return analyze_generic(code)


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def api_analyze():
    data = request.get_json(silent=True) or {}
    language = str(data.get("language", "python")).lower()
    code = str(data.get("code", "")).strip()

    if language not in {"python", "javascript", "sql", "generic"}:
        language = "generic"
    if not code:
        return jsonify({"error": "Please enter code to analyze."}), 400
    if len(code) > 100_000:
        return jsonify({"error": "Code is too large. Maximum size is 100,000 characters."}), 400

    findings = analyze_code(language, code)
    if not findings:
        findings.append({
            "severity": "success",
            "line": None,
            "title": "No obvious issues found",
            "message": "The static analysis did not detect any common problems.",
            "suggestion": "Run tests and review the code manually before deployment.",
        })

    save_analysis(language, code, findings)
    return jsonify({"language": language, "findings": findings, "timestamp": datetime.now().isoformat()})


@app.get("/api/history")
def api_history():
    connection = get_db_connection()
    if connection is None:
        return jsonify({"database": "not configured", "history": []})

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, language, findings_count, created_at FROM analyses ORDER BY created_at DESC LIMIT 20")
        history = cursor.fetchall()
        cursor.close()
        for item in history:
            item["created_at"] = item["created_at"].isoformat()
        return jsonify({"database": "connected", "history": history})
    finally:
        connection.close()


if __name__ == "__main__":
    app.run(debug=True)
