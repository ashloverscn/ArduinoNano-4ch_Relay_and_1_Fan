import asyncio
import base64
import hashlib
import hmac
import http
import json
import os
import ssl
import websockets
from websockets.http11 import Response

CERT_FILE = "cert.pem"
KEY_FILE = "key.pem"
AUTH_FILE = "auth_config.json"

DEFAULT_AUTH = {
    "username": "admin",
    "password_hash": hashlib.sha256("admin".encode("utf-8")).hexdigest(),
}

# Ephemeral active peer map only (cleared automatically on disconnect; zero state stored)
PEERS: dict[str, object] = {}


def load_auth_config() -> dict:
    if not os.path.exists(AUTH_FILE):
        with open(AUTH_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_AUTH, f, indent=2)
        return dict(DEFAULT_AUTH)
    with open(AUTH_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def verify_basic_auth(auth_header: str | None) -> bool:
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(auth_header.split(" ", 1)[1]).decode("utf-8")
        user, pwd = decoded.split(":", 1)
    except Exception:
        return False

    cfg = load_auth_config()
    expected_user = cfg.get("username", "")
    expected_hash = cfg.get("password_hash", "")
    given_hash = hashlib.sha256(pwd.encode("utf-8")).hexdigest()
    return hmac.compare_digest(user, expected_user) and hmac.compare_digest(
        given_hash, expected_hash
    )


async def process_request(connection, request):
    auth_header = request.headers.get("Authorization")
    if not verify_basic_auth(auth_header):
        print(f"[AUTH FAIL] Rejected handshake from {connection.remote_address}")
        return Response(
            http.HTTPStatus.UNAUTHORIZED,
            "Unauthorized",
            websockets.Headers([("WWW-Authenticate", 'Basic realm="Signaling"')]),
            b"Unauthorized\n",
        )
    return None


async def handle_client(websocket):
    peer_role: str | None = None
    peer_addr = websocket.remote_address
    print(f"[OPEN] {peer_addr}")

    try:
        async for raw_msg in websocket:
            text = raw_msg if isinstance(raw_msg, str) else raw_msg.decode("utf-8", errors="replace")
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue

            if not isinstance(data, dict):
                continue

            # Register ephemeral role for signaling routing only
            if data.get("type") == "hello" and data.get("role") in ("controller", "esp32"):
                peer_role = data["role"]
                PEERS[peer_role] = websocket
                print(f"[HELLO] {peer_addr} registered as '{peer_role}'")
                await websocket.send(json.dumps({"type": "registered", "role": peer_role}))
                continue

            # Forward signaling messages without storing state
            target_role = data.get("to")
            if not target_role and peer_role:
                target_role = "esp32" if peer_role == "controller" else "controller"

            target_ws = PEERS.get(target_role)
            if target_ws and target_ws != websocket:
                out = dict(data)
                if peer_role:
                    out["from"] = peer_role
                await target_ws.send(json.dumps(out))
                print(f"[SIG] {peer_role or peer_addr} -> {target_role}: {text}")
            else:
                await websocket.send(json.dumps({
                    "type": "peer_status",
                    "status": "offline",
                    "target": target_role,
                }))
    except websockets.ConnectionClosed:
        pass
    finally:
        if peer_role and PEERS.get(peer_role) is websocket:
            del PEERS[peer_role]
        print(f"[CLOSED] {peer_addr} (role={peer_role})")


async def main():
    if not (os.path.exists(CERT_FILE) and os.path.exists(KEY_FILE)):
        raise FileNotFoundError(f"Missing '{CERT_FILE}' or '{KEY_FILE}' in current folder.")

    load_auth_config()
    ssl_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_ctx.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)

    async with websockets.serve(
        handle_client,
        "0.0.0.0",
        8765,
        ssl=ssl_ctx,
        process_request=process_request,
        ping_interval=15,
        ping_timeout=10,
    ):
        print("Stateless WSS signaling server running on wss://0.0.0.0:8765")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
