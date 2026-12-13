# Python Socket File Transfer

A multithreaded client-server application built with Python TCP sockets for listing, uploading, and downloading files over a network.

## Features

- **Multithreaded TCP Server (`server.py`)**:
  - Listens on `0.0.0.0:9090` and spawns a dedicated daemon thread for each connected client.
  - Stores uploaded files in `server_files/` and streams files in 4 KB chunks.
- **Interactive CLI Client (`console_client.py`)**:
  - Connects to the server (`127.0.0.1:9090` by default, or custom `host` and `port` via CLI arguments).
  - Saves downloaded files into `downloads/`.

## Supported Commands

- `LIST` — lists all files available on the server.
- `UPLOAD <filepath>` — uploads a local file to the server.
- `DOWNLOAD <filename>` — downloads a file from the server into `downloads/`.
- `EXIT` (or `QUIT` / `BYE`) — gracefully closes the connection.

## Getting Started

1. Start the server:
   ```bash
   python server.py
   ```
2. In another terminal, start the client:
   ```bash
   python console_client.py
   # Or specify custom host and port:
   python console_client.py 127.0.0.1 9090
   ```
