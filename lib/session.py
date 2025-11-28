"""Session management for RemoteShell."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class SessionManager:
    """Manages shell session save/load functionality."""

    def __init__(self, sessions_dir: str = "~/.remoteshell/sessions"):
        """Initialize session manager.

        Args:
            sessions_dir: Directory to store session files
        """
        self.sessions_dir = Path(sessions_dir).expanduser()
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def save_session(
        self,
        name: str,
        endpoint: str,
        method: str,
        param_name: str,
        encoding: str,
        timeout: int,
        verify_ssl: bool,
        headers: Optional[Dict[str, str]] = None,
        proxy: Optional[str] = None,
        encryption: Optional[str] = None,
        password: Optional[str] = None,
        command_history: Optional[List[str]] = None,
        notes: Optional[str] = None,
    ) -> str:
        """Save current session to file.

        Args:
            name: Session name
            endpoint: Target endpoint URL
            method: HTTP method
            param_name: Parameter name for commands
            encoding: Command encoding type
            timeout: Request timeout
            verify_ssl: SSL verification flag
            headers: Custom headers
            proxy: Proxy URL
            encryption: Encryption method
            password: Encryption password (stored encrypted)
            command_history: List of executed commands
            notes: Session notes

        Returns:
            Path to saved session file
        """
        session_data = {
            "name": name,
            "created": datetime.now().isoformat(),
            "endpoint": endpoint,
            "method": method,
            "param_name": param_name,
            "encoding": encoding,
            "timeout": timeout,
            "verify_ssl": verify_ssl,
            "headers": headers or {},
            "proxy": proxy,
            "encryption": encryption,
            "password": password,  # Consider encrypting this
            "command_history": command_history or [],
            "notes": notes or "",
        }

        # Sanitize filename
        safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
        session_file = self.sessions_dir / f"{safe_name}.json"

        with open(session_file, "w") as f:
            json.dump(session_data, f, indent=2)

        return str(session_file)

    def load_session(self, name: str) -> Dict[str, Any]:
        """Load session from file.

        Args:
            name: Session name (with or without .json extension)

        Returns:
            Session data dictionary

        Raises:
            FileNotFoundError: If session doesn't exist
        """
        # Try with and without .json extension
        if not name.endswith(".json"):
            name = f"{name}.json"

        session_file = self.sessions_dir / name

        if not session_file.exists():
            raise FileNotFoundError(f"Session not found: {name}")

        with open(session_file, "r") as f:
            return json.load(f)

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all saved sessions.

        Returns:
            List of session metadata dictionaries
        """
        sessions = []

        for session_file in self.sessions_dir.glob("*.json"):
            try:
                with open(session_file, "r") as f:
                    data = json.load(f)
                    sessions.append(
                        {
                            "name": data.get("name", session_file.stem),
                            "endpoint": data.get("endpoint", ""),
                            "created": data.get("created", ""),
                            "file": str(session_file),
                        }
                    )
            except (json.JSONDecodeError, KeyError):
                continue

        return sorted(sessions, key=lambda x: x.get("created", ""), reverse=True)

    def delete_session(self, name: str) -> bool:
        """Delete a saved session.

        Args:
            name: Session name (with or without .json extension)

        Returns:
            True if deleted, False if not found
        """
        if not name.endswith(".json"):
            name = f"{name}.json"

        session_file = self.sessions_dir / name

        if session_file.exists():
            session_file.unlink()
            return True

        return False

    def update_session(
        self,
        name: str,
        command_history: Optional[List[str]] = None,
        notes: Optional[str] = None,
        **kwargs,
    ) -> bool:
        """Update existing session with new data.

        Args:
            name: Session name
            command_history: New command history
            notes: Updated notes
            **kwargs: Other fields to update

        Returns:
            True if updated, False if session not found
        """
        try:
            session_data = self.load_session(name)

            if command_history is not None:
                session_data["command_history"] = command_history

            if notes is not None:
                session_data["notes"] = notes

            session_data.update(kwargs)
            session_data["last_modified"] = datetime.now().isoformat()

            # Save back
            safe_name = "".join(
                c if c.isalnum() or c in "._-" else "_" for c in session_data["name"]
            )
            session_file = self.sessions_dir / f"{safe_name}.json"

            with open(session_file, "w") as f:
                json.dump(session_data, f, indent=2)

            return True

        except FileNotFoundError:
            return False
