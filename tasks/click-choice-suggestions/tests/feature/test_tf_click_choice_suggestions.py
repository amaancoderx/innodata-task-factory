from difflib import get_close_matches

import pytest

import click


def make_cli(choices, **kwargs):
    @click.command()
    @click.option("--color", type=click.Choice(choices, **kwargs))
    def cli(color):
        click.echo(color)

    return cli


def error_line(output):
    return [line for line in output.splitlines() if line.startswith("Error:")][0]


def test_single_close_match_is_suggested(runner):
    result = runner.invoke(make_cli(["red", "green", "blue"]), ["--color", "gren"])
    assert result.exit_code == 2
    assert error_line(result.output) == (
        "Error: Invalid value for '--color': 'gren' is not one of"
        " 'red', 'green', 'blue'. Did you mean 'green'?"
    )


def test_several_matches_are_listed_in_difflib_order(runner):
    choices = ["build", "built", "guild", "quilt", "zzz"]
    expected = get_close_matches("buld", choices, n=3, cutoff=0.6)
    assert len(expected) >= 2
    result = runner.invoke(make_cli(choices), ["--color", "buld"])
    assert result.exit_code == 2
    hint = "(Possible choices: " + ", ".join(map(repr, expected)) + ")"
    assert error_line(result.output).endswith(". " + hint)


def test_at_most_three_candidates(runner):
    choices = ["data1", "data2", "data3", "data4", "data5"]
    result = runner.invoke(make_cli(choices), ["--color", "data"])
    line = error_line(result.output)
    hint = line[line.index("(Possible choices: ") :]
    assert hint.count("'data") == 3


def test_suggest_false_disables_hints(runner):
    result = runner.invoke(make_cli(["red", "green"], suggest=False), ["--color", "gren"])
    assert result.exit_code == 2
    assert error_line(result.output) == (
        "Error: Invalid value for '--color': 'gren' is not one of 'red', 'green'."
    )


def test_suggest_attribute():
    assert click.Choice(["a"]).suggest is True
    assert click.Choice(["a"], suggest=False).suggest is False


def test_case_insensitive_choices_compare_normalised_values(runner):
    result = runner.invoke(make_cli(["Red", "Green"], case_sensitive=False), ["--color", "GREN"])
    assert result.exit_code == 2
    assert error_line(result.output).endswith("Did you mean 'green'?")


def test_single_choice_wording(runner):
    result = runner.invoke(make_cli(["green"]), ["--color", "gren"])
    assert error_line(result.output) == (
        "Error: Invalid value for '--color': 'gren' is not 'green'. Did you mean 'green'?"
    )


def test_arguments_get_suggestions_too(runner):
    @click.command()
    @click.argument("env", type=click.Choice(["staging", "production"]))
    def cli(env):
        pass

    result = runner.invoke(cli, ["prodution"])
    assert result.exit_code == 2
    assert error_line(result.output).endswith("Did you mean 'production'?")


def test_message_method_directly():
    choice = click.Choice(["alpha", "beta"])
    assert choice.get_invalid_choice_message("alpah", None) == (
        "'alpah' is not one of 'alpha', 'beta'. Did you mean 'alpha'?"
    )
    with pytest.raises(click.BadParameter, match="Did you mean 'beta'"):
        choice.convert("betta", None, None)
