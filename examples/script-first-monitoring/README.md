# Script-first monitoring

Use code to check for changes. Reserve model calls for exceptions that call for
judgment. These standalone Python 3.11+ examples require no dependencies, model,
token, or account. They do not install updates or start background jobs.

## Compare public release metadata

From this directory:

    python -B release_scan.py
    python -B -m unittest -v

The scan returns JSON with a baseline, updates, errors, and apparent feed
regressions. For a follow-up scan, save just the first report's baseline object
as baseline.json, then run:

    python -B release_scan.py --baseline baseline.json

Only successful, non-regressing observations can replace a prior version in the
proposed baseline. An unavailable feed is not a clean bill of health:
`needs_review` is true for feed errors, updates or regressions. Feed errors
preserve the last successful baseline; they never become current observations.
The script
reads only the fixed public npm and GitHub release feeds in the source; it does
not make private provider calls. A public upstream version does not confirm local
installation, compatibility, or model access.

## Notify only about new exceptions

    from exception_gate import plan

    first = plan([], ["build-queue-stuck"])
    assert first.events == ("build-queue-stuck",)
    retry = plan(first.active, ["build-queue-stuck"])
    assert retry.events == ()

Pass None when the source cannot provide a complete observation. The gate emits
a source-unavailable signal once and preserves known active incidents. A
complete empty observation clears them and allows a future reopening. Connect
send and state storage yourself. Use a durable event key if a send might succeed
before the new state can be committed. The examples do not provide exactly-once
delivery, safe upgrades, or a production monitoring service.

The repository's MIT license applies to these examples.