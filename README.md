# Bug & Error Finder

A Python Flask website that performs safe, static analysis of pasted code. It can detect common syntax and error patterns in Python, JavaScript, SQL, and generic code without executing the submitted code.

## Features

- Python syntax checking with `ast.parse`
- JavaScript brace, parenthesis, equality, and debug checks
- SQL destructive-query and missing-filter checks
- Generic brace and parenthesis checks
- Responsive interface with a dark theme
- Optional MySQL history storage
- XAMPP-compatible MySQL database setup

## Run locally

### 1. Install Python dependencies

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

For Linux or macOS:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure MySQL

1. Start Apache and MySQL in XAMPP.
2. Open `http://localhost/phpmyadmin`.
3. Import `database/schema.sql`.
4. Copy `.env.example` values into environment variables or a local process configuration.

PowerShell example:

```powershell
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_USER="root"
$env:DB_PASSWORD=""
$env:DB_NAME="bug_finder"
python app.py
```

Open `http://127.0.0.1:5000`.

MySQL is optional: if it is unavailable, the analyzer still works and returns results normally.

## API

- `GET /` — website interface
- `POST /api/analyze` — analyze JSON containing `language` and `code`
- `GET /api/history` — read recent MySQL analysis records

Example:

```bash
curl -X POST http://127.0.0.1:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"language":"python","code":"print(\"hello\")"}'
```

## Security

Submitted code is parsed or matched with regular expressions. It is **not executed**. Deploy behind a production WSGI server and restrict MySQL credentials before public deployment.

## License

MIT
