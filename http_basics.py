
import requests


# M01: Explore basic HTTP requests using the Requests library.

# 1. Check HTTP status code and response success
response = requests.get(
    "https://httpbin.org/status/404",
    timeout=5
)
print(response.status_code, response.ok)

# 2. Send a custom request header
header_response = requests.get(
    "https://httpbin.org/headers",
    headers={"X-Client": "courier-sdk/0.1"},
    timeout=5
)
print(header_response.json()["headers"]["X-Client"])

# 3. Send JSON data using POST
post_response = requests.post(
    "https://httpbin.org/post",
    json={"awb": "AWB1"},
    timeout=5
)
print(post_response.json()["json"])
