# HTTP/3 QUIC Server and Client

A Python implementation of HTTP/3 over QUIC with HTTPS/1.1 over TCP. Both protocols use TLS encryption for secure communication.

## Features

- **HTTP/3 over QUIC (UDP)**: Modern protocol with TLS 1.3 encryption
- **HTTPS/1.1 over TCP**: Traditional HTTPS with TLS encryption
- **Dual Protocol Support**: Both server and client support both protocols
- **TLS Everywhere**: All connections are encrypted with TLS
- **Self-signed Certificates**: Automatically generated for testing
- **curl-like Output**: Client displays responses similar to `curl -i`
- **Isolated Environment**: All dependencies in Python virtual environment

## Project Structure

```
http3/
├── venv/                  # Virtual environment (isolated dependencies)
├── certs/                 # SSL/TLS certificates (auto-generated)
│   ├── server.crt        # Server certificate
│   └── server.key        # Private key
├── generate_certs.py      # Certificate generation script
├── server.py              # HTTP/3 QUIC + HTTPS/1.1 dual server
├── client.py              # HTTP/3 QUIC + HTTPS/1.1 dual client
├── requirements.txt       # Python dependencies
├── .gitignore            # Protects sensitive files from git
└── README.md             # This file
```

## Quick Start

### 1. Setup (First Time Only)

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Generate SSL certificates
python generate_certs.py
```

### 2. Start the Server

```bash
# Activate venv if not already active
source venv/bin/activate

# Run both servers (QUIC on UDP:4433, HTTPS on TCP:8080)
python server.py
```

You should see:
```
INFO:server:Starting servers...
INFO:server:✓ HTTP/3 QUIC server listening on 127.0.0.1:4433 (UDP with TLS)
INFO:server:✓ HTTPS/1.1 TCP server listening on 127.0.0.1:8080 (TLS)
INFO:server:Servers are running. Press Ctrl+C to stop.
```

### 3. Test with the Client

In another terminal:

```bash
# Activate venv
source venv/bin/activate

# Test both protocols
python client.py
```

The client will display output similar to `curl -i`:

```
============================================================
HTTP/3 QUIC Request with TLS
============================================================
INFO:client:Connecting to 127.0.0.1:4433 via HTTP/3 (QUIC with TLS)...
INFO:client:Making GET request to /

HTTP/3 200
content-type: text/plain
content-length: 39

Hello from HTTP/3 QUIC Server (TLS)!

============================================================
HTTPS/1.1 TCP Request with TLS
============================================================
INFO:client:Connecting to https://127.0.0.1:8080/ via HTTPS/1.1 (TCP with TLS)...

HTTP/1.1 200 OK
Content-Type: text/plain; charset=utf-8
Content-Length: 43

Hello from HTTPS/1.1 TCP Server (TLS)!
```

## Detailed Usage

### Server Options

```bash
python server.py [OPTIONS]
```

**Options:**
- `--host HOST` - Host to bind to (default: 127.0.0.1)
- `--quic-port PORT` - QUIC/UDP port (default: 4433)
- `--tcp-port PORT` - TCP/HTTPS port (default: 8080)
- `--cert PATH` - SSL certificate file (default: certs/server.crt)
- `--key PATH` - SSL private key file (default: certs/server.key)
- `--quic-only` - Run only HTTP/3 QUIC server
- `--tcp-only` - Run only HTTPS/1.1 TCP server

**Examples:**

```bash
# Run both servers on default ports
python server.py

# Run only QUIC server
python server.py --quic-only

# Run only HTTPS server
python server.py --tcp-only

# Custom ports
python server.py --quic-port 5000 --tcp-port 9000

# Bind to all interfaces
python server.py --host 0.0.0.0
```

### Client Options

```bash
python client.py [OPTIONS]
```

**Options:**
- `--host HOST` - Server host (default: 127.0.0.1)
- `--quic-port PORT` - QUIC port (default: 4433)
- `--tcp-port PORT` - TCP port (default: 8080)
- `--path PATH` - Request path (default: /)
- `--protocol PROTO` - Protocol: quic, tcp, or both (default: both)
- `--verify-cert` - Verify SSL certificate (disabled by default)

**Examples:**

```bash
# Test both protocols
python client.py

# Test only QUIC
python client.py --protocol quic

# Test only HTTPS/TCP
python client.py --protocol tcp

# Request /info endpoint
python client.py --path /info

# Test with certificate verification (will fail with self-signed certs)
python client.py --verify-cert

# Connect to remote server
python client.py --host example.com --quic-port 443
```

### Available Endpoints

The server responds to:

- **`/`** - Returns a greeting message
  - QUIC: "Hello from HTTP/3 QUIC Server (TLS)!"
  - TCP: "Hello from HTTPS/1.1 TCP Server (TLS)!"

- **`/info`** - Returns protocol information
  - QUIC: Protocol details about HTTP/3 over QUIC
  - TCP: Protocol details about HTTPS/1.1 over TCP

- **Other paths** - Returns 404 Not Found

### Testing with curl

If you have curl with HTTP/3 support:

```bash
# HTTPS/1.1 over TCP
curl -i -k https://127.0.0.1:8080/
curl -i -k https://127.0.0.1:8080/info

# HTTP/3 over QUIC (requires curl with HTTP/3 support)
curl -i --http3 --insecure https://127.0.0.1:4433/
curl -i --http3 --insecure https://127.0.0.1:4433/info
```

Note: `-k` or `--insecure` skips certificate verification for self-signed certs.

## Technical Details

### Security

- **TLS Encryption**: All connections (QUIC and TCP) use TLS encryption
- **Self-signed Certificates**: Generated locally for development/testing
- **Certificate Verification**: Disabled by default, can be enabled with `--verify-cert`
- **Git Protection**: `.gitignore` prevents committing certificates and keys

### Protocols

**HTTP/3 over QUIC:**
- Transport: UDP
- Port: 4433 (default)
- TLS: 1.3
- Features: Multiplexing, 0-RTT, improved congestion control

**HTTPS/1.1 over TCP:**
- Transport: TCP
- Port: 8080 (default)
- TLS: 1.2+
- Features: Traditional HTTPS, wide compatibility

### Dependencies

- **aioquic** (≥0.9.25) - HTTP/3 and QUIC protocol implementation
- **aiohttp** (≥3.9.0) - Async HTTP server and client
- **cryptography** (≥41.0.0) - SSL certificate generation

## Troubleshooting

### Port Already in Use

```bash
# Check what's using the port
sudo lsof -i :4433
sudo lsof -i :8080

# Use different ports
python server.py --quic-port 5000 --tcp-port 9000
```

### Certificate Errors

```bash
# Regenerate certificates
python generate_certs.py

# Verify certificates exist
ls -la certs/
```

### Virtual Environment Issues

```bash
# Deactivate current venv
deactivate

# Remove and recreate
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Connection Refused

Make sure the server is running:
```bash
# Check if server is running
ps aux | grep server.py

# Check if ports are listening
netstat -tuln | grep 4433
netstat -tuln | grep 8080
```

### Import Errors

```bash
# Ensure venv is activated
source venv/bin/activate

# Verify packages are installed
pip list | grep aioquic
pip list | grep aiohttp

# Reinstall if needed
pip install -r requirements.txt
```

## Development

### Adding New Endpoints

Edit `server.py` and modify the `_send_response` method (for QUIC) or `handle_http_request` function (for TCP):

```python
# In _send_response for QUIC
elif path == "/custom":
    content = b"Custom response\n"
    status_code = 200

# In handle_http_request for TCP
elif path == "/custom":
    return web.Response(text="Custom response\n")
```

### Customizing TLS Settings

Modify the SSL context in `server.py`:

```python
ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
ssl_context.load_cert_chain(certfile, keyfile)
# Add custom settings:
ssl_context.minimum_version = ssl.TLSVersion.TLSv1_2
```

## License

This is a demonstration project for educational purposes.

## Further Reading

- [HTTP/3 Specification](https://www.rfc-editor.org/rfc/rfc9114.html)
- [QUIC Protocol](https://www.rfc-editor.org/rfc/rfc9000.html)
- [aioquic Documentation](https://github.com/aiortc/aioquic)
- [aiohttp Documentation](https://docs.aiohttp.org/)
