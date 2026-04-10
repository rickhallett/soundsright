from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from cli.voicectl.cli import main


def test_cli_help():
    """voicectl --help exits 0 and shows the group docstring."""
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "voicectl" in result.output


def test_client_list():
    """client list queries the DB and prints the slug."""
    # Build a fake client object
    fake_client = MagicMock()
    fake_client.slug = "acme"
    fake_client.name = "Acme Corp"
    fake_client.created_at = "2026-01-01"

    # Build a fake session whose query chain returns [fake_client]
    fake_session = MagicMock()
    fake_session.query.return_value.order_by.return_value.all.return_value = [fake_client]

    # Patch SessionLocal to return our fake session
    with patch("cli.voicectl.commands.client.SessionLocal", return_value=fake_session):
        runner = CliRunner()
        result = runner.invoke(main, ["client", "list"])

    assert result.exit_code == 0
    assert "acme" in result.output
    assert "Acme Corp" in result.output
    fake_session.close.assert_called_once()
