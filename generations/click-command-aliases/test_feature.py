import pytest

import click


def make_cli():
    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = []

    @cli.command(aliases=["ls", "l"])
    @click.option("--all", "show_all", is_flag=True)
    @click.pass_context
    def list(ctx, show_all):
        """Show all items."""
        click.echo(f"list all={show_all} via={ctx.parent.invoked_subcommand} info={ctx.info_name}")

    @cli.command()
    @click.argument("item")
    def show(item):
        """Show one item."""
        click.echo(f"show {item}")

    return cli


def test_alias_invokes_the_command_with_its_arguments(runner):
    result = runner.invoke(make_cli(), ["ls", "--all"])
    assert result.exit_code == 0, result.output
    assert result.output == "list all=True via=list info=list\n"


def test_every_alias_and_the_name_work(runner):
    for name in ("list", "ls", "l"):
        result = runner.invoke(make_cli(), [name])
        assert result.exit_code == 0, result.output
        assert result.output == "list all=False via=list info=list\n"


def test_usage_errors_show_the_canonical_name(runner):
    result = runner.invoke(make_cli(), ["ls", "--bogus"])
    assert result.exit_code == 2
    assert "Usage: cli list [OPTIONS]" in result.output
    assert "cli ls" not in result.output


def test_unknown_name_still_fails(runner):
    result = runner.invoke(make_cli(), ["lst"])
    assert result.exit_code == 2
    assert "No such command 'lst'" in result.output


def test_get_command_and_resolve_command():
    cli = make_cli()
    ctx = click.Context(cli, info_name="cli")
    assert cli.get_command(ctx, "ls") is cli.commands["list"]
    assert cli.get_command(ctx, "nope") is None
    name, cmd, rest = cli.resolve_command(ctx, ["l", "--all"])
    assert name == "list"
    assert cmd is cli.commands["list"]
    assert rest == ["--all"]


def test_help_lists_aliases_next_to_the_name(runner):
    result = runner.invoke(make_cli(), ["--help"])
    assert result.exit_code == 0
    lines = result.output.splitlines()
    commands = lines[lines.index("Commands:") + 1 :]
    assert commands[0].split("  ")[1] == "list (ls, l)"
    assert commands[0].rstrip().endswith("Show all items.")
    assert commands[1].split()[0:2] == ["show", "Show"]
    assert len(commands) == 2


def test_aliases_attribute_defaults_to_empty_tuple():
    assert click.Command("x").aliases == ()
    cmd = click.Command("x", aliases=["y", "z"])
    assert cmd.aliases == ("y", "z")
    assert isinstance(cmd.aliases, tuple)


def test_alias_colliding_with_command_name_is_rejected():
    cli = click.Group("cli")
    cli.add_command(click.Command("ls"))
    with pytest.raises(ValueError, match="Alias 'ls' of command 'list' is already used by command 'ls'."):
        cli.add_command(click.Command("list", aliases=["ls"]))
    assert "list" not in cli.commands


def test_alias_colliding_with_another_alias_is_rejected():
    cli = click.Group("cli")
    cli.add_command(click.Command("remove", aliases=["rm"]))
    with pytest.raises(ValueError, match="Alias 'rm' of command 'rmdir' is already used by command 'remove'."):
        cli.add_command(click.Command("rmdir", aliases=["rm"]))


def test_replacing_a_command_under_its_own_name_is_allowed():
    cli = click.Group("cli")
    cli.add_command(click.Command("remove", aliases=["rm"]))
    replacement = click.Command("remove", aliases=["rm", "del"])
    cli.add_command(replacement)
    ctx = click.Context(cli)
    assert cli.get_command(ctx, "del") is replacement


def test_aliases_work_in_chained_groups(runner):
    @click.group(chain=True)
    def cli():
        pass

    @cli.command(aliases=["b"])
    def build():
        click.echo("build")

    @cli.command(aliases=["t"])
    @click.pass_context
    def test(ctx):
        click.echo(f"test as {ctx.info_name}")

    result = runner.invoke(cli, ["b", "t"])
    assert result.exit_code == 0, result.output
    assert result.output == "build\ntest as test\n"
