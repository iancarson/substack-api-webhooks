"""Exercise the real HTTP clients against one disposable, in-memory fixture."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

HERE = Path(__file__).resolve().parent
CLIENTS = {
    "python": [sys.executable, "schedule.py"],
    "javascript": ["node", "schedule.mjs"],
    "curl": ["sh", "schedule.sh"],
}


class DemoHandler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def reply(self, status, data):
        self.server.codes.append(status)
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/v1/notes":
            return self.reply(404, {"error": "Unexpected path"})
        if self.headers.get("Authorization") != "Bearer demo-only":
            return self.reply(401, {"error": "Use the demo token"})
        key = self.headers.get("Idempotency-Key")
        if not key or self.headers.get_content_type() != "application/json":
            return self.reply(400, {"error": "Expected a key and JSON"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                raise ValueError()
            note = json.loads(self.rfile.read(size))
        except ValueError:
            return self.reply(400, {"error": "Invalid demo body"})

        if key in self.server.records:
            original, result = self.server.records[key]
            if note != original:
                return self.reply(409, {"code": "IDEMPOTENCY_CONFLICT"})
            return self.reply(200, result)

        if note != self.server.fixture:
            return self.reply(400, {"error": "Expected the sample Note"})
        result = {
            "success": True, "mode": "schedule", "draftId": "demo-draft",
            "operationId": "demo-operation", "idempotencyKey": key,
            "adjustedPlatforms": [],
            "notes": [{
                "id": "demo-note", "platform": "SUBSTACK", "status": "NATIVE_SCHEDULED",
                "scheduledFor": note["scheduledFor"], "postedAt": None,
                "postUrl": None, "externalPostId": "demo-native-draft", "error": None,
            }],
        }
        self.server.records[key] = (note, result)
        self.reply(202, result)


def run(name):
    with HTTPServer(("127.0.0.1", 0), DemoHandler) as server:
        server.fixture = json.loads((HERE / "note.json").read_bytes())
        if (server.fixture.get("mode") != "schedule" or
                server.fixture.get("platforms") != ["SUBSTACK"] or
                not server.fixture.get("scheduledFor")):
            raise ValueError("The demo requires a scheduled Substack Note")
        server.records = {}
        server.codes = []
        worker = Thread(target=server.serve_forever, args=(0.05,))
        worker.start()
        try:
            command = CLIENTS[name] + [str(server.server_port)]
            print(f"{name} · LOCAL SIMULATION · No real queue or publishing", flush=True)
            # Simulate a client missing the first confirmation by discarding it.
            subprocess.run(command, cwd=HERE, check=True, timeout=10, stdout=subprocess.DEVNULL)
            retry = subprocess.check_output(command, cwd=HERE, timeout=10)
            if server.codes != [202, 200] or len(server.records) != 1:
                raise RuntimeError(f"Expected one acceptance and one replay, got {server.codes}")
            result = json.loads(retry)
            if result != next(iter(server.records.values()))[1]:
                raise RuntimeError("Unexpected replay response")
            print(json.dumps(result, indent=2))
            print("HTTP 202 → HTTP 200 · 1 simulated Note · 0 published")
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=[*CLIENTS, "all"], nargs="?", default="all")
    args = parser.parse_args()
    for client in CLIENTS if args.client == "all" else [args.client]:
        run(client)
