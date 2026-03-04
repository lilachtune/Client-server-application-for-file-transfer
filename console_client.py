import socket
import os
import sys

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9090
DOWNLOAD_DIR = "downloads"

os.makedirs(DOWNLOAD_DIR, exist_ok=True)


class FileClient:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.sock: socket.socket | None = None

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.host, self.port))
        print(f"Подключён к {self.host}:{self.port}")

    def disconnect(self):
        if self.sock:
            self.sock.close()
            self.sock = None

    # ── Команды ──────────────────────────────────────────────────────────────

    def cmd_list(self):
        self._send("LIST")
        response = self._recv_line()
        if response is None:
            print("Соединение прервано.")
            return
        if not response.startswith("OK"):
            print(f"Ошибка сервера: {response}")
            return

        count = int(response.split(" ", 1)[1])
        if count == 0:
            print("Сервер: директория пуста.")
        else:
            print(f"Файлы на сервере ({count}):")
            for _ in range(count):
                line = self._recv_line()
                print(f"    {line}")

    def cmd_upload(self, filepath: str):
        if not filepath:
            print("Укажите путь к файлу: UPLOAD <путь>")
            return
        if not os.path.isfile(filepath):
            print(f"Файл не найден: {filepath}")
            return

        file_size = os.path.getsize(filepath)
        if file_size == 0:
            print("Нельзя загрузить пустой файл.")
            return

        filename = os.path.basename(filepath)
        self._send(f"UPLOAD {filename}")
        self._send(str(file_size))

        # Ждём READY от сервера
        response = self._recv_line()
        if response is None or response.strip() != "READY":
            print(f"Неожиданный ответ сервера: {response}")
            return

        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(4096)
                if not chunk:
                    break
                self.sock.sendall(chunk)

        result = self._recv_line()
        print(f"[+] {result}")

    def cmd_download(self, filename: str):
        if not filename:
            print("Укажите имя файла: DOWNLOAD <имя>")
            return

        self._send(f"DOWNLOAD {filename}")
        response = self._recv_line()
        if response is None:
            print("Соединение прервано.")
            return
        if not response.startswith("OK"):
            print(f"Ошибка сервера: {response}")
            return

        file_size = int(response.split(" ", 1)[1])
        save_path = os.path.join(DOWNLOAD_DIR, os.path.basename(filename))

        received = 0
        with open(save_path, "wb") as f:
            while received < file_size:
                chunk = self.sock.recv(min(4096, file_size - received))
                if not chunk:
                    break
                f.write(chunk)
                received += len(chunk)

        if received == file_size:
            print(f"Файл сохранён: {os.path.abspath(save_path)} ({file_size} байт)")
        else:
            print(f"Передача не завершена: получено {received}/{file_size} байт.")

    def cmd_exit(self):
        self._send("EXIT")
        response = self._recv_line()
        if response:
            print(f"[+] Сервер: {response}")

    # ── Вспомогательные методы ───────────────────────────────────────────────

    def _send(self, text: str):
        self.sock.sendall((text + "\n").encode())

    def _recv_line(self) -> str | None:
        buf = b""
        while True:
            byte = self.sock.recv(1)
            if not byte:
                return None
            if byte == b"\n":
                return buf.decode()
            buf += byte


# ── Точка входа ───────────────────────────────────────────────────────────────

def main():
    # Аргументы командной строки: [host] [port]
    host = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_HOST
    port = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PORT

    client = FileClient(host, port)
    try:
        client.connect()
    except ConnectionRefusedError:
        print(f"Не удалось подключиться к {host}:{port}. Запущен ли сервер?")
        sys.exit(1)

    try:
        while True:
            try:
                raw = input(">> ").strip()
            except EOFError:
                break

            if not raw:
                continue

            parts = raw.split(" ", 1)
            cmd = parts[0].upper()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd == "LIST":
                client.cmd_list()
            elif cmd == "UPLOAD":
                client.cmd_upload(arg)
            elif cmd == "DOWNLOAD":
                client.cmd_download(arg)
            elif cmd in ("EXIT", "QUIT", "BYE"):
                client.cmd_exit()
                break
            else:
                print(f"Неизвестная команда: {cmd}")

    except (ConnectionResetError, BrokenPipeError):
        print("Соединение с сервером прервано.")
    finally:
        client.disconnect()
        print("Соединение закрыто.")


if __name__ == "__main__":
    main()