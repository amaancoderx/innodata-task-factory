# Add a `Duration` parameter type

Command-line tools often take time spans such as `--timeout 90s` or `--retain 2w`. Click has no
built-in type for this, so every project writes its own parser. Add one to Click.

## Public API

Add a new parameter type class `Duration` to `click.types` and export it from the top-level
package, so both `click.Duration` and `click.types.Duration` refer to the same class.

```python
click.Duration(min: datetime.timedelta | None = None, max: datetime.timedelta | None = None)
```

- `name` is `"duration"`.
- `repr(click.Duration())` is `"DURATION"`.
- In `--help` output an option using this type shows the metavar `DURATION`
  (for example `--wait DURATION`).
- `convert()` returns a `datetime.timedelta`.

## Accepted input

A duration is one or more components written together with no spaces, each component being a
non-negative number (an integer or a decimal such as `1.5`) immediately followed by a unit:

| unit | meaning      |
|------|--------------|
| `w`  | weeks        |
| `d`  | days         |
| `h`  | hours        |
| `m`  | minutes      |
| `s`  | seconds      |
| `ms` | milliseconds |

Rules:

1. Units are case-insensitive (`1H5M` equals `1h5m`). Leading and trailing whitespace around
   the whole value is ignored.
2. Components must appear from the largest unit to the smallest (`1h30m` is valid, `30m1h` is
   not), and each unit may appear at most once (`1h1h` is not valid).
3. A bare number with no unit is a number of seconds (`45` means 45 seconds; `1.5` means 1.5
   seconds).
4. The components are added together: `1w2d` is 9 days, `1.5h` is 90 minutes, `250ms` is
   250 milliseconds, `0s` is a zero duration.
5. Anything else is invalid: empty strings, unknown units (`10x`), a unit without a number
   (`h`), negative numbers (`-5s`) and spaces inside the value (`1 h`).
6. If the value passed to `convert()` is already a `datetime.timedelta` (for example an
   option default), it is accepted as is (bounds still apply).

## Errors

Invalid input fails through the type's normal `fail()` mechanism (so the command exits with
usage error code 2) and the message must contain:

```
'<value>' is not a valid duration.
```

followed by a short hint (wording of the hint is up to you), where `'<value>'` is the `repr` of
the value that was given.

## Bounds

`min` and `max` are inclusive bounds. A duration equal to a bound is accepted.

- Below `min`, fail with a message containing `is shorter than the minimum of <min>.`
- Above `max`, fail with a message containing `is longer than the maximum of <max>.`

where `<min>` / `<max>` is `str()` of the bound timedelta (for example `0:00:10`).

## Constraints

- Do not change the behaviour of any existing type or any existing test.
- Standard library only.
