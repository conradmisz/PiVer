import subprocess

def count_physical_devices():
    # Run lsusb command
    output = subprocess.check_output("lsusb", shell=True).decode()
    
    # Split into lines and remove empty ones
    lines = [line for line in output.split('\n') if line.strip()]
    
    # Filter out the "Root Hubs" which are internal to the Pi
    physical_devices = [line for line in lines if "root hub" not in line.lower()]
    
    return len(physical_devices), physical_devices

if __name__ == "__main__":
    count, devices = count_physical_devices()
    print(f"Detected {count} physical device(s):")
    for d in devices:
        print(f" - {d}")