"""File operations module for RemoteShell."""

import base64
import os
from pathlib import Path
from typing import List, Optional

from .base import BaseModule


class FileModule(BaseModule):
    """Module for file operations (upload, download, listing, etc.)."""

    def upload(self, local_path: str, remote_path: str, chunk_size: int = 8192) -> bool:
        """Upload a file to the remote server.

        Args:
            local_path: Path to local file
            remote_path: Destination path on remote server
            chunk_size: Size of chunks for upload (bytes)

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(local_path, "rb") as f:
                content = f.read()

            # Base64 encode to safely transfer binary data
            encoded = base64.b64encode(content).decode()

            # Use PHP to decode and write file
            php_code = f"""
            $data = base64_decode('{encoded}');
            $result = file_put_contents('{remote_path}', $data);
            echo $result !== false ? 'SUCCESS' : 'FAILED';
            """

            result = self.execute_php(php_code).strip()
            return result == "SUCCESS"
        except Exception as e:
            self.logger.error(f"Upload failed: {e}")
            return False

    def download(self, remote_path: str, local_path: str) -> bool:
        """Download a file from the remote server.

        Args:
            remote_path: Path to remote file
            local_path: Destination path on local machine

        Returns:
            True if successful, False otherwise
        """
        try:
            # Read file and base64 encode on remote
            php_code = f"""
            if (!file_exists('{remote_path}')) {{
                echo 'FILE_NOT_FOUND';
            }} else {{
                $content = file_get_contents('{remote_path}');
                echo base64_encode($content);
            }}
            """

            result = self.execute_php(php_code).strip()

            if result == "FILE_NOT_FOUND":
                self.logger.error(f"Remote file not found: {remote_path}")
                return False

            # Decode and save locally
            content = base64.b64decode(result)
            with open(local_path, "wb") as f:
                f.write(content)

            return True
        except Exception as e:
            self.logger.error(f"Download failed: {e}")
            return False

    def ls(self, path: str = ".", detailed: bool = False) -> str:
        """List directory contents.

        Args:
            path: Directory path to list
            detailed: If True, use 'ls -la', otherwise 'ls'

        Returns:
            Directory listing
        """
        cmd = f"ls -la '{path}'" if detailed else f"ls '{path}'"
        return self.execute(cmd)

    def find(self, path: str, name: str = "", file_type: str = "") -> str:
        """Find files matching criteria.

        Args:
            path: Starting directory
            name: File name pattern (for -name option)
            file_type: File type (f=file, d=directory, l=symlink)

        Returns:
            Find command output
        """
        cmd = f"find '{path}'"
        if name:
            cmd += f" -name '{name}'"
        if file_type:
            cmd += f" -type {file_type}"
        return self.execute(cmd)

    def grep(self, pattern: str, files: str, options: str = "") -> str:
        """Search for pattern in files.

        Args:
            pattern: Search pattern
            files: File path or glob pattern
            options: Additional grep options (e.g., '-r', '-i')

        Returns:
            Grep output
        """
        cmd = f"grep {options} '{pattern}' {files}"
        return self.execute(cmd)

    def cat(self, path: str) -> str:
        """Read file contents.

        Args:
            path: File path

        Returns:
            File contents
        """
        return self.execute(f"cat '{path}'")

    def write(self, path: str, content: str, append: bool = False) -> bool:
        """Write content to a file.

        Args:
            path: File path
            content: Content to write
            append: If True, append to file, otherwise overwrite

        Returns:
            True if successful
        """
        try:
            encoded = base64.b64encode(content.encode()).decode()
            mode = "FILE_APPEND" if append else 0

            php_code = f"""
            $content = base64_decode('{encoded}');
            $result = file_put_contents('{path}', $content, {mode});
            echo $result !== false ? 'SUCCESS' : 'FAILED';
            """

            result = self.execute_php(php_code).strip()
            return result == "SUCCESS"
        except Exception as e:
            self.logger.error(f"Write failed: {e}")
            return False

    def rm(self, path: str, recursive: bool = False) -> str:
        """Remove file or directory.

        Args:
            path: Path to remove
            recursive: If True, use 'rm -rf'

        Returns:
            Command output
        """
        cmd = f"rm -rf '{path}'" if recursive else f"rm '{path}'"
        return self.execute(cmd)

    def cp(self, source: str, dest: str, recursive: bool = False) -> str:
        """Copy file or directory.

        Args:
            source: Source path
            dest: Destination path
            recursive: If True, copy recursively

        Returns:
            Command output
        """
        cmd = f"cp -r '{source}' '{dest}'" if recursive else f"cp '{source}' '{dest}'"
        return self.execute(cmd)

    def mv(self, source: str, dest: str) -> str:
        """Move/rename file or directory.

        Args:
            source: Source path
            dest: Destination path

        Returns:
            Command output
        """
        return self.execute(f"mv '{source}' '{dest}'")

    def chmod(self, path: str, mode: str) -> str:
        """Change file permissions.

        Args:
            path: File path
            mode: Permission mode (e.g., '755', 'u+x')

        Returns:
            Command output
        """
        return self.execute(f"chmod {mode} '{path}'")

    def chown(self, path: str, owner: str, group: Optional[str] = None) -> str:
        """Change file ownership.

        Args:
            path: File path
            owner: Owner name
            group: Group name (optional)

        Returns:
            Command output
        """
        owner_spec = f"{owner}:{group}" if group else owner
        return self.execute(f"chown {owner_spec} '{path}'")

    def touch(self, path: str) -> str:
        """Create empty file or update timestamp.

        Args:
            path: File path

        Returns:
            Command output
        """
        return self.execute(f"touch '{path}'")

    def mkdir(self, path: str, parents: bool = False) -> str:
        """Create directory.

        Args:
            path: Directory path
            parents: If True, create parent directories

        Returns:
            Command output
        """
        cmd = f"mkdir -p '{path}'" if parents else f"mkdir '{path}'"
        return self.execute(cmd)

    def tar_create(self, archive: str, source: str) -> str:
        """Create tar archive.

        Args:
            archive: Archive file path
            source: Source path to archive

        Returns:
            Command output
        """
        return self.execute(f"tar -czf '{archive}' '{source}'")

    def tar_extract(self, archive: str, dest: str = ".") -> str:
        """Extract tar archive.

        Args:
            archive: Archive file path
            dest: Destination directory

        Returns:
            Command output
        """
        return self.execute(f"tar -xzf '{archive}' -C '{dest}'")

    def zip_create(self, archive: str, source: str) -> str:
        """Create zip archive.

        Args:
            archive: Archive file path
            source: Source path to archive

        Returns:
            Command output
        """
        return self.execute(f"zip -r '{archive}' '{source}'")

    def unzip(self, archive: str, dest: str = ".") -> str:
        """Extract zip archive.

        Args:
            archive: Archive file path
            dest: Destination directory

        Returns:
            Command output
        """
        return self.execute(f"unzip '{archive}' -d '{dest}'")

    def web_download(self, url: str, dest: str) -> str:
        """Download file from URL using wget or curl.

        Args:
            url: URL to download
            dest: Destination file path

        Returns:
            Command output
        """
        # Try wget first, fallback to curl
        cmd = f"wget -O '{dest}' '{url}' 2>&1 || curl -o '{dest}' '{url}' 2>&1"
        return self.execute(cmd)
