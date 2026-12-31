import json

from getpass import getpass
from urllib.request import Request, urlopen
from urllib.parse import urlencode


BASE_URL = "http://127.0.0.1:8000"


def login_for_evaluation():

    email = input("Evaluation account email: ").strip()

    password = getpass("Password: ")

    form_data = urlencode({
        "username": email,
        "password": password,
        "grant_type": "password"
    }).encode("utf-8")

    request = Request(
        f"{BASE_URL}/auth/login",
        data=form_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded"
        },
        method="POST"
    )

    with urlopen(request, timeout=30) as response:
        result = json.load(response)

    print("Authentication successful.")

    return result["access_token"]


def authenticated_json(path, token, payload=None):

    headers = {
        "Authorization": f"Bearer {token}"
    }

    data = None

    if payload is not None:

        data = json.dumps(payload).encode("utf-8")

        headers["Content-Type"] = "application/json"

    request = Request(
        f"{BASE_URL}{path}",
        data=data,
        headers=headers,
        method="POST" if payload is not None else "GET"
    )

    with urlopen(request, timeout=60) as response:
        return json.load(response)