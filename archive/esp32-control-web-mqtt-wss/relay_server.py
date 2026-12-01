import asyncio
import hashlib
import json
import re
import websockets

# Map: password_hash -> set of connected websockets using that same password hash
peers_by_pass_hash: dict[str, set] = {}
# Map: websocket -> announced password_hash (or None)
ws_to_pass_hash: dict[object, str | None] = {}

ALNUM_ASCII_RE = re.compile(r"^[A-Za-z0-9]+$")


def is_valid_alnum_ascii(value: str) -> bool:
    return bool(ALNUM_ASCII_RE.fullmatch(value))


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("ascii")).hexdigest()


async def send_json(ws, payload: dict):
    await ws.send(json.dumps(payload))


async def announce_peer(ws, pass_hash: str):
    old_hash = ws_to_pass_hash.get(ws)
    if old_hash and old_hash in peers_by_pass_hash:
        peers_by_pass_hash[old_hash].discard(ws)
        if not peers_by_pass_hash[old_hash]:
            del peers_by_pass_hash[old_hash]

    ws_to_pass_hash[ws] = pass_hash
    peers_by_pass_hash.setdefault(pass_hash, set()).add(ws)


async def cleanup_peer(ws):
    pass_hash = ws_to_pass_hash.pop(ws, None)
    if pass_hash and pass_hash in peers_by_pass_hash:
        peers_by_pass_hash[pass_hash].discard(ws)
        if not peers_by_pass_hash[pass_hash]:
            del peers_by_pass_hash[pass_hash]


async def handler(ws):
    ws_to_pass_hash[ws] = None
    try:
        async for raw_msg in ws:
            try:
                data = json.loads(raw_msg)
            except json.JSONDecodeError:
                await send_json(ws, {"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = data.get("type")

            # 1. Client announces itself using alphanumeric ASCII password -> password hash
            if msg_type in ("announce", "auth"):
                password = str(data.get("pass", ""))

                if not password:
                    await send_json(ws, {
                        "type": "announce_result",
                        "ok": False,
                        "error": "Missing password"
                    })
                    continue

                if not is_valid_alnum_ascii(password):
                    await send_json(ws, {
                        "type": "announce_result",
                        "ok": False,
                        "error": "Password must be alphanumeric ASCII (A-Z, a-z, 0-9)"
                    })
                    continue

                pass_hash = hash_password(password)
                await announce_peer(ws, pass_hash)
                peer_count = len(peers_by_pass_hash.get(pass_hash, ()))

                await send_json(ws, {
                    "type": "announce_result",
                    "ok": True,
                    "hash": pass_hash,
                    "peers": peer_count,
                    "message": "Announced with password hash"
                })
                continue

            # 2. Must announce password hash before relaying
            sender_hash = ws_to_pass_hash.get(ws)
            if not sender_hash:
                await send_json(ws, {
                    "type": "error",
                    "message": "Announce your password hash first"
                })
                continue

            # 3. Inter-relay messages among clients sharing the same password hash
            if msg_type in ("relay", "message"):
                target_hash = str(data.get("to", sender_hash)).strip() or sender_hash
                payload = data.get("payload")

                if target_hash != sender_hash:
                    await send_json(ws, {
                        "type": "error",
                        "message": "Target hash must match your announced password hash"
                    })
                    continue

                peers = peers_by_pass_hash.get(sender_hash, set())
                outbound = json.dumps({
                    "type": "message",
                    "from_hash": sender_hash,
                    "payload": payload
                })

                delivered = 0
                for peer in list(peers):
                    if peer != ws:
                        try:
                            await peer.send(outbound)
                            delivered += 1
                        except Exception:
                            pass

                await send_json(ws, {
                    "type": "relay_status",
                    "ok": True,
                    "hash": sender_hash,
                    "delivered": delivered
                })

    finally:
        await cleanup_peer(ws)


async def main():
    async with websockets.serve(handler, "0.0.0.0", 8765):
        print("Password-Hash Announcement & Relay Server running on ws://0.0.0.0:8765")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())