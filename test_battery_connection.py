"""
Esy Sunhome HM6-30 — Connection Test Script
============================================
Run this first to confirm Python can talk to your inverter.

Usage:
  1. Open Command Prompt
  2. Run:  pip install pysolarmanv5
  3. Then: python test_battery_connection.py
"""

import sys

# ── Configuration ─────────────────────────────────────────────────────────────
DONGLE_IP     = "192.168.0.80"
DONGLE_SERIAL = 78594939068608  # 048308A780C0 converted to decimal

# Common Modbus register addresses for Deye/Esy Sunhome hybrid inverters
# (HM6-30 is Deye-based — these registers are well documented)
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
# ──────────────────────────────────────────────────────────────────────────────


def check_dependencies():
    try:
        from pysolarmanv5 import PySolarmanV5
        return PySolarmanV5
    except ImportError:
        print("ERROR: pysolarmanv5 not installed.")
        print("       Run:  pip install pysolarmanv5")
        sys.exit(1)


def read_register(client, address):
    """Read a single holding register, return None on error."""
    try:
        result = client.read_holding_registers(address, 1)
        return result[0] if result else None
    except Exception as e:
        return None


def signed(val):
    """Convert unsigned 16-bit to signed (for power/current values)."""
    if val is None:
        return None
    return val if val < 32768 else val - 65536


def main():
    PySolarmanV5 = check_dependencies()

    print("=" * 55)
    print("  Esy Sunhome HM6-30 — Connection Test")
    print("=" * 55)
    print(f"  Dongle IP  : {DONGLE_IP}")
    print(f"  Serial     : {hex(DONGLE_SERIAL)}")
    print("-" * 55)
    print("  Connecting...")

    try:
        client = PySolarmanV5(
            address=DONGLE_IP,
            serial=DONGLE_SERIAL,
            port=8899,
            mb_slave_id=1,
            verbose=False,
        )
        print("  Connected OK\n")
    except Exception as e:
        print(f"\nERROR: Could not connect — {e}")
        print("\nThings to check:")
        print("  • Is your PC on the same WiFi network as the dongle?")
        print("  • Is the IP still 192.168.0.80? (check router again)")
        print("  • Try pinging it:  ping 192.168.0.80")
        sys.exit(1)

    print("  Reading registers...\n")

    results = {}
    for name, address in REGISTERS.items():
        raw = read_register(client, address)
        results[name] = raw

    # Format and display
    soc  = results.get("Battery SoC (%)")
    vraw = results.get("Battery voltage (0.1V)")
    iraw = results.get("Battery current (0.1A)")
    praw = results.get("Battery power (W)")
    graw = results.get("Grid power (W)")
    lraw = results.get("Load power (W)")
    pvraw = results.get("Solar PV1 power (W)")
    traw = results.get("Inverter temp (0.1°C)")

    print(f"  {'Battery SoC':<30} {soc} %")
    print(f"  {'Battery voltage':<30} {(vraw/10):.1f} V" if vraw else f"  {'Battery voltage':<30} —")
    print(f"  {'Battery current':<30} {(signed(iraw)/10):.1f} A" if iraw else f"  {'Battery current':<30} —")
    print(f"  {'Battery power':<30} {signed(praw)} W  {'(charging)' if praw and signed(praw) > 0 else '(discharging)' if praw and signed(praw) < 0 else ''}")
    print(f"  {'Grid power':<30} {signed(graw)} W  {'(importing)' if graw and signed(graw) > 0 else '(exporting)' if graw and signed(graw) < 0 else ''}")
    print(f"  {'Load power':<30} {lraw} W" if lraw else f"  {'Load power':<30} —")
    print(f"  {'Solar PV power':<30} {pvraw} W" if pvraw else f"  {'Solar PV power':<30} —")
    print(f"  {'Inverter temp':<30} {(traw/10):.1f} °C" if traw else f"  {'Inverter temp':<30} —")

    print("\n" + "=" * 55)

    if soc is not None:
        print(f"  SUCCESS — battery is at {soc}% SoC")
        print("  Ready to build the full optimiser!")
    else:
        print("  WARNING — connected but no data returned.")
        print("  Register addresses may differ on your firmware.")
        print("  Try running with verbose=True for raw output.")

    print("=" * 55)

    try:
        client.disconnect()
    except Exception:
        pass


if __name__ == "__main__":
    main()