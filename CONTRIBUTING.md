# Contributing

Use small, auditable changes.

Before opening a PR:

```bash
make quality
```

Every new agent, tool, API endpoint, or workflow transition must include:

- typed input/output schema,
- policy check,
- failure behavior,
- audit event,
- unit test,
- documentation update.
