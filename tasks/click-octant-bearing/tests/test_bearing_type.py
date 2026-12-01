import click
import pytest
from click.testing import CliRunner


def test_bearing_param_type_valid_aliases():
    """Verify conversion of canonical octant alias strings."""
    assert click.BEARING.convert("AHEAD", None, None) == 0
    assert click.BEARING.convert("ahead", None, None) == 0
    assert click.BEARING.convert("AHEAD_RIGHT", None, None) == 45
    assert click.BEARING.convert("ahead-right", None, None) == 45
    assert click.BEARING.convert("RIGHT", None, None) == 90
    assert click.BEARING.convert("back_right", None, None) == 135
    assert click.BEARING.convert("BACK", None, None) == 180
    assert click.BEARING.convert("back_left", None, None) == 225
    assert click.BEARING.convert("LEFT", None, None) == 270
    assert click.BEARING.convert("ahead_left", None, None) == 315


def test_bearing_param_type_valid_degrees():
    """Verify conversion of valid degree integers and degree strings."""
    for deg in (0, 45, 90, 135, 180, 225, 270, 315):
        assert click.BEARING.convert(deg, None, None) == deg
        assert click.BEARING.convert(str(deg), None, None) == deg


def test_bearing_param_type_invalid_degree():
    """Verify non-multiples of 45 or out-of-range degrees raise BadParameter."""
    for invalid in (42, 360, -45, 100, "95"):
        with pytest.raises(click.BadParameter):
            click.BEARING.convert(invalid, None, None)


def test_bearing_param_type_invalid_alias():
    """Verify non-octant alias strings raise BadParameter."""
    for invalid in ("north", "forward", "backward", "diagonal", "foo"):
        with pytest.raises(click.BadParameter):
            click.BEARING.convert(invalid, None, None)


def test_bearing_param_type_in_cli_command():
    """Verify integration of click.BEARING in a Click CLI command."""

    @click.command()
    @click.option("--direction", type=click.BEARING, required=True)
    def cmd(direction):
        click.echo(f"Heading: {direction}")

    runner = CliRunner()
    res1 = runner.invoke(cmd, ["--direction", "RIGHT"])
    assert res1.exit_code == 0
    assert "Heading: 90" in res1.output

    res2 = runner.invoke(cmd, ["--direction", "225"])
    assert res2.exit_code == 0
    assert "Heading: 225" in res2.output

    res3 = runner.invoke(cmd, ["--direction", "invalid"])
    assert res3.exit_code != 0
    assert "is not a valid bearing" in res3.output
