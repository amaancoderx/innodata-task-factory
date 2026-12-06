# Declare options that cannot be used together

Let an option declare other parameters it is mutually exclusive with, enforced symmetrically
only when both were explicitly given on the command line or through environment variables,
never because of defaults, and reported as a usage error before the callback runs.

- Repository: pallets/click @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (8.5.1)
- Variation axis: `param-interaction` (new-feature)
- fail_to_pass: 12 hidden feature tests, pass_to_pass: 2434 existing tests
- Mutation score of the feature tests: 9/9
