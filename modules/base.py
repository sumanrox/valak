"""Base module class for RemoteShell modules."""

import logging
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from remoteshell import RemoteShellClient


class BaseModule:
    """Base class for all RemoteShell modules."""

    def __init__(self, client: "RemoteShellClient"):
        """Initialize the module with a client reference.

        Args:
            client: RemoteShellClient instance for executing commands
        """
        self.client = client
        self.logger = logging.getLogger(self.__class__.__name__)

    def execute(self, command: str) -> str:
        """Execute a command through the client.

        Args:
            command: Shell command to execute

        Returns:
            Command output as string
        """
        return self.client.executeCommand(command)

    def execute_php(self, php_code: str) -> str:
        """Execute PHP code on the target.

        Args:
            php_code: PHP code to execute (without <?php tags)

        Returns:
            PHP execution result
        """
        # Escape single quotes and wrap in PHP tags
        escaped = php_code.replace("'", "\\'")
        command = f"php -r '{escaped}'"
        return self.execute(command)
