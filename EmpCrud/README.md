# Employee CRUD API

FastAPI and MySQL employee API using HTTP Basic authentication. Passwords in the `users` table are stored and checked as plaintext, as requested. This is insecure: use only for development or a controlled demonstration, and use HTTPS to prevent credentials being sent over the network in cleartext.

## Setup

1. Create a MySQL database:

   ```sql
   CREATE DATABASE employee_db CHARACTER SET utf8mb4;
   ```

2. Set the MySQL connection values in `.env`. The database must already exist and the MySQL account must have permission to create tables and read and write data.
3. Install and start the application:

   ```sh
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

4. The application creates the `users` and `employees` tables on startup. Add a user with your MySQL client, replacing the example credentials:

   ```sql
   USE employee_db;
   INSERT INTO users (username, password) VALUES ('your_username', 'your_password');
   ```

Existing tables must match the models in `main.py`; startup does not migrate existing schemas. Environment variables override values in `.env`.

## API

Interactive documentation is available at `http://127.0.0.1:8000/docs`. Use its **Authorize** button with a user from the database. All employee endpoints require valid credentials; invalid or missing credentials return `401` with `{"detail":"Invalid credentials"}`.

| Method | Path | Description |
| --- | --- | --- |
| POST | `/employees/` | Create an employee |
| GET | `/employees/` | List employees |
| GET | `/employees/{id}` | Get an employee |
| PUT | `/employees/{id}` | Replace an employee |
| DELETE | `/employees/{id}` | Delete an employee |

Example:

```sh
curl -u your_username:your_password -X POST http://127.0.0.1:8000/employees/ \
  -H 'Content-Type: application/json' \
  -d '{"name":"Alex Morgan","email":"alex@example.com","position":"Engineer","salary":"75000.00"}'
```

Use the same JSON fields for `PUT`. A missing employee returns `404`; a successful deletion returns `204`.