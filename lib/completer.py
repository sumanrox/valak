"""Tab completion support for RemoteShell."""

import readline
from typing import List, Optional


class ShellCompleter:
    """Tab completion for RemoteShell commands and modules."""

    def __init__(self):
        """Initialize the shell completer."""
        self.modules = [
            "file_ops",
            "system_ops",
            "network_ops",
            "sql_ops",
            "audit_ops",
        ]

        self.module_commands = {
            "file_ops": [
                "upload",
                "download",
                "ls",
                "find",
                "grep",
                "cat",
                "rm",
                "cp",
                "chmod",
                "mkdir",
                "mv",
                "touch",
                "head",
                "tail",
            ],
            "system_ops": [
                "info",
                "whoami",
                "env",
                "ps",
                "kill",
                "killall",
                "exec",
                "service",
                "users",
                "who",
                "uptime",
                "df",
                "du",
                "free",
            ],
            "network_ops": [
                "scan",
                "ping",
                "traceroute",
                "ifconfig",
                "route",
                "dns",
                "resolve",
                "reverse",
                "test",
                "download",
                "netstat",
            ],
            "sql_ops": [
                "connect",
                "query",
                "databases",
                "tables",
                "describe",
                "export",
                "import",
                "backup",
                "restore",
            ],
            "audit_ops": [
                "history",
                "log",
                "hash",
                "verify",
                "monitor",
                "check",
                "auth",
                "collect",
            ],
        }

        self.shell_commands = [
            "exit",
            "quit",
            "help",
            "clear",
            "history",
            "session",
            "sql-console",
        ]

        self.current_matches: List[str] = []

    def complete(self, text: str, state: int) -> Optional[str]:
        """Tab completion handler.

        Args:
            text: Text to complete
            state: Completion state (0 for first call)

        Returns:
            Next completion match or None
        """
        if state == 0:
            # First call - generate matches
            line = readline.get_line_buffer()
            parts = line.split()

            if not parts or (len(parts) == 1 and not line.endswith(" ")):
                # Complete command/module
                self.current_matches = self._complete_command(text)
            elif len(parts) >= 1:
                # Complete module command
                self.current_matches = self._complete_module_command(parts[0], text)
            else:
                self.current_matches = []

        # Return match for current state
        if state < len(self.current_matches):
            return self.current_matches[state]
        return None

    def _complete_command(self, text: str) -> List[str]:
        """Complete command or module name.

        Args:
            text: Partial command text

        Returns:
            List of matching commands
        """
        candidates = self.modules + self.shell_commands

        if text:
            return [cmd for cmd in candidates if cmd.startswith(text)]
        return candidates

    def _complete_module_command(self, module: str, text: str) -> List[str]:
        """Complete module command.

        Args:
            module: Module name
            text: Partial command text

        Returns:
            List of matching module commands
        """
        if module in self.module_commands:
            commands = self.module_commands[module]
            if text:
                return [cmd for cmd in commands if cmd.startswith(text)]
            return commands
        return []

    def enable(self) -> None:
        """Enable tab completion."""
        readline.set_completer(self.complete)
        readline.parse_and_bind("tab: complete")

        # Set word delimiters
        readline.set_completer_delims(" \t\n;")

    def add_module(self, name: str, commands: List[str]) -> None:
        """Add a new module to completions.

        Args:
            name: Module name
            commands: List of module commands
        """
        if name not in self.modules:
            self.modules.append(name)
        self.module_commands[name] = commands

    def add_command(self, command: str) -> None:
        """Add a shell command to completions.

        Args:
            command: Command name
        """
        if command not in self.shell_commands:
            self.shell_commands.append(command)
