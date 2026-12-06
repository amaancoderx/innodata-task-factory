# Add a Duration parameter type that parses human time spans

Introduce a parameter type that turns compact time spans like 90s, 1h30m or 2d into
datetime.timedelta objects, with optional inclusive lower and upper bounds and precise
rejection of malformed spans such as repeated or out-of-order units.

- Repository: pallets/click @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (8.5.1)
- Variation axis: `new-type` (new-feature)
- fail_to_pass: 29 hidden feature tests, pass_to_pass: 2434 existing tests
- Mutation score of the feature tests: 15/16
