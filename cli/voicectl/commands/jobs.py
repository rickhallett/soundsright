import click

from app.celery_app import celery


@click.group()
def jobs():
    """Job management."""
    pass


@jobs.command("list")
def jobs_list():
    """Inspect Celery active and reserved tasks."""
    inspector = celery.control.inspect()

    active = inspector.active() or {}
    reserved = inspector.reserved() or {}

    click.echo("=== Active Tasks ===")
    for worker, tasks in active.items():
        for task in tasks:
            click.echo(f"  [{worker}] {task['id']}  {task['name']}")

    if not any(active.values()):
        click.echo("  (none)")

    click.echo("\n=== Reserved Tasks ===")
    for worker, tasks in reserved.items():
        for task in tasks:
            click.echo(f"  [{worker}] {task['id']}  {task['name']}")

    if not any(reserved.values()):
        click.echo("  (none)")


@jobs.command("status")
@click.argument("task_id")
def jobs_status(task_id: str):
    """Check AsyncResult status for a task."""
    result = celery.AsyncResult(task_id)
    click.echo(f"Task:   {task_id}")
    click.echo(f"Status: {result.status}")

    if result.ready():
        if result.successful():
            click.echo(f"Result: {result.result}")
        else:
            click.echo(f"Error:  {result.result}")
