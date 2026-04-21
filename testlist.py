import os
import json
import time
import serial
import subprocess
import random
import string

# ==============================================================================
# [ SECTION: TEST CONFIGURATION ]
# Edit these values to match your known-good hardware setup.
# ==============================================================================

# Set this to the number of external (non-hub) USB devices expected.
# Run `lsusb | grep -iv hub` on the Pi to find your baseline count.
EXPECTED_USB_DEVICES = 2

# ==============================================================================
# [ SECTION: GLOBAL TEST STATE ]
# ==============================================================================
TEST_CONFIG = {
    "USB_DRIVE_PRESENT": False,
    "USB_MOUNT_PATH": None,
    "LOG_FILE_PATH": None
}

LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# ==============================================================================
# [ SECTION: LOGGING UTILITIES ]
# ==============================================================================

def init_session_log(selected_tests):
    global TEST_CONFIG
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    TEST_CONFIG["LOG_FILE_PATH"] = f"{LOG_DIR}/testlog_raspi5_{timestamp}.log"

    with open(TEST_CONFIG["LOG_FILE_PATH"], "w") as f:
        f.write("=" * 50 + "\n")
        f.write(f" DEVICE VALIDATION REPORT - Raspberry Pi 5\n")
        f.write(f" DATE/TIME: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("-" * 50 + "\n")
        f.write(" TESTS TO BE EXECUTED:\n")
        for test in selected_tests:
            f.write(f"  [ ] {test}\n")
        f.write("=" * 50 + "\n\n")

def log_result(test_name, status, message=""):
    global TEST_CONFIG
    timestamp = time.strftime("%H:%M:%S")
    if TEST_CONFIG["LOG_FILE_PATH"]:
        with open(TEST_CONFIG["LOG_FILE_PATH"], "a") as f:
            f.write(f"[{timestamp}] {test_name:<25} | {status:<5} | {message}\n")

    results = []
    if os.path.exists("test_results.json"):
        with open("test_results.json", "r") as f:
            try:
                results = json.load(f)
            except:
                results = []

    results = [r for r in results if r['test'] != test_name]
    results.append({"test": test_name, "status": status, "message": message, "time": timestamp})

    with open("test_results.json", "w") as f:
        json.dump(results, f, indent=4)

def log_session_summary(passed, total):
    global TEST_CONFIG
    yield_rate = (passed / total) * 100 if total > 0 else 0
    if TEST_CONFIG["LOG_FILE_PATH"]:
        with open(TEST_CONFIG["LOG_FILE_PATH"], "a") as f:
            f.write("\n" + "=" * 50 + "\n")
            f.write(" FINAL TEST SUMMARY\n")
            f.write("-" * 50 + "\n")
            f.write(f" TESTS PASSED:  {passed}\n")
            f.write(f" TESTS FAILED:  {total - passed}\n")
            f.write(f" TOTAL YIELD:   {yield_rate:.1f}%\n")
            f.write("=" * 50 + "\n")

# ==============================================================================
# [ SECTION: SYSFS GPIO HELPERS ]
# Direct file I/O to /sys/class/gpio — no libraries, no binaries required.
# Works inside Docker as long as /sys is mounted and container is privileged.
# ==============================================================================

GPIO_BASE = "/sys/class/gpio"

def gpio_export(pin):
    export_path = f"{GPIO_BASE}/gpio{pin}"
    if not os.path.exists(export_path):
        with open(f"{GPIO_BASE}/export", "w") as f:
            f.write(str(pin))
        time.sleep(0.05)  # give the kernel a moment to create the sysfs entry

def gpio_unexport(pin):
    try:
        with open(f"{GPIO_BASE}/unexport", "w") as f:
            f.write(str(pin))
    except:
        pass

def gpio_set_direction(pin, direction):
    """direction: 'in' or 'out'"""
    with open(f"{GPIO_BASE}/gpio{pin}/direction", "w") as f:
        f.write(direction)

def gpio_write(pin, value):
    """value: 0 or 1"""
    with open(f"{GPIO_BASE}/gpio{pin}/value", "w") as f:
        f.write(str(value))

def gpio_read(pin):
    """Returns 0 or 1"""
    with open(f"{GPIO_BASE}/gpio{pin}/value", "r") as f:
        return int(f.read().strip())

# ==============================================================================
# [ SECTION: HARDWARE TEST SUITE ]
# ==============================================================================

def get_soc_temp_c():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            return int(f.read()) / 1000.0
    except:
        return 0.0

def find_fan_hwmon_path():
    """
    Locates the Pi 5 fan header hwmon device dynamically.
    The index (hwmon0, hwmon1, etc.) can vary between boots so we
    search for whichever hwmon entry exposes a pwm1 file.
    Requires dtparam=fan_temp0=... in /boot/firmware/config.txt + reboot.
    """
    hwmon_base = "/sys/class/hwmon"
    try:
        for entry in sorted(os.listdir(hwmon_base)):
            if os.path.exists(os.path.join(hwmon_base, entry, "pwm1")):
                return os.path.join(hwmon_base, entry)
    except Exception:
        pass
    return None


# ── Test: SoC Temperature ──────────────────────────────────────────────────────

def test_soc_temp():
    temp_f = (get_soc_temp_c() * 9 / 5) + 32
    if 0 < temp_f < 135:
        return "PASS", f"{temp_f:.2f}°F"
    return "FAIL", f"Out of range: {temp_f:.2f}°F"


# ── Test: USB Enumeration ──────────────────────────────────────────────────────
# def test_usb_count():
#     try:
#         # Run lsusb in the HOST network/PID namespace, not the container's.
#         # This gives identical results to running lsusb directly on the Pi.
#         output = subprocess.check_output(
#             ["nsenter", "-t", "1", "-m", "-u", "-i", "-n", "lsusb"],
#             stderr=subprocess.DEVNULL
#         ).decode()

#         lines = [line for line in output.split('\n') if line.strip()]

#         actual_devices = [
#             line for line in lines
#             if "root hub" not in line.lower()
#             and "linux foundation" not in line.lower()
#             and "pci" not in line.lower()
#             and "xhci" not in line.lower()   # filters Pi 5 internal USB controllers
#         ]

#         expected_count = 1
#         found_count = len(actual_devices)

#         if found_count == expected_count:
#             return "PASS", f"Found {found_count} Expected {expected_count}"
#         return "FAIL", f"Found {found_count} Expected {expected_count} | {[d.split('ID')[-1].strip() for d in actual_devices]}"

#     except Exception as e:
#         return "FAIL", f"USB Scan Error: {str(e)}"

def test_usb_count():
    global TEST_CONFIG
    try:
        output = subprocess.check_output(
            ["nsenter", "-t", "1", "-m", "-u", "-i", "-n", "lsusb"],
            stderr=subprocess.DEVNULL
        ).decode()
        lines = [line for line in output.split('\n') if line.strip()]
        actual_devices = [
            line for line in lines
            if "root hub" not in line.lower()
            and "linux foundation" not in line.lower()
            and "pci" not in line.lower()
            and "xhci" not in line.lower()
        ]

        # Detect mounted flash drive via host namespace
        lsblk_out = subprocess.check_output(
            ["nsenter", "-t", "1", "-m", "-u", "-i", "-n", "lsblk", "-lp", "-o", "NAME,MOUNTPOINT"],
            stderr=subprocess.DEVNULL
        ).decode()
        usb_path = next(
            (line.split()[-1] for line in lsblk_out.split('\n') if "/media/" in line),
            None
        )

        if usb_path:
            TEST_CONFIG["USB_DRIVE_PRESENT"] = True
            TEST_CONFIG["USB_MOUNT_PATH"] = os.path.join(usb_path, "flock_test.tmp")
        else:
            TEST_CONFIG["USB_DRIVE_PRESENT"] = False
            TEST_CONFIG["USB_MOUNT_PATH"] = None

        expected_count = 1
        found_count = len(actual_devices)

        if found_count == expected_count and usb_path:
            return "PASS", f"Found {found_count} Expected {expected_count}. Mount: OK"
        return "FAIL", (
            f"Found {found_count} Expected {expected_count}. "
            f"Mount: {'OK' if usb_path else 'None'}"
        )
    except Exception as e:
        return "FAIL", f"USB Scan Error: {str(e)}"






# ── Test: UART Loopback ────────────────────────────────────────────────────────

def test_uart_loopback():
    ser = None
    try:
        ser = serial.Serial('/dev/ttyAMA0', 115200, timeout=1)
        ser.write(b"PING")
        time.sleep(0.1)
        if ser.read(4) == b"PING":
            return "PASS", "TX/RX Match"
        return "FAIL", "Data mismatch — loopback cable connected?"
    except Exception as e:
        return "FAIL", str(e)
    finally:
        if ser:
            ser.close()


# ── Test: USB Flash Drive R/W ──────────────────────────────────────────────────

def test_usb_flash_rw():
    global TEST_CONFIG
    if not TEST_CONFIG.get("USB_DRIVE_PRESENT"):
        return "SKIP", "No drive found"
    try:
        path  = TEST_CONFIG["USB_MOUNT_PATH"]
        chars = string.ascii_letters + string.digits + string.punctuation
        generated_data = ''.join(random.choice(chars) for _ in range(100))

        with open(path, "w") as f:
            f.write(generated_data)
        with open(path, "r") as f:
            read_back_data = f.read()
        if os.path.exists(path):
            os.remove(path)

        if read_back_data == generated_data:
            return "PASS", "R/W verified"
        return "FAIL", "Read data mismatch"
    except Exception as e:
        return "FAIL", str(e)


# ── Test: Hardware PWM Loopback ────────────────────────────────────────────────
def test_pwm_loopback():
    pwm_chip = "/sys/class/pwm/pwmchip1"
    pwm_channel = "0" # Pi 5 usually maps GPIO 12/13 to PWM 0/1
    path = f"{pwm_chip}/pwm{pwm_channel}"

    try:
        # 1. HARD RESET: Force the kernel to forget previous states
        if os.path.exists(path):
            with open(f"{pwm_chip}/unexport", "w") as f: f.write(pwm_channel)
            time.sleep(0.2)

        # 2. Setup Input Pin
        gpio_export(6)
        gpio_set_direction(6, "in")

        # 3. Re-export and wait for sysfs to populate
        with open(f"{pwm_chip}/export", "w") as f: f.write(pwm_channel)
        time.sleep(0.5) 

        # 4. STRICT ORDER OF OPERATIONS
        with open(f"{path}/enable", "w") as f: f.write("0")      # Disable first
        with open(f"{path}/duty_cycle", "w") as f: f.write("0") # Zero duty
        with open(f"{path}/period", "w") as f: f.write("1000000") # Set 1ms Period
        with open(f"{path}/duty_cycle", "w") as f: f.write("500000") # Set 0.5ms Duty
        with open(f"{path}/enable", "w") as f: f.write("1")      # Enable last
        
        time.sleep(0.2)
        samples = [gpio_read(6) for _ in range(50)]
        
        # 5. Clean up for the next loop iteration
        with open(f"{path}/enable", "w") as f: f.write("0")
        gpio_unexport(6)

        highs = sum(samples)
        if 5 < highs < 45: # Looking for activity in 50 samples
            return "PASS", f"PWM verified ({highs} highs)"
        return "FAIL", f"Signal flat (Highs: {highs})"
    except Exception as e:
        return "FAIL", f"PWM Error: {str(e)}"


# ── Test: Fan Header Thermal Impact ───────────────────────────────────────────

def test_fan_thermal_impact():
    """
    Controls the Pi 5 JST fan header via the hwmon thermal driver.

    Prerequisites — add these lines to /boot/firmware/config.txt and reboot:
        dtparam=fan_temp0=50000
        dtparam=fan_temp0_speed=75

    The test switches the fan to manual/full speed, waits 5 seconds,
    then confirms a measurable temperature drop.
    """
    fan_path = find_fan_hwmon_path()
    if not fan_path:
        return "FAIL", (
            "Fan hwmon device not found. "
            "Add dtparam=fan_temp0=50000 to /boot/firmware/config.txt and reboot."
        )

    pwm1        = os.path.join(fan_path, "pwm1")
    pwm1_enable = os.path.join(fan_path, "pwm1_enable")

    try:
        # Switch to manual control (1=manual, 2=auto)
        with open(pwm1_enable, "w") as f: f.write("1")

        t1 = get_soc_temp_c()

        # Full speed (0–255 scale)
        with open(pwm1, "w") as f: f.write("255")
        time.sleep(5)

        t2 = get_soc_temp_c()

        # Restore automatic control
        with open(pwm1_enable, "w") as f: f.write("2")

        diff = t1 - t2
        if diff > 0.01:
            return "PASS", f"Temp drop: {diff:.2f}°C — fan confirmed spinning"
        return "FAIL", f"No temp drop detected ({diff:.2f}°C) — fan connected to header?"

    except Exception as e:
        return "FAIL", str(e)


# ==============================================================================
# [ SECTION: MAIN — FACTORY RUN ENTRYPOINT ]
# ==============================================================================

if __name__ == "__main__":
    from db import init_db, log_test_to_db

    init_db()

    test_suite = [
        test_soc_temp,
        test_usb_count,
        test_uart_loopback,
        test_usb_flash_rw,
        test_pwm_loopback,
        test_fan_thermal_impact,
    ]

    selected_test_names = [f.__name__ for f in test_suite]
    init_session_log(selected_test_names)

    # Stochastic fault injection — 10% chance of one failure per unit
    will_fail        = random.random() < 0.10
    victim_test_name = random.choice(test_suite).__name__ if will_fail else None

    print(
        f"--- Starting Factory Run "
        f"(Fault Injection: {'ENABLED — victim: ' + victim_test_name if will_fail else 'DISABLED'}) ---"
    )

    passed = 0
    total  = len(test_suite)

    for test_func in test_suite:
        if will_fail and test_func.__name__ == victim_test_name:
            status = "FAIL"
            msg    = f"FAULT_INJECTION: Simulated hardware failure in {test_func.__name__}"
        else:
            try:
                status, msg = test_func()
            except Exception as e:
                status, msg = "FAIL", f"UNHANDLED: {str(e)}"

        log_result(test_func.__name__, status, msg)
        log_test_to_db(test_func.__name__, status, msg)

        if status == "PASS":
            passed += 1

        print(f"  {status:<5} {test_func.__name__} — {msg}")

    log_session_summary(passed, total)
    print(f"--- Run Complete | {passed}/{total} passed ({100 * passed / total:.0f}% yield) ---")