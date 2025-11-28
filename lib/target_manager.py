"""Multi-target management for RemoteShell."""

from typing import Any, Dict, List, Optional

from rich import box
from rich.console import Console
from rich.table import Table

console = Console()


class Target:
    """Represents a single target/shell connection."""

    def __init__(
        self,
        name: str,
        endpoint: str,
        method: str = "POST",
        param_name: str = "cmd",
        encoding: str = "none",
        timeout: int = 30,
        **kwargs,
    ):
        """Initialize target.

        Args:
            name: Target identifier name
            endpoint: Target URL
            method: HTTP method
            param_name: Command parameter name
            encoding: Encoding type
            timeout: Request timeout
            **kwargs: Additional connection parameters
        """
        self.name = name
        self.endpoint = endpoint
        self.method = method
        self.param_name = param_name
        self.encoding = encoding
        self.timeout = timeout
        self.metadata = kwargs
        self.active = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert target to dictionary.

        Returns:
            Target as dictionary
        """
        return {
            "name": self.name,
            "endpoint": self.endpoint,
            "method": self.method,
            "param_name": self.param_name,
            "encoding": self.encoding,
            "timeout": self.timeout,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Target":
        """Create target from dictionary.

        Args:
            data: Target data dictionary

        Returns:
            Target instance
        """
        metadata = data.get("metadata", {})
        return cls(
            name=data["name"],
            endpoint=data["endpoint"],
            method=data.get("method", "POST"),
            param_name=data.get("param_name", "cmd"),
            encoding=data.get("encoding", "none"),
            timeout=data.get("timeout", 30),
            **metadata,
        )


class TargetManager:
    """Manages multiple shell targets."""

    def __init__(self):
        """Initialize target manager."""
        self.targets: Dict[str, Target] = {}
        self.active_target: Optional[str] = None

    def add_target(
        self,
        name: str,
        endpoint: str,
        method: str = "POST",
        param_name: str = "cmd",
        encoding: str = "none",
        timeout: int = 30,
        **kwargs,
    ) -> bool:
        """Add a new target.

        Args:
            name: Target identifier name
            endpoint: Target URL
            method: HTTP method
            param_name: Command parameter name
            encoding: Encoding type
            timeout: Request timeout
            **kwargs: Additional parameters

        Returns:
            True if added successfully
        """
        if name in self.targets:
            console.print(f"[red][!] Target '{name}' already exists[/red]")
            return False

        target = Target(name, endpoint, method, param_name, encoding, timeout, **kwargs)
        self.targets[name] = target

        if not self.active_target:
            self.active_target = name
            target.active = True

        console.print(f"[green][+] Added target: {name}[/green]")
        return True

    def remove_target(self, name: str) -> bool:
        """Remove a target.

        Args:
            name: Target name to remove

        Returns:
            True if removed successfully
        """
        if name not in self.targets:
            console.print(f"[red][!] Target '{name}' not found[/red]")
            return False

        del self.targets[name]

        if self.active_target == name:
            # Switch to another target if available
            if self.targets:
                self.switch_target(list(self.targets.keys())[0])
            else:
                self.active_target = None

        console.print(f"[green][+] Removed target: {name}[/green]")
        return True

    def switch_target(self, name: str) -> bool:
        """Switch active target.

        Args:
            name: Target name to switch to

        Returns:
            True if switched successfully
        """
        if name not in self.targets:
            console.print(f"[red][!] Target '{name}' not found[/red]")
            return False

        # Deactivate current
        if self.active_target and self.active_target in self.targets:
            self.targets[self.active_target].active = False

        # Activate new
        self.targets[name].active = True
        self.active_target = name

        console.print(f"[green][+] Switched to target: {name}[/green]")
        return True

    def get_active_target(self) -> Optional[Target]:
        """Get currently active target.

        Returns:
            Active target or None
        """
        if self.active_target:
            return self.targets.get(self.active_target)
        return None

    def get_target(self, name: str) -> Optional[Target]:
        """Get target by name.

        Args:
            name: Target name

        Returns:
            Target or None if not found
        """
        return self.targets.get(name)

    def list_targets(self) -> None:
        """Display all targets in a table."""
        if not self.targets:
            console.print("[yellow][!] No targets configured[/yellow]")
            return

        table = Table(title="Targets", box=box.SIMPLE, show_header=True)
        table.add_column("Active", justify="center", style="green")
        table.add_column("Name", style="cyan")
        table.add_column("Endpoint", style="white")
        table.add_column("Method", style="yellow")
        table.add_column("Encoding", style="magenta")

        for target in self.targets.values():
            active = "[*]" if target.active else ""
            table.add_row(
                active,
                target.name,
                target.endpoint,
                target.method,
                target.encoding,
            )

        console.print(table)

    def execute_on_all(self, command: str, executor_func) -> Dict[str, Any]:
        """Execute command on all targets.

        Args:
            command: Command to execute
            executor_func: Function to execute command (takes target and command)

        Returns:
            Dictionary of target_name: result
        """
        results = {}

        for name, target in self.targets.items():
            console.print(f"\n[cyan][{name}][/cyan]")
            try:
                result = executor_func(target, command)
                results[name] = {"success": True, "output": result}
                console.print(result)
            except Exception as e:
                results[name] = {"success": False, "error": str(e)}
                console.print(f"[red][!] Error: {e}[/red]")

        return results

    def execute_on_targets(
        self, target_names: List[str], command: str, executor_func
    ) -> Dict[str, Any]:
        """Execute command on specific targets.

        Args:
            target_names: List of target names
            command: Command to execute
            executor_func: Function to execute command

        Returns:
            Dictionary of target_name: result
        """
        results = {}

        for name in target_names:
            if name not in self.targets:
                console.print(f"[red][!] Target '{name}' not found[/red]")
                continue

            target = self.targets[name]
            console.print(f"\n[cyan][{name}][/cyan]")
            try:
                result = executor_func(target, command)
                results[name] = {"success": True, "output": result}
                console.print(result)
            except Exception as e:
                results[name] = {"success": False, "error": str(e)}
                console.print(f"[red][!] Error: {e}[/red]")

        return results

    def get_target_count(self) -> int:
        """Get number of configured targets.

        Returns:
            Target count
        """
        return len(self.targets)

    def export_targets(self) -> List[Dict[str, Any]]:
        """Export all targets to list of dictionaries.

        Returns:
            List of target dictionaries
        """
        return [target.to_dict() for target in self.targets.values()]

    def import_targets(self, targets_data: List[Dict[str, Any]]) -> int:
        """Import targets from list of dictionaries.

        Args:
            targets_data: List of target dictionaries

        Returns:
            Number of targets imported
        """
        count = 0
        for data in targets_data:
            try:
                target = Target.from_dict(data)
                if target.name not in self.targets:
                    self.targets[target.name] = target
                    count += 1
            except Exception as e:
                console.print(f"[red][!] Error importing target: {e}[/red]")

        if count > 0 and not self.active_target:
            self.active_target = list(self.targets.keys())[0]
            self.targets[self.active_target].active = True

        return count
