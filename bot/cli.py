import asyncio
import os
import sys
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from dotenv import load_dotenv
from .models import OrderType
from .validators import Validator
from .client import BinanceClient
from .orders import OrderService
from .logging_config import get_logger

load_dotenv()
app = typer.Typer()
console = Console(stderr=False)  # CLI outputs to stdout
logger = get_logger("cli")

def get_order_service() -> OrderService:
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    client = BinanceClient(base_url, api_key, api_secret)
    return OrderService(client, logger)

def display_summary(req):
    console.print(Panel(
        f"Symbol: {req.symbol}\nSide: {req.side.value}\nType: {req.order_type.value}\nQty: {req.quantity}\nPrice: {req.price}",
        title="Order Request Summary"
    ))

def handle_result(result):
    if not result.success:
        console.print(f"[red]✗ Error: {result.error}[/red]")
        sys.exit(1)
        
    console.print("[green]✓ Order placed successfully[/green]")
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Field")
    table.add_column("Value")
    
    if isinstance(result.data, list):
        for idx, res in enumerate(result.data):
            if res.success and res.data:
                table.add_row(f"Order ID (Slice {idx+1})", str(res.data.order_id))
                table.add_row(f"Status (Slice {idx+1})", str(res.data.status))
                table.add_row(f"Executed Qty (Slice {idx+1})", str(res.data.executed_qty))
                table.add_row(f"Avg Price (Slice {idx+1})", str(res.data.avg_price))
            else:
                table.add_row(f"Error (Slice {idx+1})", str(res.error))
    else:
        table.add_row("Order ID", str(result.data.order_id))
        table.add_row("Status", str(result.data.status))
        table.add_row("Executed Qty", str(result.data.executed_qty))
        table.add_row("Avg Price", str(result.data.avg_price))
        
    console.print(Panel(table, title="Order Result"))

@app.command()
def place(
    symbol: str = typer.Option(..., "--symbol", help="Trading pair symbol"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", help="MARKET or LIMIT"),
    quantity: float = typer.Option(..., "--quantity", help="Order quantity"),
    price: float = typer.Option(None, "--price", help="Required if type is LIMIT"),
):
    try:
        req = Validator.validate_order_request({
            "symbol": symbol,
            "side": side,
            "order_type": order_type,
            "quantity": quantity,
            "price": price
        })
        display_summary(req)
        
        service = get_order_service()
        if req.order_type == OrderType.MARKET:
            result = asyncio.run(service.place_market(req))
        elif req.order_type == OrderType.LIMIT:
            result = asyncio.run(service.place_limit(req))
        else:
            console.print("[red]✗ Error: Invalid order type for 'place' command. Use 'twap' command for TWAP.[/red]")
            sys.exit(1)
            
        handle_result(result)
    except Exception as e:
        console.print(f"[red]✗ Error: {str(e)}[/red]")
        sys.exit(1)

@app.command()
def twap(
    symbol: str = typer.Option(..., "--symbol", help="Trading pair symbol"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    quantity: float = typer.Option(..., "--quantity", help="Total TWAP quantity"),
    price: float = typer.Option(..., "--price", help="Target price (required for TWAP limit modeling)"),
    slices: int = typer.Option(5, "--slices", help="Number of slices (2-20)"),
    interval: int = typer.Option(30, "--interval", help="Seconds between slices (5-300)"),
):
    try:
        req = Validator.validate_order_request({
            "symbol": symbol,
            "side": side,
            "order_type": "TWAP",
            "quantity": quantity,
            "price": price,
            "twap_slices": slices,
            "twap_interval_seconds": interval
        })
        display_summary(req)
        
        service = get_order_service()
        
        console.print(f"[yellow]Starting TWAP: {slices} slices × {interval}s interval "
                      f"= ~{(slices-1)*interval}s total[/yellow]")
        console.print("[dim]Progress visible in logs/trading_bot.log[/dim]")
        
        with console.status("[yellow]Executing TWAP slices...[/yellow]", spinner="dots"):
            result = asyncio.run(service.place_twap(req))
            
        handle_result(result)
    except Exception as e:
        console.print(f"[red]✗ Error: {str(e)}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    app()
