import io
import unittest
from http.server import SimpleHTTPRequestHandler
from unittest.mock import MagicMock, patch

import tests.support  # noqa: F401
from network.server import server_http


class TestServerHttp(unittest.TestCase):
    def _build_handler(self, path="/"):
        handler = server_http.ServerHandler.__new__(server_http.ServerHandler)
        handler.path = path
        handler.wfile = io.BytesIO()
        handler.send_response = MagicMock()
        handler.send_header = MagicMock()
        handler.end_headers = MagicMock()
        return handler

    def test_do_get_routes_health_to_handle_health(self):
        handler = self._build_handler(path="/health")
        handler.handle_health = MagicMock()
        handler.handle_health_db = MagicMock()

        handler.do_GET()

        handler.handle_health.assert_called_once()
        handler.handle_health_db.assert_not_called()

    def test_do_get_routes_health_db_to_handle_health_db(self):
        handler = self._build_handler(path="/health_db")
        handler.handle_health = MagicMock()
        handler.handle_health_db = MagicMock()

        handler.do_GET()

        handler.handle_health_db.assert_called_once()
        handler.handle_health.assert_not_called()

    @patch.object(SimpleHTTPRequestHandler, "do_GET")
    def test_do_get_falls_back_to_super_for_unknown_route(self, mock_super_get):
        handler = self._build_handler(path="/unknown")

        handler.do_GET()

        mock_super_get.assert_called_once()

    @patch("network.server.server_http.health_check", return_value=True)
    def test_handle_health_returns_200_ok_when_healthy(self, mock_health_check):
        handler = self._build_handler(path="/health")

        handler.handle_health()

        mock_health_check.assert_called_once()
        handler.send_response.assert_called_once_with(200)
        handler.send_header.assert_called_once_with("Content-type", "text/plain")
        handler.end_headers.assert_called_once()
        self.assertEqual(handler.wfile.getvalue(), b"OK")

    @patch("network.server.server_http.health_check", return_value=False)
    def test_handle_health_returns_503_when_unhealthy(self, mock_health_check):
        handler = self._build_handler(path="/health")

        handler.handle_health()

        mock_health_check.assert_called_once()
        handler.send_response.assert_called_once_with(503)
        self.assertEqual(handler.wfile.getvalue(), b"Service Unavailable")

    @patch("network.server.server_http.health_database_check", return_value=True)
    def test_handle_health_db_returns_200_ok_when_db_healthy(self, mock_db_check):
        handler = self._build_handler(path="/health_db")

        handler.handle_health_db()

        mock_db_check.assert_called_once()
        handler.send_response.assert_called_once_with(200)
        handler.send_header.assert_called_once_with("Content-type", "text/plain")
        handler.end_headers.assert_called_once()
        self.assertEqual(handler.wfile.getvalue(), b"OK")

    @patch("network.server.server_http.health_database_check", return_value=False)
    def test_handle_health_db_returns_503_when_db_unhealthy(self, mock_db_check):
        handler = self._build_handler(path="/health_db")

        handler.handle_health_db()

        mock_db_check.assert_called_once()
        handler.send_response.assert_called_once_with(503)
        self.assertEqual(handler.wfile.getvalue(), b"Database Unavailable")

    def test_send_error_writes_str_bytes_and_none_messages(self):
        for message, expected in (
            ("Service Unavailable", b"Service Unavailable"),
            (b"Raw Bytes", b"Raw Bytes"),
            (None, b""),
        ):
            with self.subTest(message=message):
                handler = self._build_handler()
                handler.send_error(503, message)
                handler.send_response.assert_called_once_with(503)
                handler.send_header.assert_called_once_with("Content-type", "text/plain")
                handler.end_headers.assert_called_once()
                self.assertEqual(handler.wfile.getvalue(), expected)

    @patch("network.server.server_http.HTTPServer")
    def test_start_http_server(self, mock_http_server):
        httpd = MagicMock()
        mock_http_server.return_value = httpd

        server_http.start_http_server()

        mock_http_server.assert_called_once_with(("0.0.0.0", 8383), server_http.ServerHandler)
        httpd.serve_forever.assert_called_once()


if __name__ == "__main__":
    unittest.main()
