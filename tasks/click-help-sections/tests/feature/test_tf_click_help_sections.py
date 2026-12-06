import click


def sections(output):
    """Map each help heading to the first column of its rows, in order."""
    result = {}
    current = None
    for line in output.splitlines():
        if line and not line.startswith(" ") and line.endswith(":") and not line.startswith("Usage"):
            current = line[:-1]
            result[current] = []
        elif current is not None and line.startswith("  ") and line.strip():
            result[current].append(line.split()[0])
    return result


def make_cli():
    @click.command()
    @click.option("--verbose", is_flag=True, help="Talk more.")
    @click.option("--out", help_group="Output", help="Where to write.")
    @click.option("--host", help_group="Connection", help="Server host.")
    @click.option("--fmt", help_group="Output", help="Output format.")
    def cli(verbose, out, host, fmt):
        pass

    return cli


def test_groups_get_their_own_sections_in_first_appearance_order(runner):
    result = runner.invoke(make_cli(), ["--help"])
    assert result.exit_code == 0
    assert list(sections(result.output)) == ["Options", "Output", "Connection"]
    assert sections(result.output) == {
        "Options": ["--verbose", "--help"],
        "Output": ["--out", "--fmt"],
        "Connection": ["--host"],
    }


def test_exact_rendering(runner):
    result = runner.invoke(make_cli(), ["--help"])
    assert result.output.endswith(
        "Options:\n"
        "  --verbose  Talk more.\n"
        "  --help     Show this message and exit.\n"
        "\n"
        "Output:\n"
        "  --out TEXT  Where to write.\n"
        "  --fmt TEXT  Output format.\n"
        "\n"
        "Connection:\n"
        "  --host TEXT  Server host.\n"
    )


def test_attribute_default():
    assert click.Option(["--x"]).help_group is None
    assert click.Option(["--x"], help_group="Net").help_group == "Net"


def test_hidden_only_group_is_not_rendered(runner):
    @click.command()
    @click.option("--secret", hidden=True, help_group="Internal")
    @click.option("--name", help_group="Main")
    def cli(secret, name):
        pass

    result = runner.invoke(cli, ["--help"])
    assert "Internal:" not in result.output
    assert list(sections(result.output)) == ["Options", "Main"]


def test_no_options_heading_when_everything_is_grouped(runner):
    @click.command(add_help_option=False)
    @click.option("--a", help_group="First")
    @click.option("--b", help_group="Second")
    def cli(a, b):
        pass

    with click.Context(cli, info_name="cli") as ctx:
        text = cli.get_help(ctx)
    assert "Options:" not in text
    assert list(sections(text)) == ["First", "Second"]


def test_arguments_are_unaffected(runner):
    @click.command()
    @click.argument("src")
    @click.option("--force", is_flag=True, help_group="Safety")
    def cli(src, force):
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.output.startswith("Usage: cli [OPTIONS] SRC\n")
    assert sections(result.output)["Safety"] == ["--force"]


def test_group_commands_come_after_option_sections(runner):
    @click.group()
    @click.option("--debug", is_flag=True, help_group="Debugging")
    def cli(debug):
        pass

    @cli.command()
    def run():
        """Run it."""

    result = runner.invoke(cli, ["--help"])
    assert list(sections(result.output)) == ["Options", "Debugging", "Commands"]

