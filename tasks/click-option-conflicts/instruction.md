# Let options declare which other options they conflict with

Many tools have options that make no sense together, such as `--json` and `--yaml` output
modes. Today every Click user writes the same callback boilerplate to reject such
combinations. Add first-class support for it.

## Public API

`click.Option` (and therefore `@click.option`) accepts a new keyword argument:

```python
conflicts_with: collections.abc.Sequence[str] | None = None
```

- The values are parameter **names** (the Python identifier Click derives for a parameter,
  for example `yaml` for `--yaml` or `out_file` for `--out-file`), not option strings.
- The option stores them as a tuple in the attribute `Option.conflicts_with`. When the
  argument is not given, the attribute is an empty tuple `()`.
- Names that do not match any parameter of the command are ignored.

## Behaviour

1. A conflict is **symmetric**: if `--json` declares `conflicts_with=["yaml"]`, using `--json`
   and `--yaml` together is an error no matter which of the two declares the conflict and in
   which order they appear on the command line.
2. An option only counts as *used* when its value came from the command line or from an
   environment variable (`click.core.ParameterSource.COMMANDLINE` or `ENVIRONMENT`). Values
   from defaults, `default_map` or prompts never trigger a conflict. A used flag counts even
   if its value is `False` (for example `--no-color`).
3. Conflicts are only between the pairs that were declared. If `--json` conflicts with both
   `yaml` and `csv`, then `--yaml --csv` together is still allowed.
4. The check runs after all parameters of the command were parsed and before the command
   callback is invoked, so the callback never runs when there is a conflict. It is skipped
   during resilient parsing (shell completion).
5. On a conflict, raise `click.UsageError` (exit code 2) with exactly this message:

   ```
   Option '<first>' cannot be used together with option '<second>'.
   ```

   `<first>` and `<second>` are the first option string each option was declared with
   (for `@click.option("--json", "-j")` that is `--json`). The two options are named in the
   order they are declared on the command. If several conflicts exist, report the first
   conflicting pair in declaration order.

## Example

```python
@click.command()
@click.option("--json", "as_json", is_flag=True, conflicts_with=["yaml"])
@click.option("--yaml", is_flag=True)
def cli(as_json, yaml): ...
```

`cli --yaml --json` exits with code 2 and prints
`Error: Option '--json' cannot be used together with option '--yaml'.`

## Constraints

- Do not change any existing behaviour, help output or `to_info_dict()` output.
