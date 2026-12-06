from datetime import timedelta

import pytest

import click


def make_cli(**type_kwargs):
    @click.command()
    @click.option("--wait", type=click.Duration(**type_kwargs))
    def cli(wait):
        click.echo(repr(wait))

    return cli


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("90s", timedelta(seconds=90)),
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("2d", timedelta(days=2)),
        ("1w2d", timedelta(days=9)),
        ("250ms", timedelta(milliseconds=250)),
        ("1.5h", timedelta(minutes=90)),
        ("1H5M", timedelta(minutes=65)),
        ("  3m  ", timedelta(minutes=3)),
        ("2d4h10m5s20ms", timedelta(days=2, hours=4, minutes=10, seconds=5, milliseconds=20)),
        ("0s", timedelta(0)),
    ],
)
def test_parses_unit_components(runner, raw, expected):
    result = runner.invoke(make_cli(), ["--wait", raw])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(expected)


@pytest.mark.parametrize(("raw", "seconds"), [("45", 45), ("1.5", 1.5), ("0", 0)])
def test_bare_number_is_seconds(runner, raw, seconds):
    result = runner.invoke(make_cli(), ["--wait", raw])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(timedelta(seconds=seconds))


@pytest.mark.parametrize("raw", ["", "abc", "10x", "h", "-5s", "1 h", "30m1h", "1h1h", "5ms2s", "1.h"])
def test_rejects_malformed_values(runner, raw):
    result = runner.invoke(make_cli(), ["--wait", raw])
    assert result.exit_code == 2, result.output
    assert f"{raw!r} is not a valid duration." in result.output


def test_bounds_are_inclusive(runner):
    cli = make_cli(min=timedelta(seconds=10), max=timedelta(hours=1))
    for raw, expected in [("10s", timedelta(seconds=10)), ("1h", timedelta(hours=1))]:
        result = runner.invoke(cli, ["--wait", raw])
        assert result.exit_code == 0, result.output
        assert result.output.strip() == repr(expected)


def test_below_minimum_fails(runner):
    cli = make_cli(min=timedelta(seconds=10))
    result = runner.invoke(cli, ["--wait", "9s"])
    assert result.exit_code == 2
    assert "'9s' is shorter than the minimum of 0:00:10." in result.output


def test_above_maximum_fails(runner):
    cli = make_cli(max=timedelta(hours=1))
    result = runner.invoke(cli, ["--wait", "61m"])
    assert result.exit_code == 2
    assert "'61m' is longer than the maximum of 1:00:00." in result.output


def test_timedelta_default_passes_through(runner):
    @click.command()
    @click.option("--wait", type=click.Duration(), default=timedelta(minutes=5))
    def cli(wait):
        click.echo(repr(wait))

    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(timedelta(minutes=5))
    assert click.Duration().convert(timedelta(days=1), None, None) == timedelta(days=1)


def test_timedelta_value_still_checked_against_bounds():
    with pytest.raises(click.BadParameter, match="longer than the maximum"):
        click.Duration(max=timedelta(hours=1)).convert(timedelta(hours=2), None, None)


def test_public_api_and_help(runner):
    assert click.Duration is click.types.Duration
    assert click.Duration.name == "duration"
    assert repr(click.Duration()) == "DURATION"
    result = runner.invoke(make_cli(), ["--help"])
    assert result.exit_code == 0
    assert "--wait DURATION" in result.output
