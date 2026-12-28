"""Send the sample Note to the local demo server only."""
import json
import sys
from http.client import HTTPConnection
from pathlib import Path

port = int(sys.argv[1])
body = Path(__file__).with_name("note.json").read_bytes()
connection = HTTPConnection("127.0.0.1", port, timeout=5)
try:
    connection.request("POST", "/api/v1/notes", body, {
        "Authorization": "Bearer demo-only",
        "Content-Type": "application/json",
        "Idempotency-Key": "newsletter-question-001",
    })
    response = connection.getresponse()
    if response.status not in (202, 200):
        sys.exit(f"Schedule request failed (HTTP {response.status})")
    result = json.load(response)
    if result.get("success") is not True or result.get("mode") != "schedule":
        sys.exit("Check the scheduling result before retrying.")
    print(json.dumps(result, indent=2))
finally:
    connection.close()
