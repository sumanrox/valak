"""HTTP/SOCKS proxy server through compromised host."""

import base64
import socket
import struct
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from typing import Callable, Optional
from urllib.parse import urlparse

from rich.console import Console

console = Console()


class ProxyHandler(BaseHTTPRequestHandler):
    """HTTP proxy request handler."""

    execute_func: Optional[Callable[[str], str]] = None

    def log_message(self, format, *args):
        """Override to use Rich console."""
        console.print(f"[dim]{self.address_string()} - {format % args}[/dim]")

    def do_CONNECT(self):
        """Handle CONNECT method for HTTPS tunneling."""
        console.print(f"[yellow][!] CONNECT method not fully supported: {self.path}[/yellow]")
        self.send_error(501, "CONNECT method not implemented")

    def do_GET(self):
        """Handle GET requests."""
        self._handle_request("GET")

    def do_POST(self):
        """Handle POST requests."""
        self._handle_request("POST")

    def do_HEAD(self):
        """Handle HEAD requests."""
        self._handle_request("HEAD")

    def _handle_request(self, method: str):
        """Handle HTTP request through remote shell.

        Args:
            method: HTTP method
        """
        if not self.execute_func:
            self.send_error(500, "Proxy not properly initialized")
            return

        # Parse request
        url = self.path
        if not url.startswith("http"):
            url = f"http://{self.headers.get('Host', '')}{url}"

        parsed = urlparse(url)

        # Build curl command
        curl_cmd = f"curl -s -X {method}"

        # Add headers
        for header, value in self.headers.items():
            if header.lower() not in ["host", "connection", "proxy-connection"]:
                curl_cmd += f" -H '{header}: {value}'"

        # Add POST data if applicable
        if method == "POST":
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length)
                encoded_data = base64.b64encode(post_data).decode()
                curl_cmd += f" --data-binary \"$(echo '{encoded_data}' | base64 -d)\""

        # Add URL
        curl_cmd += f" '{url}'"

        # Add options
        curl_cmd += " -i"  # Include headers in output

        try:
            # Execute through remote shell
            response = self.execute_func(curl_cmd)

            # Parse response
            if not response:
                self.send_error(502, "Bad Gateway - Empty response")
                return

            # Split headers and body
            parts = response.split("\r\n\r\n", 1)
            if len(parts) < 2:
                parts = response.split("\n\n", 1)

            if len(parts) == 2:
                headers_text, body = parts
            else:
                # No clear separation, treat all as body
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(response.encode() if isinstance(response, str) else response)
                return

            # Parse HTTP status line
            header_lines = headers_text.split("\n")
            status_line = header_lines[0]

            # Extract status code
            try:
                status_parts = status_line.split()
                status_code = int(status_parts[1])
            except (IndexError, ValueError):
                status_code = 200

            # Send response
            self.send_response(status_code)

            # Send headers
            for line in header_lines[1:]:
                line = line.strip()
                if ":" in line:
                    header, value = line.split(":", 1)
                    header = header.strip()
                    value = value.strip()
                    # Skip problematic headers
                    if header.lower() not in ["transfer-encoding", "connection"]:
                        self.send_header(header, value)

            self.end_headers()

            # Send body
            self.wfile.write(body.encode() if isinstance(body, str) else body)

        except Exception as e:
            console.print(f"[red][!] Proxy error: {e}[/red]")
            self.send_error(502, f"Bad Gateway - {str(e)}")


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Threaded HTTP server for handling concurrent requests."""

    daemon_threads = True


class HTTPProxyServer:
    """HTTP proxy server tunneling through remote shell."""

    def __init__(
        self, execute_func: Callable[[str], str], host: str = "127.0.0.1", port: int = 8080
    ):
        """Initialize HTTP proxy server.

        Args:
            execute_func: Function to execute commands on remote shell
            host: Bind address
            port: Bind port
        """
        self.execute_func = execute_func
        self.host = host
        self.port = port
        self.server: Optional[ThreadedHTTPServer] = None
        self.thread: Optional[threading.Thread] = None

    def start(self) -> bool:
        """Start proxy server.

        Returns:
            True if started successfully
        """
        try:
            # Set execute function in handler class
            ProxyHandler.execute_func = self.execute_func

            # Create server
            self.server = ThreadedHTTPServer((self.host, self.port), ProxyHandler)

            # Start in background thread
            self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.thread.start()

            console.print(f"[green][+] HTTP Proxy started on {self.host}:{self.port}[/green]")
            console.print(
                f"[cyan][*] Configure your browser/tools to use: http://{self.host}:{self.port}[/cyan]"
            )
            return True

        except Exception as e:
            console.print(f"[red][!] Failed to start proxy: {e}[/red]")
            return False

    def stop(self) -> None:
        """Stop proxy server."""
        if self.server:
            console.print("[cyan][*] Stopping proxy server...[/cyan]")
            self.server.shutdown()
            self.server.server_close()
            self.server = None
            self.thread = None
            console.print("[green][+] Proxy server stopped[/green]")


class SOCKSProxyServer:
    """SOCKS5 proxy server tunneling through remote shell."""

    def __init__(
        self, execute_func: Callable[[str], str], host: str = "127.0.0.1", port: int = 1080
    ):
        """Initialize SOCKS proxy server.

        Args:
            execute_func: Function to execute commands on remote shell
            host: Bind address
            port: Bind port
        """
        self.execute_func = execute_func
        self.host = host
        self.port = port
        self.running = False
        self.server_socket: Optional[socket.socket] = None
        self.thread: Optional[threading.Thread] = None

    def start(self) -> bool:
        """Start SOCKS proxy server.

        Returns:
            True if started successfully
        """
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)

            self.running = True
            self.thread = threading.Thread(target=self._accept_loop, daemon=True)
            self.thread.start()

            console.print(f"[green][+] SOCKS5 Proxy started on {self.host}:{self.port}[/green]")
            console.print(
                f"[cyan][*] Configure your tools to use: socks5://{self.host}:{self.port}[/cyan]"
            )
            return True

        except Exception as e:
            console.print(f"[red][!] Failed to start SOCKS proxy: {e}[/red]")
            return False

    def stop(self) -> None:
        """Stop SOCKS proxy server."""
        self.running = False
        if self.server_socket:
            console.print("[cyan][*] Stopping SOCKS proxy server...[/cyan]")
            self.server_socket.close()
            self.server_socket = None
            console.print("[green][+] SOCKS proxy server stopped[/green]")

    def _accept_loop(self):
        """Accept incoming SOCKS connections."""
        while self.running and self.server_socket:
            try:
                client_socket, address = self.server_socket.accept()
                console.print(f"[dim]SOCKS connection from {address}[/dim]")
                threading.Thread(
                    target=self._handle_client, args=(client_socket,), daemon=True
                ).start()
            except Exception as e:
                if self.running:
                    console.print(f"[red][!] SOCKS accept error: {e}[/red]")

    def _handle_client(self, client_socket: socket.socket):
        """Handle SOCKS client connection.

        Args:
            client_socket: Client socket
        """
        try:
            # SOCKS5 greeting
            version, nmethods = struct.unpack("!BB", client_socket.recv(2))

            if version != 5:
                client_socket.close()
                return

            # Get methods
            methods = client_socket.recv(nmethods)

            # Send no authentication required
            client_socket.sendall(struct.pack("!BB", 5, 0))

            # Get request
            version, cmd, _, address_type = struct.unpack("!BBBB", client_socket.recv(4))

            if address_type == 1:  # IPv4
                address = socket.inet_ntoa(client_socket.recv(4))
            elif address_type == 3:  # Domain name
                domain_length = client_socket.recv(1)[0]
                address = client_socket.recv(domain_length).decode()
            else:
                client_socket.close()
                return

            port = struct.unpack("!H", client_socket.recv(2))[0]

            # For simplicity, we only support CONNECT command
            if cmd != 1:
                # Send command not supported
                reply = struct.pack("!BBBBIH", 5, 7, 0, 1, 0, 0)
                client_socket.sendall(reply)
                client_socket.close()
                return

            # Note: Full SOCKS implementation through shell is complex
            # This is a simplified version that sends "not supported" response
            console.print(
                f"[yellow][!] SOCKS5 CONNECT to {address}:{port} - Feature in development[/yellow]"
            )

            # Send "command not supported" for now
            reply = struct.pack("!BBBBIH", 5, 7, 0, 1, 0, 0)
            client_socket.sendall(reply)

        except Exception as e:
            console.print(f"[red][!] SOCKS client error: {e}[/red]")
        finally:
            client_socket.close()
