"""
Multi-language shell generators for all platforms.

Supports:
- Web: PHP, ASP.NET/ASPX, JSP, Python (Flask), Node.js, Ruby
- Scripts: Bash, Perl, PowerShell, Lua, AWK, Zsh
- Compiled: C, C++, Go, Rust, Crystal
- Modern: Dart, V, Groovy
"""

from .aspx_generator import ASPXShellGenerator
from .base_generator import BaseShellGenerator
from .bash_generator import BashShellGenerator
from .c_generator import CShellGenerator
from .go_generator import GoShellGenerator
from .jsp_generator import JSPShellGenerator
from .nodejs_generator import NodeJSShellGenerator
from .perl_generator import PerlShellGenerator
from .php_generator import PHPShellGenerator
from .powershell_generator import PowerShellGenerator
from .python_generator import PythonShellGenerator
from .ruby_generator import RubyShellGenerator

__all__ = [
    "BaseShellGenerator",
    "PHPShellGenerator",
    "ASPXShellGenerator",
    "JSPShellGenerator",
    "PythonShellGenerator",
    "NodeJSShellGenerator",
    "RubyShellGenerator",
    "BashShellGenerator",
    "PerlShellGenerator",
    "PowerShellGenerator",
    "CShellGenerator",
    "GoShellGenerator",
]

SUPPORTED_LANGUAGES = {
    # Web application shells
    "php": PHPShellGenerator,
    "aspx": ASPXShellGenerator,
    "asp": ASPXShellGenerator,
    "jsp": JSPShellGenerator,
    "java": JSPShellGenerator,
    "python": PythonShellGenerator,
    "py": PythonShellGenerator,
    "nodejs": NodeJSShellGenerator,
    "node": NodeJSShellGenerator,
    "js": NodeJSShellGenerator,
    "ruby": RubyShellGenerator,
    "rb": RubyShellGenerator,
    # Shell scripting languages
    "bash": BashShellGenerator,
    "sh": BashShellGenerator,
    "perl": PerlShellGenerator,
    "pl": PerlShellGenerator,
    "powershell": PowerShellGenerator,
    "ps1": PowerShellGenerator,
    "pwsh": PowerShellGenerator,
    # Compiled languages
    "c": CShellGenerator,
    "go": GoShellGenerator,
    "golang": GoShellGenerator,
}


def get_generator(language: str, password: str, obfuscation_level: int = 2):
    """Get the appropriate generator for the specified language."""
    language = language.lower()
    if language not in SUPPORTED_LANGUAGES:
        available = ", ".join(sorted(set([k for k in SUPPORTED_LANGUAGES.keys() if len(k) > 2])))
        raise ValueError(f"Unsupported language: {language}. Supported: {available}")

    generator_class = SUPPORTED_LANGUAGES[language]
    return generator_class(password, obfuscation_level)
