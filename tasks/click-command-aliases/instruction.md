# Support aliases for subcommands

Users of tools like `git` or `kubectl` expect short aliases (`ls` for `list`, `rm` for
`remove`). Click only supports this through a custom `Group` subclass. Add built-in support.

## Public API

`click.Command` accepts a new keyword argument:

```python
aliases: collections.abc.Sequence[str] | None = None
```

It is stored as a tuple in `Command.aliases` (an empty tuple `()` when not given). Because the
`@click.command()` / `@group.command()` decorators forward extra keyword arguments to the
command class, `@cli.command(aliases=["ls", "l"])` must work.

## Resolution

For `click.Group`:

1. `Group.get_command(ctx, name)` first looks up `name` as a registered command name, exactly
   as today. If there is no such command, it returns the registered command that lists `name`
   in its `aliases`, or `None`.
2. Invoking a group with an alias runs the aliased command with the remaining arguments.
3. When a command is reached through an alias, the group reports the **canonical** name (the
   name the command is registered under): `Group.resolve_command()` returns the canonical
   name, so `ctx.invoked_subcommand` is the canonical name and the subcommand's context
   `info_name` is the canonical name (usage lines and error messages show
   `Usage: cli list ...`, not `cli ls ...`).
4. Unknown names still fail with the existing `No such command` error.
5. Aliases work in chained groups (`chain=True`) as well.

## Registration rules

`Group.add_command(cmd, name=None)` must raise `ValueError` when one of `cmd.aliases` is equal
to the registered name or to one of the aliases of a *different* command already in the group.
The error message must contain:

```
Alias '<alias>' of command '<name>' is already used by command '<other>'.
```

where `<name>` is the name `cmd` is being registered under and `<other>` the registered name
of the command that already uses it. Re-registering a command under its own existing name
(replacing it) is still allowed.

## Help output

In the `Commands:` section of a group's `--help`, a command with aliases is shown as its name
followed by the aliases in parentheses, in declaration order, separated by `, `:

```
Commands:
  list (ls, l)  Show all items.
  show          Show one item.
```

Aliases are not listed as separate rows. Commands without aliases render exactly as before.

## Constraints

- Shell completion and `to_info_dict()` output are unchanged.
- Do not change any existing behaviour for commands without aliases.
