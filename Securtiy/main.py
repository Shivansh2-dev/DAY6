import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pydantic import BaseModel


SECRET_KEY = os.getenv("SECRET_KEY")
DEMO_USERNAME = os.getenv("DEMO_USERNAME")
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD")
if not SECRET_KEY or not DEMO_USERNAME or not DEMO_PASSWORD:
    raise RuntimeError("Set SECRET_KEY, DEMO_USERNAME, and DEMO_PASSWORD in the environment.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
password_hash = PasswordHash.recommended()
stored_password_hash = password_hash.hash(DEMO_PASSWORD)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI(title="Security API", description="A minimal OAuth2 password and bearer-token example.")


class Token(BaseModel):
    access_token: str
    token_type: str


def authenticate_user(username: str, password: str) -> bool:
    return username == DEMO_USERNAME and password_hash.verify(password, stored_password_hash)


def create_access_token(username: str) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": username, "exp": expires_at}, SECRET_KEY, algorithm=ALGORITHM)


@app.post("/token", response_model=Token)
async def issue_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    if not authenticate_user(form_data.username, form_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return Token(access_token=create_access_token(form_data.username), token_type="bearer")


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> dict[str, str]:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username != DEMO_USERNAME:
            raise credentials_error
    except InvalidTokenError as error:
        raise credentials_error from error

    return {"username": username}


@app.get("/users/me")
async def read_current_user(
    current_user: Annotated[dict[str, str], Depends(get_current_user)],
) -> dict[str, str]:
    return current_user