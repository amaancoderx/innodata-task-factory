# Suggest the closest valid choice when a Choice value is mistyped

Change the invalid-choice error so that a typo is answered with the nearest accepted spelling,
or up to three candidates, computed on normalised values so case-insensitive choices work, with
a switch to turn hints off for secret or very large choice sets.

- Repository: pallets/click @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (8.5.1)
- Variation axis: `error-behaviour` (behaviour-change)
- fail_to_pass: 9 hidden feature tests, pass_to_pass: 2434 existing tests
- Mutation score of the feature tests: 9/10
