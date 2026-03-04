"""
Файловый сервер — принимает подключения клиентов и обрабатывает команды:
LIST, UPLOAD, DOWNLOAD, EXIT
"""

import socket
import threading
import os

HOST = "0.0.0.0"
PORT = 9090
STORAGE_DIR = "server_files"

# Создаём директорию хранения, если её нет
os.makedirs(STORAGE_DIR, exist_ok=True)


def handle_client(conn: socket.socket, addr):
    print(f"[+] Клиент подключён: {addr}")
    try:
        while True:
            raw = recv_line(conn)
            if raw is None:
                print(f"[-] Клиент {addr} отключился.")
                break

            parts = raw.strip().split(" ", 1)
            cmd = parts[0].upper()
            arg = parts[1] if len(parts) > 1 else ""

            if cmd == "LIST":
                handle_list(conn)
            elif cmd == "UPLOAD":
                handle_upload(conn, arg)
            elif cmd == "DOWNLOAD":
                handle_download(conn, arg)
            elif cmd == "EXIT":
                send_line(conn, "OK Goodbye")
                break
            else:
                send_line(conn, "ERROR Unknown command")

    except (ConnectionResetError, BrokenPipeError):
        print(f"[-] Соединение с {addr} прервано.")
    except Exception as e:
        print(f"[!] Ошибка при обработке клиента {addr}: {e}")
    finally:
        conn.close()


def handle_list(conn: socket.socket):
    """Отправляет список файлов в директории сервера."""
    files = os.listdir(STORAGE_DIR)
    if not files:
        send_line(conn, "OK 0")
    else:
        send_line(conn, f"OK {len(files)}")
        for name in files:
            send_line(conn, name)


def handle_upload(conn: socket.socket, filename: str):
    """Принимает файл от клиента и сохраняет его на сервере."""
    if not filename:
        send_line(conn, "ERROR Filename not specified")
        return

    # Читаем размер файла
    size_line = recv_line(conn)
    if size_line is None:
        return
    try:
        file_size = int(size_line.strip())
    except ValueError:
        send_line(conn, "ERROR Invalid file size")
        return

    if file_size == 0:
        send_line(conn, "ERROR Empty file")
        return

    send_line(conn, "READY")

    # Получаем данные файла
    filepath = os.path.join(STORAGE_DIR, os.path.basename(filename))
    received = 0
    with open(filepath, "wb") as f:
        while received < file_size:
            chunk = conn.recv(min(4096, file_size - received))
            if not chunk:
                break
            f.write(chunk)
            received += len(chunk)

    if received == file_size:
        send_line(conn, f"OK File '{os.path.basename(filename)}' uploaded ({file_size} bytes)")
    else:
        send_line(conn, "ERROR Transfer incomplete")


def handle_download(conn: socket.socket, filename: str):
    """Отправляет файл клиенту."""
    if not filename:
        send_line(conn, "ERROR Filename not specified")
        return

    filepath = os.path.join(STORAGE_DIR, os.path.basename(filename))

    if not os.path.isfile(filepath):
        send_line(conn, f"ERROR File '{filename}' not found")
        return

    file_size = os.path.getsize(filepath)
    send_line(conn, f"OK {file_size}")

    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(4096)
            if not chunk:
                break
            conn.sendall(chunk)


# ── Вспомогательные функции ──────────────────────────────────────────────────

def send_line(conn: socket.socket, text: str):
    """Отправляет строку, завершённую символом новой строки."""
    conn.sendall((text + "\n").encode())


def recv_line(conn: socket.socket) -> str | None:
    """Читает строку (до '\n') из сокета. Возвращает None при обрыве."""
    buf = b""
    while True:
        byte = conn.recv(1)
        if not byte:
            return None
        if byte == b"\n":
            return buf.decode()
        buf += byte


# ── Точка входа ──────────────────────────────────────────────────────────────

def main():
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((HOST, PORT))
    server_sock.listen(5)
    print(f"[*] Сервер запущен на {HOST}:{PORT}")
    print(f"[*] Директория хранения: {os.path.abspath(STORAGE_DIR)}")

    try:
        while True:
            conn, addr = server_sock.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            thread.start()
    except KeyboardInterrupt:
        print("\n[*] Сервер остановлен.")
    finally:
        server_sock.close()


if __name__ == "__main__":
    main()