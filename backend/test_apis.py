import sys
sys.path.insert(0, '.')

from fastapi.testclient import TestClient
from main import app, startup_event

# Run startup event to seed admin user
startup_event()

client = TestClient(app)

print("=== 1. Testing GET /health ===")
response = client.get("/health")
print("Status Code:", response.status_code)
print("Response Body:", response.json())
assert response.status_code == 200
assert response.json()["status"] == "online"

print("\n=== 2. Testing POST /auth/login ===")
login_payload = {
    "username": "admin",
    "password": "adminpassword123"
}
response = client.post("/auth/login", json=login_payload)
print("Status Code:", response.status_code)
tokens = response.json()
print("Tokens:", tokens)
assert response.status_code == 200
assert "access_token" in tokens
assert "refresh_token" in tokens

access_token = tokens["access_token"]
refresh_token = tokens["refresh_token"]

print("\n=== 3. Testing GET /auth/me ===")
headers = {"Authorization": f"Bearer {access_token}"}
response = client.get("/auth/me", headers=headers)
print("Status Code:", response.status_code)
user_data = response.json()
print("User Profile:", user_data)
assert response.status_code == 200
assert user_data["username"] == "admin"
assert user_data["role"] == "admin"

print("\n=== 4. Testing POST /auth/refresh ===")
refresh_payload = {"refresh_token": refresh_token}
response = client.post("/auth/refresh", json=refresh_payload)
print("Status Code:", response.status_code)
new_tokens = response.json()
print("New Tokens:", new_tokens)
assert response.status_code == 200
assert "access_token" in new_tokens

print("\nALL API ENDPOINTS TESTED AND PASSED SUCCESSFULLY!")
