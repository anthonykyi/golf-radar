import serial
import struct
import time


class KLD7:
    BAUD_RATE = 115200
    PORT = "/dev/ttyAMA0"

    def __init__(self, port=PORT, speed_threshold_kmh=30.0):
        self.port = port
        self.speed_threshold = speed_threshold_kmh
        self.ser = None

    def connect(self):
        self.ser = serial.Serial(
            port=self.port,
            baudrate=self.BAUD_RATE,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_EVEN,
            stopbits=serial.STOPBITS_ONE,
            timeout=2,
        )
        time.sleep(0.5)
        self.ser.reset_input_buffer()
        self.ser.reset_output_buffer()

        resp = self._send_cmd(b"INIT", (0).to_bytes(4, "little"))
        if not self._is_ok(resp):
            raise ConnectionError(f"KLD7 INIT failed: {resp.hex()}")
        print(f"KLD7 connected on {self.port}")

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self._send_cmd(b"GBYE")
            self.ser.close()
            print("KLD7 disconnected")

    def request_frame(self):
        self.ser.write(
            b"GNFD" + (4).to_bytes(4, "little") + (0x28).to_bytes(4, "little")
        )
        time.sleep(0.3)
        data = self.ser.read(self.ser.in_waiting or 128)
        return self._parse(data)

    def _parse(self, data):
        i = 0
        while i <= len(data) - 8:
            try:
                hdr = data[i : i + 4].decode("ascii")
            except Exception:
                i += 1
                continue

            length = struct.unpack_from("<I", data, i + 4)[0]
            payload = data[i + 8 : i + 8 + length]

            if hdr == "TDAT" and len(payload) >= 8:
                dist_cm = struct.unpack_from("<H", payload, 0)[0]
                speed_raw = struct.unpack_from("<h", payload, 2)[0]
                angle_raw = struct.unpack_from("<h", payload, 4)[0]
                mag_raw = struct.unpack_from("<H", payload, 6)[0]
                return {
                    "distance_cm": dist_cm,
                    "speed_kmh": round(speed_raw / 100, 2),
                    "angle_deg": round(angle_raw / 100, 2),
                    "magnitude_db": round(mag_raw / 100, 2),
                }

            i += 8 + length

        return None

    def _send_cmd(self, header, payload=b""):
        pkt = header + len(payload).to_bytes(4, "little") + payload
        self.ser.write(pkt)
        time.sleep(0.2)
        return self.ser.read(self.ser.in_waiting or 9)

    def _is_ok(self, resp):
        return len(resp) >= 9 and resp[:4] == b"RESP" and resp[8:9] == b"\x00"

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.disconnect()
