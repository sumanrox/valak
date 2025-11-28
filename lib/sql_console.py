"""Interactive SQL console for RemoteShell."""

import json
import re
import readline
from typing import Any, Callable, Dict, List, Optional

from rich import box
from rich.console import Console
from rich.table import Table

console = Console()


class SQLConsole:
    """Interactive SQL console with persistent connection."""

    def __init__(self, execute_func: Callable[[str], str]):
        """Initialize SQL console.

        Args:
            execute_func: Function to execute remote commands
        """
        self.execute_func = execute_func
        self.connected = False
        self.db_type = None
        self.connection_params = {}
        self.current_database = None
        self.history = []

        # SQL keywords for syntax highlighting
        self.sql_keywords = [
            "SELECT",
            "FROM",
            "WHERE",
            "INSERT",
            "UPDATE",
            "DELETE",
            "CREATE",
            "DROP",
            "ALTER",
            "TABLE",
            "DATABASE",
            "INDEX",
            "JOIN",
            "INNER",
            "LEFT",
            "RIGHT",
            "OUTER",
            "ON",
            "AS",
            "ORDER",
            "BY",
            "GROUP",
            "HAVING",
            "LIMIT",
            "OFFSET",
            "UNION",
            "AND",
            "OR",
            "NOT",
            "NULL",
            "IS",
            "IN",
            "LIKE",
            "BETWEEN",
            "CASE",
            "WHEN",
            "THEN",
            "ELSE",
            "END",
        ]

    def connect(
        self,
        db_type: str,
        host: str = "localhost",
        user: str = "",
        password: str = "",
        database: str = "",
        port: Optional[int] = None,
    ) -> bool:
        """Connect to database.

        Args:
            db_type: Database type (mysql, postgres, sqlite)
            host: Database host
            user: Database username
            password: Database password
            database: Database name
            port: Database port

        Returns:
            True if connection successful
        """
        self.db_type = db_type.lower()
        self.connection_params = {
            "host": host,
            "user": user,
            "password": password,
            "database": database,
            "port": port,
        }
        self.current_database = database

        # Test connection
        test_query = "SELECT 1" if db_type != "sqlite" else "SELECT 1"
        result = self._execute_query(test_query)

        if "CONNECTION_FAILED" not in result and "ERROR" not in result:
            self.connected = True
            console.print(f"[green][+] Connected to {db_type} database: {database}[/green]")
            return True
        else:
            console.print(f"[red][!] Connection failed: {result}[/red]")
            return False

    def _execute_query(self, query: str) -> str:
        """Execute SQL query on remote database.

        Args:
            query: SQL query to execute

        Returns:
            Query result as string
        """
        import base64

        if not self.connected:
            return "ERROR: Not connected to database"

        encoded_query = base64.b64encode(query.encode()).decode()

        if self.db_type == "mysql":
            php_code = f"""
            $query = base64_decode('{encoded_query}');
            $conn = mysqli_connect(
                '{self.connection_params.get('host', 'localhost')}',
                '{self.connection_params.get('user', 'root')}',
                '{self.connection_params.get('password', '')}',
                '{self.connection_params.get('database', '')}'
            );
            if (!$conn) {{
                echo 'CONNECTION_FAILED: ' . mysqli_connect_error();
                exit;
            }}
            $result = mysqli_query($conn, $query);
            if ($result === false) {{
                echo 'QUERY_FAILED: ' . mysqli_error($conn);
            }} else if ($result === true) {{
                echo 'QUERY_SUCCESS: ' . mysqli_affected_rows($conn) . ' rows affected';
            }} else {{
                $rows = array();
                while ($row = mysqli_fetch_assoc($result)) {{
                    $rows[] = $row;
                }}
                echo json_encode($rows);
            }}
            mysqli_close($conn);
            """
        elif self.db_type == "postgres":
            port = self.connection_params.get("port", 5432)
            php_code = f"""
            $query = base64_decode('{encoded_query}');
            $conn_string = "host={self.connection_params.get('host', 'localhost')} " .
                          "port={port} " .
                          "dbname={self.connection_params.get('database', 'postgres')} " .
                          "user={self.connection_params.get('user', 'postgres')} " .
                          "password={self.connection_params.get('password', '')}";
            $conn = pg_connect($conn_string);
            if (!$conn) {{
                echo 'CONNECTION_FAILED';
                exit;
            }}
            $result = pg_query($conn, $query);
            if (!$result) {{
                echo 'QUERY_FAILED: ' . pg_last_error($conn);
            }} else {{
                $rows = array();
                while ($row = pg_fetch_assoc($result)) {{
                    $rows[] = $row;
                }}
                echo json_encode($rows);
            }}
            pg_close($conn);
            """
        elif self.db_type == "sqlite":
            db_file = self.connection_params.get("database", "")
            php_code = f"""
            $query = base64_decode('{encoded_query}');
            $db = new SQLite3('{db_file}');
            if (!$db) {{
                echo 'CONNECTION_FAILED';
                exit;
            }}
            $result = $db->query($query);
            if (!$result) {{
                echo 'QUERY_FAILED: ' . $db->lastErrorMsg();
            }} else {{
                $rows = array();
                while ($row = $result->fetchArray(SQLITE3_ASSOC)) {{
                    $rows[] = $row;
                }}
                echo json_encode($rows);
            }}
            $db->close();
            """
        else:
            return "ERROR: Unsupported database type"

        return self.execute_func(php_code)

    def _format_results(self, result: str) -> None:
        """Format and display query results.

        Args:
            result: JSON-encoded query results
        """
        if not result or result.strip() == "":
            console.print("[yellow][!] No results[/yellow]")
            return

        if "QUERY_SUCCESS" in result:
            console.print(f"[green]{result}[/green]")
            return

        if "QUERY_FAILED" in result or "CONNECTION_FAILED" in result or "ERROR" in result:
            console.print(f"[red][!] {result}[/red]")
            return

        try:
            rows = json.loads(result)

            if not rows or len(rows) == 0:
                console.print("[yellow][!] Query returned no rows[/yellow]")
                return

            # Create table
            table = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")

            # Add columns
            for col in rows[0].keys():
                table.add_column(col)

            # Add rows
            for row in rows:
                table.add_row(*[str(v) if v is not None else "NULL" for v in row.values()])

            console.print(table)
            console.print(f"[dim]({len(rows)} rows)[/dim]")

        except json.JSONDecodeError:
            # Raw output
            console.print(result)

    def run(self) -> None:
        """Run interactive SQL console."""
        if not self.connected or not self.db_type:
            console.print("[red][!] Not connected to database[/red]")
            return

        console.print(f"\n[cyan]Interactive SQL Console - {self.db_type.upper()}[/cyan]")
        console.print("[dim]Type 'exit' or 'quit' to return, '\\h' for help[/dim]\n")

        # Setup readline for history
        readline.parse_and_bind("tab: complete")

        multi_line_buffer = []

        while True:
            try:
                # Prompt changes for multi-line queries
                if multi_line_buffer:
                    prompt = f"{self.current_database or 'db'}-# "
                else:
                    prompt = f"{self.current_database or 'db'}=# "

                console.print(f"[bold blue]{prompt}[/bold blue]", end="")
                line = input().strip()

                if not line:
                    continue

                # Exit commands
                if line.lower() in ["exit", "quit", "\\q"] and not multi_line_buffer:
                    break

                # Help command
                if line == "\\h":
                    self._show_help()
                    continue

                # List tables
                if line == "\\dt" or line == "\\d":
                    self._list_tables()
                    continue

                # Describe table
                if line.startswith("\\d "):
                    table_name = line[3:].strip()
                    self._describe_table(table_name)
                    continue

                # List databases
                if line == "\\l":
                    self._list_databases()
                    continue

                # Switch database
                if line.startswith("\\c "):
                    db_name = line[3:].strip()
                    self._switch_database(db_name)
                    continue

                # Clear screen
                if line == "\\c":
                    console.clear()
                    continue

                # History
                if line == "\\s":
                    self._show_history()
                    continue

                # Multi-line query handling
                multi_line_buffer.append(line)

                # Check if query is complete (ends with semicolon)
                full_query = " ".join(multi_line_buffer)
                if full_query.rstrip().endswith(";"):
                    # Execute query
                    query = full_query.rstrip(";")
                    self.history.append(query)

                    result = self._execute_query(query)
                    self._format_results(result)

                    multi_line_buffer = []

            except KeyboardInterrupt:
                console.print("\n[yellow]^C[/yellow]")
                multi_line_buffer = []
                continue
            except EOFError:
                break

        console.print("\n[dim]Exiting SQL console...[/dim]\n")

    def _show_help(self) -> None:
        """Show help for SQL console commands."""
        help_table = Table(box=box.SIMPLE, show_header=True)
        help_table.add_column("Command", style="cyan")
        help_table.add_column("Description", style="white")

        help_table.add_row("\\h", "Show this help")
        help_table.add_row("\\q, exit, quit", "Exit SQL console")
        help_table.add_row("\\l", "List all databases")
        help_table.add_row("\\c <database>", "Switch to database")
        help_table.add_row("\\dt, \\d", "List all tables")
        help_table.add_row("\\d <table>", "Describe table structure")
        help_table.add_row("\\s", "Show query history")
        help_table.add_row("\\c", "Clear screen")

        console.print(help_table)

    def _list_tables(self) -> None:
        """List all tables in current database."""
        if self.db_type == "mysql":
            query = "SHOW TABLES"
        elif self.db_type == "postgres":
            query = "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        elif self.db_type == "sqlite":
            query = "SELECT name FROM sqlite_master WHERE type='table'"
        else:
            console.print("[red][!] Unsupported database type[/red]")
            return

        result = self._execute_query(query)
        self._format_results(result)

    def _describe_table(self, table_name: str) -> None:
        """Describe table structure.

        Args:
            table_name: Name of table to describe
        """
        if self.db_type == "mysql":
            query = f"DESCRIBE {table_name}"
        elif self.db_type == "postgres":
            query = f"SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name = '{table_name}'"
        elif self.db_type == "sqlite":
            query = f"PRAGMA table_info({table_name})"
        else:
            console.print("[red][!] Unsupported database type[/red]")
            return

        result = self._execute_query(query)
        self._format_results(result)

    def _list_databases(self) -> None:
        """List all databases."""
        if self.db_type == "mysql":
            query = "SHOW DATABASES"
        elif self.db_type == "postgres":
            query = "SELECT datname FROM pg_database WHERE datistemplate = false"
        elif self.db_type == "sqlite":
            console.print("[yellow][!] SQLite uses file-based databases[/yellow]")
            return
        else:
            console.print("[red][!] Unsupported database type[/red]")
            return

        result = self._execute_query(query)
        self._format_results(result)

    def _switch_database(self, db_name: str) -> None:
        """Switch to different database.

        Args:
            db_name: Database name to switch to
        """
        if not self.db_type:
            console.print("[red][!] Not connected to database[/red]")
            return

        self.connection_params["database"] = db_name
        self.current_database = db_name

        # Reconnect
        if self.connect(
            self.db_type,
            self.connection_params.get("host", "localhost"),
            self.connection_params.get("user", ""),
            self.connection_params.get("password", ""),
            db_name,
            self.connection_params.get("port"),
        ):
            console.print(f"[green][+] Switched to database: {db_name}[/green]")
        else:
            console.print(f"[red][!] Failed to switch to database: {db_name}[/red]")

    def _show_history(self) -> None:
        """Show query history."""
        if not self.history:
            console.print("[yellow][!] No query history[/yellow]")
            return

        console.print("[cyan]Query History:[/cyan]")
        for i, query in enumerate(self.history[-20:], 1):  # Last 20 queries
            console.print(f"  {i}. {query}")
