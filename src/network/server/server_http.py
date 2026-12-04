from http.server import HTTPServer, SimpleHTTPRequestHandler

from network.server.health.health_check import health_check, health_database_check


class ServerHandler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        routes = {
            '/health': self.handle_health,
            '/health_db': self.handle_health_db,
        }
        handler = routes.get(self.path)
        if handler:
            handler()
        else:
            super().do_GET()

    def handle_health(self) -> None:
        self._respond_health(health_check, 'Service Unavailable')

    def handle_health_db(self) -> None:
        self._respond_health(health_database_check, 'Database Unavailable')

    def _respond_health(self, check_fn, error_message: str) -> None:
        if check_fn():
            self.send_response(200)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'OK')
            return
        self.send_error(503, error_message)

    def send_error(self, code: int, message=None) -> None:
        self.send_response(code)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        if isinstance(message, bytes):
            payload = message
        else:
            payload = (message or '').encode('utf-8')
        self.wfile.write(payload)

def start_http_server():
    port = 8383
    server_address = ('0.0.0.0', port)
    httpd = HTTPServer(server_address, ServerHandler)
    print(f"HTTP server running on port {port}...")
    httpd.serve_forever()