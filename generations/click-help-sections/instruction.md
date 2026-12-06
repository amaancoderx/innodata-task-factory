# Group options under named sections in `--help`

Commands with many options produce one long, flat `Options:` list. Let authors organise options
into named sections.

## Public API

`click.Option` (and therefore `@click.option`) accepts a new keyword argument
`help_group: str | None = None`, stored in the attribute `Option.help_group` (`None` when not
given).

## Help rendering

`Command.format_options()` changes as follows:

1. Options whose `help_group` is `None` (including the automatic `--help` option) are written
   exactly as today, in a section titled `Options`.
2. Every distinct `help_group` value gets its own section whose heading is that value
   followed by a colon, for example `help_group="Output"` renders a heading line `Output:`.
3. The `Options` section (if it has any rows) comes first. The named sections follow in the
   order in which each group name **first appears** among the command's parameters. Within a
   section, options keep their declaration order.
4. Each section is a separate definition list, so its columns are aligned independently.
5. A section is only written when it has at least one row: if all options of a group are
   hidden, the group's heading does not appear, and if every option belongs to a group and the
   help option is disabled, there is no `Options:` heading.
6. Arguments are not affected (`Argument` has no `help_group`).
7. For a `click.Group`, all option sections come before the `Commands:` section.

Example:

```python
@click.command()
@click.option("--verbose", is_flag=True, help="Talk more.")
@click.option("--out", help_group="Output", help="Where to write.")
@click.option("--host", help_group="Connection", help="Server host.")
@click.option("--fmt", help_group="Output", help="Output format.")
def cli(verbose, out, host, fmt): ...
```

renders

```
Options:
  --verbose  Talk more.
  --help     Show this message and exit.

Output:
  --out TEXT  Where to write.
  --fmt TEXT  Output format.

Connection:
  --host TEXT  Server host.
```

## Constraints

- Help output of commands that use no `help_group` must not change at all.
- `to_info_dict()` output is unchanged.
