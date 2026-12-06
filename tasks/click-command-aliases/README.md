# Give subcommands aliases that a group resolves to the canonical command

Allow a subcommand to be registered with alternative short names. A group dispatches an alias
to its canonical command, reports the canonical name to the parent context, lists aliases next
to the command in help, and refuses alias collisions at registration time.

- Repository: pallets/click @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (8.5.1)
- Variation axis: `command-dispatch` (new-feature)
- fail_to_pass: 11 hidden feature tests, pass_to_pass: 2434 existing tests
- Mutation score of the feature tests: 15/16
