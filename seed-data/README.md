# Seed data

Deterministic data for the local stacks, the backend pytest run and the frontend
e2e run. One file per entity, all plain JSON arrays.

Loaded by one management command, which the backend entrypoint runs whenever
`PRODUCTION` is not `True`:

```bash
python manage.py seed_dev_data
```

It is idempotent — re-running changes nothing — and refuses to run against
`PRODUCTION=True` without `--allow-production`.

The directory is resolved from `settings.SEED_DATA_DIR`, which defaults to
`<repo>/seed-data` and is overridable with the `SEED_DATA_DIR` env var. The
compose files bind-mount it into the backend container.

## Files

| File | Fields |
|---|---|
| `users.json` | `username`, `email`, `password`, `is_staff` (also superuser), `recieves_newsletter` |
| `jokes.json` | `text` (unique), `created_by` (a seeded `username`), `weight` |
| `jokes-of-the-day.json` | `text` (a seeded joke), `days_ago`, `picture_file` (under `assets/joke-pictures/`, or `null`), `shareable_file` (under `assets/shareable-images/`, or `null`) |
| `newsletter-recievers.json` | `email`, `is_active`, fixed `activation_token` and `unsubscribe_token` |

The user called `admin` is shown as `jomi` by the API, like in production.
