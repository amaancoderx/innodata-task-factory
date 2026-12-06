import click


def make_cli(calls, json_conflicts=("yaml",), yaml_conflicts=()):
    @click.command()
    @click.option("--json", "-j", "as_json", is_flag=True, conflicts_with=list(json_conflicts))
    @click.option("--yaml", is_flag=True, envvar="APP_YAML", conflicts_with=list(yaml_conflicts))
    @click.option("--csv", is_flag=True)
    def cli(as_json, yaml, csv):
        calls.append((as_json, yaml, csv))
        click.echo("ran")

    return cli


def test_using_both_is_a_usage_error(runner):
    calls = []
    result = runner.invoke(make_cli(calls), ["--json", "--yaml"])
    assert result.exit_code == 2
    assert "Error: Option '--json' cannot be used together with option '--yaml'." in result.output
    assert calls == []


def test_conflict_is_symmetric_and_named_in_declaration_order(runner):
    # Only --json declares the conflict and the user writes --yaml first.
    result = runner.invoke(make_cli([]), ["--yaml", "-j"])
    assert result.exit_code == 2
    assert "Option '--json' cannot be used together with option '--yaml'." in result.output


def test_conflict_declared_on_the_later_option(runner):
    result = runner.invoke(make_cli([], json_conflicts=(), yaml_conflicts=("as_json",)), ["--json", "--yaml"])
    assert result.exit_code == 2
    assert "Option '--json' cannot be used together with option '--yaml'." in result.output


def test_each_option_alone_is_fine(runner):
    for args in (["--json"], ["--yaml"], []):
        calls = []
        result = runner.invoke(make_cli(calls), args)
        assert result.exit_code == 0, result.output
        assert calls and result.output == "ran\n"


def test_only_declared_pairs_conflict(runner):
    cli = make_cli([], json_conflicts=("yaml", "csv"))
    assert runner.invoke(cli, ["--yaml", "--csv"]).exit_code == 0
    result = runner.invoke(cli, ["--json", "--csv"])
    assert result.exit_code == 2
    assert "Option '--json' cannot be used together with option '--csv'." in result.output


def test_environment_variable_counts_as_used(runner):
    result = runner.invoke(make_cli([]), ["--json"], env={"APP_YAML": "1"})
    assert result.exit_code == 2
    assert "cannot be used together" in result.output


def test_defaults_and_default_map_do_not_count(runner):
    @click.command(context_settings={"default_map": {"mode": "fast"}})
    @click.option("--level", default=3, conflicts_with=["mode", "raw"])
    @click.option("--mode")
    @click.option("--raw", is_flag=True)
    def cli(level, mode, raw):
        click.echo(f"{level} {mode} {raw}")

    result = runner.invoke(cli, ["--raw"])
    assert result.exit_code == 0, result.output
    assert result.output == "3 fast True\n"
    result = runner.invoke(cli, ["--level", "5"])
    assert result.exit_code == 0, result.output


def test_flag_used_with_false_value_still_counts(runner):
    @click.command()
    @click.option("--color/--no-color", default=True, conflicts_with=["plain"])
    @click.option("--plain", is_flag=True)
    def cli(color, plain):
        click.echo("ran")

    result = runner.invoke(cli, ["--no-color", "--plain"])
    assert result.exit_code == 2
    assert "Option '--color' cannot be used together with option '--plain'." in result.output


def test_first_conflicting_pair_is_reported(runner):
    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=["c"])
    @click.option("--b", is_flag=True, conflicts_with=["c"])
    @click.option("--c", is_flag=True)
    def cli(a, b, c):
        pass

    result = runner.invoke(cli, ["--c", "--b", "--a"])
    assert result.exit_code == 2
    assert "Option '--a' cannot be used together with option '--c'." in result.output


def test_attribute_and_unknown_names():
    assert click.Option(["--x"]).conflicts_with == ()
    opt = click.Option(["--x"], conflicts_with=["y", "z"])
    assert opt.conflicts_with == ("y", "z")
    assert isinstance(opt.conflicts_with, tuple)


def test_unknown_names_are_ignored(runner):
    @click.command()
    @click.option("--x", is_flag=True, conflicts_with=["does_not_exist"])
    def cli(x):
        click.echo("ok")

    result = runner.invoke(cli, ["--x"])
    assert result.exit_code == 0
    assert result.output == "ok\n"


def test_resilient_parsing_skips_the_check():
    cli = make_cli([])
    ctx = cli.make_context("cli", ["--json", "--yaml"], resilient_parsing=True)
    assert ctx.params["as_json"] is True and ctx.params["yaml"] is True
