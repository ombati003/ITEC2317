import json
import platform
import shutil
import subprocess

import psutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import webbrowser

def get_windows_hardware():
    command = (
        "$c = Get-CimInstance Win32_ComputerSystem; "
        "$e = Get-CimInstance Win32_SystemEnclosure; "
        "[PSCustomObject]@{Manufacturer=$c.Manufacturer; "
        "Model=$c.Model; ChassisTypes=$e.ChassisTypes} | "
        "ConvertTo-Json -Compress"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return {}


def classify_device(chassis_types):
    laptop_types = {8, 9, 10, 14}
    desktop_types = {3, 4, 5, 6, 7, 15, 16}

    if laptop_types.intersection(chassis_types):
        return "Laptop"
    if desktop_types.intersection(chassis_types):
        return "Desktop"
    return "Unknown"


hardware = get_windows_hardware()
chassis_types = hardware.get("ChassisTypes") or []
if not isinstance(chassis_types, list):
    chassis_types = [chassis_types]

root_path = shutil.disk_usage("C:\\")

print(f"Device type: {classify_device(chassis_types)}")
print(f"Manufacturer: {hardware.get('Manufacturer', 'Unknown')}")
print(f"Model: {hardware.get('Model', 'Unknown')}")
print(f"Computer name: {platform.node()}")
print(f"Operating system: {platform.system()} {platform.release()}")
print(f"CPU: {platform.processor() or 'Unknown'}")
print(f"CPU cores: {psutil.cpu_count(logical=False) or 'Unknown'}")
print(f"RAM: {psutil.virtual_memory().total / (1024 ** 3):.1f} GB")
print(f"C: drive total: {root_path.total / (1024 ** 3):.1f} GB")
print(f"C: drive free: {root_path.free / (1024 ** 3):.1f} GB")

battery = psutil.sensors_battery()
if battery:
    print(f"Battery: {battery.percent:.0f}%")
else:
    print("Battery: Not detected")

# ...existing code...

def get_monitor_info():
    command = """
$ids = Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorID
$basics = Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorBasicDisplayParams
$conns = Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorConnectionParams
$result = foreach ($m in $ids) {
    $b = $basics | Where-Object InstanceName -eq $m.InstanceName | Select-Object -First 1
    $c = $conns | Where-Object InstanceName -eq $m.InstanceName | Select-Object -First 1
    [PSCustomObject]@{
        Name = ([char[]]($m.UserFriendlyName | Where-Object { $_ -ne 0 })) -join ''
        WidthCm = $b.MaxHorizontalImageSize
        HeightCm = $b.MaxVerticalImageSize
        Connection = $c.VideoOutputTechnology
    }
}
$result | ConvertTo-Json -Compress
"""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            check=True,
        )
        monitors = json.loads(result.stdout)
        return monitors if isinstance(monitors, list) else [monitors]
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []


# ...existing code...

monitors = get_monitor_info()
connection_types = {
    0: "VGA",
    4: "DVI",
    5: "HDMI",
    6: "LVDS",
    10: "DisplayPort",
    11: "Embedded DisplayPort",
    15: "Miracast",
}

print("\nDisplays:")
if not monitors:
    print("No monitor information available.")
else:
    for number, monitor in enumerate(monitors, start=1):
        name = monitor.get("Name") or f"Monitor {number}"
        connection = connection_types.get(
            monitor.get("Connection"), "Unknown connection"
        )
        width = monitor.get("WidthCm") or 0
        height = monitor.get("HeightCm") or 0

        if width and height:
            size = ((width ** 2 + height ** 2) ** 0.5) / 2.54
            size_text = f"{size:.1f} inches"
        else:
            size_text = "Unavailable"

        print(f"{name}: {connection}, approximately {size_text}")

# ...existing code...

connection_names = {
    0: "VGA",
    4: "DVI",
    5: "HDMI",
    6: "LVDS",
    10: "DisplayPort",
    11: "Embedded DisplayPort",
    15: "Miracast",
}

display_data = {
    "Device type": classify_device(chassis_types),
    "Manufacturer": hardware.get("Manufacturer", "Unknown"),
    "Model": hardware.get("Model", "Unknown"),
    "Computer name": platform.node(),
    "Operating system": f"{platform.system()} {platform.release()}",
    "CPU": platform.processor() or "Unknown",
    "CPU cores": psutil.cpu_count(logical=False) or "Unknown",
    "RAM": f"{psutil.virtual_memory().total / (1024**3):.1f} GB",
    "C: drive total": f"{root_path.total / (1024**3):.1f} GB",
    "C: drive free": f"{root_path.free / (1024**3):.1f} GB",
    "Battery": f"{battery.percent:.0f}%" if battery else "Not detected",
    "Displays": [],
}

for number, monitor in enumerate(monitors, start=1):
    width = monitor.get("WidthCm") or 0
    height = monitor.get("HeightCm") or 0
    size = ((width**2 + height**2) ** 0.5) / 2.54 if width and height else None

    display_data["Displays"].append({
        "Name": monitor.get("Name") or f"Monitor {number}",
        "Connection": connection_names.get(
            monitor.get("Connection"), "Unknown connection"
        ),
        "Approximate size": f"{size:.1f} inches" if size else "Unavailable",
    })


class DisplayHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/display":
            file_path = Path(__file__).with_name("Display.html")
            try:
                content = file_path.read_bytes()
            except OSError:
                self.send_error(404, "Display.html not found")
                return
            content_type = "text/html; charset=utf-8"

        elif self.path == "/api/display":
            content = json.dumps(display_data).encode("utf-8")
            content_type = "application/json; charset=utf-8"

        else:
            self.send_error(404, "Not found")
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 8000), DisplayHandler)
url = "http://127.0.0.1:8000/display"
threading.Timer(1, lambda: webbrowser.open(url, new=2)).start()

print(f"\nDisplay information page: {url}")
try:
    server.serve_forever()
except KeyboardInterrupt:
    print("\nStopping server...")
finally:
    server.server_close()


class DisplayHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/display":
            content = DISPLAY_HTML.encode("utf-8")
            content_type = "text/html; charset=utf-8"
        elif self.path == "/api/display":
            content = json.dumps(display_data).encode("utf-8")
            content_type = "application/json; charset=utf-8"
        else:
            self.send_error(404, "Not found")
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 8000), DisplayHandler)
url = "http://127.0.0.1:8000/display"
threading.Timer(1, lambda: webbrowser.open(url, new=2)).start()

print(f"\nDisplay information page: {url}")
try:
    server.serve_forever()
except KeyboardInterrupt:
    print("\nStopping server...")
finally:
    server.server_close()