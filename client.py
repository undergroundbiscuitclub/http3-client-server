#!/usr/bin/env python3
"""
HTTP/3 QUIC Client with fallback to HTTP/1.1 over TCP
"""

import asyncio
import logging
import argparse
import ssl
from aioquic.asyncio.client import connect
from aioquic.quic.configuration import QuicConfiguration
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import DataReceived, HeadersReceived, H3Event
from aioquic.asyncio.protocol import QuicConnectionProtocol
import aiohttp


logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("client")


class HttpClientProtocol(QuicConnectionProtocol):
    """HTTP/3 client protocol handler"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._http = H3Connection(self._quic)
        self._request_events = {}
        self._request_waiter = {}
        
    def quic_event_received(self, event):
        """Handle QUIC events"""
        for http_event in self._http.handle_event(event):
            self._h3_event_received(http_event)
    
    def _h3_event_received(self, event: H3Event):
        """Handle HTTP/3 events"""
        if isinstance(event, HeadersReceived):
            # Store headers
            if event.stream_id not in self._request_events:
                self._request_events[event.stream_id] = {"headers": [], "data": b""}
            
            for header, value in event.headers:
                self._request_events[event.stream_id]["headers"].append(
                    (header.decode(), value.decode())
                )
                
        elif isinstance(event, DataReceived):
            # Store data
            if event.stream_id not in self._request_events:
                self._request_events[event.stream_id] = {"headers": [], "data": b""}
            
            self._request_events[event.stream_id]["data"] += event.data
            
            # If stream is ended, signal waiter
            if event.stream_ended and event.stream_id in self._request_waiter:
                self._request_waiter[event.stream_id].set_result(
                    self._request_events[event.stream_id]
                )
    
    async def make_request(self, method: str, path: str) -> dict:
        """Make an HTTP/3 request"""
        stream_id = self._quic.get_next_available_stream_id()
        
        # Prepare request headers
        headers = [
            (b":method", method.encode()),
            (b":scheme", b"https"),
            (b":authority", b"localhost"),
            (b":path", path.encode()),
        ]
        
        # Create waiter for response
        self._request_waiter[stream_id] = asyncio.Future()
        
        # Send request
        self._http.send_headers(stream_id=stream_id, headers=headers, end_stream=True)
        self.transmit()
        
        # Wait for response
        response = await self._request_waiter[stream_id]
        return response


async def request_quic(host: str, port: int, path: str, verify_cert: bool = False):
    """Make HTTP/3 QUIC request with TLS"""
    configuration = QuicConfiguration(
        alpn_protocols=H3_ALPN,
        is_client=True,
        verify_mode=ssl.CERT_NONE if not verify_cert else ssl.CERT_REQUIRED,
    )
    
    logger.info(f"Connecting to {host}:{port} via HTTP/3 (QUIC with TLS)...")
    
    async with connect(
        host,
        port,
        configuration=configuration,
        create_protocol=HttpClientProtocol,
    ) as client:
        logger.info(f"Making GET request to {path}")
        response = await client.make_request("GET", path)
        
        # Print response in curl -i format
        print()
        # Print status line first
        status_code = None
        for header, value in response["headers"]:
            if header == ":status":
                status_code = value
                print(f"HTTP/3 {status_code}")
                break
        
        # Print other headers
        for header, value in response["headers"]:
            if not header.startswith(":"):
                print(f"{header}: {value}")
        
        # Print blank line separator
        print()
        
        # Print body
        print(response['data'].decode(), end='')
        
        return response


async def request_tcp(host: str, port: int, path: str, verify_cert: bool = False):
    """Make HTTPS/1.1 TCP request with TLS"""
    url = f"https://{host}:{port}{path}"
    logger.info(f"Connecting to {url} via HTTPS/1.1 (TCP with TLS)...")
    
    # Create SSL context
    ssl_context = ssl.create_default_context()
    if not verify_cert:
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
    
    connector = aiohttp.TCPConnector(ssl=ssl_context)
    async with aiohttp.ClientSession(connector=connector) as session:
        async with session.get(url) as response:
            status = response.status
            reason = response.reason
            text = await response.text()
            
            # Print response in curl -i format
            print()
            # Print status line
            print(f"HTTP/{response.version.major}.{response.version.minor} {status} {reason}")
            
            # Print headers
            for header, value in response.headers.items():
                print(f"{header}: {value}")
            
            # Print blank line separator
            print()
            
            # Print body
            print(text, end='')
            
            return {"status": status, "text": text}


async def main():
    parser = argparse.ArgumentParser(description="HTTP/3 QUIC and HTTP/1.1 TCP Client")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Server host")
    parser.add_argument("--quic-port", type=int, default=4433, help="QUIC port (UDP)")
    parser.add_argument("--tcp-port", type=int, default=8080, help="TCP port")
    parser.add_argument("--path", type=str, default="/", help="Request path")
    parser.add_argument("--protocol", type=str, choices=["quic", "tcp", "both"], default="both", 
                        help="Protocol to use")
    parser.add_argument("--verify-cert", action="store_true", help="Verify SSL certificate")
    
    args = parser.parse_args()
    
    if args.protocol in ["quic", "both"]:
        print("\n" + "="*60)
        print("HTTP/3 QUIC Request with TLS")
        print("="*60)
        try:
            await request_quic(args.host, args.quic_port, args.path, args.verify_cert)
        except Exception as e:
            logger.error(f"QUIC request failed: {e}")
    
    if args.protocol in ["tcp", "both"]:
        print("\n" + "="*60)
        print("HTTPS/1.1 TCP Request with TLS")
        print("="*60)
        try:
            await request_tcp(args.host, args.tcp_port, args.path, args.verify_cert)
        except Exception as e:
            logger.error(f"TCP request failed: {e}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Client interrupted")
