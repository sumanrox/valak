"""System operations module for RemoteShell."""

from typing import Dict, List, Optional

from .base import BaseModule


class SystemModule(BaseModule):
    """Module for system information and management."""

    def info(self) -> Dict[str, str]:
        """Get comprehensive system information.

        Returns:
            Dictionary of system information
        """
        info = {}

        # Basic info
        info["hostname"] = self.execute("hostname").strip()
        info["kernel"] = self.execute("uname -r").strip()
        info["architecture"] = self.execute("uname -m").strip()
        info["os"] = self.execute(
            "cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d= -f2"
        ).strip('"')

        # Current user
        info["user"] = self.execute("whoami").strip()
        info["uid_gid"] = self.execute("id").strip()

        # System resources
        info["uptime"] = self.execute("uptime").strip()
        info["cpu_info"] = self.execute(
            "cat /proc/cpuinfo | grep 'model name' | head -1 | cut -d: -f2"
        ).strip()
        info["memory"] = self.execute("free -h | grep Mem").strip()

        # Disk usage
        info["disk"] = self.execute("df -h | grep -E '^/dev'").strip()

        return info

    def processes(self, detailed: bool = False) -> str:
        """List running processes.

        Args:
            detailed: If True, show detailed process info

        Returns:
            Process listing
        """
        if detailed:
            return self.execute("ps auxww")
        else:
            return self.execute("ps aux")

    def top_processes(self, count: int = 10) -> str:
        """Get top processes by CPU usage.

        Args:
            count: Number of top processes to show

        Returns:
            Top processes
        """
        return self.execute(f"ps aux --sort=-%cpu | head -n {count + 1}")

    def kill_process(self, pid: int, force: bool = False) -> str:
        """Kill a process.

        Args:
            pid: Process ID
            force: If True, use SIGKILL (-9)

        Returns:
            Command output
        """
        signal = "-9" if force else "-15"
        return self.execute(f"kill {signal} {pid}")

    def which(self, command: str) -> str:
        """Find location of command.

        Args:
            command: Command name

        Returns:
            Path to command or empty if not found
        """
        return self.execute(f"which {command} 2>/dev/null || command -v {command}")

    def env_vars(self) -> str:
        """Get environment variables.

        Returns:
            Environment variables
        """
        return self.execute("env")

    def set_env(self, name: str, value: str) -> str:
        """Set environment variable.

        Args:
            name: Variable name
            value: Variable value

        Returns:
            Command output
        """
        return self.execute(f"export {name}='{value}'")

    def installed_packages(self, package_manager: str = "auto") -> str:
        """List installed packages.

        Args:
            package_manager: Package manager to use (auto, apt, yum, dnf, pacman)

        Returns:
            Package list
        """
        if package_manager == "auto":
            # Try to detect package manager
            managers = {
                "dpkg -l": "apt",
                "rpm -qa": "yum/dnf",
                "pacman -Q": "pacman",
            }
            for cmd, name in managers.items():
                result = self.execute(f"{cmd} 2>/dev/null | head -1")
                if result and not "command not found" in result.lower():
                    return self.execute(cmd)
            return "No supported package manager found"

        commands = {
            "apt": "dpkg -l",
            "yum": "rpm -qa",
            "dnf": "dnf list installed",
            "pacman": "pacman -Q",
        }

        return self.execute(commands.get(package_manager, "echo 'Unknown package manager'"))

    def service_status(self, service: str) -> str:
        """Get service status.

        Args:
            service: Service name

        Returns:
            Service status
        """
        return self.execute(f"systemctl status {service} 2>/dev/null || service {service} status")

    def list_services(self) -> str:
        """List all services.

        Returns:
            Service list
        """
        return self.execute(
            "systemctl list-units --type=service 2>/dev/null || service --status-all"
        )

    def disk_usage(self, path: str = "/") -> str:
        """Get disk usage for path.

        Args:
            path: Path to check

        Returns:
            Disk usage information
        """
        return self.execute(f"du -sh {path}/* 2>/dev/null | sort -hr | head -20")

    def mounted_filesystems(self) -> str:
        """List mounted filesystems.

        Returns:
            Mount point list
        """
        return self.execute("mount | column -t")

    def logged_in_users(self) -> str:
        """Show logged in users.

        Returns:
            User list
        """
        return self.execute("who")

    def last_logins(self, count: int = 10) -> str:
        """Show last login attempts.

        Args:
            count: Number of entries to show

        Returns:
            Last login information
        """
        return self.execute(f"last -n {count}")

    def system_logs(self, log_file: str = "/var/log/syslog", lines: int = 50) -> str:
        """Read system logs.

        Args:
            log_file: Path to log file
            lines: Number of lines to show

        Returns:
            Log contents
        """
        return self.execute(f"tail -n {lines} {log_file} 2>/dev/null")

    def clear_log(self, log_file: str) -> str:
        """Clear a log file.

        Args:
            log_file: Path to log file

        Returns:
            Command output
        """
        return self.execute(f"echo '' > {log_file} 2>/dev/null")

    def remove_from_log(self, log_file: str, pattern: str) -> str:
        """Remove lines matching pattern from log.

        Args:
            log_file: Path to log file
            pattern: Pattern to remove

        Returns:
            Command output
        """
        return self.execute(f"sed -i '/{pattern}/d' {log_file} 2>/dev/null")

    def php_extensions(self) -> List[str]:
        """Get loaded PHP extensions.

        Returns:
            List of PHP extensions
        """
        php_code = "echo json_encode(get_loaded_extensions());"
        result = self.execute_php(php_code)
        try:
            import json

            return json.loads(result)
        except:
            return []

    def webserver_info(self) -> str:
        """Get web server information.

        Returns:
            Web server details
        """
        php_code = """
        echo "SERVER_SOFTWARE: " . $_SERVER['SERVER_SOFTWARE'] . "\\n";
        echo "SERVER_NAME: " . $_SERVER['SERVER_NAME'] . "\\n";
        echo "SERVER_ADDR: " . $_SERVER['SERVER_ADDR'] . "\\n";
        echo "SERVER_PORT: " . $_SERVER['SERVER_PORT'] . "\\n";
        echo "DOCUMENT_ROOT: " . $_SERVER['DOCUMENT_ROOT'] . "\\n";
        echo "SCRIPT_FILENAME: " . $_SERVER['SCRIPT_FILENAME'] . "\\n";
        """
        return self.execute_php(php_code)

    def shell_sh(self, use_bash: bool = True) -> str:
        """Get current shell type.

        Args:
            use_bash: Try to use bash if available

        Returns:
            Shell path
        """
        if use_bash:
            return self.execute("echo $BASH_VERSION 2>/dev/null || echo $SHELL")
        return self.execute("echo $SHELL")

    def create_user(self, username: str, password: Optional[str] = None) -> str:
        """Create a system user (requires root).

        Args:
            username: Username to create
            password: User password (optional)

        Returns:
            Command output
        """
        cmd = f"useradd {username}"
        if password:
            cmd += f" && echo '{username}:{password}' | chpasswd"
        return self.execute(cmd)

    def change_password(self, username: str, password: str) -> str:
        """Change user password (requires appropriate permissions).

        Args:
            username: Username
            password: New password

        Returns:
            Command output
        """
        return self.execute(f"echo '{username}:{password}' | chpasswd 2>/dev/null")
