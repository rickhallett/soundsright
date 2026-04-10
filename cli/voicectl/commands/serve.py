import click


@click.command("serve")
@click.option("--host", default="0.0.0.0", help="Bind host.")
@click.option("--port", default=8080, type=int, help="Bind port.")
def serve(host: str, port: int):
    """Start the SoundsRight API server."""
    import uvicorn

    click.echo(f"Starting SoundsRight on {host}:{port}")
    uvicorn.run("app.main:app", host=host, port=port, reload=False)
