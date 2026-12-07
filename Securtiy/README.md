# Security API

A minimal FastAPI application with two endpoints:

- `POST /token` checks the configured demo credentials and returns a signed JWT.
- `GET /users/me` requires a bearer token and returns the authenticated username.

## Run

Install dependencies, copy `.env.example` to `.env`, and replace the example values. Generate a signing key with `openssl rand -hex 32` and use a strong password for the demo account.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
$EDITOR .env
set -a
source .env
set +a
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` to try the endpoints. Use the `Authorize` control with the configured username and password. Tokens expire after 30 minutes.

This example keeps one account in environment variables and does not include a database, refresh tokens, or account management. Use HTTPS and a persistent user store before deploying it publicly.