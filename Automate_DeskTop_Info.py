import json
import platform
import shutil
import subprocess

import psutil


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

DISPLAY_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Computer and Display Information</title>
  <style>
    body { font: 16px Arial, sans-serif; margin: 2rem; color: #222; }
    table { border-collapse: collapse; margin: 1rem 0 2rem; min-width: 320px; }
    th, td { border: 1px solid #ccc; padding: 8px 12px; text-align: left; }
    th { background: #f2f2f2; }
  </style>
</head>
<body>
  <h1>Computer and Display Information</h1>
  <main id="info">Loading information...</main>
  <script>
    fetch("/api/display")
      .then(response => {
        if (!response.ok) throw new Error("Could not load information");
        return response.json();
      })
      .then(data => {
        const main = document.getElementById("info");

        function addTable(title, rows) {
          const heading = document.createElement("h2");
          heading.textContent = title;
          main.appendChild(heading);

          const table = document.createElement("table");
          for (const [label, value] of rows) {
            const row = table.insertRow();
            row.insertCell().textContent = label;
            row.insertCell().textContent = value ?? "Unavailable";
          }
          main.appendChild(table);
        }

        const {Displays, ...computer} = data;
        addTable("Computer", Object.entries(computer));

        if (Displays.length) {
          addTable("Displays", Displays.map((display, index) => [
            `Monitor ${index + 1}`,
            `${display.Name} — ${display.Connection}, ${display["Approximate size"]}`
          ]));
        } else {
          addTable("Displays", [["Status", "No monitor information available"]]);
        }
      })
      .catch(error => {
        document.getElementById("info").textContent = error.message;
      });
  </script>
</body>
</html>
"""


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