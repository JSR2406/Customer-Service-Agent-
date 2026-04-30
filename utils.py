import sys
import time
import json
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich import box

console = Console()

def print_panel(content, title="Output", style="bold cyan"):
    if content is None:
        console.print(Panel("No response.", title=title, style=style))
    elif isinstance(content, (dict, list)):
        console.print(Panel(json.dumps(content, indent=2), title=title, style=style))
    else:
        console.print(Panel(str(content), title=title, style=style))

def print_table(rows: list[dict], title="Table"):
    if not rows:
        console.print(f"[bold yellow]No data for {title}[/bold yellow]")
        return
    table = Table(title=title, box=box.ROUNDED)
    keys = list(rows[0].keys())
    for key in keys:
        table.add_column(key)
    for row in rows:
        table.add_row(*[str(row.get(k, "")) for k in keys])
    console.print(table)

def print_typing(text: str, delay=0.02):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def print_separator(label=""):
    console.rule(label)

def print_status(status: str, message: str):
    color_map = {
        "success": "green",
        "no_match": "yellow",
        "insufficient_stock": "orange3",
        "invalid_request": "red",
        "unsupported_intent": "magenta"
    }
    color = color_map.get(status, "white")
    console.print(f"[{color}][bold]{status.upper()}[/bold]: {message}[/{color}]")
