#!/usr/bin/env python3
"""
HTTP/3 QUIC Server with fallback to HTTP/1.1 over TCP
Supports both QUIC (UDP) and traditional HTTP (TCP)
"""

import asyncio
import logging
import ssl
from typing import Optional
from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import DataReceived, HeadersReceived, H3Event
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aiohttp import web
import argparse


logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("server")


class HttpServerProtocol(QuicConnectionProtocol):
    """HTTP/3 server protocol handler"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._http = H3Connection(self._quic)
        
    def quic_event_received(self, event):
        """Handle QUIC events"""
        for http_event in self._http.handle_event(event):
            self._h3_event_received(http_event)
    
    def _h3_event_received(self, event: H3Event):
        """Handle HTTP/3 events"""
        if isinstance(event, HeadersReceived):
            # Extract request information
            headers = {}
            for header, value in event.headers:
                headers[header.decode()] = value.decode()
            
            method = headers.get(":method", "GET")
            path = headers.get(":path", "/")
            
            logger.info(f"HTTP/3 Request: {method} {path}")
            
            # Send response
            self._send_response(event.stream_id, path)
            
        elif isinstance(event, DataReceived):
            # Handle request body if needed
            pass
    
    def _send_response(self, stream_id: int, path: str):
        """Send HTTP/3 response"""
        # Prepare response based on path
        if path == "/":
            content = b"Hello from HTTP/3 QUIC Server (TLS)!\n"
            status_code = 200
        elif path == "/info":
            content = b"Protocol: HTTP/3 over QUIC (UDP) with TLS\nServer: Python aioquic\n"
            status_code = 200
        else:
            content = b"Not Found\n"
            status_code = 404
        
        # Send response headers
        headers = [
            (b":status", str(status_code).encode()),
            (b"content-type", b"text/plain"),
            (b"content-length", str(len(content)).encode()),
        ]
        self._http.send_headers(stream_id=stream_id, headers=headers)
        
        # Send response data
        self._http.send_data(stream_id=stream_id, data=content, end_stream=True)
        
        # Transmit everything
        self.transmit()


# HTTPS/1.1 TCP Server with TLS
async def handle_http_request(request):
    """Handle HTTPS/1.1 requests over TCP with TLS"""
    path = request.path
    logger.info(f"HTTPS/1.1 Request: {request.method} {path}")
    
    if path == "/":
        return web.Response(text="Hello from HTTPS/1.1 TCP Server (TLS)!\n")
    elif path == "/info":
        return web.Response(text="Protocol: HTTPS/1.1 over TCP with TLS\nServer: Python aiohttp\n")
    else:
        return web.Response(text="Not Found\n", status=404)


async def start_tcp_server(host: str, port: int, certfile: str, keyfile: str):
    """Start HTTPS/1.1 TCP server with TLS"""
    app = web.Application()
    app.router.add_get('/', handle_http_request)
    app.router.add_get('/{path:.*}', handle_http_request)
    
    # Create SSL context for TLS
    ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ssl_context.load_cert_chain(certfile, keyfile)
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port, ssl_context=ssl_context)
    await site.start()
    logger.info(f"✓ HTTPS/1.1 TCP server listening on {host}:{port} (TLS)")


async def start_quic_server(host: str, port: int, certfile: str, keyfile: str):
    """Start HTTP/3 QUIC server"""
    configuration = QuicConfiguration(
        alpn_protocols=H3_ALPN,
        is_client=False,
        max_datagram_frame_size=65536,
    )
    
    # Load SSL certificate
    configuration.load_cert_chain(certfile, keyfile)
    
    # Start server
    await serve(
        host,
        port,
        configuration=configuration,
        create_protocol=HttpServerProtocol,
    )
    logger.info(f"✓ HTTP/3 QUIC server listening on {host}:{port} (UDP with TLS)")


async def main():
    parser = argparse.ArgumentParser(description="HTTP/3 QUIC and HTTP/1.1 TCP Server")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--quic-port", type=int, default=4433, help="QUIC port (UDP)")
    parser.add_argument("--tcp-port", type=int, default=8080, help="TCP port")
    parser.add_argument("--cert", type=str, default="certs/server.crt", help="SSL certificate file")
    parser.add_argument("--key", type=str, default="certs/server.key", help="SSL key file")
    parser.add_argument("--quic-only", action="store_true", help="Run QUIC server only")
    parser.add_argument("--tcp-only", action="store_true", help="Run TCP server only")
    
    args = parser.parse_args()
    
    logger.info("Starting servers...")
    
    tasks = []
    
    # Start QUIC server
    if not args.tcp_only:
        tasks.append(start_quic_server(args.host, args.quic_port, args.cert, args.key))
    
    # Start TCP server with TLS
    if not args.quic_only:
        tasks.append(start_tcp_server(args.host, args.tcp_port, args.cert, args.key))
    
    if not tasks:
        logger.error("No server specified to run!")
        return
    
    # Run servers
    await asyncio.gather(*tasks)
    
    # Keep running
    logger.info("Servers are running. Press Ctrl+C to stop.")
    await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutting down servers...")
