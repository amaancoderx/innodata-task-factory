# Suggest close matches for an invalid `Choice` value

When a user mistypes a subcommand or an option name, Click already answers with
"Did you mean ...?". A mistyped `click.Choice` value gets no such help:

```
Error: Invalid value for '--color': 'gren' is not one of 'red', 'green', 'blue'.
```

Change `click.Choice` so the error suggests the closest valid choices.

## Public API

`click.Choice` accepts a new keyword argument `suggest: bool = True`, stored in the attribute
`Choice.suggest`. With `suggest=False` the error message is exactly what it is today.

## Behaviour

The message produced by `Choice.get_invalid_choice_message(value, ctx)` keeps its current
first sentence unchanged, and when suggestions are enabled appends hints:

1. Candidates are found with `difflib.get_close_matches(word, possibilities, n=3, cutoff=0.6)`
   where `word` is the invalid value normalised with `Choice.normalize_choice(value, ctx)` and
   `possibilities` are the normalised choices (the same strings the message already lists).
   This makes suggestions respect `case_sensitive=False` and `token_normalize_func`.
2. Exactly one candidate: append a space and `Did you mean '<choice>'?`
3. Two or three candidates: append a space and `(Possible choices: '<a>', '<b>')`, the
   candidates in the order `get_close_matches` returns them, each in `repr` form, joined with
   `, `.
4. No candidate: nothing is appended.

Example:

```
Error: Invalid value for '--color': 'gren' is not one of 'red', 'green', 'blue'. Did you mean 'green'?
```

With a single choice the first sentence keeps its singular form:
`'gren' is not 'green'. Did you mean 'green'?`

This applies to options and arguments alike.

## Constraints

- `to_info_dict()` output of `Choice` is unchanged.
- Existing tests that assert the exact old message for a value that now has a close match are
  expected to change; all other existing behaviour must stay the same.
