# Operations guide

## Acceptance walkthrough

1. Register `.` to index the bundled demo fixture.
2. Search for password authentication and inspect the returned snippets.
3. Open a citation in the source viewer. Explore possible call edges in the graph tab.
4. Set REPO_ROOT to your own trusted repositories and re-index after editing. Remove an index without deleting its source files.

## Troubleshooting

- Confirm port 8200 is free before starting. Use `lsof -i :8200` on macOS.
- Check server logs and the browser Network panel for unsuccessful API calls.
- Restart with a fresh test data directory when reproducing persistence tests. Never delete production data to troubleshoot.
- Run `./scripts/check.sh` after modifying source.
- Use the README to configure external dependencies and benchmark commands.

## Deployment boundary

Bind to loopback for local development. Before public deployment implement authentication, TLS, appropriate authorization, rate limits, observability, secret rotation and retention policies. External integrations require independent verification.
