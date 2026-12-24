"""Runs lidar-zigbeed on this computer against a stand-in for the radio."""
import os
import pathlib
import select
import socket
import subprocess
import tempfile
import time
import unittest

SOURCE = pathlib.Path(__file__).parents[1] / "sources/device/amazon/lidar/zigbee/lidar_zigbeed.c"
STATUS = b"status net=none left=0 ch=0 pan=FFFF id=FFFF eui=0011223344556677\r\n"


class ZigbeedTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        binary = f"{self.dir.name}/zigbeed"
        subprocess.run(["cc", "-Wall", "-Wextra", "-Werror", "-D_GNU_SOURCE", "-o", binary, SOURCE], check=True)
        self.radio, tty = os.openpty()
        self.path = f"{self.dir.name}/socket"
        self.process = subprocess.Popen([binary, os.ttyname(tty), self.path])
        self.tty = tty
        self.sockets = []
        while not os.path.exists(self.path):
            time.sleep(0.01)
        time.sleep(0.05)

    def tearDown(self):
        self.process.kill()
        self.process.wait()
        for s in self.sockets:
            s.close()
        os.close(self.radio)
        os.close(self.tty)
        self.dir.cleanup()

    def client(self):
        s = socket.socket(socket.AF_UNIX)
        s.connect(self.path)
        s.settimeout(4)
        self.sockets.append(s)
        return s

    def heard(self, wait=0.3):
        """What the service sent to the radio."""
        data = b""
        while select.select([self.radio], [], [], wait)[0]:
            data += os.read(self.radio, 1000)
        return data

    def test_passes_commands_and_answers(self):
        a, b = self.client(), self.client()
        self.assertEqual(self.heard(), b"\nstatus\n" * 2)
        os.write(self.radio, b"\x11BL > .\r\n" + STATUS)
        self.assertEqual(a.recv(200), STATUS.replace(b"\r", b""))
        self.assertEqual(b.recv(200), STATUS.replace(b"\r", b""))
        for command in b"pair", b"leave":
            a.sendall(command + b"\n")
            self.assertEqual(self.heard(), b"\n" + command + b"\n")
            os.write(self.radio, b"ok\r\n")
            self.assertEqual(a.recv(200), b"ok\n")

    def test_refuses_everything_else(self):
        a = self.client()
        self.heard()
        os.write(self.radio, STATUS)
        a.recv(200)
        for line in b"1\n", b"pair now\n", b"\x00pair\n":
            a.sendall(line)
            self.assertEqual(a.recv(200), b"error unknown\n")
        a.sendall(b"x" * 5000 + b"\n")
        self.assertEqual(self.heard(), b"")

    def test_reports_a_silent_radio_once(self):
        a = self.client()
        self.assertEqual(a.recv(200), b"status net=no-reply\n")
        a.settimeout(2.5)
        with self.assertRaises(socket.timeout):
            a.recv(200)

    def test_outlives_its_clients(self):
        for _ in range(20):
            self.client().close()
        many = [self.client() for _ in range(10)]
        self.heard()
        os.write(self.radio, STATUS)
        self.assertTrue(many[0].recv(200).startswith(b"status "))
        self.assertIsNone(self.process.poll())


if __name__ == "__main__":
    unittest.main()
