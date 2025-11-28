"""Remote file editing with local editor integration."""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Optional

from rich.console import Console

console = Console()


class FileEditor:
    """Handles remote file editing with local editor."""

    def __init__(self, download_func: Callable, upload_func: Callable):
        """Initialize file editor.

        Args:
            download_func: Function to download files (remote_path, local_path)
            upload_func: Function to upload files (local_path, remote_path)
        """
        self.download_func = download_func
        self.upload_func = upload_func

    def get_editor(self) -> str:
        """Get preferred editor from environment.

        Returns:
            Editor command
        """
        # Try various editor environment variables
        for var in ["VISUAL", "EDITOR"]:
            editor = os.environ.get(var)
            if editor:
                return editor

        # Fallback to common editors
        for editor in ["nano", "vim", "vi", "emacs", "code", "gedit"]:
            if self._command_exists(editor):
                return editor

        return "nano"  # Ultimate fallback

    def _command_exists(self, command: str) -> bool:
        """Check if command exists in PATH.

        Args:
            command: Command name

        Returns:
            True if command exists
        """
        try:
            subprocess.run(
                ["which", command],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def edit_file(
        self,
        remote_path: str,
        editor: Optional[str] = None,
        backup: bool = True,
    ) -> bool:
        """Edit remote file with local editor.

        Args:
            remote_path: Path to remote file
            editor: Editor command (auto-detect if None)
            backup: Create backup before uploading

        Returns:
            True if file was modified and uploaded
        """
        if not editor:
            editor = self.get_editor()

        # Create temporary file
        with tempfile.NamedTemporaryFile(
            mode="w+b", suffix=Path(remote_path).suffix, delete=False
        ) as tmp_file:
            tmp_path = tmp_file.name

        try:
            # Download remote file
            console.print(f"[cyan][*] Downloading {remote_path}...[/cyan]")
            try:
                self.download_func(remote_path, tmp_path)
            except Exception as e:
                console.print(f"[red][!] Download failed: {e}[/red]")
                os.unlink(tmp_path)
                return False

            # Get original file hash
            original_hash = self._file_hash(tmp_path)

            # Open in editor
            console.print(f"[cyan][*] Opening in {editor}...[/cyan]")
            try:
                subprocess.run([editor, tmp_path], check=True)
            except subprocess.CalledProcessError:
                console.print(f"[red][!] Editor exited with error[/red]")
                os.unlink(tmp_path)
                return False
            except FileNotFoundError:
                console.print(f"[red][!] Editor not found: {editor}[/red]")
                os.unlink(tmp_path)
                return False

            # Check if file was modified
            new_hash = self._file_hash(tmp_path)
            if original_hash == new_hash:
                console.print("[yellow][!] No changes detected[/yellow]")
                os.unlink(tmp_path)
                return False

            # Create backup if requested
            if backup:
                backup_path = f"{remote_path}.backup"
                console.print(f"[cyan][*] Creating backup at {backup_path}...[/cyan]")
                try:
                    self.upload_func(tmp_path, backup_path)
                except Exception as e:
                    console.print(f"[yellow][!] Backup failed: {e}[/yellow]")

            # Upload modified file
            console.print(f"[cyan][*] Uploading changes to {remote_path}...[/cyan]")
            try:
                self.upload_func(tmp_path, remote_path)
                console.print("[green][+] File updated successfully[/green]")
                return True
            except Exception as e:
                console.print(f"[red][!] Upload failed: {e}[/red]")
                return False

        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def _file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file.

        Args:
            file_path: Path to file

        Returns:
            Hex digest of file hash
        """
        import hashlib

        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def edit_new_file(
        self,
        remote_path: str,
        template: Optional[str] = None,
        editor: Optional[str] = None,
    ) -> bool:
        """Create and edit new remote file.

        Args:
            remote_path: Path for new remote file
            template: Optional template content
            editor: Editor command (auto-detect if None)

        Returns:
            True if file was created and uploaded
        """
        if not editor:
            editor = self.get_editor()

        # Create temporary file with template
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=Path(remote_path).suffix, delete=False
        ) as tmp_file:
            if template:
                tmp_file.write(template)
            tmp_path = tmp_file.name

        try:
            # Open in editor
            console.print(f"[cyan][*] Opening new file in {editor}...[/cyan]")
            try:
                subprocess.run([editor, tmp_path], check=True)
            except subprocess.CalledProcessError:
                console.print(f"[red][!] Editor exited with error[/red]")
                os.unlink(tmp_path)
                return False

            # Check if file has content
            if os.path.getsize(tmp_path) == 0:
                console.print("[yellow][!] File is empty, not uploading[/yellow]")
                os.unlink(tmp_path)
                return False

            # Upload new file
            console.print(f"[cyan][*] Uploading to {remote_path}...[/cyan]")
            try:
                self.upload_func(tmp_path, remote_path)
                console.print("[green][+] File created successfully[/green]")
                return True
            except Exception as e:
                console.print(f"[red][!] Upload failed: {e}[/red]")
                return False

        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def diff_file(self, remote_path: str, local_path: str) -> None:
        """Show diff between remote and local file.

        Args:
            remote_path: Path to remote file
            local_path: Path to local file
        """
        # Download remote file to temp
        with tempfile.NamedTemporaryFile(mode="w+b", delete=False) as tmp_file:
            tmp_path = tmp_file.name

        try:
            console.print(f"[cyan][*] Downloading {remote_path}...[/cyan]")
            self.download_func(remote_path, tmp_path)

            # Run diff
            console.print(f"[cyan][*] Comparing files...[/cyan]")
            try:
                result = subprocess.run(
                    ["diff", "-u", local_path, tmp_path],
                    capture_output=True,
                    text=True,
                )
                if result.stdout:
                    console.print(result.stdout)
                elif result.returncode == 0:
                    console.print("[green][+] Files are identical[/green]")
            except FileNotFoundError:
                console.print("[yellow][!] diff command not found[/yellow]")

        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
