from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException

# Connection details for your Rocky Linux VM
rocky_vm = {
    "device_type": "linux",
    "host": "192.168.30.131", 
    "username": "student",  
    "password": "Password01#", 
    "port": 22,
}

# Dictionary mapping display labels to standard Linux commands
commands = {
    "Hostname": "hostname",
    "OS Info": "cat /etc/os-release | grep -E '^(NAME|VERSION)='",
    "Uptime": "uptime -p",
    "Disk Usage": "df -h",
    "Memory": "free -h",
}

def gather_system_info():
    print(f"Connecting to Rocky Linux VM at {rocky_vm['host']}...\n")
    try:
        with ConnectHandler(**rocky_vm) as net_connect:
            for label, cmd in commands.items():
                output = net_connect.send_command(cmd)
                print("=" * 50)
                print(f"{label}:")
                print("=" * 50)
                print(output.strip())
                print()

        print("Data collection complete. Connection closed.")

    except NetmikoAuthenticationException:
        print("Authentication failed. Check your username and password.")
    except NetmikoTimeoutException:
        print("Connection timed out. Verify the VM IP address, network adapter, and SSH service.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    gather_system_info()