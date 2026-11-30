import asyncio
import base64
import json
import queue
import ssl
import threading
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext
import websockets

DEFAULT_WSS_URL = "wss://ashloverscn-58056.portmap.host:58056"
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin"
LATCH_TIMEOUT_SEC = 5.0


def build_basic_auth_header(username: str, password: str) -> dict:
    token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}"}


class SignalingClientWorker:
    def __init__(self, on_message_cb, on_log_cb, on_status_cb):
        self.on_message_cb = on_message_cb
        self.on_log_cb = on_log_cb
        self.on_status_cb = on_status_cb

        self.loop: asyncio.AbstractEventLoop | None = None
        self.thread: threading.Thread | None = None
        self.ws = None
        self.out_queue: queue.Queue[str] = queue.Queue()
        self.stop_flag = threading.Event()
        self.connected = False

    def connect(self, url: str, username: str, password: str):
        self.disconnect()
        self.stop_flag.clear()
        while not self.out_queue.empty():
            try:
                self.out_queue.get_nowait()
            except queue.Empty:
                break

        self.thread = threading.Thread(
            target=self._run_loop, args=(url, username, password), daemon=True
        )
        self.thread.start()

    def disconnect(self):
        self.stop_flag.set()
        if self.loop and not self.loop.is_closed() and self.ws:
            try:
                asyncio.run_coroutine_threadsafe(self.ws.close(), self.loop)
            except Exception:
                pass
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=3)
        self.connected = False

    def send_json(self, payload: dict):
        self.out_queue.put(json.dumps(payload))

    def _run_loop(self, url: str, username: str, password: str):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._session(url, username, password))
        finally:
            self.connected = False
            self.on_status_cb(False, "Disconnected")
            self.loop.close()

    async def _session(self, url: str, username: str, password: str):
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

        headers = build_basic_auth_header(username, password)
        self.on_status_cb(False, "Handshaking...")

        try:
            async with websockets.connect(
                url,
                ssl=ssl_ctx,
                additional_headers=headers,
                open_timeout=10,
                ping_interval=15,
                ping_timeout=10,
            ) as ws:
                self.ws = ws
                self.connected = True
                self.on_status_cb(True, "Signaling Connected (WSS)")
                self.on_log_cb(f"[SIGNALING OPEN] {url}")

                hello_msg = json.dumps({"type": "hello", "role": "controller"})
                await ws.send(hello_msg)
                self.on_log_cb(f"[SIG TX] {hello_msg}")

                recv_task = asyncio.create_task(self._recv_loop(ws))
                send_task = asyncio.create_task(self._send_loop(ws))

                _, pending = await asyncio.wait(
                    [recv_task, send_task],
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
        except Exception as exc:
            self.on_log_cb(f"[SIGNALING ERR] {exc}")
        finally:
            self.ws = None
            self.connected = False

    async def _recv_loop(self, ws):
        async for raw_msg in ws:
            text = (
                raw_msg
                if isinstance(raw_msg, str)
                else raw_msg.decode("utf-8", errors="replace")
            )
            try:
                data = json.loads(text)
            except Exception:
                self.on_log_cb(f"[RAW RX] {text}")
                continue
            self.on_message_cb(data)
            self.on_log_cb(f"[SIG RX] {text}")

    async def _send_loop(self, ws):
        while not self.stop_flag.is_set():
            try:
                msg = await asyncio.to_thread(self._pop_outgoing)
                if msg is None:
                    break
                await ws.send(msg)
                self.on_log_cb(f"[SIG TX] {msg}")
            except Exception as exc:
                self.on_log_cb(f"[SIG TX ERR] {exc}")
                break

    def _pop_outgoing(self) -> str | None:
        while not self.stop_flag.is_set():
            try:
                return self.out_queue.get(timeout=0.1)
            except queue.Empty:
                continue
        return None


class ControllerGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Latched Round-Trip Controller (WSS Signaling)")
        self.root.geometry("610x620")
        self.root.resizable(False, False)

        self.latched_relays = [0, 0, 0, 0]
        self.latched_dimmer = 0

        self.pending_command: str | None = None
        self.pending_since: float | None = None

        self.ui_queue: queue.Queue = queue.Queue()
        self._suppress_dimmer_send = False

        self.worker = SignalingClientWorker(
            on_message_cb=lambda d: self.ui_queue.put(("msg", d)),
            on_log_cb=lambda m: self.ui_queue.put(("log", m)),
            on_status_cb=lambda ok, txt: self.ui_queue.put(("status", (ok, txt))),
        )

        self._build_ui()
        self._poll_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        conn_frame = tk.LabelFrame(self.root, text="Signaling Endpoint & Auth", padx=10, pady=8)
        conn_frame.pack(fill="x", padx=12, pady=(10, 6))

        tk.Label(conn_frame, text="WSS URL:").grid(row=0, column=0, sticky="w", pady=2)
        self.url_entry = tk.Entry(conn_frame, width=48)
        self.url_entry.insert(0, DEFAULT_WSS_URL)
        self.url_entry.grid(row=0, column=1, columnspan=3, padx=6, pady=2, sticky="w")

        tk.Label(conn_frame, text="Username:").grid(row=1, column=0, sticky="w", pady=2)
        self.user_entry = tk.Entry(conn_frame, width=16)
        self.user_entry.insert(0, DEFAULT_USERNAME)
        self.user_entry.grid(row=1, column=1, padx=6, pady=2, sticky="w")

        tk.Label(conn_frame, text="Password:").grid(row=1, column=2, sticky="w", pady=2)
        self.pass_entry = tk.Entry(conn_frame, width=16, show="*")
        self.pass_entry.insert(0, DEFAULT_PASSWORD)
        self.pass_entry.grid(row=1, column=3, padx=6, pady=2, sticky="w")

        self.connect_btn = tk.Button(
            conn_frame, text="Connect Signaling", command=self.connect_pipeline
        )
        self.connect_btn.grid(row=2, column=0, columnspan=2, pady=(6, 2), sticky="w")

        self.conn_status_label = tk.Label(conn_frame, text="Status: Disconnected", fg="#c62828")
        self.conn_status_label.grid(row=2, column=2, columnspan=2, pady=(6, 2), sticky="e")

        latch_frame = tk.LabelFrame(self.root, text="Round-Trip Latch Status", padx=10, pady=6)
        latch_frame.pack(fill="x", padx=12, pady=4)

        self.latch_label = tk.Label(
            latch_frame,
            text="Latch State: IDLE (Waiting for ATmega328P feedback)",
            font=("Consolas", 10, "bold"),
            fg="#37474f",
        )
        self.latch_label.pack(anchor="w")

        relay_frame = tk.LabelFrame(
            self.root, text="Relays (1 - 4) - Latched via ATmega328P", padx=10, pady=10
        )
        relay_frame.pack(fill="x", padx=12, pady=6)

        self.relay_buttons = []
        for i in range(4):
            btn = tk.Button(
                relay_frame,
                text=f"Relay {i + 1}: OFF",
                width=14,
                height=2,
                command=lambda idx=i: self.toggle_relay(idx),
            )
            btn.grid(row=0, column=i, padx=6)
            self.relay_buttons.append(btn)
            self._style_relay_button(i)

        dim_frame = tk.LabelFrame(
            self.root, text="Phase Dimmer (0 - 9) - Latched via ATmega328P", padx=10, pady=10
        )
        dim_frame.pack(fill="x", padx=12, pady=6)

        self.dim_scale = tk.Scale(
            dim_frame,
            from_=0,
            to=9,
            orient="horizontal",
            length=340,
            command=lambda val: self._on_dimmer_ui_change(int(float(val))),
        )
        self.dim_scale.set(0)
        self.dim_scale.grid(row=0, column=0, padx=(4, 12))

        self.dim_spin = tk.Spinbox(
            dim_frame,
            from_=0,
            to=9,
            width=5,
            font=("Consolas", 12, "bold"),
            command=lambda: self._on_dimmer_ui_change(self._safe_spin_value()),
        )
        self.dim_spin.delete(0, "end")
        self.dim_spin.insert(0, "0")
        self.dim_spin.grid(row=0, column=1, padx=6)
        self.dim_spin.bind(
            "<Return>", lambda _e: self._on_dimmer_ui_change(self._safe_spin_value())
        )

        self.dim_readout = tk.Label(dim_frame, text="Latched: 0", font=("Consolas", 11, "bold"))
        self.dim_readout.grid(row=0, column=2, padx=10)

        util_frame = tk.Frame(self.root)
        util_frame.pack(fill="x", padx=12, pady=(2, 4))

        tk.Button(util_frame, text="ALL ON", command=lambda: self.send_cmd("ALL_ON")).pack(
            side="left", expand=True, fill="x", padx=(0, 4)
        )
        tk.Button(util_frame, text="ALL OFF", command=lambda: self.send_cmd("ALL_OFF")).pack(
            side="left", expand=True, fill="x", padx=4
        )
        tk.Button(
            util_frame, text="SYNC LATCHED STATUS", command=lambda: self.send_cmd("STATUS")
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

        log_frame = tk.LabelFrame(self.root, text="Signaling & Round-Trip Console", padx=10, pady=8)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self.log_box = scrolledtext.ScrolledText(
            log_frame, height=11, state="disabled", font=("Consolas", 9)
        )
        self.log_box.pack(fill="both", expand=True)

    def _safe_spin_value(self) -> int:
        try:
            val = int(self.dim_spin.get())
            return max(0, min(9, val))
        except ValueError:
            return self.latched_dimmer

    def _set_dimmer_widgets_silently(self, val: int):
        val = max(0, min(9, int(val)))
        self._suppress_dimmer_send = True
        try:
            self.dim_scale.set(val)
            self.dim_spin.delete(0, "end")
            self.dim_spin.insert(0, str(val))
            self.dim_readout.configure(text=f"Latched: {val}")
        finally:
            self._suppress_dimmer_send = False

    def _style_relay_button(self, idx: int):
        is_on = bool(self.latched_relays[idx])
        self.relay_buttons[idx].configure(
            text=f"Relay {idx + 1}: {'ON' if is_on else 'OFF'}",
            bg="#2e7d32" if is_on else "#424242",
            fg="white",
            activebackground="#1b5e20" if is_on else "#616161",
            activeforeground="white",
        )

    def send_cmd(self, cmd: str):
        cmd = cmd.strip()
        if not cmd:
            return
        if not self.worker.connected:
            self._append_log(f"[WARN] Not connected; cannot send '{cmd}'.")
            return

        self.pending_command = cmd
        self.pending_since = time.monotonic()
        self.latch_label.configure(
            text=f"Latch State: PENDING '{cmd}' (awaiting ATmega328P confirmation...)",
            fg="#ef6c00",
        )
        self.worker.send_json({"type": "signal", "command": cmd})

    def toggle_relay(self, idx: int):
        target_state = "OFF" if self.latched_relays[idx] else "ON"
        self.send_cmd(f"POWER{idx + 1} {target_state}")

    def _on_dimmer_ui_change(self, val: int):
        val = max(0, min(9, int(val)))
        self._set_dimmer_widgets_silently(val)
        if self._suppress_dimmer_send:
            return
        if val != self.latched_dimmer:
            self.send_cmd(f"DIMMER:{val}")

    def _extract_state_dict(self, data: dict) -> dict | None:
        if not isinstance(data, dict):
            return None
        if isinstance(data.get("state"), dict):
            return data["state"]
        if isinstance(data.get("payload"), dict):
            return data["payload"]
        if any(
            k in data
            for k in ("POWER1", "POWER2", "POWER3", "POWER4", "Dimmer", "relays", "dimmer")
        ):
            return data
        return None

    def _apply_latched_state(self, data: dict):
        state = self._extract_state_dict(data)
        if not state:
            return

        changed = False
        for i in range(4):
            key = f"POWER{i + 1}"
            if key in state:
                new_val = 1 if str(state[key]).upper() == "ON" else 0
                if new_val != self.latched_relays[i]:
                    self.latched_relays[i] = new_val
                    changed = True
                self._style_relay_button(i)

        if isinstance(state.get("relays"), list) and len(state["relays"]) == 4:
            for i in range(4):
                if state["relays"][i] in (0, 1):
                    if state["relays"][i] != self.latched_relays[i]:
                        self.latched_relays[i] = state["relays"][i]
                        changed = True
                    self._style_relay_button(i)

        raw_dim = state.get("Dimmer", state.get("dimmer"))
        if raw_dim is not None:
            try:
                new_dim = max(0, min(9, int(raw_dim)))
                if new_dim != self.latched_dimmer:
                    self.latched_dimmer = new_dim
                    changed = True
                self._set_dimmer_widgets_silently(new_dim)
            except (TypeError, ValueError):
                pass

        if self.pending_command is not None:
            done_cmd = self.pending_command
            self.pending_command = None
            self.pending_since = None
            self.latch_label.configure(
                text=f"Latch State: LATCHED & CONFIRMED after '{done_cmd}'",
                fg="#2e7d32",
            )
        elif changed:
            self.latch_label.configure(
                text="Latch State: LATCHED (Hardware State Synced)",
                fg="#2e7d32",
            )

    def _check_pending_timeout(self):
        if self.pending_command is not None and self.pending_since is not None:
            if (time.monotonic() - self.pending_since) >= LATCH_TIMEOUT_SEC:
                timed_out_cmd = self.pending_command
                self.pending_command = None
                self.pending_since = None
                self._set_dimmer_widgets_silently(self.latched_dimmer)
                self.latch_label.configure(
                    text=f"Latch State: TIMEOUT on '{timed_out_cmd}' (not latched yet)",
                    fg="#c62828",
                )
                self._append_log(
                    f"[LATCH TIMEOUT] No latched state received for '{timed_out_cmd}'."
                )

    def _append_log(self, msg: str):
        self.log_box.configure(state="normal")
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def connect_pipeline(self):
        url = self.url_entry.get().strip()
        user = self.user_entry.get().strip()
        pwd = self.pass_entry.get()
        if not url:
            messagebox.showerror("Error", "WSS URL cannot be empty.")
            return
        self.worker.connect(url, user, pwd)

    def _poll_ui(self):
        while not self.ui_queue.empty():
            kind, val = self.ui_queue.get_nowait()
            if kind == "msg":
                self._apply_latched_state(val)
            elif kind == "log":
                self._append_log(val)
            elif kind == "status":
                ok, txt = val
                self.conn_status_label.configure(
                    text=f"Status: {txt}", fg="#2e7d32" if ok else "#c62828"
                )
        self._check_pending_timeout()
        self.root.after(100, self._poll_ui)

    def on_close(self):
        self.worker.disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ControllerGUI(root)
    root.mainloop()
