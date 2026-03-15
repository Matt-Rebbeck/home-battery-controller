"""
Esy Sunhome HM6-30 — Modbus TCP Direct Test
=============================================
The WiFi-IOT Pro uses Modbus TCP directly (not Solarman V5 protocol).
This script tries to connect on port 502 and read battery registers.

Usage:
  pip install pymodbus
  python test_modbus_direct.py
"""

import sys
import socket

DONGLE_IP = "192.168.0.80"

# Ports to try — WiFi-IOT Pro may use 502 (standard) or 503/8502 (variants)
PORTS_TO_TRY = [502, 503, 8502, 8899, 4196]

# Deye/Esy Sunhome register map
REGISTERS = {
    "Battery SoC (%)":         0x00B8,
    "Battery voltage (0.1V)":  0x00B7,
    "Battery current (0.1A)":  0x00B9,
    "Battery power (W)":       0x00BE,
    "Grid power (W)":          0x00A9,
    "Load power (W)":          0x00AD,
    "Solar PV1 power (W)":     0x00B6,
    "Inverter temp (0.1°C)":   0x005A,
}


def check_port_open(ip, port, timeout=3):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        result = sock.connect_ex((ip, port))
        return result == 0
    except Exception:
        return False
    finally:
        sock.close()


def check_dependencies():
    try:
        from pymodbus.client import ModbusTcpClient
        return ModbusTcpClient
    except ImportError:
        print("ERROR: pymodbus not installed.")
        print("       Run:  pip install pymodbus")
        sys.exit(1)


def signed(val):
    if val is None:
        return None
    return val if val < 32768 else val - 65536


def main():
    ModbusTcpClient = check_dependencies()

    print("=" * 55)
    print("  WiFi-IOT Pro — Modbus TCP Direct Test")
    print("=" * 55)
    print(f"  IP: {DONGLE_IP}")
    print()

    # First scan for open ports
    print("  Scanning for open ports...")
    open_ports = []
    for port in PORTS_TO_TRY:
        status = check_port_open(DONGLE_IP, port)
        symbol = "OPEN" if status else "closed"
        print(f"    Port {port:5d}: {symbol}")
        if status:
            open_ports.append(port)

    if not open_ports:
        print("\n  No ports open. The device may be firewalled or")
        print("  using a non-standard port.")
        print("\n  Try a full port scan:")
        print("    pip install python-nmap")
        print("    nmap -p 1-10000 192.168.0.80")
        sys.exit(1)

    print(f"\n  Open ports found: {open_ports}")
    print(f"  Trying Modbus TCP on each...\n")

    for port in open_ports:
        print(f"  --- Port {port} ---")
        try:
            client = ModbusTcpClient(host=DONGLE_IP, port=port, timeout=5)
            if not client.connect():
                print(f"  Could not connect on port {port}")
                continue

            print(f"  Connected on port {port} — reading registers...")

            # Try slave IDs 1, 2, and 0
            for slave_id in [1, 2, 0]:
                try:
                    result = client.read_holding_registers(
                        address=0x00B8, count=1, slave=slave_id
                    )
                    if not result.isError():
                        soc = result.registers[0]
                        if 0 <= soc <= 100:
                            print(f"\n  *** SUCCESS on port {port}, slave ID {slave_id} ***")
                            print(f"  Battery SoC: {soc}%\n")

                            # Read all registers
                            print("  Reading all registers...")
                            for name, addr in REGISTERS.items():
                                r = client.read_holding_registers(
                                    address=addr, count=1, slave=slave_id
                                )
                                if not r.isError():
                                    val = r.registers[0]
                                    print(f"    {name:<30} {val}")
                                else:
                                    print(f"    {name:<30} (error)")

                            print(f"\n  Use these settings in your config:")
                            print(f"    DONGLE_IP = '{DONGLE_IP}'")
                            print(f"    MODBUS_PORT = {port}")
                            print(f"    SLAVE_ID = {slave_id}")
                            client.close()
                            return
                        else:
                            print(f"    Slave {slave_id}: got {soc} (out of range, skipping)")
                    else:
                        print(f"    Slave {slave_id}: register error")
                except Exception as ex:
                    print(f"    Slave {slave_id}: {ex}")

            client.close()

        except Exception as e:
            print(f"  Error on port {port}: {e}")

    print("\n  Could not read valid data on any port/slave combination.")
    print("  The device may use a proprietary protocol.")
    print("  Please share the full output above for further diagnosis.")
    print("=" * 55)


if __name__ == "__main__":
    main()