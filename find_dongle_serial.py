"""
Find Solarman/WiFi-IOT dongle serial number
============================================
Sends a broadcast discovery packet and listens for the dongle's response,
which contains its real serial number.

Usage:
  python find_dongle_serial.py
"""

import socket
import struct
import binascii

DONGLE_IP = "192.168.0.80"
DONGLE_PORT = 48899
BROADCAST_IP = "255.255.255.255"

# Standard Solarman/IGEN discovery packet
DISCOVERY_MSG = b"WIFIKIT-214028-READ"


def try_broadcast_discovery():
    print("Trying broadcast discovery on port 48899...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(5)
    try:
        sock.sendto(DISCOVERY_MSG, (BROADCAST_IP, DONGLE_PORT))
        while True:
            try:
                data, addr = sock.recvfrom(1024)
                print(f"\n  Response from {addr[0]}:")
                print(f"  Raw: {binascii.hexlify(data).decode()}")
                print(f"  Text: {data.decode('ascii', errors='replace')}")
                # Serial is often embedded in the response
                parts = data.decode('ascii', errors='replace').split(',')
                for p in parts:
                    print(f"    Field: {p}")
            except socket.timeout:
                break
    except Exception as e:
        print(f"  Broadcast failed: {e}")
    finally:
        sock.close()


def try_direct_discovery():
    print(f"\nTrying direct discovery to {DONGLE_IP}:48899...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)
    try:
        sock.sendto(DISCOVERY_MSG, (DONGLE_IP, DONGLE_PORT))
        data, addr = sock.recvfrom(1024)
        print(f"  Response from {addr[0]}:")
        print(f"  Raw: {binascii.hexlify(data).decode()}")
        print(f"  Text: {data.decode('ascii', errors='replace')}")
        parts = data.decode('ascii', errors='replace').split(',')
        for p in parts:
            print(f"    Field: {p}")
    except socket.timeout:
        print("  No response (timeout)")
    except Exception as e:
        print(f"  Error: {e}")
    finally:
        sock.close()


def try_tcp_handshake():
    print(f"\nTrying TCP connection to {DONGLE_IP}:8899...")
    # Solarman V5 hello packet — this often triggers a response containing the serial
    hello = bytes.fromhex("a5170010450000000000000000000000000000000000000000000015")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    try:
        sock.connect((DONGLE_IP, 8899))
        print("  TCP connected")
        sock.send(hello)
        data = sock.recv(1024)
        print(f"  Response: {binascii.hexlify(data).decode()}")
        # Serial number is bytes 11-14 (little-endian uint32) in Solarman V5 frame
        if len(data) >= 15:
            serial = struct.unpack('<I', data[11:15])[0]
            print(f"\n  *** Possible serial number (uint32 LE): {serial} ***")
        if len(data) >= 19:
            serial2 = struct.unpack('<I', data[15:19])[0]
            print(f"  *** Possible serial number (uint32 LE offset+4): {serial2} ***")
    except socket.timeout:
        print("  No response (timeout)")
    except Exception as e:
        print(f"  Error: {e}")
    finally:
        sock.close()


def try_mac_as_serial():
    """The WiFi-IOT Pro may use last 4 bytes of MAC as serial."""
    mac = "048308A780C0"
    last4 = mac[-8:]  # last 4 bytes
    serial = int(last4, 16)
    print(f"\nMAC-derived serial candidates:")
    print(f"  Last 4 bytes of MAC ({last4}): {serial}")
    full = int(mac, 16)
    # Some devices use lower 32 bits
    lower32 = full & 0xFFFFFFFF
    print(f"  Lower 32 bits of MAC: {lower32}")
    mid32 = (full >> 8) & 0xFFFFFFFF
    print(f"  Mid 32 bits of MAC:   {mid32}")


if __name__ == "__main__":
    print("=" * 55)
    print("  WiFi-IOT Pro — Serial Number Discovery")
    print("=" * 55)

    try_broadcast_discovery()
    try_direct_discovery()
    try_tcp_handshake()
    try_mac_as_serial()

    print("\n" + "=" * 55)
    print("  Copy any serial number candidates above and")
    print("  share them — we'll test each one.")
    print("=" * 55)