from fastapi import FastAPI, Depends, HTTPException, status, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from jose import jwt, jwk
from jose.exceptions import JWTError, JWKError
from pydantic import BaseModel
import httpx
import uuid
import json
from typing import List
import os

app = FastAPI()

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["authorization"],
)

KEYCLOAK_URL = os.environ.get("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.environ.get("KEYCLOAK_REALM", "reports-realm")
KEYCLOAK_CLIENT_ID = os.environ.get("KEYCLOAK_CLIENT_ID", "reports-frontend")
KEYCLOAK_CERTS_URL = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"
REQUIRED_ROLE = "prothetic_user"
KEYCLOAK_ISSUER = "http://localhost:8080/realms/reports-realm"

security = HTTPBearer()


class Report(BaseModel):
    id: str
    content: str
    generated_for: str


async def fetch_keycloak_certs():
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(KEYCLOAK_CERTS_URL)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Failed to fetch Keycloak certificates: {str(e)}"
            )


async def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    token = credentials.credentials
    try:
        certs = await fetch_keycloak_certs()

        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        key = next((k for k in certs["keys"] if k["kid"] == kid), None)
        if not key:
            raise JWKError("Public key not found")

        public_key = jwk.construct(key)

        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=KEYCLOAK_CLIENT_ID,
            issuer=KEYCLOAK_ISSUER
        )
        return payload

    except JWTError as e:
        print(f"JWT validation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def check_user_role(payload: dict = Depends(verify_token)):
    if REQUIRED_ROLE not in payload.get("realm_access", {}).get("roles", []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required role: {REQUIRED_ROLE}",
        )
    return payload


def generate_sample_report(username: str) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "content": json.dumps({
            "report_type": "monthly_usage",
            "period": "2023-11",
            "metrics": {
                "logins": 42,
                "actions": 128,
                "storage_used": "3.2 GB"
            }
        }),
        "generated_for": username
    }


@app.get("/reports", response_model=List[Report])
async def get_reports(payload: dict = Depends(check_user_role)):
    username = payload.get("preferred_username", "unknown_user")
    reports = [generate_sample_report(username) for _ in range(3)]
    return reports