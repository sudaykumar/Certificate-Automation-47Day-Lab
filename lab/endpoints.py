"""Simulated TLS endpoints (stand-ins for load balancer virtual servers / web servers).
Each endpoint has a state file: installed certificates and the one currently BOUND (served).
The server reads the bound certificate on every handshake, so changes take effect like a device config."""
import json, os, socket, ssl, threading

class Endpoint:
    def __init__(self, idx, port, statedir, default_cert):
        self.idx, self.port = idx, port
        self.state_path = os.path.join(statedir, f"ep{idx:03d}.json")
        self.default_cert = default_cert            # (crt, key) served when nothing valid is bound
        self._cache = {}
        self.write({"installed": {}, "bound": None})

    # ---- "device configuration" ----
    def read(self):
        with open(self.state_path) as f: return json.load(f)
    def write(self, st):
        tmp = self.state_path + ".tmp"
        with open(tmp, "w") as f: json.dump(st, f)
        os.replace(tmp, self.state_path)
    def install(self, fp, crt, key):
        st = self.read(); st["installed"][fp] = [crt, key]; self.write(st)
    def bind(self, fp):
        st = self.read(); st["bound"] = fp; self.write(st)

    # ---- serving ----
    def _context(self):
        st = self.read(); b = st.get("bound")
        crt, key = st["installed"].get(b, self.default_cert) if b else self.default_cert
        if (crt, key) not in self._cache:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(crt, key)
            self._cache[(crt, key)] = ctx
        return self._cache[(crt, key)]

    def serve_forever(self):
        srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", self.port)); srv.listen(16)
        while True:
            conn, _ = srv.accept()
            try:
                with self._context().wrap_socket(conn, server_side=True) as tls:
                    tls.recv(1)
            except Exception:
                pass
            finally:
                try: conn.close()
                except Exception: pass

def start_all(endpoints):
    for ep in endpoints:
        threading.Thread(target=ep.serve_forever, daemon=True).start()
