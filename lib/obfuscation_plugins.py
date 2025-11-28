"""Custom obfuscation plugin system for shell generators."""

import importlib.util
import inspect
import random
import string
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Type

from rich.console import Console

console = Console()


class ObfuscationPlugin(ABC):
    """Base class for obfuscation plugins."""

    name: str = "base"
    description: str = "Base obfuscation plugin"
    supported_languages: List[str] = []

    @abstractmethod
    def obfuscate(self, code: str, language: str) -> str:
        """Obfuscate code.

        Args:
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code
        """
        pass

    def can_handle(self, language: str) -> bool:
        """Check if plugin can handle language.

        Args:
            language: Programming language

        Returns:
            True if supported
        """
        return language in self.supported_languages or not self.supported_languages


class Base64StringPlugin(ObfuscationPlugin):
    """Encode strings as base64."""

    name = "base64_strings"
    description = "Encode all strings as base64"
    supported_languages = ["php", "python", "javascript"]

    def obfuscate(self, code: str, language: str) -> str:
        """Obfuscate strings as base64.

        Args:
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code
        """
        import base64
        import re

        if language == "php":
            # Find and encode PHP strings
            def encode_string(match):
                string_content = match.group(1)
                encoded = base64.b64encode(string_content.encode()).decode()
                return f'base64_decode("{encoded}")'

            code = re.sub(r'"([^"]+)"', encode_string, code)

        elif language == "python":
            # Find and encode Python strings
            def encode_string(match):
                string_content = match.group(1)
                encoded = base64.b64encode(string_content.encode()).decode()
                return f'__import__("base64").b64decode("{encoded}").decode()'

            code = re.sub(r'"([^"]+)"', encode_string, code)

        elif language == "javascript":
            # Find and encode JavaScript strings
            def encode_string(match):
                string_content = match.group(1)
                encoded = base64.b64encode(string_content.encode()).decode()
                return f'atob("{encoded}")'

            code = re.sub(r'"([^"]+)"', encode_string, code)

        return code


class XOREncryptPlugin(ObfuscationPlugin):
    """XOR encrypt code sections."""

    name = "xor_encrypt"
    description = "XOR encrypt code sections"
    supported_languages = ["php", "python"]

    def __init__(self, key: Optional[str] = None):
        """Initialize with optional key.

        Args:
            key: XOR key (generated if not provided)
        """
        self.key = key or self._generate_key()

    def _generate_key(self, length: int = 16) -> str:
        """Generate random XOR key.

        Args:
            length: Key length

        Returns:
            Random key string
        """
        return "".join(random.choices(string.ascii_letters + string.digits, k=length))

    def obfuscate(self, code: str, language: str) -> str:
        """XOR encrypt code.

        Args:
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code with decryption stub
        """
        import base64

        # XOR encrypt
        encrypted = ""
        for i, char in enumerate(code):
            key_char = self.key[i % len(self.key)]
            encrypted += chr(ord(char) ^ ord(key_char))

        encrypted_b64 = base64.b64encode(encrypted.encode("latin-1")).decode()

        if language == "php":
            return f"""<?php
$key = '{self.key}';
$encrypted = base64_decode('{encrypted_b64}');
$decrypted = '';
for ($i = 0; $i < strlen($encrypted); $i++) {{
    $decrypted .= chr(ord($encrypted[$i]) ^ ord($key[$i % strlen($key)]));
}}
eval($decrypted);
?>"""

        elif language == "python":
            return f"""import base64
key = '{self.key}'
encrypted = base64.b64decode('{encrypted_b64}').decode('latin-1')
decrypted = ''
for i, char in enumerate(encrypted):
    decrypted += chr(ord(char) ^ ord(key[i % len(key)]))
exec(decrypted)
"""

        return code


class VariableRenamePlugin(ObfuscationPlugin):
    """Rename variables to random names."""

    name = "variable_rename"
    description = "Rename variables to random names"
    supported_languages = ["php", "python", "javascript"]

    def __init__(self):
        """Initialize variable mapping."""
        self.mapping: Dict[str, str] = {}

    def _generate_var_name(self) -> str:
        """Generate random variable name.

        Returns:
            Random variable name
        """
        return "_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=8))

    def obfuscate(self, code: str, language: str) -> str:
        """Rename variables.

        Args:
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code
        """
        import re

        if language == "php":
            # Find all PHP variables
            variables = set(re.findall(r"\$([a-zA-Z_][a-zA-Z0-9_]*)", code))

            # Create mappings
            for var in variables:
                if var not in self.mapping:
                    self.mapping[var] = self._generate_var_name()

            # Replace variables
            for original, obfuscated in self.mapping.items():
                code = re.sub(rf"\${original}\b", f"${obfuscated}", code)

        elif language == "python":
            # Find all Python variables (simple regex, not perfect)
            variables = set(re.findall(r"\b([a-z_][a-z0-9_]*)\b", code))

            # Exclude keywords
            keywords = {
                "and",
                "or",
                "not",
                "if",
                "else",
                "elif",
                "for",
                "while",
                "def",
                "class",
                "import",
                "from",
                "as",
                "return",
                "yield",
                "lambda",
                "with",
                "try",
                "except",
                "finally",
                "raise",
                "pass",
                "break",
                "continue",
                "global",
                "nonlocal",
                "True",
                "False",
                "None",
            }

            variables = variables - keywords

            # Create mappings
            for var in variables:
                if var not in self.mapping:
                    self.mapping[var] = self._generate_var_name()

            # Replace variables
            for original, obfuscated in self.mapping.items():
                code = re.sub(rf"\b{original}\b", obfuscated, code)

        return code


class DeadCodePlugin(ObfuscationPlugin):
    """Insert dead code for obfuscation."""

    name = "dead_code"
    description = "Insert unreachable dead code"
    supported_languages = ["php", "python", "javascript"]

    def obfuscate(self, code: str, language: str) -> str:
        """Insert dead code.

        Args:
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code with dead code
        """
        dead_snippets = []

        if language == "php":
            dead_snippets = [
                "if (false) { $unused = 'fake'; }",
                "// " + "".join(random.choices(string.ascii_letters, k=20)),
                "$_UNUSED_VAR_" + "".join(random.choices(string.digits, k=5)) + " = null;",
            ]

        elif language == "python":
            dead_snippets = [
                "if False: unused = 'fake'",
                "# " + "".join(random.choices(string.ascii_letters, k=20)),
                "_unused_var_" + "".join(random.choices(string.digits, k=5)) + " = None",
            ]

        elif language == "javascript":
            dead_snippets = [
                "if (false) { var unused = 'fake'; }",
                "// " + "".join(random.choices(string.ascii_letters, k=20)),
                "var _unused_" + "".join(random.choices(string.digits, k=5)) + " = null;",
            ]

        # Insert dead code randomly
        lines = code.split("\n")
        for _ in range(random.randint(3, 7)):
            if dead_snippets:
                pos = random.randint(0, len(lines))
                lines.insert(pos, random.choice(dead_snippets))

        return "\n".join(lines)


class PluginManager:
    """Manages obfuscation plugins."""

    def __init__(self, plugins_dir: Optional[str] = None):
        """Initialize plugin manager.

        Args:
            plugins_dir: Directory containing plugin files
        """
        self.plugins: Dict[str, Type[ObfuscationPlugin]] = {}
        self.plugin_instances: Dict[str, ObfuscationPlugin] = {}

        # Load built-in plugins
        self._load_builtin_plugins()

        # Load custom plugins from directory
        if plugins_dir:
            self._load_plugins_from_dir(plugins_dir)

    def _load_builtin_plugins(self):
        """Load built-in plugins."""
        builtin_plugins = [
            Base64StringPlugin,
            XOREncryptPlugin,
            VariableRenamePlugin,
            DeadCodePlugin,
        ]

        for plugin_class in builtin_plugins:
            self.register_plugin(plugin_class)

    def _load_plugins_from_dir(self, plugins_dir: str):
        """Load plugins from directory.

        Args:
            plugins_dir: Directory containing plugin files
        """
        plugins_path = Path(plugins_dir)

        if not plugins_path.exists():
            console.print(f"[yellow][!] Plugins directory not found: {plugins_dir}[/yellow]")
            return

        for plugin_file in plugins_path.glob("*.py"):
            if plugin_file.stem.startswith("_"):
                continue

            try:
                # Load module
                spec = importlib.util.spec_from_file_location(plugin_file.stem, plugin_file)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)

                    # Find plugin classes
                    for name, obj in inspect.getmembers(module):
                        if (
                            inspect.isclass(obj)
                            and issubclass(obj, ObfuscationPlugin)
                            and obj != ObfuscationPlugin
                        ):
                            self.register_plugin(obj)
                            console.print(f"[green][+] Loaded plugin: {obj.name}[/green]")

            except Exception as e:
                console.print(f"[red][!] Failed to load plugin {plugin_file}: {e}[/red]")

    def register_plugin(self, plugin_class: Type[ObfuscationPlugin]):
        """Register a plugin class.

        Args:
            plugin_class: Plugin class to register
        """
        instance = plugin_class()
        self.plugins[instance.name] = plugin_class
        self.plugin_instances[instance.name] = instance

    def get_plugin(self, name: str) -> Optional[ObfuscationPlugin]:
        """Get plugin by name.

        Args:
            name: Plugin name

        Returns:
            Plugin instance or None
        """
        return self.plugin_instances.get(name)

    def list_plugins(self) -> List[str]:
        """List all available plugins.

        Returns:
            List of plugin names
        """
        return list(self.plugins.keys())

    def apply_plugin(self, plugin_name: str, code: str, language: str) -> str:
        """Apply obfuscation plugin.

        Args:
            plugin_name: Name of plugin to apply
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code
        """
        plugin = self.get_plugin(plugin_name)

        if not plugin:
            console.print(f"[red][!] Plugin not found: {plugin_name}[/red]")
            return code

        if not plugin.can_handle(language):
            console.print(
                f"[yellow][!] Plugin '{plugin_name}' does not support {language}[/yellow]"
            )
            return code

        return plugin.obfuscate(code, language)

    def apply_plugins(self, plugin_names: List[str], code: str, language: str) -> str:
        """Apply multiple obfuscation plugins in sequence.

        Args:
            plugin_names: List of plugin names to apply
            code: Original code
            language: Programming language

        Returns:
            Obfuscated code
        """
        result = code

        for plugin_name in plugin_names:
            result = self.apply_plugin(plugin_name, result, language)

        return result
