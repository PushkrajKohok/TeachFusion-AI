import requests

BASE_URL = "http://127.0.0.1:8000"

def test_auth():
    print("--- 🔍 Testing TeachFusion Auth Pipeline ---")
    
    # 1. Register
    reg_data = {
        "name": "Test Professor",
        "email": "test_prof@example.com",
        "password": "password123"
    }
    print(f"1. Registering: {reg_data['email']}...")
    try:
        res = requests.post(f"{BASE_URL}/register", json=reg_data)
        if res.status_code == 200:
            print("✅ Registration Successful")
        else:
            print(f"❌ Registration Failed: {res.status_code} - {res.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        return

    # 2. Login
    login_data = {
        "username": reg_data["email"],
        "password": reg_data["password"]
    }
    print(f"2. Logging in with form-encoded data: {login_data['username']}...")
    try:
        # FastAPI OAuth2 expects application/x-www-form-urlencoded
        res = requests.post(f"{BASE_URL}/login", data=login_data)
        if res.status_code == 200:
            token = res.json().get("access_token")
            print(f"✅ Login Successful! Token: {token[:10]}...")
        else:
            print(f"❌ Login Failed: {res.status_code} - {res.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    test_auth()
