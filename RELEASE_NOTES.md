# Release Notes

## Version 0.80.0 (14.12.2026)

### Added
- **`--no-anonymize-companies` keeps real company names after a restore.** With
  `--anonymize`, company partners (`is_company = true`) used to be renamed like everyone
  else, so a test system lost the customer and vendor names its users test against.
  The new switch (`odoodev db restore --anonymize --no-anonymize-companies`; playbook
  `anonymize-companies: false` in `db.restore`, `anonymize_companies: false` in
  `server.restore`) leaves only those partners untouched. Natural persons,
  `res_partner_bank`, `hr_employee` and `crm_lead` are anonymized as before. The default
  stays on: without the switch nothing changes.

### Fixed
- **A dump from a newer pg_dump no longer reports a SQL error for `transaction_timeout`.**
  pg_dump 17 and later writes `SET transaction_timeout = 0;` into the dump header; a
  PostgreSQL 16 or older target rejects it with `unrecognized configuration parameter`
  and psql carries on. The restore was complete, but `server.restore` reported
  "1 SQL error(s) during the restore" and made a clean run look broken. That one line is
  now logged as a harmless note; every other SQL error is reported as before.

## Version 0.79.2 (05.12.2026)

### Changed
- Baselines follow the base images of 05.12.2026: Pillow 12.3.0 -> 13.0.0 (v16, v18,
  v19; 43 advisories, 5 critical), pypdf 6.19.0 -> 6.21.4 (v18, v19; 18 DoS
  advisories), oauthlib 4.0.0 -> 4.0.1 (v16, v18, v19; GHSA-3jp2-3mrg-2vxc) and
  `deepl<2` (v16, v18): deepl 2.0.0 removed `deepl.Translator`, which the DeepL
  translation modules use. A local environment picks the new pins up at the next
  `odoodev start` or `odoodev venv setup`.

## Version 0.79.1 (04.12.2026)

### Changed
- Typing only, no change in behaviour: the second type checker `ty` passes without findings.
  `pg_exec_container` declares `Generator[None]`, the questionary checkbox symbols are set
  through `setattr`, an unreachable `None` case in the dump check raises `RuntimeError`
  instead of relying on a mypy suppression, and the import of the optional
  `odoorpc_toolbox` (extra `[rpc]`) is marked as optional for `ty`.

## Version 0.79.0 (04.12.2026)

### Added
- **`odoodev start ... -u all` now counts as an update for `db list`.** Until now only
  `odoodev db update` wrote the update state, so a database updated through
  `odoodev start 19 --tui --dev -d <db> -u all` stayed `(stale: never updated)` in `db list` and was
  picked up again by `db update --stale`. The server keeps running after the update, so `start`
  reads Odoo's log instead of waiting for an exit code: the update is over at the
  `Registry loaded in …` line of the target database, and it is recorded when no ERROR or CRITICAL
  line appeared since the start of that load cycle (warnings are fine, the same rule as
  `db update`). The repository heads are taken when the cycle starts, so a file edited while the
  update runs leaves the database stale. TUI and plain mode both report the outcome
  (recorded / not recorded and why).
  - Only a full `-u all` counts (also inside a list such as `-u base,all`); `-u some_module` does
    not. The last `-d`/`-u` wins, as in Odoo, so a TUI restart with another database or a module
    update records the right thing — or nothing.
  - A `--dev=reload` hot reload re-runs `-u all` and is recorded again.
  - Plain mode (without `--tui`) now pipes Odoo's output through odoodev when `-u all` is given;
    colours are kept via `ODOO_PY_COLORS`. Without `-u all` nothing changes.

## Version 0.78.4 (24.11.2026)

### Changed
- **Baselines v16, v18 and v19 match the online images.** The pinned packages now equal the
  `prepare-odoo16`, `prepare-18` and `prepare-19` base images that production servers run on
  (state 24.11.2026), so a local environment behaves like the server:
  - v16: **Werkzeug 2.3.8** (was 3.0.6 — Odoo 16 imports the URL API that Werkzeug 3.0 removed;
    the local tree only ran on 3.0.x through its monkeypatch), Babel 2.9.1, oauthlib 4.0.0,
    urllib3 2.8.0, and `setuptools<82` (Odoo 16 imports `pkg_resources`).
  - v18: pandas 2.2.3 (was unpinned and resolved to pandas 3), pypdf 6.19.0, oauthlib 4.0.0,
    urllib3 2.8.0; new: beautifulsoup4 4.15.0, boto3, typst, markdownify.
  - v19: Babel 2.16.0, beautifulsoup4 4.15.0, pypdf 6.19.0, oauthlib 4.0.0, urllib3 2.8.0;
    new: typst, markdownify.

  Kept on purpose: `psycopg2-binary` instead of `psycopg2` on macOS, and the development-only
  `websocket-client` and `watchdog`. The online images run Python 3.12.16 (v16) and 3.13.18
  (v18/v19); pin that in the environment's `.python-version` and run `odoodev venv setup --force`.

## Version 0.78.3 (24.11.2026)

### Changed
- **Baselines v16, v18, v19 and v20 require eq-chatbot-core 4.3.2 or newer** (was 4.0.1). 4.3.2
  closes a DNS-rebinding gap in the SSRF transports (the connect now goes to the address that
  passed the check) and hardens the fence of `wrap_external_content()`. It raises its own
  dependency floors (openai 3.58, anthropic 1.17, httpx2 2.16.2, pydantic 2.14.4, click 8.5.1,
  qdrant-client 1.20 via `[rag]`); none of them conflicts with a pin in the baselines. Run
  `odoodev requirements sync` and reinstall to pick it up in an existing environment.

## Version 0.78.2 (23.11.2026)

### Fixed
- **`server.install` / `server.uninstall` no longer fail while a scheduled action is running.**
  Odoo 16-19 refuses module operations with "Odoo is currently processing a scheduled action"
  when `ir_cron` is locked. After `server.rebuild` the module cron jobs are due at once, so the
  container's cron thread often held that lock exactly when the install started; a minute later
  the same install worked. The generated shell script now probes `SELECT 1 FROM ir_cron FOR UPDATE
  NOWAIT` (language-independent, every probe ends with a rollback so it never holds the lock into
  the install), waits and polls every 10 s for up to 600 s, and retries the whole call up to 3
  times if the lock is lost between probe and call. If the wait times out, the step fails with a
  reason naming the `ir_cron` lock (in the existing `errors` detail). The wait is reported as
  progress.

## Version 0.78.1 (23.11.2026)

### Fixed
- **`server.install` / `server.uninstall` name the reason when a module fails.** Until now the
  step only said "install failed for: <module>"; the exception went to the stderr of
  `odoo-bin shell` and was lost, so a one-off failure could not be diagnosed afterwards. The
  shell report now carries a new key `errors` (one entry per failed module: exception type,
  message and the last 15 lines of the traceback), and the step error message appends it
  (capped at 4000 characters). The existing report keys are unchanged; a report without
  `errors` behaves as before.

### Changed
- **`AGENTS.md` removed.** The project is worked on with Claude Code only; `CLAUDE.md` is the
  single source of project instructions and says so.

## Version 0.78.0 (20.11.2026)

### Added
- **Playbook step `server.install`: install modules on a customer-server target.** The counterpart
  of `server.uninstall`, built the same way: it waits until the target's Odoo container is healthy,
  then installs the modules like the Apps menu does (`button_immediate_install`, dependencies
  included) in an `odoo-bin shell --no-http` next to the serving process. A module that is already
  installed is skipped and reported. A module the database does not know yet triggers an update of
  the module list (`update_list()`) first, so modules newly present in the addons path are found;
  if it is still unknown the step fails and names it - nothing is installed in that case. Afterwards
  the database is checked: every requested module must be `installed`, otherwise the step fails
  listing module and state. The container is restarted by default (`restart: false` to skip). An
  empty `modules` list is a successful no-op.

## Version 0.77.4 (17.11.2026)

### Fixed
- **`export modules --scope no-enterprise` also works on a Community database.** 0.77.3 found
  the modules that depend on an Enterprise module through the licence `OEEL-1` of the module
  they depend on. A Community database does not have the Enterprise repository on its addons
  path, so it holds no record for those modules at all - `eq_datev_export` and four other
  modules stayed in the list of such a database. A dependency the database has no record for
  now counts like an Enterprise module; the module cannot be installed there either way.

## Version 0.77.3 (17.11.2026)

### Fixed
- **`export modules --scope no-enterprise` (and the TUI scope "all without Enterprise") no longer
  lets Enterprise modules back in through dependencies.** The scope only filtered on the licence
  `OEEL-1`. A module under another licence that depends on an Enterprise module stayed in the
  list - own, customer and partner modules, and the few modules of the Enterprise repository
  whose manifest carries no `OEEL-1` (e.g. `account_online_payment`, `ai_fields`). Resolving the
  dependencies of such a list in the Releasemanager then added the Enterprise modules again.
  The export now also drops every module that depends on an Enterprise module, directly or
  transitively, names them in a warning and returns them as `skipped_enterprise_dependents` in
  the `--json` result (additive key). Both paths (`odoo-bin shell` and XML-RPC) behave the same.

## Version 0.77.2 (16.11.2026)

### Fixed
- **`server.restore` hands the restored filestore to the user the Odoo image really runs as.**
  The default was a fixed 1000:1000, but the ownERP images have run Odoo as UID/GID 8069 since
  07.10.2026: the restored attachments were readable, new ones could not be written next to them.
  Without `chown_uid`/`chown_gid` the step now takes the owner of `data_dir`, then of
  `data_dir/filestore` (a root owner is skipped), and falls back to 8069:8069. Servers with an
  older image keep their 1000 through their data directory. `chown_uid` alone also sets the gid.
  The step reports the owner it chose and where it came from, and returns it as
  `filestore_owner`. `chown_uid`/`chown_gid` are now listed in the step schema.

## Version 0.77.1 (11.11.2026)

### Changed
- **The dump check before a restore no longer accepts `\connect`.** Only `pg_dump -C` and
  `pg_dumpall` write that command, and it would steer the restore into a different database
  than the one being restored. Plain `pg_dump <db>` dumps - what odoodev, Odoo's database
  manager and the server backup script produce - do not contain it. `\restrict` and
  `\unrestrict` remain accepted.
- **The dump check also refuses SQL that runs code on the database server.** psql commands
  were only one way in: `COPY ... FROM PROGRAM` and `COPY ... TO PROGRAM` (also inside function
  bodies), top-level `DO` blocks, `ALTER SYSTEM` and functions in an untrusted language (C,
  internal, plpython, plperlu, pltclu, plsh) are refused with the line number. None of them
  occurs in a pg_dump of an Odoo database. `--allow-psql-meta` / `allow_psql_meta: true` still
  lets a trusted backup through. This is a filter for the known shortcuts, not a sandbox: SQL
  restored by a database superuser is code, and dynamic SQL built inside a function body cannot
  be recognised by scanning. Restore a backup of unknown origin on a throw-away machine first.
- **The playbook step `docker.up` refuses the placeholder database password**, as
  `odoodev start` and `odoodev docker up` already do. A playbook cannot answer a prompt, so the
  step ends with an error; `allow_default_credentials: true` on the step overrides it.
- mypy 2.4 instead of 1.20, and `odoodev/cli.py` is type-checked as well. Test coverage is now
  measured with branch coverage; the threshold stays at 75 %.

### Fixed
- **7z backups are checked before they are extracted.** 0.77.0 only looked for symlinks pointing
  outside the extraction directory, after the 7z tool had already written its files. The member
  names are now read from the archive listing first; an absolute path, a drive letter or a `..`
  component refuses the archive, as does a listing that cannot be read.

## Version 0.77.0 (11.11.2026)

### Changed
- **The module CSV export no longer asks for an Odoo login.** The TUI export dialog (`x`) had
  two ways to read the module list — XML-RPC with a login, and `odoo-bin shell` as superuser —
  although the shell is always available in the TUI and yields the same CSV. The dialog now asks
  only for the database, the scope and the two catalog options; the export always runs through
  `odoo-bin shell`. The login fields and the checkboxes "Via odoo-bin shell" and "Save
  credentials for future exports" are gone.
- **TUI `a` (update apps list) and `k` (remove non-installed modules) run through
  `odoo-bin shell` directly.** They no longer try the stored XML-RPC login first.
- **`odoodev export modules` uses `odoo-bin shell` by default.** No Odoo login is needed and
  the server need not be running. XML-RPC against a running Odoo is used only on request: the
  new flag `--via-rpc`, or any of `--user`, `--password`, `--host`, `--port`; and automatically,
  with a notice, when this machine has no odoo-bin environment for the version. `--via-shell`
  still exists and forces the shell without a fallback. The `--json` result is unchanged.
- **The dev PostgreSQL container is published on `127.0.0.1` only.** It used to listen on all
  network interfaces, so the database was reachable from the local network with the dev
  password. This applies to Apple Container and to the generated `docker-compose.yml`. Set
  `DB_BIND=0.0.0.0` in the version's `.env` to get the old behaviour. A container that already
  exists keeps its binding until it is created again; the data volume is not touched.
- **`odoodev docker up` refuses the placeholder database password**, as `odoodev start` already
  did. `--allow-default-credentials` overrides it.
- **`rpc.execute` in server playbooks refuses plaintext logins to remote hosts.** A playbook
  with `http://<remote host>` or a bare remote host name now fails with a message. Use an
  `https://` URL, or set `allow_insecure_remote: true` in the `rpc:` section for a trusted LAN.
- Dependency floors raised to the versions developed against (ruff, pytest, pytest-cov, mypy);
  the obsolete `types-click` stub is removed; the lock file is refreshed, which updates dev-only
  packages with known vulnerabilities (aiohttp, idna, msgpack, multidict). mypy now checks the
  TUI package as well, and the coverage threshold is 75 % instead of 55 %.

### Added
- **User management inside the running TUI.** Key `p`, or "Users & passwords…" in the quick
  menu (`m`), opens the user list of the database Odoo is serving — the same view as
  `odoodev db users`: `p` sets a password, `t` disables 2FA. It writes straight to PostgreSQL,
  so no Odoo login is needed. Escape returns to the log.
- **A restore checks the dump before it reaches psql.** psql executes backslash commands it
  reads from a dump (`\! command`, `\o |command`, `\copy … program`), so a manipulated or
  swapped backup could run commands on the restoring machine. `odoodev db restore` and the
  playbook steps `server.restore` and `db.restore` now scan the dump first and refuse it,
  naming the line, if it contains anything pg_dump does not write itself. Dumps made by
  pg_dump or odoodev pass unchanged. For a backup you trust: `--allow-psql-meta`, in a
  playbook `allow_psql_meta: true`.

### Fixed
- **"Save credentials for future exports" never saved anything when "Via odoo-bin shell" was
  ticked** — the option was dropped without a message. The export dialog no longer has either
  option (see above).
- **A failed XML-RPC module update in the TUI (`u`) said nothing.** It fell back to a restart
  silently, so a wrong stored login went unnoticed. The TUI now shows a warning with the cause.
- **`config.yaml` and `.env` kept loose permissions if they already existed.** Mode 0600 was
  only applied to newly created files; both hold the database password. Every write now sets
  0600.
- **A database password containing a backslash was written wrongly into `odoo.conf`** — it was
  read as a regex replacement escape.
- The PostgreSQL password is no longer passed on the container runtime's command line, where
  `ps` showed it; it is handed over through the environment.
- repos.yaml: a repository path that leaves the base directory is skipped with an error, and a
  branch name starting with `-` is refused instead of being read by git as an option.
- 7z backups: extraction fails when an extracted symlink points outside the extraction
  directory.
- The TUI no longer raises at shutdown when a timer fires while the widgets are being removed.

## Version 0.76.1 (03.11.2026)

### Fixed
- **Apple Container: the dev PostgreSQL container gets 4 GB of memory.** The shipped
  `postgresql.conf` sets `shared_buffers = 1GB` (25 % of a 4 GB system), but `container run`
  without `--memory` gives every container 1 GB. PostgreSQL then ran out of memory under load and
  could not even finish crash recovery, so it stopped starting at all, although the data on the
  volume was intact. `odoodev docker up` and `odoodev start` now create the container with
  `--memory 4g`. A container that is already running keeps its old limit until it is created
  again (`odoodev docker up`); the data volume is not touched. `odoodev bench` still runs on the
  runtime default, so its results stay comparable. Docker is unchanged.

## Version 0.76.0 (29.10.2026)

### Added
- **Module CSV export without an Odoo login.** Demo databases deliberately have no admin
  account, so the Releasemanager export (`x` in the TUI, `odoodev export modules`) could not
  authenticate. The new option reads the module list through `odoo-bin shell --no-http` as
  superuser instead of XML-RPC: in the TUI export dialog the checkbox "Via odoo-bin shell (no
  Odoo login needed)", on the CLI `--via-shell`. Same scopes, same filters, same CSV; cleanup and
  apps-list update work too and are committed explicitly (the shell rolls back on exit). The
  server may keep running. The CLI error message of the XML-RPC path now points to `--via-shell`.
- **TUI `a` (update apps list) and `k` (remove non-installed modules) work without a login
  too.** They still try XML-RPC with the stored login first; if the login or the connection fails,
  the same step runs as superuser through `odoo-bin shell` (a notice says so). Only when that
  fails as well is an error shown.

### Changed
- **TUI quick menu: "Back up database" moved up** into the group "Export & backup", right below
  the CSV export. It sat at the very end of the "Server" group and fell below the visible area on
  smaller terminals. The `b` key is unchanged.
- The export dialog's checkboxes are compact (one line each), so the Export button stays visible
  on a 28-line terminal despite the additional option.

## Version 0.75.7 (21.10.2026)

### Added
- **New playbook step `server.uninstall`: uninstall modules on a restored test copy.** It does
  what the Apps menu does: inside the running Odoo container it starts `odoo-bin shell --no-http`
  (as the `odoo` user, script via stdin) and calls `button_immediate_uninstall`, one requested
  module at a time; Odoo takes the dependent modules along. Args: `modules` (required list of
  technical names, only `[a-z0-9_]`), `restart` (default `true`), `timeout` (default 1800),
  `odoo_bin_path`, `config_path`. Place it after `server.rebuild`.
  - Marking modules `state = 'to remove'` by SQL before the rebuild never worked (the rebuild's
    `-u all` writes `installed` back), and SQL plus `server.update-all` ran `odoo-bin -u` next to
    the serving process and ended in `DeadlockDetected` on `ir_module_module`. The step avoids
    both: it waits until the container reports healthy before it starts its own process.
  - The shell prints one result line (modules that were installed, modules actually uninstalled
    including dependents, unknown, already uninstalled, failed); Odoo's log output around it is
    ignored. Afterwards the step asks the database: a requested module still `installed`,
    `to remove` or `to upgrade` fails the step.
  - Nothing to uninstall (already uninstalled, or unknown because the backup predates the
    module) is a successful no-op, so the step can run on every restore.
- `docker_exec()` takes `user` and `timeout`.
- Documented in `usage/run.md`, `usage/playbook.md`, `usage/AGENT.md`; commented example in
  `server-mirror.yaml`.

### Changed
- The healthy-wait of `server.verify` is now a shared helper (`_wait_container_healthy`);
  behaviour unchanged.

## Version 0.75.6 (21.10.2026)

### Fixed
- **`server.restore` no longer fails when the backup directory is read-only.** The step extracted
  the backup next to the archive. A backup directory on a read-only network share could be read
  but not written, so the step stopped with `Read-only file system` after the Odoo container had
  already been stopped. The extraction directory is now the first one that really accepts a new
  directory (probed by creating it, not by `os.access`, which is unreliable on network shares):
  the backup's directory, then the parent of the data directory (same filesystem as the
  filestore, so it is moved into place by renaming), then the system temp directory. The space
  check runs against the directory actually chosen; a directory without room is skipped too, and
  when none works the message names every directory tried and why.
- **A `temp_dir` that cannot be written is reported plainly** (directory and reason) instead of
  as a bare errno string. An explicit `temp_dir` is never replaced by a fallback.

### Added
- **Documented step argument `temp_dir` for `server.restore`** (playbook schema, example
  playbook, usage docs).
- **Preflight:** `odoodev run --dry-run` reports an error when no writable extraction directory
  exists for a `server.restore` step, before any container is stopped.

## Version 0.75.5 (19.10.2026)

### Fixed
- **ZIP and tar.zst backups of large databases no longer fail with "No space left on device".**
  `odoodev db backup -t zip|tar.zst` and the playbook step `db.backup` first write the
  uncompressed `dump.sql` to a staging directory and then bundle it with the filestore. That
  directory used to be created in the system temp directory, which on many Linux machines is a
  RAM-backed tmpfs with a few GB of room — far less than the dump of a large database, while the
  disk chosen with `-o` had plenty of space. The staging directory is now a hidden
  `.odoodev_backup_*` folder inside the output directory and is removed after the run, so dump
  and archive share the disk the user picked. If the dump still fails, odoodev names the staging
  directory and the free space left there.
- **A pre-check warns when the output directory looks too small.** Before dumping, odoodev
  compares database size plus filestore size (+15 %) with the free space in the output
  directory. The database size includes indexes, so the estimate is generous: it only warns,
  the backup still runs.

## Version 0.75.4 (18.10.2026)

### Fixed
- **`odoodev requirements prune` no longer deletes the comments of entries it keeps.** The
  command used to rebuild `requirements.local.txt` from scratch: the template header, then the
  kept pins, each with only its trailing `# ...` comment. A comment written on its own line above
  a kept pin (typically the reason why the pin exists) was lost, even though the pin stayed.
  Prune now edits the file line by line. It removes the redundant entries and the comment block
  directly above each of them (consecutive `#` lines up to the next blank line); everything else,
  including comments above kept pins, the template header and passthrough lines, stays as it was.
  Blank lines that a removal would leave doubled are collapsed.

## Version 0.75.3 (18.10.2026)

### Changed
- **All five baselines (v16–v20) include websocket-client 1.8.0.** Odoo does not list it in its
  own requirements because only the test framework needs it. Without it every HttpCase browser
  test — tours and JS suites — is skipped with "websocket-client module is not installed", and
  the run still ends with "0 failed", so a green test run silently contained no browser test.
  Machines that added the package to `requirements.local.txt` can drop that entry with
  `odoodev requirements prune`.

## Version 0.75.2 (08.10.2026)

### Fixed
- **The source package (sdist) contains only what a build needs.** Hatch does not read
  `MANIFEST.in`; without its own list the sdist packed the whole working directory, including
  planning notes, local tool settings and security scan reports. It now ships the `odoodev`
  package, `usage/AGENT.md`, README, LICENSE, RELEASE_NOTES and `pyproject.toml`. The wheel
  was not affected. 0.75.1 was tagged but not published on PyPI; its changes are part of this
  release.

## Version 0.75.1 (08.10.2026)

### Changed
- **Baselines v16, v18, v19 and v20 require eq-chatbot-core 4.0.1 or newer.** 4.0 no longer
  ships model IDs — every call must name its model — and 4.0.0 was withdrawn from PyPI.
  4.0.1 needs cryptography 50.0.2 or newer, so the pin moves from 50.0.0 to 50.0.2; with the
  old pin the v18 baseline could not be resolved.

## Version 0.75.0 (30.09.2026)

### Added
- **`server.restore` works without root.** On a server operated by an unprivileged account in
  the `docker` group the restore failed at the filestore: the data directory belongs to the
  container's user (uid 1000), so the account could neither write into it nor hand files to
  that uid. The step now notices that it cannot write the filestore directory and does those
  operations — placing the filestore, the swap by renaming, removing the previous state and
  the sessions — through a short-lived root container started from the database container's
  image, without network. As root nothing changes. The result message says when the helper
  was used.

### Fixed
- **A playbook path that may not be read ends in an error message, not a traceback.**
  `odoodev run /root/playbooks/x.yaml` as another user raised `PermissionError` from the
  existence check.

## Version 0.74.0 (30.09.2026)

### Added
- **`odoodev run` shows where a playbook is.** A rebuild of seven minutes used to show one
  line, "Running playbook", and then nothing until it was over. Now every step is announced
  when it starts, with its position and its name (`[2/5] Restore backup into test`), and
  long-running steps report what they are doing:
  - `server.rebuild` passes on every line of the update script as it is printed — release
    fetch, image build, module update, restart.
  - `server.restore` names its phases: extracting, restoring into the staging database,
    moving the filestore, swapping, sanitizing.
  - `server.backup`, `server.update-all` and `server.verify` say what they are waiting for.
  On a terminal the running step is a live line with a spinner and the elapsed time, and what
  the step reported stays above it. Into a pipe or a cron log the same appears as plain lines.
- `--output json` emits two new events: `step_start` (`index`, `total`, `name`, `command`)
  before each step, and `step_progress` (the same fields plus `message`). Not in a dry run.

### Changed
- A step's result carries the **name the playbook gives it**, not the command
  (`[OK] 2/5 Restore backup into test` instead of `[OK] server.restore`). In NDJSON
  `step_done.name` changes accordingly; `command` is unchanged.
- Durations are printed readably: `7m 19s` instead of `439393ms`. NDJSON keeps `duration_ms`.
- `server.rebuild` runs the update script with `PYTHONUNBUFFERED=1` and reads its output line
  by line; stderr is merged into stdout.

## Version 0.73.0 (30.09.2026)

### Added
- **The playbook assistant uses what the server already knows.** On a myodoo-docker server
  `odoodev playbook create` no longer asks for container names, database names and data
  directories by hand:
  - **Instances from `~/docker2update.yaml`.** Source and destination are picked from the
    instances the update routine maintains ("live-odoo — database acme_prod (DB container
    live-db)"). Odoo container, database, DB container, database user and the host path of
    the data directory are taken from that entry; the instance chosen as source is not offered
    as destination. "Another container pair" keeps the manual entry. The version question is
    preselected from the file, and an instance configured for another Odoo version than the
    playbook is named the moment it is picked.
  - **Backup directory from `~/container2backup.yaml`** (`defaults.backup_path` + `docker`) as
    the default for the source backup, the safety backup and the newest-file search — instead
    of a fixed `/opt/backups/docker`.
  - **Existing backups as a list.** "Use an existing backup file" shows the newest archives of
    that directory with date and size; "Another file" keeps the path prompt.
  - **Checked against the server at the end.** After writing the playbook the assistant runs
    the preflight of 0.72.0 on the spot and prints its findings. The playbook is written either
    way; a host that cannot be read yields "no findings" and says what that covers.
  On any other machine nothing changes: without the two files the assistant asks as before.
  The `--answers` mode and the schema are unchanged.

### Changed
- The assistant no longer asks for a "rebuild target". Behind the restore the rebuild is the
  update of the destination; there was nothing to choose, and picking the source there would
  have rebuilt the wrong instance.

## Version 0.72.0 (30.09.2026)

Server playbooks, after the first restore onto a fresh customer server: the restore itself
worked, the instance did not come up, and nothing in the run said so.

### Changed
- **`server.restore` no longer drops the database before the restore has succeeded.** The dump
  is restored into a staging database (`<db>__odoodev_new`), the filestore into
  `filestore/<db>.odoodev_new`, and only a complete restore is renamed into place; the previous
  state is parked as `…_old` for the swap and removed afterwards. A broken archive, a full disk
  or a missing extension used to leave the server with neither the old database nor the new
  one. Consequences: the step needs room for both databases side by side; a leftover
  `<db>__odoodev_old` from an interrupted run stops the next restore, because it may be the
  only copy; `drop: false` now refuses an existing database with a clear message instead of
  failing in `createdb`. Database names may contain `-` and `.`.
- **`server.restore` reads what `psql` reported.** `psql` exits 0 when statements of a dump
  fail, so a restore that ran out of disk space counted as a success. Errors that mean
  incomplete data (disk full, lost connection, truncated or mis-encoded dump) now fail the
  step; every other SQL error is counted and quoted in the step's message. Before the swap the
  restored copy must have installed modules in `ir_module_module`; `check_restored: false`
  allows a non-Odoo dump. `db restore` is unchanged.
- **The module update belongs behind the restore.** `server.rebuild` — the server's own update
  routine `update_docker_odoo.py` — was generated *before* stop and restore, so it updated the
  database about to be replaced and left the restored one on the module state of its backup.
  The assistant and the bundled `server-mirror.yaml` now place it after the restore; it starts
  the container itself, so no `container.start` is generated next to it. `server.update-all`
  (`odoo-bin -u all` inside the running container) stays available as the exception for hosts
  without the update script and is off by default. **Answers files keep their behaviour:**
  `schema_version` 1–3 still put the rebuild first; `schema_version: 4` or
  `recipe.rebuild.position: "after_restore"` selects the new order.
- **`server.rebuild` no longer trusts exit code 0 alone.** The update script reported
  `successful updates 1` while Odoo could not load the database at all — a release whose modules
  were newer than its kernel, so the first import failed. Output carrying `Failed to initialize
  database`, `Failed to load registry` or `Couldn't load module` now fails the step and quotes
  those lines. `trust_exit_code: true` restores the old behaviour.
- `odoodev run` prints what a successful `server.*` step reports (file written, checks passed,
  notes) instead of its name only.

### Added
- **Preflight for server playbooks.** Before the first step of a playbook with `server.restore`
  or `server.rebuild`, the host is held against it: `docker2update.yaml` names another database
  or another `odoo_version` than the playbook, the container is missing there, the image is
  another Odoo major version, the image's kernel is older than the one the backup was taken
  on, an existing database would be replaced without a backup, or nothing updates the restored
  database. Errors stop the run before anything is changed; `--dry-run` runs the same checks
  and exits 1 on an error (it used to list the steps and check nothing); `--no-preflight` skips
  them. What cannot be read — no Docker, no config file, no manifest — yields no finding.
- **`server.verify`** — checks that Odoo really serves the database: the container reports
  healthy, no module is left in `to upgrade`/`to install`/`to remove`, the database's login page
  answers below HTTP 500, and the image's kernel is not older than the backup's.
- **`server.backup` with `safety: true`** — the backup of a restore's destination before it is
  replaced: a no-op when the database does not exist yet, SQL-only when it has no filestore,
  named `…_prerestore_…` and never handed to a `from_backup_step` restore. The assistant offers
  it by default.
- **`server.backup` writes a manifest** (`<file>.manifest`, 0600) naming the kernel the database
  ran on; restore, preflight and `server.verify` compare the destination image against it.
- **`server.restore` checks for pgvector before touching anything**, as `db restore` does since
  0.71.0: a dump that creates the `vector` extension stops the step when the database server
  does not offer it; `without_pgvector: true` restores without the AI tables.

### Fixed
- `server.restore` left `<data_dir>/filestore` owned by root on a server that had no filestore
  yet. The database's own folder was handed to the Odoo user, its parent was not, so Odoo could
  not create the filestore of a second database. The parent is now handed over as well.
- A backup without a filestore was refused only *after* the database had been replaced; the
  check now runs before the first change.

## Version 0.71.0 (29.09.2026)

### Added
- **pgvector for the dev database, opt-in per version.** `PGVECTOR=true` in the version's `.env`
  (the template now carries `PGVECTOR=false`; a missing key means off) makes `docker up` build
  `odoodev-postgres-pgvector:<POSTGRES_VERSION>` once from the bundled
  `odoodev/data/pgvector/Dockerfile` and start PostgreSQL from it — Apple Container via
  `container build`, Docker via `docker build` plus `POSTGRES_IMAGE` for compose. The build sits on
  the same `postgres:<version>` image: on Alpine pgvector 0.8.6 is compiled from source so an
  existing data volume keeps its collations; on Debian tags it installs
  `postgresql-<major>-pgvector` from apt.postgresql.org. Proxy variables are passed as build args.
  Verified on 16.11-alpine, 17.4-alpine and 17.4 with Apple Container.
  Off by default for a reason: Odoo 19 Enterprise's `ai_auto_install` (auto_install, depends only
  on `mail`) installs the AI module `ai` in every new database whenever the server offers the
  `vector` extension.
- **`db restore` checks for pgvector before touching anything.** A dump that creates the `vector`
  extension, restored into a server without pgvector, used to "succeed" with the extension and
  every table with a vector column (`ai_embedding`) silently missing — psql carries on after the
  error. `db restore` now stops, names `PGVECTOR=true` + `docker up`, and asks whether to restore
  without the AI tables (default no). `-y` does not answer that question; `--without-pgvector`
  does.

### Changed
- **`db restore` drops the existing target database after extraction, not before.** A failed
  extraction (wrong 7z password, missing `zstd`) or a stop at the pgvector check now leaves it in
  place.
- The docker-compose template reads `image: ${POSTGRES_IMAGE:-postgres:${POSTGRES_VERSION:-…}}`.
  An existing generated file without `POSTGRES_IMAGE` keeps working unchanged; only
  `PGVECTOR=true` on the Docker runtime needs the new line, and `docker up` prints it.

## Version 0.70.1 (25.09.2026)

### Added
- **`markdown2==2.5.5` in the v20 baseline.** Odoo 20's `mail` renders Markdown attachments with
  it (`addons/mail/controllers/attachment.py`) and only logs `markdown2 is not installed, markdown
  will not be rendered` when it is missing — which a fresh v20 database did on every start. Odoo
  does not list it in its own `requirements.txt`. Verified on CPython 3.14.7.

## Version 0.70.0 (25.09.2026)

### Added
- **Odoo 20 support.** New registry entry `"20"`: Python 3.14, PostgreSQL 17.4 (Odoo 20 requires
  PostgreSQL >= 16 and accepts Python 3.12-3.14), ports 20432 / 20069 / 20072 / 20025 / SMTP 2025,
  paths `~/gitbase/v20/{v20-server,v20-dev/dev20_native,v20-dev/conf}`, server repository
  `v20/v20-server.git` on `develop`. Same PostgreSQL major as v19, so a
  `migrate create --from 19 --to 20` group shares one database without a version warning.
- **v20 example files** for `odoodev init 20`: `repos.yaml` skeleton, `odoo20_template.conf`,
  `postgresql.conf` and a `requirements.base.txt` baseline. The baseline starts from the v19 one
  and adds `h11==0.16.0` from the v20 server pins. Five pins move up because the v19 ones ship no
  Python 3.14 wheels: gevent 25.9.1, greenlet 3.3.2, psycopg2-binary 2.9.11, python-stdnum 2.2 and
  vobject 0.9.9 (the last three are Odoo's own 3.14 pins). Verified by a full install on CPython
  3.14.7 / macOS arm64; `pytz` and `xlwt` stay although v20-server no
  longer imports them, because addons ported from v19 still do. The `external_dependencies`
  block is carried over from v19 and should be re-checked once the v20 repositories are filled.

### Changed
- `odoodev setup` offers the versions from the registry instead of a hard-coded v16-v19 list, and
  the default `active_versions` include `20`.

## Version 0.69.0 (15.09.2026)

### Added
- **`db update --output ndjson`** — live event stream for GUIs: one JSON object per line on stdout
  (`plan`, `start`, `issue`, `result`, `summary`, plus `error` for a failed preflight and
  `interrupted` on SIGTERM/Ctrl+C), each flushed immediately; all human-readable output goes to
  stderr. The events come from the same callbacks as the progress bar, so the stream and the text
  output cannot diverge. Requires an explicit selection like `--json`; `--json` and `--output
  ndjson` cannot be combined. SIGTERM/SIGHUP at any point of an NDJSON run ends it with an
  `interrupted` event, and a second SIGTERM during cleanup no longer skips the forced kill of
  odoo-bin.

## Version 0.68.1 (15.09.2026)

### Changed
- **v19 baseline: a comment listed a customer repository by name.** The note on the packages
  removed on 19.08.2026 enumerated the repositories that were checked, including one customer
  repository that belongs under "the customer repos" like the others. Comment-only change — no
  pin moved. Because the baseline hash covers the whole file, v19 environments regenerate
  `requirements.txt` on the next `start` and ask once "Update packages now?"; the install
  changes nothing.

## Version 0.68.0 (15.09.2026)

### Added
- **`odoodev db update` — `-u all` across many databases in one go.** After a repository sync
  every development database needs a module update before it runs cleanly again; until now that
  was one `start -d DB -u all` per database. The new command runs
  `odoo-bin -c <conf> -d <db> -u <modules> --stop-after-init` sequentially for a selection of
  databases (same selection as `db drop`: `-n` repeatable, `-m` checkbox, `--all`, `--filter`),
  shows one progress bar with the current database and elapsed time, and per database echoes
  **only** the WARNING/ERROR/CRITICAL lines Odoo logged (plus the traceback after an error) — the
  complete output goes to `~/odoodev-logs/update_v<version>_<db>_<timestamp>.log`. A summary
  table (status, duration, warnings, errors, log path) closes the run; exit 1 if any database
  failed, `--stop-on-error` aborts after the first failure, `--timeout` caps each database
  (default 3600 s), `-u eq_base,eq_sale` updates specific modules, `--dry-run` only lists the
  plan, `--json` returns the per-database results for GUIs and agents.
- **Stale detection.** A clean `-u all` (exit 0 and nothing logged at ERROR) records the HEAD
  commit of every repository in `repos.yaml` per database in
  `devXX_native/.odoodev-update-state.yaml`. `db update --stale` then updates only databases
  whose repositories changed since (or that were never updated this way), `db list` marks them
  with `(stale: 2 repos changed: v19-addons, v19e)` and `db list --json` carries a `stale`
  map. `db drop` removes the entry of a dropped database. A partial `-u eq_base` or a run with
  logged errors does not mark a database current.
- **`odoodev pull --update`** chains the stale update onto the pull: repositories first, config
  regeneration, then `db update --stale` without prompts. Without the flag `pull` prints the
  `db update --stale` hint after a successful pull.
- **Playbook step `db.update`** (`name` string/list, `all: true`, `stale: true`, `modules`,
  `stop_on_error`, `timeout`) — non-interactive, no progress output, per-database results in the
  step details.

### Safeguards (from the pre-release review)
- **Interrupting is safe.** Odoo runs in its own process group, which Ctrl+C from the terminal
  never reaches — an interrupted `db update`, or a GUI ending odoodev, used to leave
  `odoo-bin -u all` running on the database in the background until it finished. The runner now
  kills the whole group before the interruption propagates; the command exits 130 and the
  interrupted database is not marked current.
- **The update record follows the database.** `db restore` (CLI and playbook) forgets the record
  before dropping, so a freshly restored production backup is never skipped by `--stale` as
  "current". `db rename` moves the record, `db copy` duplicates it, and the `db.drop` playbook
  step forgets it like `db drop` already did.
- **Uncommitted changes count.** A repository with local edits is recorded as
  `<sha>+dirty-<digest>` (digest over `git status` and `git diff HEAD`), so a database updated
  against a dirty tree becomes stale again with the next edit or commit. Edits inside an untracked
  file are not seen; adding one is.
- **`--json` is safe to parse.** It requires an explicit selection (`-n`, `--all` or `--stale`;
  `-m` and the interactive picker are refused), every human-readable message goes to stderr, and
  stdout carries exactly one JSON line, now with `server_running`.
- **`--stale` with no databases at all is "nothing to do" (exit 0)**, so `pull --update` on a fresh
  version no longer fails; an explicit `--all` without databases still exits 1.
- A timed-out database reports `exit_code: 124` (was the `-15` SIGTERM left behind); on platforms
  without process groups the child is terminated directly. The `db.update` step skips system
  databases, reports `server_running` in its details, and the playbook assistant offers `timeout`.

## Version 0.67.1 (10.09.2026)

### Fixed
- **The v18 baseline could not be resolved together with eq-chatbot-core 3.3.0.** Its `docs`
  extra declares `openpyxl>=3.1.5` (since 3.2.1), while the baseline still pinned Odoo's 3.1.2,
  so `venv setup 18` failed with "No solution found". With the old `>=3.0.0` floor uv fell back
  to eq-chatbot-core 3.2.0 instead, where reading `.xlsx` through markitdown and pandas aborts at
  runtime. v18 now pins `openpyxl==3.1.5`, as v19 already did.
- **`requirements sync --check` reported a stale file as "already current".** Check mode never
  writes, so the output always took the "current" branch; only the exit code (1) was right. A
  stale file now gets a warning naming the `sync` command to run.

### Changed
- **v16, v18 and v19 baselines require `eq-chatbot-core>=3.3.0`.** `eq_chatbot_mcp` passes
  `allow_private_ranges=` to `get_mcp_client()`, which older releases reject with a `TypeError`
  when a remote MCP server is connected. Environments pick the new baseline up on the next
  `venv setup` or `start`; a local overlay pin for either package can be dropped with
  `odoodev requirements prune`.

## Version 0.67.0 (09.09.2026)

### Added
- **`.python-version` per environment.** The registry only carries `major.minor`
  (`python: "3.13"`), which `uv venv --python 3.13` resolves to whatever 3.13 it happens to
  prefer — usually its own managed build, not the newest one installed. A `.python-version`
  file in `vXX-dev/devXX_native/` now pins the exact interpreter for that one environment and
  wins over the registry in `venv setup`, `venv check`, `start`'s preflight, `init` and the
  `venv.setup` playbook step. Blank lines and `#` comments are skipped; uv's own spellings
  (`3.13.15`, `cpython@3.13.15`, `cpython-3.13.15-macos-aarch64-none`) are accepted. A value
  that is not a version — a leading `-` would reach uv's argv as a flag, an interpreter path,
  anything with inner whitespace — is refused with a warning and the registry value is used.
  A pin from a different release series than the registry expects is honoured but reported.
- **`venv check --json`** gained `python_pin` and `python_pin_source` (`file`|`registry`);
  `python_matches` now compares against the pin's `major.minor` instead of the registry's.

### Fixed
- **The "Newer Python available" advisory suggested a command that could not fix it.** Both
  `start` and `venv check` printed `Run: odoodev venv setup VERSION --force`, but that call
  re-resolved `major.minor` from the registry and produced the very same patch version again —
  only the requirements were reinstalled. `start` now names the full version
  (`--force --python-version 3.13.15`) and offers the `.python-version` alternative.
- **The advisory no longer fires against a deliberate pin.** With an exact `.python-version`,
  a newer patch release on the system is not a finding; only a venv that deviates from the pin
  is reported.

## Version 0.66.0 (02.09.2026)

### Added
- **`db restore --reset-passwords` / `--reset-2fa`** — after restoring a production backup
  nobody knows the production passwords, and a user with TOTP enabled cannot log in at all.
  `--reset-passwords` sets `--user-password` (default `ownerp`) for **every** user — `admin`
  and portal users included, logins unchanged; only the technical accounts (`__system__`,
  `default`, `public`, `portaltemplate`) are left alone. `--reset-2fa` clears every
  `totp_secret`, drops the trusted devices (`auth_totp_device`) and removes the
  `auth_totp.policy` parameter of `auth_totp_mail_enforce` — an enforced policy would push
  every user into a mail OTP that a neutralized database never delivers. Both are standalone
  opt-ins, never implied by `--sanitize`, schema-guarded (no `auth_totp` → no-op), listed by
  `--dry-run`, and run after `--anonymize-users` so the reset password wins.
- **`odoodev db reset-auth VERSION -n DB --passwords --2fa [--user-password PW] [-y]`** — the
  same two steps for an already restored database, non-interactive counterpart of the
  `db users` TUI. Refuses to run without a selection; y/N confirmation unless `-y`.
- **Playbook `db.restore`** now understands `anonymize-users`, `user-password`,
  `reset-passwords` and `reset-2fa` (both spellings), and the assistant offers them. Before,
  the CLI flag `--anonymize-users` had no playbook equivalent at all.

### Fixed
- **`--wipe` left every invoice PDF and bank file in place.** Since Odoo 17 the legal invoice
  PDF is a Binary field (`account.move.invoice_pdf_report_file`), and the `res_field IS NOT
  NULL` guard introduced in 0.62.0 to protect product images spared it wholesale — a real v18
  restore still carried 1655 invoice PDFs (250 MB) and 1847 EBICS bank files after
  `--sanitize`. The wipe now also deletes the Binary-field attachments of an explicit model
  list (`WIPE_BINARY_DELETE_MODELS`: `account.move`, `account.payment`, bank statements,
  `ebics.*`, `hr.employee`/`hr.version`/`hr.contract`/`hr.applicant`, `sign.*`), the contact
  photos of every partner the anonymizer touches (not those behind `res_users`/`res_company`),
  and every Binary-field attachment whose owning record no longer exists (the
  `documents.document` thumbnails that survived their cascaded rows). Product images, company
  logo, themes, report layouts and spreadsheets stay untouched. An explicit list is used on
  purpose: an allowlist is brittle across modules, and an "images only" rule would hit logos.
- **The recompute after `--anonymize` died on one bad record — and committed nothing.**
  `flush_all()` raises the moment any record fails a constraint. Seen in the wild: a partner
  whose stored Peppol endpoint was already invalid in production, re-validated by
  `_check_peppol_fields` because `vat` changed. The script aborted, no `complete_name` was
  ever written, and list/kanban views kept showing the real names after anonymization. The
  recompute script now rolls back on failure, bisects the batch, skips the single offending
  records (reported as `[WARN] Recompute skipped res.partner id=…: …`) and commits every
  successful batch on its own. `--anonymize` additionally nulls `peppol_endpoint`, which is
  derived from VAT / company registry anyway.
- **The wipe reports what it did.** `[OK] Chatter and attachments deleted — 1655 attachment
  row(s), 1650 filestore file(s) removed` instead of a bare `[OK]`; the file count used to go
  to the debug log only, so the restore log could not answer "did it actually delete anything".

### Changed
- `wipe_database()` returns a `WipeResult` (truthy on success, with `attachments_deleted` and
  `files_removed`) instead of a bare bool. Callers that only test truthiness keep working.
- `--user-password` is now shared by `--anonymize-users` and `--reset-passwords`.

## Version 0.65.0 (31.08.2026)

### Added
- **`odoodev requirements prune [VERSION]`** — removes overlay entries the baseline
  already covers. Every environment migrated before 0.64.1 accumulated them, and
  clearing them out by hand took a `sed` over two dozen package names per machine.
  Four categories qualify, and each is reported with its baseline counterpart before
  anything is written:
  - `redundant` — the entry is identical to the baseline.
  - `holds back` — the overlay pin is older than the baseline's (19 of these in a
    real v18 overlay, every one of them a security bump that never arrived).
  - `drops extras` — the entry loses extras the baseline declares, e.g. an
    `eq-chatbot-core>=1.1.0` that silently discards `[rag,security,docs]`.
  - `unpins` — the entry says less than the baseline: no specifier at all where the
    baseline has one (a bare `PyYAML` re-admits the 7.x that `>=6.0.1,<7.0.0`
    excludes), or a range over an exact pin (`pyopenssl>=25.0.0` discards the
    `==26.4.0` that exists because <26 dies on Odoo startup).
- Kept are a deliberately **newer** pin, any package the baseline does not know, and
  passthrough lines (`-e`, VCS and URL requirements). A range over a baseline range is
  also kept: judging whether it is narrower needs version algebra this tool
  deliberately leaves to uv.
- `--dry-run` writes nothing, `--yes` skips the confirmation, and the previous overlay
  is kept as `requirements.local.txt.pre-prune`. A `sync` runs automatically afterwards.

### Changed
- The baseline-matching rule from 0.64.1 (exact `(name, marker)` first, then the name
  when one side is unmarked) is now shared by `adopt` and `prune` through
  `_index_baseline` / `_baseline_counterpart`, instead of being written twice.
- `requirements_merge` exports `holds_back()`, `drops_extras()` and `unpins()`, so the
  classification behind the sync warnings and the one behind `prune` cannot drift apart.

## Version 0.64.1 (31.08.2026)

### Fixed
- **An overlay entry whose environment marker differs from the baseline's no
  longer produces two contradictory pins.** The merge key is
  `(name, environment marker)`, so a hand-maintained `python-ldap==3.4.4 ;
  sys_platform != 'win32'` did not match the baseline's unmarked
  `python-ldap==3.4.5`, was classed as a package the baseline does not know, and
  both lines were written — after which uv refused to resolve: *"you require
  python-ldap==3.4.5 and python-ldap{sys_platform != 'win32'}==3.4.4"*. The same
  shape affected `gevent`, `greenlet` and `rl-renderPM` on v18, where the pins
  happened to agree and the duplication stayed invisible.
- Such entries are now matched on the package name — but only when one of the two
  carries no marker at all, because an unmarked entry applies everywhere and
  therefore genuinely overlaps. Two *different* markers stay side by side: the v17
  `python_version` pairs and splits like `< '3.13'` / `>= '3.13'` are
  complementary, and collapsing them would drop a platform. Name-level matching
  runs only after every exact `(name, marker)` match has claimed its counterpart.
- `requirements adopt` applies the same rule, so a marker-only difference is now
  offered as a conflict instead of passing as a local-only entry — without this,
  `--yes` kept the old pin after all, which is exactly what 0.64.0 set out to stop.

## Version 0.64.0 (31.08.2026)

### Changed
- **BREAKING: `requirements adopt --yes` now takes the baseline for a conflicting
  pin instead of keeping the local one.** A hand-maintained `requirements.txt`
  predates the baseline, so its version of a baseline package is the older state
  rather than a local decision. Keeping all of them reverted the entire security
  baseline in one step — on v16 it also made the set unsolvable, because the
  baseline's `cryptography` bump is exactly what `eq-chatbot-core[rag]>=3.0.0`
  requires, and `adopt --yes` reinstated `cryptography==46.0.0` against it. uv
  then refused to resolve, naming packages but not the file that caused it.
  Packages the baseline does not know still move to the overlay unchanged; only
  entries that collide with a baseline package are now dropped in its favour.
- Interactive `adopt` (no flags) is unchanged: it still asks per conflict.

### Added
- **`requirements adopt --keep-local`** restores the previous `--yes` behaviour
  for a deliberate local downgrade: every local pin is kept without prompting,
  and each one is reported as overriding its baseline counterpart.
- **A failed dependency resolution now names the overlay.** When `uv pip install`
  cannot resolve after the `--refresh` retry, odoodev points at
  `requirements.local.txt` and `odoodev requirements diff` — `requirements.txt`
  is generated, so it is not the file to edit, which uv's own error cannot know.

## Version 0.63.0 (28.08.2026)

### Added
- **Requirements are now a baseline plus a machine-local overlay.** Each version
  keeps a shipped baseline (`odoodev/data/examples/vXX/requirements.base.txt`)
  and a local `requirements.local.txt` that odoodev never overwrites; the
  effective `requirements.txt` is generated from both. Overlay entries replace
  their baseline counterpart in place, matched on `(PEP 503 name, environment
  marker)` — v17 pins six packages twice, distinguished only by a
  `python_version` marker, and a name-only match would have dropped one of each.
- **New command group `odoodev requirements`**: `sync` (regenerate, `--all` for
  every configured version, `--check` for CI), `diff` (baseline vs. overlay vs.
  installed, `--json`), `adopt` (one-time lossless migration of a hand-maintained
  file, keeping a `requirements.txt.pre-adopt` backup).
- **A held-back pin is now reported.** When an overlay pin blocks a baseline
  bump, every sync says so (`Werkzeug: overlay holds 3.0.6 back (base: 3.1.3)`)
  instead of letting a security update disappear silently. The same applies when
  an overlay entry drops the baseline's extras.

### Changed
- `odoodev start` regenerates `requirements.txt` when the shipped baseline moved
  on, immediately before the existing SHA256 freshness check — so a baseline
  update flows into the familiar *"Update packages now?"* prompt without any
  hand-editing of package lines.
- `odoodev init` seeds an empty annotated overlay and generates the effective file.
- `requirements.txt` was removed from `example_templates._get_template_mapping()`.
  Previously `init` offered *"Replace requirements.txt with bundled version?"*,
  and answering yes ran `shutil.copy2` over the local file — an all-or-nothing
  overwrite that discarded every local pin. The bundled files were renamed to
  `requirements.base.txt` to make the role explicit.
- The four shipped baselines were re-curated from the maintained environments.
  The v16 bundle had drifted far enough to pin `Werkzeug==2.3.8` while the real
  environment ran `3.0.6`.

### Safety
- `requirements sync` refuses to run when the existing `requirements.txt` was not
  generated by odoodev and no overlay exists, and points at `adopt`. Without that
  guard a sync would have replaced a hand-maintained file with the bare baseline
  — roughly 20 packages on v16.
- `requirements adopt` now refuses to run once `requirements.local.txt` already
  carries real entries, and points at `sync` instead. Its earlier guard checked
  whether the *current* `requirements.txt` carried the generated header — the
  wrong signal, because that header is not durable: a `git pull` in the shared
  `vXX-dev` repo, or a colleague still on a pre-0.63.0 odoodev regenerating the
  file, can bring back a non-generated `requirements.txt` without touching the
  overlay at all. With the header gone, the old guard no longer tripped, and a
  second `adopt` run overwrote the overlay with only what that stale
  `requirements.txt` implied — discarding every hand edit made since the first
  adopt, with no `.pre-adopt`-style recovery for the overlay itself. The guard
  now keys on the overlay's own content, which nothing outside odoodev ever
  touches, so it cannot be bypassed this way. `adopt` also backs up
  `requirements.local.txt` to `requirements.local.txt.pre-adopt` before writing
  it, the same way it already backed up `requirements.txt` — belt and braces,
  since in practice the new guard means that backup only ever captures an empty
  template.

## Version 0.62.2 (26.08.2026)

### Fixed
- **`--wipe` deleted the SCSS sources of the asset bundles and left dangling
  XML IDs behind.** After a wipe of a database with `website` and a theme, the
  backend showed a permanent red *"style error"* banner: `web.assets_frontend`
  and `web.report_assets_common` no longer compiled, so the last CSS rule of the
  bundle carried the `css_error_message` selector that Odoo's
  `scss_error_display` service turns into that notification. The attachment
  DELETE kept only `res_model IN ('ir.ui.view','ir.ui.menu')`, while every asset
  SOURCE has `res_model IS NULL` and was therefore caught by the very branch
  meant to cover orphaned uploads:
  - the theme customization SCSS (`/_custom/web.assets_frontend/.../user_values.scss`,
    `user_color_palette.scss`, `user_theme_color_palette.scss`), referenced by
    `ir_asset` records with `directive=replace`,
  - `web.asset_styles_company_report` (`web/static/asset_styles_company_report.scss`),
    listed as a bundle file in web's manifest,
  - the 135 `website.s_*_default_image` snippet images and `web.image_placeholder`.

  Because `ir_model_data` has no foreign key to `ir_attachment`, the XML IDs of
  the deleted rows survived: `env.ref('web.asset_styles_company_report')` returned
  a dead `res_id`, so `_update_asset_style()` rebuilt nothing and the bundle stayed
  broken. The filestore was never the cause — only DB rows were removed.

  `WIPE_ATTACHMENT_DELETE_SQL` now also keeps every attachment with a `url` (the
  asset sources) and every attachment referenced by `ir_model_data` (module data,
  not user content). Invoice PDFs, chatter uploads and `res_model IS NULL`
  attachments without an XML ID are still deleted.

### Changed
- **`--wipe` repairs what a v0.62.0 wipe left behind.** Two statements
  (`WIPE_ORPHAN_REPAIR_SQL`) run after the attachment DELETE and are a no-op on a
  healthy database: `ir_model_data` rows pointing at a deleted attachment are
  removed, and `ir_asset` records with `path LIKE '/_custom/%'` whose source
  attachment is gone are dropped so Odoo falls back to the original module files.
  This makes an already-damaged database compile again; the deleted attachments
  themselves are not restored — run `odoodev start <version> -d <db> -u web,website`
  for that (see `usage/db.md`).
- **`--wipe` help text corrected.** It promised "keeps asset bundles and image
  fields", which was true of the compiled bundles but not of the sources they are
  built from. It now names what is actually kept: image fields, asset bundles,
  their SCSS sources and every attachment with an XML ID.
- Eight regression tests in `tests/test_database.py::TestWipeKeepsAssetSources`
  execute the wipe statements against SQLite with the row shapes from the bug
  report, so the guards are checked by which rows survive rather than by string
  matching: asset sources and XML-ID attachments stay, invoice PDFs and orphaned
  uploads go, no `ir_model_data` row points at a deleted attachment, and the
  repair runs after the DELETE.
- `pyproject.toml` was still at `0.62.0` while `odoodev/__init__.py` said
  `0.62.1` — a wheel built from that commit carried the wrong version. Both are
  at `0.62.2` now.

## Version 0.62.1 (19.08.2026)

### Fixed
- **`odoodev repos` could produce a config with a broken `addons_path`.** The
  regex that replaces the value in the template only ever matched the key line:
  in `r"addons_path\s*=\s*(\n[^\[]*)?"` the `\s*` after the `=` already
  consumed the newline, so the optional group had nothing left to match and the
  match ended right after `addons_path =`. Consequences on any template whose
  `addons_path` was not empty:
  - **The old paths survived** and the freshly generated block was merely
    prepended to them, so every path appeared twice in the generated config.
  - **Two paths ended up glued across a newline** wherever an inline value met
    the generated block — e.g.
    `/gitbase/v16/v16-chatbot\n/gitbase/v16/v16-server/odoo/addons`. Odoo splits
    `addons_path` on `,` alone, so that entry becomes a single path that cannot
    exist. Everything resolved through it fails, and Odoo reports nothing above
    debug level: in v16 this surfaced as an HTTP 500 on the image placeholder
    route (`/web/image/0/200x150`) and as a failing `web.TestImage` test, with
    the actual `FileNotFoundError` buried in the log.
  - The pattern also ran `[^\[]*` — everything up to the next `[` — so in a
    config without a following section header it could swallow the remaining
    keys.

  The value now matches what INI actually defines: the key line plus every
  indented continuation line (`r"^addons_path[ \t]*=[^\n]*\n(?:[ \t]+[^\n]*\n)*"`
  with `re.MULTILINE`). Generation is idempotent — feeding a generated config
  back in yields the same paths instead of accumulating them. Six regression
  tests in `tests/test_odoo_config.py::TestAddonsPathReplacement` cover the
  empty, inline, block, inline+block and following-keys cases, and assert
  through `configparser` + `split(",")`, which is exactly how Odoo reads it.

## Version 0.62.0 (03.08.2026)

### Fixed
- **`--wipe` did not actually wipe anything.** `wipe_database()` ran exactly two
  statements — `UPDATE mail_message SET email_from = NULL, subject = NULL,
  body = '<p>[anonymized]</p>'` and `UPDATE ir_attachment SET index_content =
  NULL` — while its help text promised "delete messages & attachments". The
  consequences on a restored production database:
  - **The chatter stayed fully readable.** Only the message body was
    overwritten. `mail_tracking_value` (the field-change history rendered in the
    chatter), `record_name`, `mail_followers`, `mail_activity` and
    `mail_notification` were never touched, so every tracked value, follower and
    activity remained visible in the UI.
  - **Attachments were not deleted at all.** Nulling `index_content` only clears
    the full-text search index; `datas` / `store_fname` and the files in the
    filestore survived intact, so invoice PDFs stayed both in the database and
    on disk.

  `--wipe` now performs real deletions: the chatter tables in
  `WIPE_DELETE_TABLES` are DELETEd child-before-parent (so the wipe also works
  where a foreign key is `NO ACTION` instead of `ON DELETE CASCADE`), followed
  by the attachment rows and — new — the orphaned files in the filestore via the
  new `gc_filestore()`.

  Two categories are deliberately **kept**, because a wipe should empty content,
  not break the database: attachments with `res_field IS NOT NULL` (Odoo stores
  `fields.Image` in `ir_attachment`, so deleting these would strip every product
  image and avatar) and the compiled asset bundles on `ir.ui.view` / `ir.ui.menu`.
  Attachments with `res_model IS NULL` are now included in the delete — a plain
  `NOT IN (...)` would have silently kept them, since `NULL NOT IN (...)`
  evaluates to `NULL` rather than true.

### Added
- **`gc_filestore(db_name, filestore_path)`** in `core/database.py` — removes
  filestore files no longer referenced by any surviving `ir_attachment.store_fname`,
  mirroring Odoo's own `ir.attachment._gc_file_store`. The surviving set is read
  *after* the delete, so a file shared by a kept attachment (Odoo deduplicates by
  checksum) is preserved. Two guards keep it from ever deleting the wrong tree: a
  failed query aborts the pass instead of being read as "nothing is referenced",
  and the directory must be named after the database.
- **`wipe_database(..., filestore_path=...)`** — the new optional argument that
  triggers the filestore pass. All three callers pass it: `db restore`
  (`RestorePipeline._wipe_step`), the local playbook runner (`core/automation.py`)
  and the server playbook runner (`core/server_automation.py`, using the
  freshly swapped-in filestore of the restored database).

### Changed
- `--wipe` help text and the playbook wizard label now describe what the flag
  really does ("delete chatter & attachments (incl. files)" / "Chatter & Anhänge
  löschen (inkl. Dateien)"), and the restore step reports
  "Chatter and attachments deleted (database + filestore)".
- `ANONYMIZE_STATIC_QUERIES` is replaced by `WIPE_DELETE_TABLES` and
  `WIPE_ATTACHMENT_DELETE_SQL`.

## Version 0.61.2 (30.07.2026)

### Fixed
- **Database backups no longer world-readable.** A backup contains the complete
  database — including the `res_users` password hashes — but
  `backup_database_sql()`, `create_backup_zip()` and `create_backup_tar_zst()`
  created their output with a plain `open()` / `zipfile.ZipFile(path)` /
  `zstd -o path`, so the file inherited the process umask (mode `0644` on a
  typical host) and was readable by every other local account on a shared
  development or CI machine. All three now write through the new
  `_open_private()` helper in `core/database.py` (`os.open(..., 0o600)` plus an
  explicit `fchmod`, so an existing file left at looser permissions is tightened
  too — `O_CREAT`'s mode argument is a no-op on an existing file). The
  `.tar.zst` writer switched from `zstd -o <path>` to `zstd -c` with its stdout
  pointed at the private file handle, which keeps the permissions under
  odoodev's control rather than zstd's; the archive format is unchanged and
  still restores through `extract_backup()`.
- **Dependency floors raised to the versions actually tested against.**
  `textual>=1.0.0`, `Faker>=20.0.0` and `rich>=13.7.0` were far below the
  locked versions in use (textual 8.2.4, Faker 40.19.1, rich 15.0.0). Since
  `uv.lock` is not shipped inside the wheel, a fresh `pip install
  odoodev-equitania` could legally resolve textual 1.x and break the TUI at
  runtime. Floors are now `textual>=8.0.0`, `Faker>=40.0.0`, `rich>=15.0.0`.

### Changed
- **Test suite no longer depends on a running container runtime.** 47 of 1464
  tests failed on any machine without Docker / Apple Container running: they
  invoke `db` subcommands through `CliRunner`, and the real
  `_ensure_pg_reachable()` preflight probes the PostgreSQL port and requires
  host client tools or a matching DB container. Three test classes stubbed it
  locally, five others (`TestRestoreCliFlags`, `TestRestoreBackupHandling`,
  `TestDbCopyRenameCommands`, `TestDbUninstallCommand`, `TestDbUsersCommand`,
  `TestDbListJson`) did not. Replaced the per-class patching with an autouse
  fixture in `tests/conftest.py`, so a newly added `db` test cannot reintroduce
  the dependency by forgetting it; the five tests that assert the preflight's
  own behavior opt out via the new `@pytest.mark.real_pg_precheck` marker.
  Suite is now 1464 passed / 0 failed at 76% coverage, independent of the local
  container runtime.

## Version 0.61.1 (26.07.2026)

### Fixed
- **Command execution via `repos.yaml` `git_url` closed (HIGH).** A `git_url`
  read from `repos.yaml` reached `git`'s argv unvalidated. Because these are
  direct, top-level git invocations, git's default `protocol.ext.allow=user`
  policy honored the `ext::` (and `fd::`) remote-helper transport, so a URL
  such as `ext::sh -c '<command>'` executed an arbitrary shell command as the
  user running `odoodev repos` / `odoodev init` — local RCE from a tampered or
  supply-chain-compromised `repos.yaml`. A URL starting with `-` could also be
  parsed as an option instead of the positional repository argument.
  `_is_safe_git_url()` in `core/git_ops.py` now validates every URL at the
  sink and guards all three call sites (`check_repo_access`,
  `clone_repo_with_progress`, `clone_repo`; `clone_repo_fresh` and
  `switch_branch_and_update` inherit it): anything starting with `-` or
  containing `::` is rejected, and only `ssh://`, `https://`, `http://`,
  `git://` and the SCP-like `user@host:path` shorthand are accepted — every
  URL form the bundled `repos.yaml` examples and `versions.yaml` already use.
- **Generated `odoo_YYMMDD.conf` no longer world-readable.** The config holds
  `db_password` and `admin_passwd` (the Odoo master password) in plaintext but
  was written with a plain `open()`, so it inherited the process umask — mode
  `0644` on a typical host, readable by every other local account on a shared
  development or CI machine. `create_odoo_config()` now writes it via
  `os.open(..., 0o600)` plus an explicit `fchmod`, so the restriction also
  applies when an earlier run left the file at looser permissions
  (`O_CREAT`'s mode argument is a no-op on an existing file). The generated
  content is unchanged.

## Version 0.61.0 (24.07.2026)

### Added
- **`odoodev db restore --dry-run` — restore preflight.** Validates the restore
  without changing anything: backup file exists (path + size reported), target
  database collision (would be dropped with `--drop`, hard failure with
  `--no-drop`), free disk space (`check_restore_space`, honors
  `--no-check-space`), and lists the planned post-restore steps derived from
  the given sanitize flags (uninstall-modules, deactivate-cron, neutralize,
  anonymize, wipe, purge-transactions, purge-master-data, anonymize-users,
  recompute). Exits 0 when the restore would proceed, 1 when it would fail;
  nothing is dropped, created, extracted, or restored. This implements the
  contract behind the GUI restore wizard's Dry-Run button, which previously
  sent a `--dry-run` flag the CLI did not have.

## Version 0.60.0 (24.07.2026)

### Added
- **`odoodev db cleanup` — filestore ↔ database consistency check.** Compares
  the version's filestore directory (`~/odoo-share/vXX/filestore/`) against
  the databases on its PostgreSQL instance and reports both directions:
  orphaned filestores (directory without a database, listed with size) and
  databases without a filestore directory (report-only — a fresh or
  attachment-free database legitimately has none). Report-only by default;
  `--delete-orphans` removes orphaned filestores after a y/N confirmation
  (`-y` skips it), `--json` provides the GUI/agent contract (never deletes).
  An active migration group's shared filestore base is honored.
- **Runtime-aware container diagnosis (`diagnose_runtime`).** When PostgreSQL
  is not reachable, `odoodev db …` no longer prints a blanket "Start Docker
  services" hint. The configured runtime (Docker or Apple Container) is
  probed — CLI installed? daemon / `container-apiserver` running? — and the
  error path surfaces the concrete remedy: `container system start` for a
  stopped Apple Container API server, `open -a Docker` for a stopped Docker
  daemon, install/switch-runtime hints when the CLI is missing, and always
  the closing `odoodev docker up <version>` step (which dispatches to the
  configured runtime).
- **Self-healing `service_up`.** Starting the dev PostgreSQL (via
  `odoodev docker up` or the `start` preflight) now verifies the runtime
  first: on Apple Container a stopped `container-apiserver` is started
  transparently (`container system start`); on Docker a stopped daemon
  produces a clear error with the start command instead of a raw compose
  failure. A missing runtime CLI can no longer surface as a
  `FileNotFoundError` traceback.
- **`odoodev docker status` reports a non-ready runtime** (with its remedy)
  instead of a raw CLI error — without mutating state (no API-server
  auto-start on a status call).

## Version 0.59.1 (17.07.2026)

### Changed
- **`odoodev export --help` is a real help page now.** The group and the
  `modules` subcommand carry usage examples, the credential-precedence chain,
  the default output path and the `--json` result contract — instead of a
  bare one-liner.

### Fixed
- **TUI export dialog: Export button was clipped off-screen.** With the new
  credential fields the dialog grew taller than typical terminals, so the
  button row rendered below the visible area and appeared missing (the same
  root cause already affected the pre-0.59.0 dialog on short terminals).
  The layout is now compact (login + password side by side, filler margins
  removed), the dialog scrolls when the terminal is very short
  (`max-height: 90%` + `overflow-y: auto`), and **Enter in any input field
  submits the export** — a visibility regression test pins the button inside
  a 28-line viewport.

## Version 0.59.0 (17.07.2026)

### Added
- **`odoodev export modules` CLI command.** The Releasemanager CSV export is
  now a standalone command sharing its core with the TUI's `x` dialog
  (`core/xmlrpc_client.py` + `core/module_export.py`), so the GUI can shell
  out to it instead of reimplementing the RPC logic. Flags: `-d/--database`
  (interactive picker when omitted), `--user`/`--password` (precedence:
  flags > `ODOODEV_ODOO_USER`/`ODOODEV_ODOO_PASSWORD` env vars > stored
  config > admin/admin), `--scope all|no-enterprise|installed`,
  `--update-list`, `--cleanup`, `--output`, `--host`, `--port` (defaults to
  the version's effective `ODOO_PORT`), `--json` (single-line machine result:
  `version`, `database`, `scope`, `path`, `count`, `updated`, `cleaned`) and
  `--yes`. An empty module list is a soft outcome (`count: 0`, exit 0).
- **`odoo_login` section in the global config.** The Odoo XML-RPC login
  (res.users) used by module actions is configurable via
  `odoodev config set odoo_login.username|odoo_login.password` (masked in
  output, stored 0600) and shown (username only) in `config show`. Every
  XML-RPC call site (TUI export/update-list/cleanup/hot-update, CLI export)
  now uses these credentials instead of hardcoded admin/admin.
- **TUI export dialog: credential fields + progress.** The `x` dialog gains
  editable username/password inputs (pre-filled from the stored config),
  a "save credentials" checkbox and an Escape binding. The export itself now
  runs in a worker thread with a progress overlay (connect → cleanup →
  update → listing) — previously it ran synchronously and froze the TUI.

### Changed
- **`odoodev start` shows the instance info FIRST.** Ports (Odoo/DB/Gevent/
  Mailpit), database, mode, config preview and directories are printed
  directly after `.env` loading, followed by ONE confirmation prompt; the
  side-effecting preflight checks (pgpass write, venv/source/config checks,
  container start) only run after confirmation. Declining both the start and
  the shell fallback now leaves the system untouched. `--yes/-y` (previously
  hidden) is documented and skips only the prompt — the info table still
  prints for CI logs.
- **`odoodev repos` surfaces git failures.** Clone/update errors per repo are
  printed (previously swallowed — a failed clone of a new repos.yaml entry
  looked like success), a Cloned/Updated/Skipped/Failed summary table is
  shown (mirroring `pull`), inaccessible repos are listed by name at normal
  verbosity, and the command exits 1 when any repo failed (config generation
  still runs best-effort first). Playbook `repos` steps report failures too.
- **`xmlrpc_client.py`/`module_export.py` moved to `core/`.** They are shared
  by the TUI and the new CLI export; imports updated, no shims.

### Fixed
- **`odoodev start` re-prompted for requirements updates forever.** The
  start-triggered `requirements.txt` update installed the packages but never
  stored the SHA256 hash (`store_requirements_hash`), so every subsequent
  start asked again. Only `odoodev venv setup` wrote the hash. The hash is
  now stored right after a successful install; `venv.py`'s duplicate
  `_hash_file` helper was deduplicated into `core/venv_manager.py`.
- **New repos.yaml entries were never cloned.** Three root causes: (1) the
  batch SSH access check gated the clone attempt — a transiently failing
  probe silently skipped brand-new repos (now diagnostic-only: a warning is
  printed and the clone is attempted anyway); (2) `clone_repo` errors were
  discarded by `switch_branch_and_update`; (3) `clone_repo` crashed with an
  uncaught `FileNotFoundError` when the parent directory didn't exist yet
  (now `os.makedirs` first, like `clone_repo_with_progress`).
- **Failed clones produced phantom `addons_path` entries.** `get_module_paths`
  returned the repo dir unconditionally; it now returns `[]` when the
  directory doesn't exist, so generated configs no longer point at missing
  paths.
- **`odoodev repos --config-only` performed git operations** despite being
  documented as "no git operations" — it now passes `skip_git=True`
  (CLI and playbook handler).
- **Playbook `pull` steps misreported failures as success.** `update_repo`
  returns a `(success, error)` tuple; `handle_pull` treated the always-truthy
  tuple as success, so failed pulls counted as updated.

## Version 0.58.0 (16.07.2026)

### Added
- **`effective_ports` in `config versions --json`.** Each version now also
  reports the ports it actually uses at runtime: the registry defaults
  overridden by the version's `.env` (`DB_PORT`, `ODOO_PORT`, `GEVENT_PORT`,
  `MAILPIT_PORT`). On multi-user hosts every user has an own port prefix
  (user 2 → 28069/28432, …) stored in their `v1X-dev/.env`; GUIs and agents
  must match containers and build URLs against `effective_ports`, not the
  unchanged `ports` defaults.

## Version 0.57.0 (15.07.2026)

### Added
- **`backup_source.mode: from_backup_step`.** The playbook runner now hands
  the exact file a `server.backup` step created to a later `server.restore`
  in the same run (`_runtime` injection, like `_rpc_config` for RPC steps) —
  no more pattern guessing between backup and restore, immune to parallel
  backups landing in the same directory. `file` and `newest_in_dir` remain
  fully supported; a restore with `from_backup_step` but no prior backup step
  fails with a clear message.

### Changed
- **Wizard: no pattern questions for a fresh backup.** Choosing "create a
  fresh backup from the running source system" no longer derives/asks a
  restore pattern — the generated playbook simply uses `from_backup_step`
  (the wizard says so in one info line). Found by the Captain: "then you
  already know the backup file's name."
- **Wizard: ONE decision about the restored database.** The neutralize
  choice no longer appears twice (recipe checkbox + sanitize flags). The
  restore's question "What should happen to the restored database?" is the
  single place: picking `neutralize` sets the psql sanitize flag AND adds
  the `server.neutralize` step (odoo-bin neutralize after container.start;
  skipped with a warning when "start after restore" is off). The options
  checkbox now only covers infrastructure steps.
- Wizard schema `schema_version: 3`; answers files of versions 1 and 2 stay
  valid (`recipe.neutralize` is still accepted — the wizard now derives it).

## Version 0.56.0 (15.07.2026)

### Added
- **Playbook assistant: language question.** When no language is explicitly
  configured (`--lang`, `ODOODEV_LANG`, `cli.language` in the config file),
  the wizard opens with "Sprache / Language?" (Deutsch/English, default from
  the shell locale) and offers to persist the choice as the odoodev-wide
  default in `~/.config/odoodev/config.yaml`.

### Changed
- **Playbook assistant: guided source → destination flow.** The server
  branch now walks through numbered steps ("Step 1/6 — Basics" … "Step 6/6 —
  Summary") with a short intro explaining the mirror model (SOURCE ->
  DESTINATION); the dev branch gets the same mechanic with 4 steps.
- **Role-specific prompts.** The source block asks "Source name:", the
  destination block "Destination name:" — the generic "Target name:" is
  reserved for the optional extra-target loop (previously the SOURCE
  question was immediately followed by a confusing "Target name:" prompt).
- **Plain-language choices.** on_error questions now read "What should
  happen when a step fails?" with labeled options (stop/continue/inherit);
  the source choices drop the step-name jargon; `select_by` and the sanitize
  flags show descriptive labels (e.g. "anonymize — replace personal data
  with fake data"). All stored values are unchanged — answers files and
  generated YAML stay identical.

### Fixed
- **Shell-locale language detection actually works now.** `_config_language()`
  returned the dataclass default "en" even when no config file existed,
  which silently disabled the documented locale fallback (`de_*` -> de).

## Version 0.55.0 (14.07.2026)

### Changed
- **Playbook assistant: source-first server flow.** The wizard now asks
  "What is the SOURCE of the mirror?" before anything else — (a) create a
  fresh backup from a running container pair (asks the source target, then
  derives the restore source automatically from the backup filename
  convention `{db}_{container}_dockerbackup_*.tar.zst`), (b) an existing
  backup file, or (c) the newest backup matching a pattern. The destination
  target is asked separately afterwards, with a self-mirror guard: restoring
  back onto the container pair that was just backed up requires an explicit
  confirmation. `server.restore` is always part of the mirror; the recipe
  checkbox now only covers the optional steps (rebuild, stop/start,
  neutralize, update-all, SQL, RPC). Fixes the v0.54.0 flow where a single
  target silently became backup source AND restore destination.
- Wizard field schema bumped to `schema_version: 2` (new `server_source`
  section, server-side paths as `text` fields). Answers files remain
  unchanged and `schema_version: 1` is still accepted.
- Builder validation rejects answers where the backup source target equals
  the restore destination (the self-mirror failure mode).

### Fixed
- **Server-side paths are no longer expanded locally.** `~/update_docker_odoo.py`
  etc. stay literal in the generated YAML (the handlers expand them on the
  server); previously the wizard wrote the local machine's home directory
  into the playbook and default values leaked into the YAML.
- **No more empty secrets files.** When no secret values are entered, the
  assistant skips writing the env file instead of creating a header-only one.

## Version 0.54.0 (14.07.2026)

### Added
- **`odoodev playbook create` — interactive playbook assistant.** A guided
  interview that generates runnable playbook YAML for both modes: the server
  branch is an opinionated live→test mirror recipe (backup → optional container
  rebuild → stop → restore with sanitize checkbox → SQL statement builder with
  presets for enterprise code, eq_cloud cleanup and website-domain swap → start
  → neutralize → update-all → rpc.execute), the dev branch is a grouped step
  checkbox with per-step argument prompts. Secrets never land in the YAML: the
  assistant optionally writes a 0600 env_file (merge-aware for existing files)
  and auto-detects every `{{ env.X }}` reference for the checklist. Every
  generated playbook is round-trip validated through the runner's own
  `_validate_playbook` before it is written.
- **`odoodev playbook create --answers file.json --non-interactive`** — the
  GUI/agent submission endpoint: the identical answers dict the wizard builds,
  as a JSON file; one shared generator core (`core/playbook_builder.py`), so
  wizard and GUI can never drift. Structural validation reports ALL problems at
  once; existing output/env files are refused without `--force`.
- **`odoodev playbook schema --json`** — machine-readable wizard field schema
  (sections, field types, defaults, conditionals, SQL presets, per-step arg
  specs; `schema_version: 1`) as the GUI form-rendering contract
  (`core/playbook_schema.py` is the single source of truth for both frontends).
- **`odoodev playbook validate PLAYBOOK [--json]`** — non-executing validation
  via the runner's `load_playbook()`.
- **New server-mode step `server.rebuild`** — full Odoo container rebuild via
  the deployed `update_docker_odoo.py` (myodoo-docker): release fetch by access
  code, `docker build`, container recreation. Args: `container` (defaults to
  the target's `odoo_container`), `script_path` (`~/update_docker_odoo.py`),
  `config` (`~/docker2update.yaml`), `timeout` (7200s), `extra_args`. Exit code
  is the contract. Place it before `container.stop` + `server.restore` — the
  script starts the container itself.
- `output.password_input()` — masked questionary prompt for secret values.
- New doc `usage/playbook.md`; ~90 new DE/EN i18n keys (`playbook.*`).

## Version 0.53.0 (14.07.2026)

### Added
- **`odoodev config paths [VERSION] --json`** — machine-readable per-version
  inventory of all editable config files: `native_dir`/`conf_dir`/`myconfs_dir`
  plus path + exists flag for `.env`, `docker-compose.yml`, `requirements.txt`,
  `repos.yaml`, `postgresql.conf`, the `odoo{version}_template.conf` and the
  latest generated `odoo_YYMMDD.conf`. Respects `repos.yaml` `paths.template` /
  `paths.config_dir` overrides. Without `--json` a human-readable table is
  printed. Primary path-discovery surface for odoodev-gui and agents.

### Changed
- Template/config-dir resolution extracted into reusable
  `resolve_config_paths()` + `latest_generated_conf()` helpers in
  `core/odoo_config.py`; `repos` config generation now uses the shared helper
  (no behavior change).

## Version 0.52.0 (14.07.2026)

### Added
- **`odoodev capability-card`** — the tool now serves its own agent capability
  card: prints `usage/AGENT.md` as raw Markdown on stdout with the version
  header injected live from `__version__` (the card can no longer go stale).
  The card is bundled into the wheel via hatchling force-include
  (`usage/AGENT.md` → `odoodev/data/AGENT.md`); in editable/repo checkouts the
  command falls back to `usage/AGENT.md` directly. Primary self-description
  surface for LLM agents — no repo or website lookup needed.

### Changed
- `usage/AGENT.md` refreshed: version header, new **Self-serve** pointer,
  `capability-card` row, missing flags added (`run --steps`, `start -y/--yes`,
  `venv setup --python-version`), machine-readable outputs section extended.

## Version 0.51.1 (13.07.2026)

### Fixed
- **`odoodev doctor` (version-less run) no longer prints a bogus
  "PostgreSQL not accessible on localhost:0" warning.** Without a version
  there is no PostgreSQL port to probe; the check was already excluded from
  the summary table but its detail line still leaked — `run_all_checks`
  now skips the probe entirely when no port is given.

## Version 0.51.0 (13.07.2026)

### Fixed
- **Live per-step playbook output.** `odoodev run` previously executed the entire
  playbook before printing any step result — GUIs and pipes consuming
  `--output json` saw all `step_done` NDJSON lines only after the run finished.
  `PlaybookRunner.execute()` now accepts an `on_step` callback and the CLI emits
  each step result (NDJSON line or Rich text line) immediately when the step
  completes, so long-running server playbooks (`server.backup`/`server.restore`)
  show real-time progress. Output content and ordering are unchanged.

### Added
- **`odoodev run --steps [--output json]`** — machine-readable capability listing
  of all valid playbook step commands, annotated with `mode: dev|server`. Lets
  GUIs and agents discover the step surface instead of hardcoding it. New
  `SERVER_COMMANDS` export in `odoodev.core.playbook` classifies the 8
  server-mode steps.

## Version 0.50.0 (12.07.2026)

### Added
- **Server-mode playbooks: automated live -> test database mirroring on customer servers.**
  odoodev playbooks can now run on production servers where Odoo + PostgreSQL exist only
  as Docker containers (`live-odoo`/`live-db`, `test-odoo`/`test-db`) — no dev layout, no
  host psql, no published DB ports. New top-level playbook sections: `targets:` (named
  Odoo/DB container pairs with db name, owner and data dir), `env_file:` (secrets loaded
  into `{{ env.X }}`, file values win over process env; never stored in YAML) and `rpc:`
  (connection for RPC steps, falling back to `ODOO_URL`/`ODOO_USER`/`ODOO_PASSWORD`/
  `ODOO_DATABASE`/`ODOO_PORT` from the env_file). Example: `data/examples/playbooks/server-mirror.yaml`.
- **New playbook steps:**
  - `container.stop` / `container.start` — idempotent Docker lifecycle for a target's
    odoo/db container.
  - `server.backup` — fresh dump + filestore archive from the live pair, written as
    container2backup-compatible `{db}_{container}_dockerbackup_{YYYY-MM-DD_HH-MM-SS}.tar.zst`.
  - `server.restore` — restore into the test pair: drop + `CREATE DATABASE ... TEMPLATE
    template0`, dump via `docker exec psql`, filestore swap on the host data dir (resolved
    via `docker inspect` mounts — works for bind mounts and legacy named volumes), sessions
    cleanup, `chown -R 1000:1000`; plus opt-in psql sanitize steps reusing the existing
    `db restore` machinery (`deactivate_cron`, `neutralize` bank-sync, `anonymize`, `wipe`,
    `purge_transactions`, `purge_master_data`). Backup source is either an explicit file or
    the newest file matching a glob pattern (`newest_in_dir`, by mtime or filename timestamp).
    Refuses to run while the target Odoo container is up, and hard-errors on backups without
    a filestore (no silent half-mirrored state).
  - `server.neutralize` / `server.update-all` — `odoo-bin neutralize` / `-u all
    --stop-after-init` via `docker exec` inside the *running* Odoo container (place after
    `container.start`); update-all restarts the container afterwards by default.
  - `sql.execute` — arbitrary playbook-defined SQL statements (list, with Jinja templating)
    or a SQL file against a server target — or, without a target, against the dev
    environment's PostgreSQL.
  - `rpc.execute` — declarative Odoo RPC via `odoorpc-toolbox` (new optional extra:
    `uv pip install 'odoodev-equitania[rpc]'`): `model` + `method` + `args`/`kwargs`, or
    `domain` + `values` for search-then-write.
- **`pg_exec_container()` context manager** (`core/database.py`) — routes every psql/
  pg_dump/createdb/dropdb call through `docker exec -i <container>` by explicit container
  name (context-local, never cached), so the whole existing backup/restore/sanitize
  machinery works unchanged against containers that publish no ports.

### Changed
- **Jinja rendering of step args is now recursive** — `{{ vars.x }}`/`{{ env.X }}` work
  inside nested mappings (`backup_source:`) and lists (`statements:`), not only in
  top-level string values. Existing playbooks are unaffected.
- `create_database()` accepts a `template` parameter (dev default `template1` unchanged;
  server restores use `template0`) and sets the connecting user as explicit owner.

## Version 0.49.1 (10.07.2026)

### Fixed
- **Master-data purge no longer aborts on transient wizard tables.** On a real Odoo 16
  DB, `db restore --sanitize` (and standalone `db purge-master-data`) rolled back with
  `odoodev-purge-abort: unhandled FK account_payment_register.partner_id still references
  a partner to delete`. `account_payment_register` is an Odoo TransientModel (the "Register
  Payment" wizard) whose `partner_id` FK is `NO ACTION`, so it fell into the drift guard's
  "unhandled" bucket and blocked the whole purge. odoodev now introspects
  `ir_model.transient` and clears such throwaway wizard tables wholesale before deleting the
  partners — generically, so every current and future wizard table is handled, not just a
  hand-maintained list. Non-transient unknown FKs still trigger the guard abort (protecting
  real master data added by custom/OCA modules); if the `ir_model` lookup fails, the code
  falls back to the conservative guard.

## Version 0.49.0 (10.07.2026)

### Fixed
- **Destructive confirmation prompts unified to a plain `y/N`.** The bulk `db drop`,
  `db purge-master-data` and the `db restore` master-data-purge step previously
  demanded typing the exact record count (`Type 3334 to confirm …`) and aborted
  silently on anything else — so an operator answering `yes` (as every other prompt
  expects) cancelled the operation without any hint that the input was invalid. All
  three now use the standard `confirm()` (`y/N`, default No); the loud multi-line
  WARN block is retained and `-y/--yes` still skips the prompt entirely.
- **Garbled post-restore output under the docker-exec psql fallback.** When host
  psql/pg_dump are absent, database commands run via `docker exec -i <container>`.
  With the controlling TTY as stdin, the docker client switched the terminal to raw
  mode (ONLCR off) and left it there, so every log line from the sanitize pipeline
  onward ran together without line breaks. The psql/pg_dump and `odoo-bin neutralize`
  subprocesses now run with `stdin=subprocess.DEVNULL`, keeping the terminal
  untouched (calls that pipe a dump/script via stdin are unaffected).

## Version 0.48.0 (09.07.2026)

### Changed
- **`--sanitize` now performs a full "template-DB from production" reset (BREAKING).**
  Previously `--sanitize` only anonymized data and never deleted master records.
  It now additionally runs a new **`--purge-master-data`** step that DELETES all
  movement data (stock/sale/purchase/account/MRP/POS), CRM leads, HR employee
  records, helpdesk tickets, messages/activities and communication artifacts, the
  customer/vendor/contact partners, and the attachments of every removed record.
  **Kept:** products, pricelists, users (+ their partner), companies (+ their
  partner) and configuration. Opt out with `--no-purge-master-data`; the deletion
  requires typing the partner count to confirm (skipped with `-y`, so scripted
  `--sanitize -y` now deletes master data — review your automation).

### Added
- **`--purge-master-data/--no-purge-master-data` restore flag + standalone
  `odoodev db purge-master-data` command** (`-n`, `--dry-run`, `-y`). Runs one
  `session_replication_role = replica` transaction (superuser required): empties the
  movement + content cascade closures, deletes non-user/company partners following
  the FK graph (multi-hop cascade children removed, SET-NULL back-references nulled,
  the keep-set includes each kept partner's parent/commercial ancestors so nothing
  dangles), then deletes the attachments of the removed records — product images and
  system assets are never targeted. Aborts with no deletion (rollback) if the cascade
  would reach a protected master table or if an unhandled RESTRICT FK still references
  a to-be-deleted partner (drift guard). `--dry-run` reports the impact without
  deleting.
- **`--anonymize` also keeps the own company's partner legible.** The res_partner
  anonymization keep-set now excludes `res_company` partners too (not just
  `res_users`), consistent with the master-data purge keep-set.

## Version 0.47.0 (09.07.2026)

### Added
- **`db drop`: bulk / multi-database deletion.** Cleaning up after many failed
  test runs no longer means dropping databases one at a time. New options on
  `odoodev db drop`:
  - `-m/--multi` — interactive checkbox multi-select (reuses the `[✔]`/`[ ]`
    checkbox helper); single-select stays the default without the flag.
  - `-n/--name` is now **repeatable** (`-n a -n b`) for non-interactive bulk drops.
  - `--all` — target every non-system database at once.
  - `--filter TEXT` — narrow the candidates to names containing TEXT (e.g.
    `--filter test_`); combines with `--all` and `-m`.
  - `--terminate-connections` — kill active connections per database before
    dropping (reuses `terminate_connections`); without it a database held open by
    a running Odoo server fails and is reported in the tally.

  Safety: system databases (`postgres`/`template0`/`template1`) are never offered
  and are rejected when named explicitly; the three selection modes are mutually
  exclusive; bulk deletions (`>1` database) require typing the exact count to
  confirm (single-database drop keeps the simple yes/no prompt). Each database's
  filestore is removed on success, and a final tally reports dropped vs. failed
  (exit code 1 if any failed).

### Fixed
- **`--anonymize` no longer renames internal users.** The `res_partner`
  anonymization also hit the partners linked to `res_users`, so after a sanitize
  the user list showed Faker names even though `res_users` itself is deliberately
  left untouched — which made it hard to keep track of who is who while testing.
  Partners referenced by a `res_users.partner_id` are now excluded from every
  `res_partner` anonymization pass (per-row Faker + the static `eq_birthday`
  wipe), so internal users keep their real name and contact data. Opt into user
  anonymization explicitly with `--anonymize-users` as before.

## Version 0.46.2 (09.07.2026)

### Fixed
- **`db restore --uninstall-modules`: singleton crash on multi-module uninstall.**
  The `odoo-bin shell` script called `button_immediate_uninstall()` on the whole
  recordset. Third-party modules commonly override that method with singleton
  assumptions (e.g. `simplify_access_management` reads `self.name`), so uninstalling
  two or more modules failed with `Expected singleton: ir.module.module(...)` —
  exactly on the invasive modules this feature exists to remove. Modules are now
  uninstalled one at a time, in the given order, with a fresh environment per
  iteration (each uninstall rebuilds the registry). A module cascade-uninstalled by
  a previous iteration is reported as `not-installed`; a failing module no longer
  blocks the remaining ones (`odoodev-uninstall: failed <name>` marker, traceback on
  stderr, non-zero exit at the end so the existing continue/abort prompt still fires).
- **Uninstall failure output keeps the stdout markers.** `run_uninstall_modules()`
  now returns stdout + stderr on failure instead of stderr only, so the
  `odoodev-uninstall:` markers show which modules still succeeded before the error.
- **`db users` TUI always showed "No users found".** `list_users()` built one
  tab-joined text column (`|| E'\t' ||`) and split the psql output on tabs — but
  psql's default aligned format renders embedded tabs as spaces, so no line ever
  parsed into the expected 6 fields and every database appeared empty. On top,
  the `::text` boolean casts produce `true`/`false` while the parser compared
  against `t`. Row queries now run through a new `_run_psql_tuples()` helper
  (`psql -t -A -F <tab>`: one line per row, literal tab bytes, booleans natively
  `t`/`f`) and select six plain columns. Verified against a live v18 database
  (admin user listed with correct active/2FA flags).

## Version 0.46.1 (09.07.2026)

### Added
- **`-c` / `--config` option for `odoodev start`.** When multiple `odoo_*.conf`
  files exist in `myconfs/` for different systems, a specific config can be selected
  explicitly instead of relying on the glob-based latest-wins selection
  (`_find_odoo_config` sorts `odoo_*.conf` lexicographically and takes the last).
  Usage: `odoodev start 18 -c ~/gitbase/v18/myconfs/odoo_custom.conf`.
  Without `-c`, the existing glob logic is unchanged. The option also accepts
  relative paths (expanded via the `ExpandedPath` Click type). A non-existent
  override path exits with a clear error (no generate-prompt, since the operator
  chose it explicitly).
- **Playbook `config` arg for the `start` step.** The automation handler
  `handle_start` now reads `args.get("config")` and uses it directly when present,
  bypassing `_find_odoo_config`. A missing override path produces a `StepResult`
  error. Without the arg, the glob-based discovery runs as before.
  Example:
  ```yaml
  - name: start
    args:
      config: ~/gitbase/v18/myconfs/odoo_custom.conf
  ```

## Version 0.46.0 (09.07.2026)

### Fixed
- **Second-order SQL injection in `_null_repair_targets`.** The purge introspection
  helper interpolated DB-sourced `regclass::text` table names into a SQL `IN (...)`
  clause without the `_check_identifier` guard that every other DB-content-driven
  builder in the same module applies. A maliciously double-quoted table name in a
  restored backup could smuggle SQL through the introspection SELECT. The guard now
  validates every `closure` element before interpolation, matching the protection
  already present in the downstream `DELETE`/`UPDATE` statements.

### Changed
- **`VersionConfigProtocol` replaces 13 `# type: ignore[attr-defined]`.** A new
  structural `Protocol` in `version_registry.py` declares the `VersionConfig`
  attributes used by `container_backend.py` and `start.py`. All `version_cfg: object`
  parameter types are now `VersionConfigProtocol` (or `VersionConfigProtocol | None`),
  eliminating 8+5 `type: ignore[attr-defined]` comments and enabling `warn_unused_ignores`
  in the new mypy config to catch future regressions.
- **`db restore` refactored into `RestorePipeline` class.** The 283-line `db_restore`
  command body is now a ~85-line orchestrator that delegates post-restore processing
  (uninstall → deactivate-cron → neutralize → anonymize → wipe → purge → anon-users →
  recompute) to a new `RestorePipeline` class with one method per step. `RestoreOptions`
  dataclass encapsulates the tri-state flag reconciliation. No behavioral change — all
  flags, messages, exit codes and step ordering are identical.
- **Narrowed `except Exception` in `migrate.py` `_check_container_running`.** The broad
  catch is now `(FileNotFoundError, subprocess.TimeoutExpired, subprocess.SubprocessError)`,
  matching the actual failure modes (Docker not installed, timeout, subprocess error)
  instead of silently swallowing all exceptions.

### Added
- **mypy configuration.** `[tool.mypy]` section in `pyproject.toml` with
  `warn_unused_ignores`, `warn_redundant_casts`, `no_implicit_optional`. Per-module
  overrides for Click decorator (`cli.py`), Textual framework overrides (`tui/*`),
  and Rich `Any`-returning APIs (`output.py`, `container_backend.py`, etc.). `mypy odoodev`
  now passes clean (54 source files, 0 errors).
- **`SECURITY.md`.** Responsible-disclosure policy (security@equitania.de, 90-day
  window) covering the `odoodev` CLI tool itself — relevant because the tool handles
  database credentials, SSH keys, and `.pgpass` files.
- **`.pre-commit-config.yaml`.** Local pre-commit hooks for ruff (check + format) and
  mypy, scoped to `odoodev/` and `tests/`. Optional for contributors; no CI dependency.
- **Pre-existing mypy issues fixed.** `git_ops.py` lambda replaced with a typed helper
  function; `venv_manager.py` `subprocess.run` missing `text=True` added — both
  surfaced by the new mypy config.

## Version 0.45.0 (08.07.2026)

### Added
- **`odoodev db users` — interactive TUI for user management after a restore.** Textual-based
  user browser (Login / Name / 2FA / Active columns, live search with `/`, portal-user toggle
  with `a`, DB switch with `d`): `p` sets a new password (stored as an Odoo-compatible
  `pbkdf2_sha512` hash, input pre-filled with the team dev password), `t` disables TOTP
  two-factor authentication (clears `res_users.totp_secret` and removes `auth_totp_device`
  trusted devices, both schema-guarded so databases without `auth_totp` are a safe no-op).
  Without `-n` the database picker opens inside the TUI. New core helpers `list_users()`,
  `set_user_password()`, `disable_user_2fa()`.
- **Module uninstall before the sanitize pipeline.** Some installed modules conflict with the
  sanitize steps — `odoodev db restore` now accepts `--uninstall-modules mod1,mod2`
  (technical names) and, when run interactively with a sanitize step enabled and no flag
  given, asks which modules to uninstall (Enter skips). The uninstall runs via
  `odoo-bin shell` (`button_immediate_uninstall`) BEFORE deactivate-cron/neutralize/
  anonymize/wipe; not-found / not-installed names are reported as warnings, not errors.
  On uninstall failure the interactive flow asks whether to continue the sanitize pipeline
  (default: abort). Also available standalone as `odoodev db uninstall [-n DB] -m mod1,mod2`
  and as playbook arg `uninstall-modules` (string or YAML list) for `db.restore`.
- **`db restore` gained `-y/--yes`** to skip its interactive prompts (module-uninstall
  question, uninstall-failure confirmation) for scripted use.

### Changed
- **Apple Container is only offered on macOS.** The runtime picker in `odoodev start`
  (PostgreSQL not running) and the setup wizard no longer list Apple Container on Linux —
  on non-macOS hosts the picker collapses to a simple "Start it with Docker?" confirm.
  A configured `container_runtime: apple` (e.g. synced config) falls back to Docker with a
  warning; an explicit `--runtime apple` on non-macOS errors out; `config set
  container_runtime apple` warns but still persists (shared-config friendly). New guard in
  `get_backend()` as the single enforcement point.

## Version 0.44.4 (06.07.2026)

### Changed
- **v18 example requirements aligned with the prepare-18 base image (security + chatbot).**
  Same treatment as v0.44.3 did for v19: brought
  `odoodev/data/examples/v18/requirements.txt` to the prepare-18 state — nine CVE bumps
  (bleach 6.4.0, pdfminer.six 20260107, cryptography 46.0.7, python-ldap 3.4.5,
  urllib3 2.7.0, requests 2.33.0, zeep 4.3.3, idna 3.15, cbor2 5.9.0), lxml to the
  Odoo 18 pin (5.4.0), and the stale AI/Chatbot pins realigned to eq-chatbot-core 1.17.2
  (eq-chatbot-core >=1.17.2, openai >=2.0.0, anthropic >=0.90.0,<2.0.0, pydantic >=2.11.0,
  click <9.0.0). Verified: clean resolve, residual OSV set identical to prepare-18/19.

## Version 0.44.3 (06.07.2026)

### Changed
- **v19 example requirements aligned with the prepare-19 base image (security + chatbot).**
  Brought `odoodev/data/examples/v19/requirements.txt` to the same state as
  `ci-myodoo/prepare-19`: bumped nine packages for known CVEs (bleach 6.4.0, pdfminer.six
  20260107, cryptography 46.0.7, python-ldap 3.4.5, urllib3 2.7.0, requests 2.33.0,
  zeep 4.3.3, idna 3.15, cbor2 5.9.0), aligned lxml to the Odoo 19 pin (5.4.0), and fixed
  the stale AI/Chatbot pins that lagged behind eq-chatbot-core 1.17.2 (eq-chatbot-core
  >=1.17.2, openai >=2.0.0, anthropic >=0.90.0,<2.0.0, pydantic >=2.11.0, click <9.0.0).
  Verified: clean resolve, residual OSV set now identical to prepare-19.

## Version 0.44.2 (06.07.2026)

### Added
- **Anonymization extended to more Equitania `res_partner` PII fields.** Building on
  v0.44.1's `eq_firstname`, anonymization now also blanks the custom name lines
  `eq_name2`/`eq_name3` and the address district `eq_citypart` (per-row), and nulls
  the date-of-birth `eq_birthday` (via the schema-filtered static pass, since it is a
  Date column). All column-filtered → no-op on non-Equitania databases. Verified
  end-to-end: populated values became NULL after anonymization.

## Version 0.44.1 (06.07.2026)

### Added
- **Anonymization now covers the Equitania `eq_firstname` field.** On databases with
  the `eq_res_partner` module, the custom first-name column held a real first name
  that anonymization missed, and it also fed the stored `complete_name`
  (`@api.depends(..., "eq_firstname")`) — so overviews still showed the real given
  name. `eq_firstname` is now Faker-anonymized on person records and added to the
  recompute triggers so `complete_name` is refreshed. Column-filtered, so it is a
  no-op on non-Equitania databases.

## Version 0.44.0 (06.07.2026)

### Added
- **`db purge` — reset a database to a clean transactional state for stress tests.**
  New standalone command `odoodev db purge` and restore flag `--purge-transactions`
  that delete all movement data (stock moves/pickings, sale & purchase orders,
  accounting moves/payments/reconciliations, MRP, POS) and zero on-hand stock,
  while **keeping products, pricelists, partners, users and configuration**.
  Combine with `--anonymize` (`odoodev db restore … --purge-transactions --anonymize`)
  for an anonymized, movement-free copy. `--purge-transactions` is a separate opt-in,
  NOT part of `--sanitize`. `db purge --dry-run` lists the target tables without
  deleting; the standalone command prompts for confirmation (skip with `-y`).
  - Mechanism: the ON-DELETE-CASCADE closure of the movement roots is DELETEd in one
    transaction with `session_replication_role = replica` (FK enforcement off), then
    the `ON DELETE SET NULL` back-references from kept tables (e.g.
    `res_company.account_opening_move_id`) are nulled. A plain `TRUNCATE … CASCADE`
    is deliberately **not** used: Postgres' TRUNCATE ignores each FK's ON DELETE
    action and would also wipe `res_company` and everything chained off it. A safety
    pre-check aborts (no deletion) if the closure would reach a protected master
    table (custom/OCA CASCADE FK), and the purge requires a superuser role.
  - Playbook-addressable as `db.purge`; also runs inside `db.restore` via
    `purge-transactions: true`.

### Fixed
- **Anonymized data now shows correctly in kanban/list overviews.** Raw-SQL
  anonymization changed `res_partner.name` etc. without going through the ORM, so
  the stored computed field `complete_name` (which `display_name` reads) stayed at
  the original value — kanban cards and the invoice partner column kept showing the
  real names. `db restore --anonymize` now recomputes the affected stored computed
  fields via `odoo-bin shell` (`modified()` + `flush_all()`), and a standalone
  `odoodev db recompute` triggers it manually. Auto-runs after `--anonymize`
  (disable with `--no-recompute`); gracefully skipped when the dev env
  (venv/odoo-bin/conf) is not ready.

## Version 0.43.0 (06.07.2026)

### Changed
- **BREAKING: `db restore` leaves the restored database completely untouched by default.**
  All post-restore processing is now opt-in instead of opt-out — previously
  cron deactivation, neutralize and anonymize ran unless explicitly disabled,
  which made it easy to end up with a half-processed database without noticing.
  New flag surface:
  - `--deactivate-cron` — deactivate crons/mail/fetchmail (was: on by default)
  - `--neutralize` — native `odoo-bin neutralize` + bank-sync cleanup (was: on by default)
  - `--anonymize` — Faker GDPR anonymization, now **only** the per-row Faker
    updates and HR PII wipes (was: on by default and bundled with deletion)
  - `--wipe` — **new**: the content deletion split out of anonymize
    (mail_message bodies/subjects, ir_attachment index content, linkage-table
    DELETEs)
  - `--sanitize` — **new** convenience flag enabling deactivate-cron +
    neutralize + anonymize + wipe at once; explicit `--no-*` flags win
  - `--anonymize-users` — now works standalone (no longer requires
    `--anonymize`), still NOT included in `--sanitize`
  A restore without processing flags prints a hint that the database was left
  untouched. Playbook `db.restore` steps follow the same defaults (`sanitize:`,
  `anonymize:`, `wipe:` args added). Core: `wipe_database()` split out of
  `anonymize_database()` in `core/database.py`.

## Version 0.42.2 (06.07.2026)

### Fixed
- **`odoodev start` no longer races Apple Container's PostgreSQL boot.** With `container_runtime: apple`, odoo-bin launched immediately but a requested `-u all` only began after 10-30s: the readiness gate was a bare TCP port check plus a flat `time.sleep(5)`, and the Apple Container micro-VM's port forwarder accepts TCP *before* PostgreSQL inside the VM is ready (VM boot, possibly first-time `initdb`) — so Odoo sat silently retrying its DB connection. New `prerequisites.wait_for_postgres_ready()` polls at the PostgreSQL protocol level (host `pg_isready` when available, otherwise a dependency-free raw-socket SSLRequest probe — no libpq required) with a Rich spinner and 60s timeout. Applied at both `start` gates (initial check fails fast when nothing listens, so the "start services?" prompt still appears instantly; post-`service_up` polls the full timeout) and to `odoodev docker up` for parity. The Docker runtime benefits too (slow container boots are now covered); the compose healthcheck alone was never consulted. 16 new regression tests, including a guard that the flat sleep cannot return.

## Version 0.42.1 (03.07.2026)

### Fixed
- **Migration mode: the target version's stale .env DB_PORT no longer overrides the shared port.** `db backup 18` (and every other `db` command, `start`, playbook steps and the generated odoo.conf) tried the target's regular port (e.g. 18432) instead of the active migration's shared source port (e.g. 16432), because every port resolution preferred `.env` `DB_PORT` over the migration-redirected registry value — only the source version worked, contradicting the documentation. New central resolver `migration_config.resolve_db_port()` with precedence **active-migration target override > .env DB_PORT > registry default**, applied at all eight resolution sites (`db.py`, `automation.py` ×2, `start.py` ×4 incl. `PGPORT` for odoo-bin, `repos.py` config generation). 14 new regression tests; the test suite now also isolates itself from the developer machine's real `~/.config/odoodev/migration.yaml`.

## Version 0.42.0 (03.07.2026)

### Added
- **`odoodev db *`: automatic container exec fallback when host psql/pg_dump are missing.** On migration servers PostgreSQL runs only inside the Docker container and the host has no client tools — previously every `db` command crashed with a raw `FileNotFoundError: 'psql'` traceback. All pg client invocations (psql, pg_dump, createdb, dropdb) now resolve an execution mode per port: host tools when present, otherwise `docker exec -i <container> ...` into the container publishing that port (located via `docker ps`, so migration mode's shared-port redirection just works — no name/version mapping needed). Inside the container the Unix socket is trust-authenticated and the client version always matches the server, which also sidesteps Debian 12's `postgresql-client-15` vs. postgres 16/17 version-mismatch problem. Override with `ODOODEV_PG_EXEC=host|container`. Apple Container runtime is not covered yet (install `libpq` there).
- **Clean, actionable errors instead of tracebacks.** New `_ensure_pg_reachable` precheck in all `db` commands (list, drop, copy, rename, restore, backup, neutralize): unreachable port → "start Docker services"; no host tools *and* no running container → two remediation options (install postgresql-client / `odoodev docker up`). All `database.py` call sites additionally catch `FileNotFoundError` as defense in depth.

### Changed
- **`db restore` / anonymization SQL now pipe dumps via stdin instead of `psql -f`.** Required for the container fallback (the file path does not exist inside the container) and identical in behavior for host mode.

## Version 0.41.1 (02.07.2026)

### Fixed
- **Type safety: two mypy errors resolved** (18 → 16 remaining, rest is the known `cli.py` registration backlog):
  - `commands/start.py`: `_load_env_file()` — explicit `dict[str, str]` annotation for `env_vars`.
  - `commands/env.py`: `env show` — values from `dotenv_values()` (typed `str | None`) are normalized with `(v or "")` before display; a key without a value now renders as empty instead of `None`.
- **Dev dependencies: 13 known CVEs eliminated** (security review 02.07.2026): aiohttp 3.13.5 → 3.14.1 (11 CVEs), idna 3.12 → 3.18 (PYSEC-2026-215), msgpack 1.1.2 → 1.2.1 (GHSA-6v7p-g79w-8964) — all from the textual-dev chain, runtime dependencies were not affected. `pip-audit` is clean.

## Version 0.41.0 (01.07.2026)

### Fixed
- **TUI: the marked text in the log is now actually highlighted on screen.** Two distinct root causes, both fixed:
  1. **Style overlay order.** `render_line` drew the selection via `Strip.apply_style(sel_style)`, but `Segment.apply_style` combines as `(sel_style + segment.style)` — so each segment's *own* background (the log surface colour) overrode the selection background, leaving the highlight invisible even though it was "applied". The span is now rebuilt as `(segment.style + sel_style)` so the selection colour wins. (The old test only checked "something differs", which is why it never caught this — it now asserts the actual selection background is present.)
  2. **Missing repaint.** Textual notifies the widget via `selection_updated`, but the inherited default only calls `self.refresh()`, which clears `_styles_cache` and **not** RichLog's own `_line_cache` (keyed without selection info) — so stale strips survived and an old selection lingered until an unrelated repaint ("old + new" artefact). `SelectableRichLog` now overrides `selection_updated` to clear `_line_cache` and refresh, mirroring Textual's own `Log` widget.

### Changed
- **TUI: mark mode is now unmistakable at a glance.** A persistent hint line above the footer shows `y = mark mode` in normal use; while marking it switches to `◉ MARK · drag to select · y copies · Esc cancels · auto-scroll paused`, the status bar shows the `● MARK` badge, and the FilterBar auto-scroll indicator reflects the paused scroll. The three mode-toggle sites are consolidated into a single `_set_mark_mode()` helper.

## Version 0.40.0 (01.07.2026)

### Fixed
- **TUI: mouse selection in the log finally works — you can now see what you mark.** The real root cause behind four failed attempts (v0.36–0.39): unlike Textual's `Log` widget, `RichLog.render_line` never calls `Strip.apply_offsets`, so it never embeds the `"offset"` style meta the compositor needs to map a mouse position to a content offset. Without it `screen.selections` stayed **empty forever** — the selection was never tracked, the highlight code was never reached (nothing visible), and the terminal emulator's own selection took over, grabbing "all visible lines". `SelectableRichLog.render_line` now embeds the offsets on every line, so selection, the `screen--selection` highlight, and copying all work.

### Changed
- **TUI: explicit selection ("mark") mode, toggled with `y`.** Marking is now a deliberate, tmux-copy-mode-style state instead of always-on auto-copy. Press `y` to enter mark mode: auto-scroll freezes so the content holds still, the log gets an accent border and the status bar shows a `● MARK` badge, and mouse selection is enabled. Drag over the log to mark a region (visibly highlighted). Press `y` again to copy exactly that region and leave the mode, or `Esc` to leave without copying. Outside mark mode the mouse behaves normally (the app no longer claims it) and nothing is ever auto-copied. Selection is gated per-widget via an `allow_select` override; the old auto-copy-on-release handler and the drag-only auto-scroll freeze are removed.

## Version 0.39.0 (30.06.2026)

### Fixed
- **TUI: the mouse selection is now visibly highlighted while marking.** Marking text was effectively blind — `RichLog.render_line` returns its pre-built strips directly and bypasses Textual's Visual/styles pipeline, so the selection (tracked in `screen.selections`, which is what `y` copies) was never drawn on screen. `SelectableRichLog.render_line` now applies the `screen--selection` component style to the selected span of each line (mirroring Textual's own per-line selection rendering), using content-absolute coordinates that match `get_selection` — so the highlight and the copied text cover exactly the same region. The selection style is also made opaque/high-contrast (`background: $accent; color: $text`) instead of Textual's barely-visible default (`$primary 50%`).
- **TUI: dragging the mouse over the log now copies on release — no key needed (Claude-Workbench-style).** Reinstates the v0.36.0 `on_text_selected` auto-copy that was reverted in v0.37.0 because every release "grabbed all visible lines" in the live, auto-scrolling log. Root cause: Textual maps the screen cursor position to a log row against the widget's *current* scroll offset on every mouse-move, so a log that keeps auto-scrolling mid-drag makes the same screen position land on a different row each time. `LogViewer` now freezes `auto_scroll` for the duration of a click/drag and restores it on release, so the mapping — and the resulting selection and copy — stays pinned to what was actually dragged. The `y` key remains as a manual fallback.

## Version 0.38.0 (30.06.2026)

### Changed
- **TUI: copy the mouse-marked selection with the `y` key (yank), not `Ctrl+C`.** `Ctrl+C`/`Cmd+C` are intercepted by virtually every terminal (Terminus, iTerm, Terminal.app, Linux terminals) as interrupt / their own copy and never reach the TUI, so they were unusable. Copying the marked selection is now bound to a dedicated, terminal-independent letter key — `y` (vim-style yank): mark a region with the mouse (it stays highlighted), then press `y` to copy **exactly** that region. With nothing marked, `y` is a no-op with a hint. The `c`/`e`/`w` line-copy shortcuts are unchanged.

## Version 0.37.0 (30.06.2026)

### Changed
- **TUI mouse copy reworked — mark + `Ctrl+C` instead of auto-copy on release.** The v0.36.0 auto-copy-on-mouse-release proved unusable in a live, auto-scrolling log: every button release grabbed some (often large) selection and copied "all visible lines" with a toast. Now the mouse only **marks** a region (the dragged area is highlighted) and copying happens **only** on a deliberate `Ctrl+C`/`Cmd+C`, which copies **exactly** the marked selection. (On macOS the terminal often intercepts `Cmd+C`; `Ctrl+C` is the reliable key.) The `c`/`e`/`w` line-copy shortcuts are unchanged. The `on_text_selected` auto-copy handler was removed; the underlying `SelectableRichLog.get_selection` and `pbcopy`/`xclip`/`xsel` clipboard backend remain.

### Fixed
- **Brittle `db copy` test made robust.** `test_copy_active_connections_abort_without_flag` asserted on raw Rich output and broke when the warning line wrapped "active connection(s)" across lines (console-width dependent). The assertion now strips ANSI codes and collapses whitespace before checking — the command behaviour (exit 1 + active-connection warning) is unchanged.

## Version 0.36.0 (30.06.2026)

### Added
- **TUI: auto-copy mouse text selection to clipboard on release** — in the runtime TUI's log view, selecting text with the mouse now copies it to the clipboard the moment the mouse button is released (Claude-Workbench-style), with a brief `N line(s) copied to clipboard` toast. No `Ctrl+C` keypress needed. A plain focus-click does **not** overwrite the clipboard (Textual clears a non-drag selection before the copy fires), and the existing `Ctrl+C`/`Cmd+C` and `c`/`e`/`w` copy paths are unchanged. Reuses the existing `pbcopy`/`xclip`/`xsel` clipboard backend with OSC-52 fallback.

## Version 0.35.0 (29.06.2026)

### Fixed
- **`Ctrl+C` now stops the Odoo server cleanly** — server modes (normal/`--dev`/`--test`) launch `odoo-bin` in its own session (`start_new_session=True`), so `Ctrl+C` in the terminal reaches only `odoodev`, which forwards a `SIGTERM`→`SIGKILL` to the whole Odoo process group. Previously only the master process was killed and forked workers survived, keeping the Odoo port occupied (especially visible with the Apple Container runtime). The interactive `--shell` mode keeps the foreground process group (no `SIGTTIN` on the REPL).

### Added
- **Persist the runtime choice from `start`** — when PostgreSQL must be started and the selected runtime (interactive choice or `--runtime` override) differs from the stored default, `start` now offers `Save '<runtime>' as default runtime?` and writes `container_runtime` to the global config. No more passing `--runtime apple` on every invocation.
- **Apple Container visibility** — after `start` provisions PostgreSQL via Apple Container it prints the container name (`{user}-dev-db-{version}-native`) with the hint to inspect via `container ls` (not `container machine list`, which only lists VM infrastructure). `odoodev docker status --runtime apple` now also names the expected container before listing.
- **Apple Container end-to-end guide** — new `usage/apple-container.md` documents prerequisites (macOS 26, Apple silicon), how to set the runtime as default, start/status/stop, and troubleshooting. `usage/AGENT.md` regenerated for 0.35.0 (documents `bench` and `--runtime`).

## Version 0.34.0 (28.06.2026)

### Added
- **Switchable container runtime: Docker or Apple Container** — the local PostgreSQL service can now run on Docker (via docker-compose, default, unchanged) **or** Apple Container (via a single `container run`, mirroring the compose service: name, named volume, published port, credentials and `postgresql.conf`). A new global setting `container_runtime` (`docker` | `apple`) selects the default:
  - `odoodev config set container_runtime apple` / shown in `odoodev config show`.
  - The interactive `odoodev setup` wizard asks for the runtime.
  - `odoodev start --runtime docker|apple` overrides per call; when PostgreSQL is not running, `start` offers an interactive runtime choice (Docker / Apple Container / skip).
  - `odoodev docker up|down|status|logs` now act on the configured runtime (with a `--runtime` override) — despite the group name, they manage whichever runtime is active.
  - `odoodev init` starts the service via the configured runtime.
  - `odoodev doctor` checks the configured runtime's prerequisites (Docker+Compose, or Apple Container).
- **Container runtime abstraction extended** — `ContainerBackend` gained a dev-service lifecycle (`service_up/down/status/logs`); `DockerBackend` delegates to docker-compose (behaviour unchanged), `AppleContainerBackend` provisions the dev postgres directly. New helpers `build_dev_spec()`, `read_env_file()`, `resolve_runtime()`, `get_active_backend()`. The Apple data volume uses the `PGDATA` subdirectory workaround (EXT4 `lost+found`).

### Notes
- Docker remains the default — existing setups are unaffected until `container_runtime` is changed.
- Apple Container requires macOS 26 on Apple silicon (see 0.33.0 / `odoodev bench`).

## Version 0.33.0 (28.06.2026)

### Added
- **`odoodev bench` — PostgreSQL performance: Docker vs Apple Container** — a new benchmark command provisions an *isolated* PostgreSQL container (dedicated name/volume/port, on database `odoodev_bench` — existing dev databases are never touched) under each available runtime and compares **cold start**, **transaction throughput** (`pgbench`, with a psql-throughput fallback when pgbench is absent), **bulk I/O** (timed bulk `INSERT` + index build) and a best-effort **idle memory/CPU** snapshot. Results are shown side by side with the per-metric winner highlighted and a suggested default runtime. Both runtimes use the raw `run` path with identical flags (`-p`/`-v`/`--shm-size`/`-e`), so the comparison isolates the runtime/storage layer. Flags: `--runtime docker|apple|both` (default both), `--duration`, `--scale`, `--port`, `--keep`. Phase-1 decision gate for adopting Apple's `container` (https://github.com/apple/container, v1.0.0, macOS 26) as a Docker alternative — no configuration is changed yet.
- **Container runtime abstraction (`core/container_backend.py`)** — a thin `ContainerBackend` interface with `DockerBackend` and `AppleContainerBackend` implementations (raw `run`/`stop`/`volume`/`pull`/`stats`) plus a `PostgresSpec` dataclass and `get_backend()` factory. Foundation for the upcoming switchable Docker/Apple Container runtime selection.
- **`check_apple_container()` prerequisite** — probes the `container` CLI presence and a live `container system status`, mirroring the existing Docker check.

## Version 0.32.0 (24.06.2026)

### Added
- **`odoodev db restore` checks free disk space before extracting** — a new pre-check estimates the uncompressed payload (exact for ZIP via the central directory; conservative `size × 3` heuristic for opaquely-compressed `.tar.zst`/`.7z`/`.tar.gz`/`.gz`) and compares it against the free space on the extraction *and* filestore filesystems. When space is tight it warns with concrete numbers and asks `Continue anyway?` (default no) instead of failing mid-copy with "No space left on device". Toggle with `--no-check-space`. The non-interactive playbook path logs the same warning.
- **`odoodev db restore` can delete the original backup afterwards** — after a successful restore you are asked `Delete original backup file?` (default no — a backup is never removed automatically, since a restore may need a retry). New flags `--delete-backup` (remove without prompting) and `--keep-backup` (never ask/delete) make this scriptable.

### Changed
- **Leaner restore data handling — the filestore is now moved, not copied** — previously the restore held the filestore three times on disk (original backup + extracted temp + copied destination). The destination transfer now uses `shutil.move`, which is an instantaneous rename when temp and `~/odoo-share` share a filesystem (the common case under `$HOME`) and transparently falls back to copy+delete across filesystems — eliminating the transient double-storage. `--keep-temp` still copies (so the extracted temp stays intact for debugging). The playbook restore path was aligned to the same logic and now also routes its temp dir through `get_restore_temp_dir` (disk-backed on Linux, not tmpfs).

## Version 0.31.4 (23.06.2026)

### Added
- **`odoodev db backup` supports `.tar.zst` stream backups** — a third backup type (`--type tar.zst`) now produces a Zstandard-compressed tar (`dump.sql` + `filestore/`) matching the Equitania backup server (`container2backup` v4.7.0+) and the restore added in 0.31.2. Implemented symmetrically to the restore: a Python `tarfile` stream is piped into the `zstd` CLI (no `zstandard` package needed). Well suited to large databases with a big filestore. A new `--level/-l` option sets the zstd compression level (1=fastest .. 19/22=smallest, default 5, multi-threaded `-T0`). The interactive backup-type prompt lists `TAR.ZST` alongside `SQL` and `ZIP`, and the command fails early with an install hint if the `zstd` CLI is missing.

## Version 0.31.3 (19.06.2026)

### Fixed
- **Interactive backup-file prompt rejected valid paths with surrounding whitespace** — when a path pasted (or autocompleted) into `odoodev db restore`'s `Backup file:` prompt carried a trailing space or newline, `os.path.exists` failed and the restore aborted with "File not found" even though the file existed. `path_input` now strips surrounding whitespace before expanding `~`, so all interactive path prompts (restore, copy, …) tolerate stray whitespace.

## Version 0.31.2 (19.06.2026)

### Added
- **`odoodev db restore` supports `.tar.zst` stream backups** — the Equitania backup server (`container2backup` v4.7.0+) now produces a Zstandard-compressed tar (`dump.sql` + `filestore/`) for large databases instead of a staged ZIP/7z, avoiding the threefold disk overhead. Restore decompresses these directly via a `zstd | tarfile` stream (no intermediate uncompressed tar on disk), with path-traversal protection (`filter="data"`). `odoodev doctor` gained a matching `zstd` soft check with per-platform install hints (`brew install zstd` / `apt install zstd`).

## Version 0.31.1 (18.06.2026)

### Added
- **`odoodev doctor` now checks for a 7-Zip CLI** — a new soft check probes `7zz`/`7z`/`7za` so a fresh setup (e.g. Debian/WSL2) is warned up front when `.7z` backups would not be restorable, with the correct per-platform install hint (`brew install 7zip` / `apt install 7zip` / `p7zip-full`).

### Fixed
- **7z backups failed to restore on Debian/WSL2** — `odoodev db restore` only probed the `7zz` and `7z` binaries. Debian's `p7zip` package (without `-full`) ships only `7za`, so 7-Zip was effectively undetected and the restore aborted as "not supported" even though 7-Zip was installed. The extraction now also tries `7za`, and the not-found message names the correct packages per platform (`brew install 7zip`, `apt install 7zip`, `apt install p7zip-full`).
- **wkhtmltopdf install hint was unusable on Linux** — the "not found" message only said what *not* to do. It now points to the patched-Qt `.deb` from `github.com/wkhtmltopdf/packaging/releases` (`sudo dpkg -i …`) for Linux/Debian and keeps the `.pkg` hint for macOS. The detector also searches `/opt/wkhtmltox/bin` (default tarball/.deb location), and the `doctor` summary hint is now OS-aware.

## Version 0.31.0 (16.06.2026)

### Added
- **TUI database backup (`b`)** — back up the running database straight from the TUI. A dialog picks the (editable) target database and backup type (ZIP with filestore, or SQL only); the dump runs in a worker thread so the UI stays responsive and the file lands in `~/Downloads/`.
- **TUI database switch (`d`)** — switch the served database at runtime. A picker lists the available PostgreSQL databases (current one marked and listed first) and restarts Odoo bound to the choice; the status bar updates immediately.
- **TUI module-catalog maintenance (`a` / `k`)** — `a` runs *Update apps list* (`ir.module.module.update_list`) to re-scan the addons path; `k` removes all non-installed modules (`state != 'installed'`) from the catalog. Both run via XML-RPC in a worker thread.
- **Module-CSV export pre-steps** — the export dialog (`x`) gained two checkboxes: *Update apps list before export* and *Remove non-installed modules before export*. Cleanup runs first, then the update, so a CSV exported after a restore reflects only the modules truly installed on the current system.

### Changed
- **`odoodev db backup` now defaults to `~/Downloads/`** — previously the backup landed in the current working directory (`--output` default `.`, effectively `~/gitbase/`). It now follows the same convention as the module-CSV export. `--output` still overrides the destination.

## Version 0.30.1 (15.06.2026)

### Fixed
- **Quick menu (`m`) clipped its last entry (`Load language`)** — the fixed `max-height: 26` cut off the bottom row on normal terminals, hiding the `Load language` action. The menu height is now adaptive (`95%`), so all entries are visible (and the list scrolls on very small terminals). A regression test asserts every action — including `load_language` — is present in the menu.

## Version 0.30.0 (15.06.2026)

### Fixed
- **TUI footer (keybinding bar) was hidden by the version label** — The bottom-right `odoodev v{version}` label was a second `dock: bottom` widget, which Textual places on the *same* bottom row as the `Footer`, covering the `q Quit | m Menu | ? Help` keys. The version label is now a normal flow row directly above the docked footer, so both are fully visible. A regression test asserts the footer and version label occupy different rows.

### Changed
- **Quick menu (`m`) now shows the direct shortcut key for each action** — every entry is prefixed with its key (e.g. `0  All levels`, `s  Save visible log`, `x  Export modules as CSV`), so the menu doubles as a cheat sheet now that the footer only shows `q | m | ?`.

## Version 0.11.0 (15.06.2026)

Semver-correct minor release that promotes the TUI feature work shipped under
0.10.0–0.10.1 to a proper minor version. No functional changes versus 0.10.1 —
this release exists to reflect that the 0.10.x line introduced user-facing
features. Rolled-up highlights of the TUI feature set:

### Added
- **Quick action menu (`m`)** — bottom-anchored menu that folds upward, grouping View / Log / Export / Server actions (arrow keys + Enter); the footer stays minimal (`q Quit | m Menu | ? Help`) on narrow terminals.
- **Module CSV export** (Releasemanager format) with an **editable target-database field** in the dialog.
- **Live database detection** from the Odoo log lines, shown in the status bar.
- **odoodev version shown bottom-right** in the TUI.

### Fixed
- TUI database is resolved from `-d`/`--database` (and the `-- -d <db>` form) instead of being guessed.
- Module export works on Odoo 19 (`state`-based filter; the `installable` field was removed from `ir.module.module` in v19).
- Odoo 19 `/xmlrpc/2` deprecation warning is silenced (correct `xmlrpc` controller logger).

## Version 0.10.1 (15.06.2026)

### Fixed
- **TUI module export crashed on Odoo 19** — The export query filtered on `ir.module.module.installable`, but that field was removed from the model in Odoo 19, raising `ValueError: Invalid field ir.module.module.installable`. The non-installable filter now uses `state != 'uninstallable'` (and installed-only uses `state = 'installed'`), which is the core `state` field present across v16-v19. Behavior is unchanged on v16-v18.
- **Odoo 19 XML-RPC deprecation warning now silenced** — `_add_v19_log_handlers` only muted the `jsonrpc` controller, but the module export uses `/xmlrpc/2`, whose deprecation warning comes from the `xmlrpc` controller. Both controllers are now raised to ERROR on v19+, so the export no longer spams the deprecation warning into the TUI log.

### Added
- **TUI: odoodev version shown bottom-right** — The running odoodev version (`odoodev v{version}`) is now displayed in the bottom-right of the TUI, overlaid on the footer row.

## Version 0.10.0 (15.06.2026)

### Fixed
- **TUI: correct database is now used, not guessed** — `odoodev start <v> --tui -d <db>` (and the `-- -d <db>` form) previously passed the database to `odoo-bin` but the TUI ignored it, falling back to the `db_name` in `odoo.conf` or a hardcoded `v{version}_exam`. The export then targeted the wrong database. The TUI now resolves the database by priority: explicit `--database` → `-d`/`--database` in extra args → `odoo.conf` → fallback. Additionally, the **actually served database is detected live from the Odoo log lines** (`OdooLogEntry.database`) and shown in the status bar, so even a database opened at runtime is reflected.

### Added
- **TUI: quick action menu (`m`)** — A bottom-anchored menu that folds upward (Textual `OptionList`, arrow keys + Enter), grouping View / Log / Export / Server actions. Solves the overcrowded footer on narrow terminals. The footer now shows only `q Quit | m Menu | ? Help`; all direct keys still work and stay reachable via the menu. DE/EN localized.
- **Export dialog: editable target database** — The CSV export dialog now has an editable database field, pre-filled with the live-detected database. The user can override it (or type one when none could be detected). The export uses exactly this database for both the XML-RPC query and the output filename.

## Version 0.9.0 (15.06.2026)

### Added
- **TUI: module CSV export (`x`)** — Export the running instance's module list as an import-compatible Odoo CSV for the Equitania Releasemanager ("Import Module CSV"). A modal dialog offers three scopes: all available modules, all without Enterprise (`license = OEEL-1`), or installed only. Test (`test_*`) and hardware (`hw_*`) modules are always excluded, non-installable modules are dropped, and themes (`theme_*`) are always kept. The file is written to `~/Downloads/modules_{db}_{scope}_{timestamp}.csv` with the header `.id,name,installed_version,display_name`. Reuses the existing XML-RPC client; dialog and notifications are DE/EN localized.

## Version 0.8.0 (11.06.2026)

### Added
- **`odoodev doctor [VERSION]`** — All environment prerequisite checks (uv, Docker, Compose, wkhtmltopdf, pg tools, PostgreSQL port, Node.js + packages, system libs, venv packages) in one Rich summary table with per-check remediation hints. Hard requirements exit 1 on failure; the rest only warn. Includes a PyPI freshness check (2s timeout, graceful offline skip) that announces when a newer odoodev release is available. Wires the previously unused `run_all_checks()` into the CLI.
- **`db copy` / `db rename`** — Copy a database via `createdb -T` or rename it via `ALTER DATABASE`, both including the filestore (copy / move). Active connections (e.g. a running Odoo server) are detected; terminate them interactively or with `--terminate-connections`. All names pass the SQL identifier guard.
- **`config set <key> <value>` / `config edit`** — Change `base_dir`, `language`, `db.user`, `db.password` and `active_versions` from the CLI (validated whitelist, passwords never echoed), or open `config.yaml` in `$EDITOR`. No more hand-editing YAML for routine changes.
- **`venv remove [VERSION]`** — Cleanly delete a version's venv (confirmation unless `--yes/-y`, idempotent, symlink-safe). Counterpart to `venv setup`.
- **Machine-readable `--json` output** for `db list`, `config versions` and `venv check` (non-interactive; exit 1 when the venv is missing) — for scripts, CI and AI agents.
- **Playbook variables** — New `vars:` block plus optional `description:`; step args are rendered through a sandboxed Jinja2 environment with `{{ vars.x }}`, `{{ env.X }}` and `{{ date }}` (ISO). Override per run with `--var/-D KEY=VALUE`. Template errors fail the step and honor `on_error`.
- **`run --list`** — Discover playbooks (`*.yaml`/`*.yml`) in `./playbooks/` and `<native_dir>/scripts/playbooks/` with name, description, source and path (Rich table or `--output json`).
- **TUI: log export (`s`)** — Save the visible (filtered) log buffer to `~/odoodev-logs/odoo_{version}_{db}_{timestamp}.log`.
- **TUI: help overlay (`?`)** — Modal screen listing every keybinding grouped by Server / Filtering / Clipboard & Export; a test asserts the overlay stays complete. Full keybinding table added to `usage/start.md` (DE + EN).
- **Unified `--yes/-y`** — `-y` short form on `db drop` and `migrate remove`; hidden `--yes/-y` alias for `start --no-confirm`; new commands use `--yes/-y` natively.

### Fixed
- **`.pgpass`: passwords with `:` or `\` now work** — Previously a password containing a colon silently skipped the `.pgpass` write (falling back to env-var auth) and a backslash corrupted the entry. Fields are now escaped per pgpass(5) (`\\` and `\:`); only newlines (illegal in the format) still skip the write.
- **TUI: one-shot module update args** — `OdooProcess.restart(extra_args=["-u", ...])` no longer retains the extra args internally, so a later direct `start()` cannot accidentally repeat the module update.

## Version 0.7.2 (11.06.2026)

### Changed
- **passlib dependency removed** — The opt-in `res_users` anonymization now builds the Odoo-compatible `$pbkdf2-sha512$` password hash with the Python standard library (`hashlib.pbkdf2_hmac` + `secrets`, passlib "ab64" encoding, 25,000 rounds). passlib has been unmaintained since 2020; Odoo still verifies the format on its side, so nothing changes for restored databases. `passlib`/`types-passlib` were dropped from the project dependencies (the `data/examples/*/requirements.txt` keep `passlib` — that is Odoo's own dependency).

### Fixed
- **Security: credentials files now written with owner-only permissions** — `~/.config/odoodev/config.yaml` and the generated `.env` (both contain the PostgreSQL password in plaintext) are created with mode `0600`, the config directory with `0700`. Previously they inherited the umask and could be world-readable on shared systems.
- **Security: restored backup content restricted to the current user** — After extraction, `extract_backup()` chmods the extracted dump/filestore to `0700`/`0600`. Dumps contain production PII until anonymization completes; extracted files previously inherited the umask.
- **Security: SQL guards against identifier/WHERE injection** — New `_check_identifier()` (strict `[A-Za-z_][A-Za-z0-9_]*` regex) and `_check_where_fragment()` (rejects `;`, `--`, `/*`) validators fail fast in all f-string query builders (`_existing_columns`, `_build_static_update`, `_fetch_ids`, `_build_anonymize_sql`). All current callers pass hardcoded constants — this hardens the builders against future reuse with untrusted input.

## Version 0.7.1 (02.06.2026)

### Fixed
- **venv setup: stale uv index cache caused false "no solution found"** — When a version required by `requirements.txt` was just published to PyPI but not yet visible in uv's locally cached index, `odoodev venv setup` (and the `init` / `start` package-update paths) aborted with a misleading unsatisfiable-dependency error. `install_requirements()` now retries once with `uv pip install --refresh` on failure, which refreshes the index and recovers automatically; a warning is printed before the retry. The three inline `uv pip install` call sites (`venv setup`, `init`, `start`) were consolidated onto this single core function, which gained `capture` (stream vs. suppress uv output) and `cwd` parameters to preserve their existing behavior.

## Version 0.7.0 (29.05.2026)

### Added
- **db restore: bank-sync neutralization** — Native `odoo-bin neutralize` does not reset `account_journal.bank_statements_source` and only marks `account_online_link.client_id = 'duplicate'` (no delete). New `neutralize_bank_sync()` core function closes that gap FK-safely: it detaches journals (`bank_statements_source = 'undefined'`, online account/link FKs set to NULL), then deletes `account_online_account` (child) before `account_online_link` (parent). Each statement runs as its own `psql` call (separate transaction) — required because bundling the journal update and the deletes in one transaction can fail. Column/table guarded (no-op when the accounting/bank-sync modules are absent). Runs under the `--neutralize` flag (also in standalone `db neutralize`), even when native neutralize was skipped for lack of a venv.
- **db: HR/employee data anonymization** — `anonymize_database()` now anonymizes employee PII: `hr_employee` (name + work email per-row Faker; private address, phones, ID/passport/SSN numbers, birth/spouse/emergency data, PIN/barcode, notes, image & scan binaries wiped; salary/distance fields zeroed), `hr_version` (v19) and `hr_contract` (v16/v18) wages zeroed, and the v19 `employee_bank_account_rel` link table cleared. Version-robust via the new `_existing_columns()` helper: every column is matched against `information_schema` before the `UPDATE`, so the same spec works across v16/v18/v19 despite their differing HR schemas (v16 keeps private data on `res_partner`, v18 on `hr_employee`, v19 on `hr_version`).
- **db restore: optional res_users anonymization** — New `--anonymize-users/--no-anonymize-users` flag (off by default) plus `--user-password` (default `ownerp`). When enabled, non-system logins become `user{id}` and passwords are reset to one shared dev password stored as an Odoo-compatible `pbkdf2_sha512` hash (via the new `passlib` dependency) — so every user stays loginable as `user<id>` / `ownerp` while `admin` (id=1) keeps its original credentials.
- **start hint after restart-requiring operations** — New shared `print_start_hint(version, db_name)` helper. After `db restore`, `pull` and `repos`, odoodev now recommends the dev-mode start command including `--tui --dev` (e.g. `odoodev start 19 --tui --dev -d <db> -u all`, plus the no-update follow-up), as copy-pasteable green command lines.

### Changed
- **db restore: res_users no longer anonymized by default** — Previously the default anonymization cleared user logins/passwords, which made the restored database impossible to log into. `res_users` is now left untouched by default (keeping logins testable); use `--anonymize-users` to opt in. The customer-facing data-protection guide and `usage/db.md` were updated accordingly (HR tables, bank-sync, corrected login section, new audit queries).

### Fixed
- **path inputs: `~` was not expanded** — `odoodev db restore` (and other prompts) failed with "File not found" when a path like `~/Downloads/backup.7z` was entered interactively, because Python does not expand `~`. `path_input()` now runs the result through `os.path.expanduser()`, and a new `ExpandedPath` (`click.Path` subclass) expands `~` for the `--backup-file`, `--output`, `--config` and `playbook` CLI options too.

## Version 0.6.0 (27.05.2026)

### Added
- **db restore: native Odoo neutralization** — After the import, `odoodev db restore` now runs Odoo's built-in `odoo-bin neutralize` (new `run_neutralize()` core executor), which executes each installed module's `data/neutralize.sql`. This covers far more than the previous hand-picked SQL: payment providers, IAP accounts, webhooks, mass-mailing, OAuth tokens, the "NEUTRALIZED" banner, and any custom module shipping a `neutralize.sql` (including the in-house Nextcloud/Office365 modules). New `--neutralize/--no-neutralize` flag, **on by default** with graceful skip: if venv/odoo-bin/generated `odoo_*.conf` are not ready, the step is skipped with a warning (non-fatal) instead of failing. Neutralize is a standalone Odoo CLI subcommand — it connects directly to PostgreSQL and does not boot a server.
- **`odoodev db neutralize [VERSION] -n <db>`** — New standalone command to (re-)neutralize a database on demand, e.g. after `repos` + `start -u all` have populated the addons path. Supports `--stdout` to print the neutralization SQL instead of applying it (dry run). Available in playbooks via the `neutralize` arg on the `db.restore` step.

### Changed
- **db restore: replaced custom cloud deactivation with native neutralize** — Removed `deactivate_cloud()` and the `--deactivate-cloud-integrations/--no-deactivate-cloud-integrations` flag (and the `deactivate-cloud-integrations` playbook arg). Nextcloud/Office365 are now neutralized through their modules' own `data/neutralize.sql` via `odoo-bin neutralize`. The psql-only `deactivate_cronjobs()` remains as an always-available baseline (no running Odoo required).

## Version 0.5.0 (27.05.2026)

### Added
- **db restore: GDPR data anonymization** — `odoodev db restore` now anonymizes personal data after the import via a new `anonymize_database()` post-restore step (GDPR Art. 5 data minimization, Art. 25 privacy by default). Replacement values are generated with **Faker** (`de_DE`, seeded per row id so results are deterministic/reproducible) and applied as one bundled, chunked `UPDATE ... FROM (VALUES ...)` per table via `psql -f`. Covered: `res_partner` (split by `is_company` — companies get `fake.company()` names, persons get `fake.name()` plus a job title), `res_users` (system/admin accounts excluded), `crm_lead`, `res_partner_bank` (per-row Faker), plus `mail_message` and `ir_attachment` (whole-table wipes). E-mail and login columns are never Faker-generated but forced onto RFC 2606 reserved targets (`p{id}@example.invalid`, `user{id}`) so no real address is reachable and unique constraints hold. Missing tables (uninstalled modules) are skipped (non-fatal). New `Faker>=20.0.0` runtime dependency.

### Changed
- **db restore: anonymization is on by default (opt-out)** — The new `--anonymize/--no-anonymize` flag defaults to `--anonymize`. Restoring a production dump into the local dev environment now strips personal data unless `--no-anonymize` is passed. Non-system users end up with login `user{id}` and no password; the `admin` login stays usable.

## Version 0.4.54 (05.05.2026)

### Fixed
- **prereq: false positive for `libfreetype6-dev` on Debian 13** — `check_system_libs()` did a pure `dpkg -l <name>` lookup and hardcoded the legacy package names `libfreetype6-dev`, `libxslt1-dev`, and `libldap2-dev`. Debian 13 dropped these in favor of `libfreetype-dev`, `libxslt-dev`, and `libldap-dev`, so `odoodev init` warned about missing libraries that were actually installed and printed an apt install hint that no longer resolves. `LINUX_LIBS` is now a `dict[str, list[str]]` mapping each description to a list of candidate package names (modern first); the probe accepts the entry as soon as any candidate is installed, and the install hint always recommends the modern name.

## Version 0.4.53 (04.05.2026)

### Fixed
- **tui: per-level filter was cumulative and leaked RAW lines** — The TUI filter was a *minimum-level* filter (`level_ge`), so picking "WARNING" still showed ERROR and CRITICAL, and RAW lines (Odoo stdout, tracebacks, startup output) were always rendered regardless of the active level. Selecting "WARNING" therefore appeared to also show INFO-style output via these RAW lines. The filter is now a **multi-toggle**: each level (DEBUG, INFO, WARNING, ERROR, CRITICAL) is independently on/off. RAW continuation lines now inherit the level of the preceding structured log entry, so a traceback after an ERROR is filtered alongside that ERROR.

### Changed
- **tui: footer now exposes filter hotkeys** — Replaced the single `f` cycle binding with explicit per-level hotkeys: `0` activates all levels, `1`–`5` toggle DEBUG/INFO/WARNING/ERROR/CRITICAL individually, `f` jumps to "issues only" (WARNING + ERROR + CRITICAL). All filter bindings are visible in the footer with short labels. Copy bindings (`c`/`e`/`w`) moved to `show=False` to keep the footer focused on common actions.
- **tui: filter bar tabs are now toggle controls** — Each level tab independently shows active (bold green reverse) or inactive (dim) state. Clicking a tab toggles only that level instead of replacing the entire filter selection. Added a leading "Levels:" label for clarity.

## Version 0.4.52 (30.04.2026)

### Added
- **i18n: DE/EN localization for CLI guidance** — New `odoodev/i18n.py` module with flat dict-of-dicts MESSAGES, `t(key, **kwargs)` translator, and 5-tier precedence detection (`--lang` flag → `ODOODEV_LANG` env → `cli.language` in config → system locale → `en`). Phase-1 strings cover the setup wizard, `start` preflight, placeholder-password panel, and DB-restore hints. New global `--lang en|de` flag (`odoodev --lang de start 18`).
- **setup: language preference in wizard** — First wizard step now asks for the preferred CLI language and persists it to `~/.config/odoodev/config.yaml` under `cli.language`. New `CliConfig` dataclass in `core/global_config.py`.
- **start: blocking placeholder-password preflight** — New `_check_placeholder_password` preflight renders a Rich panel with the affected `.env` path and aborts unless the user explicitly confirms (TTY) or passes the new `--allow-default-credentials` flag (CI/scripts). Replaces the easily overlooked single-line `logger.warning`.
- **repos/pull: enterprise inclusion prompt** — `_prompt_enterprise_inclusion` detects repositories tagged `section: Enterprise` or matching the `vNNe` path convention (`v16e`, `v17e`, `v18e`, `v19e`) and offers to exclude them in this run. New `--no-enterprise-prompt` flag for non-interactive use. The `repos.yaml` is never modified.

### Fixed
- **start: hardcoded port fallback in URL panel** — `env.get("ODOO_PORT", "18069")` was a v18-only constant regardless of the version actually starting. Now falls back to `version_cfg.ports.odoo`, so `odoodev start 16` shows port `16069` instead of misleading users into typing `18069` in the browser.
- **start: URL panel hidden in --dev/--shell/--test** — The `Web: http://localhost:PORT` panel only rendered in normal mode. It now renders in every mode with the active mode annotated in the title (`Odoo v18 — Native Development (--dev)`).
- **database: placeholder warning visibility** — `_warn_once_on_placeholder` now uses `print_warning` (Rich panel) instead of `logger.warning`, so the warning is no longer drowned in standard log output.

### Changed
- **docs: workflow wiki hardening** — Port-overview table for all four versions added directly after the workflow diagram, plus a prominent `.env`-edit reminder. Cross-references rewritten to `usage/<file>.md` so paths stay readable without a Markdown renderer. Two new troubleshooting entries: "Connection refused" (port mix-ups) and "Insecure default credentials" (placeholder password). DE and EN sections kept symmetric.

## Version 0.4.51 (27.04.2026)

### Fixed
- **repos/pull: divergent branch handling** — `update_repo()` now uses `git pull --ff-only` instead of bare `git pull`. When local and remote branches have diverged, the command fails immediately with a clear, actionable hint pointing the user to `git -C <path> pull --rebase` or `--no-rebase`. Previously the failure surfaced as opaque git hint text and depended on the user's global `pull.rebase`/`pull.ff` configuration.

## Version 0.4.50 (22.04.2026)

### Fixed
- **security: TAR symlink/device-file hardening** — `tarfile.extractall()` now uses the `filter="data"` parameter (Python 3.12+) in addition to the explicit member-path check. This closes a residual gap where a prepared archive containing a relative symlink could redirect extraction outside the target directory despite the path check passing.
- **security: XML-RPC credential leakage on remote hosts** — `OdooXmlRpcClient` now refuses plaintext HTTP connections to non-local hosts by default (`ValueError` instead of a passive warning). New `use_https=True` parameter enables TLS; `allow_insecure_remote=True` provides an explicit opt-in for trusted LANs.
- **security: SSTI hardening in Jinja2 templates** — `commands/env.py` and `core/docker_compose.py` now use `jinja2.sandbox.SandboxedEnvironment` instead of the default `Environment`. Prevents template-expression injection via attacker-influenced config values (`db_password`, `dev_user`, etc.).
- **security: placeholder-password runtime warning** — One-shot warning when PostgreSQL commands fall back to the `CHANGE_AT_FIRST` placeholder (from `global_config.py` defaults, `PGPASSWORD` env, or `.env` file). Hints at `odoodev setup` to configure a real password.
- **security: Odoo server binds to loopback by default** — `odoodev start` now sets `HOST=127.0.0.1` instead of `0.0.0.0`, keeping the dev server off shared network interfaces. New `--host` option re-exposes the previous behaviour (`--host 0.0.0.0`) for VM-based or multi-host workflows.



### Fixed
- **security: TAR path traversal protection** — Backup extraction for `.tar`/`.tgz` files now validates all member paths before extraction (CWE-22), consistent with the existing ZIP protection.
- **security: password masking in CLI output** — `odoodev env show` now masks `PGPASSWORD`/`DB_PASSWORD` as `***` instead of displaying in cleartext. Setup summary also masks the DB password.
- **quality: coverage threshold raised** — Test coverage threshold increased from 20% to 55% (current coverage: 57.64%).

## Version 0.4.48 (31.03.2026)

### Fixed
- **db: migration-aware hints** — All database commands (`list`, `drop`, `backup`, `restore`) now display a `[MIGRATION]` hint when an active migration is detected, showing which PostgreSQL container is being accessed.
- **start: migration-aware Docker auto-start** — `_check_services()` now redirects the Docker auto-start to the source version's container when the target version is started during an active migration, preventing a wrong container from being launched.
- **stop: migration-aware Docker shutdown** — `odoodev stop` for the migration source now warns that the shared container will be stopped. For the migration target, `docker compose down` is skipped entirely since it has no own container.

## Version 0.4.47 (31.03.2026)

### Fixed
- **init: migration-aware Docker startup** — `odoodev init` no longer starts a separate PostgreSQL container when the version is the target of an active migration. Instead, it displays a `[MIGRATION]` hint and refers to the shared source container. When initializing the source version, the success message indicates the container is shared with the migration target.

### Changed
- **docs: README usage index** — Added complete usage documentation index (10 sections) after Quick Start in both DE and EN, replacing the single setup link.
- **docs: usage/migrate.md** — New bilingual usage page for the migration command with quick-start workflow, subcommand reference, and link to technical details.
- **docs: Obsolete Components removed** — Removed the "Obsolete Components" sections from README (both DE and EN) as they are no longer relevant.

## Version 0.4.46 (30.03.2026)

### Fixed
- **prerequisites: Node.js install hints** — Linux install hints now recommend NodeSource repository for Node.js 20+ instead of `apt install nodejs`. Upgrade hint shown when Node.js < 20 detected. `npm install -g` commands now include `sudo`. System library install command now lists only missing packages instead of all.
- **examples: v16 requirements.txt** — Unpinned `msal==1.31.1` to `msal>=1.31` to resolve dependency conflict with `cryptography==46.0.0` (msal 1.31.x requires cryptography<46).
- **examples: v17 repos.yaml** — Fixed server git URL from `v17/v17-server.git` to `v17-odoo/v17-server.git` (matching the actual GitLab namespace).
- **versions.yaml: v17 server URL** — Same fix applied to bundled version registry.

## Version 0.4.45 (30.03.2026)

### Added
- **migrate: Migration Mode for cross-version database migrations** — New `odoodev migrate` command group for sharing PostgreSQL containers and filestore paths between Odoo versions during database migrations. Supports the full migration workflow (v16→v17→v18→v19):
  - `odoodev migrate create --from 16 --to 18` — Create a migration group
  - `odoodev migrate activate 16-to-18` — Activate: target version uses source's DB container and shared filestore
  - `odoodev migrate deactivate` — Restore normal per-version isolation
  - `odoodev migrate status` — Show active migration, ports, filestore path, container status
  - `odoodev migrate list` — List all defined migration groups
  - `odoodev migrate remove` — Remove a migration group definition
- **Transparent integration**: Active migration automatically overrides target version's DB port in `load_versions()` and filestore path in `get_filestore_path()` — all existing commands (`start`, `db`, `docker`) work without changes
- **Safety warnings**: `docker down` on shared source container warns about disconnecting target version; `docker up` on target version redirects to source container
- **PostgreSQL compatibility check**: Warns when source and target use different PG major versions (e.g., v18 pg16 → v19 pg17)
- **Persistent config**: Migration state persisted in `~/.config/odoodev/migration.yaml` — survives shell restarts
- New `docs/migration-mode.md` with complete usage documentation
- 47 new tests covering migration config, CLI commands, version registry integration, and filestore path resolution

### Fixed
- **prerequisites: Missing Debian system libraries** — Added 6 missing packages to `LINUX_LIBS` check: `libssl-dev`, `libffi-dev`, `libpng-dev`, `libfreetype6-dev`, `libpq-dev`, `libcups2-dev`. These are required for compiling Python C extensions (cryptography, Pillow, psycopg2, pycups) on fresh Debian/Ubuntu installations.

## Version 0.4.44 (27.03.2026)

### Fixed
- **examples: Internal GitLab URLs** — All example `repos.yaml` files (v16-v19) now use `git@gitlab.ownerp.io` URLs instead of public GitHub URLs. Consistent with `versions.yaml` and production configurations. Replaces 3 separate OCA GitHub repos (rest-framework, web-api, server-auth) with single `vXX-oca` repo. Adds Equitania addons entry to all versions.

## Version 0.4.43 (26.03.2026)

### Added
- **TUI: Mouse support** — Full mouse interaction for the TUI log viewer (`odoodev start --tui`):
  - **Text selection**: Click-drag to select text in the log output, automatically copies to system clipboard via `pbcopy`/`xclip`/`xsel` (OSC 52 fallback)
  - **Clickable filter tabs**: Click on DEBUG/INFO/WARNING/ERROR/CRITICAL labels to switch log level filter directly
  - **Clickable auto-scroll toggle**: Click the auto-scroll indicator to toggle between auto-scroll and manual mode
  - **Clickable footer shortcuts**: All shortcuts in the footer bar are now clickable (built-in Textual 8.1.1)
- New `SelectableRichLog` widget subclass that overrides `get_selection()` to extract plain text from the internal Strip line buffer
- New `FilterBar` widget with `FilterTab` and `ScrollToggle` subwidgets replacing the static filter bar
- 7 new tests covering filter tab clicks, scroll toggle clicks, and text selection extraction

## Version 0.4.42 (26.03.2026)

### Changed
- **start: Explicit Odoo options `-d`, `-u`, `-i`** — The `--` separator is no longer needed for the most common Odoo flags. `odoodev start 19 --dev -d v19_equitania -u all` now works directly. Less common Odoo flags (`--workers`, `--log-level`, etc.) still use the `--` separator. Typos in odoodev's own flags are still caught by Click. Updated `db restore` hint and documentation accordingly.
- 16 new tests covering `_build_odoo_extra_args` helper and CLI option parsing

## Version 0.4.41 (26.03.2026)

### Fixed
- **pull: Double git operations eliminated** — `odoodev pull` no longer executes `git checkout` + `git pull` twice on all addon repositories. The config regeneration phase (`_process_repos`) now uses `skip_git=True` to only collect local paths without triggering git operations that were already performed. This fixes `index.lock` errors that occurred when the second git pass overlapped with lingering lock files.

## Version 0.4.40 (22.03.2026)

### Added
- **examples: OCA REST-Framework Stack** — Added 3 OCA repositories (rest-framework, web-api, server-auth) and 8 Python dependencies (fastapi, a2wsgi, ujson, python-multipart, extendable, extendable-pydantic, pyjwt, typing-extensions) to v18 and v19 example templates. Provides FastAPI endpoints, JWT auth, and API key auth for Odoo out of the box.

## Version 0.4.39 (20.03.2026)

### Added
- **start: Session cleanup (`--clean-sessions`)** — New `--clean-sessions` flag for `odoodev start` removes all Odoo session files from `data_dir/sessions/` before starting. Without the flag, an interactive prompt appears when sessions are found (default: No). `--no-confirm` skips the prompt without cleaning. Session directory is recreated empty after cleanup.
- **README.md updated** — Feature list now includes all features added since v0.4.30 (interactive addon selector, language loading, session cleanup) in both DE and EN sections. Badge version updated.
- **usage/repos.md updated** — Added `--select` flag documentation with examples for `repos` and `pull` commands in both DE and EN sections.
- 8 new tests covering session cleanup logic (no data_dir, no sessions dir, empty sessions, force flag, interactive yes/no, no-confirm skip, CLI flag presence)

## Version 0.4.38 (20.03.2026)

### Added
- **repos/pull: Interactive addon selector (`--select`)** — New `--select` flag for `odoodev repos` and `odoodev pull` commands. Shows a questionary checkbox UI grouped by section (OCA, Enterprise, Equitania, Customer, etc.) with pre-selection based on `repos.yaml` `use` field. Allows toggling individual addons on/off before config generation. Includes change summary output and TTY guard for CI/CD safety.
- **output: `checkbox_with_separators()`** — New output helper with section separators and patched checkbox indicators (`[✔]/[ ]`) for better terminal visibility
- **repos: DRY refactor** — `_collect_all_repos()` now delegates to `_collect_all_repos_with_status()`, eliminating duplicated use-field resolution logic
- **Circular import fix** — `resolve_version` import in `repos.py` made lazy to break `repos.py → cli.py → pull.py → repos.py` cycle
- 16 new tests covering addon selector logic, metadata updates, selection summary, CLI flag presence, and non-TTY fallback

## Version 0.4.37 (18.03.2026)

### Fixed
- **repos: Config generation now respects .env password** — `_generate_config()` previously read database credentials exclusively from global config (`~/.config/odoodev/config.yaml`), ignoring version-specific `.env` files. Now reads `PGUSER` and `PGPASSWORD` from the `.env` file in `native_dir` first, falling back to global config only if `.env` is missing or values are not set.

## Version 0.4.36 (18.03.2026)

### Fixed
- **wkhtmltopdf: Remove wrong Homebrew recommendation for macOS** — `brew install wkhtmltopdf` does not work on macOS. Prerequisite check now recommends the `.pkg` installer from wkhtmltopdf.org instead. Removed `/opt/homebrew/bin` from macOS search paths. Updated `env.template.j2` and `usage/setup.md` (DE/EN) accordingly.

## Version 0.4.35 (17.03.2026)

### Added
- **i18n/Language reload**: New CLI options `--load-language` and `--i18n-overwrite` for `odoodev start` — load or reload translations without manually passing Odoo flags via `--`
  - `odoodev start 18 --load-language=de_DE --i18n-overwrite -- -d v18_exam`
  - `odoodev start 18 --load-language=all` to reload all installed languages
  - `--i18n-overwrite` automatically adds `-u all` when no `-u` is provided (Odoo requirement)
  - Works with all start modes (normal, `--dev`, `--tui`)
- **TUI Language Load dialog**: Press `l` in TUI mode to open a modal dialog for language loading — enter language code and toggle overwrite option, then restart Odoo with the flags
- 10 new tests: 7 CLI tests (help text, command building, flag ordering, auto -u all), 3 TUI tests (keybinding, widgets, cancel)

## Version 0.4.33 (17.03.2026)

### Fixed
- **TUI: Ctrl+Q now stops Odoo process** — Textual's built-in `ctrl+q` binding called `action_quit()` which only exited the TUI without stopping Odoo. Now `action_quit()` is overridden to call `OdooProcess.stop()` before exit. Explicit `ctrl+q` binding also added to BINDINGS.
- **TUI: Safety-net process cleanup** — `_launch_tui()` in `start.py` now calls `app._odoo.stop()` after `app.run()` returns, ensuring Odoo is terminated even if the TUI exits abnormally (crash, exception, signal). `OdooProcess.stop()` is idempotent so double-calls are safe.

### Added
- 2 new TUI integration tests: `test_ctrl_q_stops_process`, `test_action_quit_override_stops_process`

## Version 0.4.31 (16.03.2026)

### Changed
- **start.py refactored**: Extracted 241-line `start()` command into 6 focused helper functions (`_check_env_file`, `_check_venv`, `_check_odoo_source`, `_check_odoo_config`, `_check_services`, `_launch_tui`) — `start()` itself is now ~70 lines of orchestration
- **Atomic .pgpass write**: `_write_pgpass()` now uses temp-file + `os.rename()` instead of `O_TRUNC` — prevents data loss on crash mid-write
- **Password validation for .pgpass**: Rejects passwords containing `:` or newline characters that would corrupt the pgpass format
- **XML-RPC non-localhost warning**: `OdooXmlRpcClient` logs a warning when connecting to non-local hosts over plaintext HTTP
- **Narrowed exception handling**: `_get_default_credentials()` in `database.py` now catches `(ImportError, AttributeError, KeyError, OSError)` instead of bare `Exception`
- **Dead code removed**: Identical if/else branches in `version_registry.py` load_versions() simplified to single assignment
- **Debug logging added**: Silent `except Exception` blocks in `screens.py`, `process_manager.py` now log to `logger.debug()` with traceback

### Fixed
- **Type safety**: `xmlrpc_client.py` `_uid` now uses explicit `int()` cast for XML-RPC authenticate return value

### Added
- **28 new tests for start.py**: `_find_odoo_config`, `_get_config_value`, `_load_env_file`, `_write_pgpass` (atomic write, permissions, colon/newline rejection), `_add_v19_log_handlers`
- **28 new tests for database.py**: `extract_backup` (ZIP, SQL, path traversal protection), `detect_backup_type`, `copy_filestore`, `format_size`, `get_filestore_path`, `get_restore_temp_dir`, `cleanup_restore_temp`
- **3 new tests for xmlrpc_client.py**: Non-localhost HTTP warning (localhost, 127.0.0.1, remote host)
- Test coverage increased from 21% to 52% (451 total tests)

## Version 0.4.30 (16.03.2026)

### Added
- **Port conflict detection**: `odoodev start` detects when the Odoo port is already in use, identifies the blocking process via `lsof`, and offers to kill it

## Version 0.4.29 (16.03.2026)

### Fixed
- **Werkzeug pinned** for v16/v17 compatibility in templates

## Version 0.4.28 (16.03.2026)

### Changed
- **Restore temp dir**: Linux always uses `$HOME/odoodev-tmp`, macOS uses system tmp

## Version 0.4.27 (16.03.2026)

### Fixed
- **TUI error copy**: Now includes full tracebacks in clipboard output

## Version 0.4.26 (16.03.2026)

### Fixed
- **setuptools pinned to <82**: Version 82+ removed `pkg_resources`

## Version 0.4.25 (16.03.2026)

### Fixed
- **setuptools**: Install during init, use `--reinstall` for UV

## Version 0.4.24 (16.03.2026)

### Added
- **Odoo 19 RPC deprecation warning mute**: Automatically adds `--log-handler=odoo.addons.rpc.controllers.jsonrpc:ERROR` for Odoo v19+ to suppress deprecated XML-RPC/JSON-RPC endpoint warnings (migration to `/json/2/` API planned for odoorpc-toolbox)
- **Restore temp directory space check**: `db restore` now checks free space on `/tmp` before extraction — falls back to `$HOME/odoodev-tmp` when system temp has insufficient space; auto-cleanup removes fallback directory after restore
- **Linux build dependency checks**: Added `python3-dev`, `build-essential`, `pkg-config` to system prerequisite checks — catches missing C compiler toolchain on fresh Debian/Ubuntu before `uv pip install` fails with cryptic errors
- **Auto-install setuptools for Odoo v16/v17**: `ensure_setuptools()` detects and installs `setuptools` (providing `pkg_resources`) automatically — required on Python 3.12+ where it is no longer bundled
- 18 new tests: v19 log handlers (7), restore temp dir + cleanup (11)

### Changed
- `format_size()` moved from `commands/db.py` to `core/database.py` to eliminate duplication
- `venv setup` for v16/v17: installs setuptools right after venv creation
- `start` for v16/v17: checks and auto-fixes missing setuptools before launching Odoo

## Version 0.4.21 (15.03.2026)

### Security
- **ZIP path traversal fix** (CWE-22): `extract_backup()` in `database.py` now validates all ZIP member paths before extraction — rejects entries containing `../` or absolute paths to prevent writing outside the target directory
- 3 new tests for ZIP traversal protection (safe extraction, `../` traversal, absolute paths)

### Changed
- Coverage threshold adjusted from 45% to 20% — many modules require a running Odoo/PostgreSQL server and cannot be unit-tested; actual coverage is 49.55%

## Version 0.4.20 (15.03.2026)

### Added
- **Clipboard copy** for TUI mode: Copy log output directly to system clipboard for AI/debugging transfer
  - `c` — Copy all currently visible (filtered) log lines
  - `e` — Copy only ERROR/CRITICAL lines
  - `w` — Copy WARNING + ERROR + CRITICAL lines
  - Cross-platform support: macOS (`pbcopy`), Linux (`xclip`, `xsel`)
- 5 new tests for clipboard and text extraction functions

## Version 0.4.19 (15.03.2026)

### Added
- **TUI runtime mode** (`odoodev start --tui`): Terminal UI for Odoo server management based on Textual
  - **Log Viewer**: Scrollable log output with level filtering (DEBUG/INFO/WARNING/ERROR/CRITICAL), search highlighting, and auto-scroll toggle
  - **Status Bar**: Real-time server state (Running/Stopped/Starting), version, port, database, uptime
  - **Module Update Dialog**: Update modules via restart with `-u` flag or XML-RPC hot upgrade without restart
  - **Keyboard Shortcuts**: `q` Quit, `r` Restart, `u` Update Module, `f` Filter Level, `/` Search, `Ctrl+L` Clear, `Space` Auto-scroll
  - **Process Group Isolation**: `os.setsid()` isolates Odoo in its own process group — Ctrl+C reliably terminates the entire process tree via `os.killpg(SIGTERM)` with SIGKILL escalation
  - `tui/log_parser.py`: Regex-based Odoo log line parser with `OdooLogEntry` frozen dataclass
  - `tui/odoo_process.py`: `OdooProcess` class with queue-based I/O, daemon threads, restart-with-extra-args
  - `tui/xmlrpc_client.py`: XML-RPC client for hot module upgrades via `ir.module.module.button_immediate_upgrade`
  - `tui/app.py`: Textual App with CSS layout, filter bar, and modal screens
  - `tui/widgets/log_viewer.py`: RichLog wrapper with 10,000-entry buffer and level/search filtering
  - `tui/widgets/status_bar.py`: Reactive status display with uptime formatting
- `stop_process_group()` in `process_manager.py`: Terminate entire process groups via `os.killpg()`
- `textual>=1.0.0` added as dependency
- `pytest-asyncio` and `textual-dev` added to dev dependencies
- 72 new tests: log parser (27), OdooProcess (14), process group (3), TUI app integration (18), XML-RPC client (10)

## Version 0.4.17 (14.03.2026)

### Security
- **SSH hardening**: Replaced `StrictHostKeyChecking=accept-new` with `StrictHostKeyChecking=yes` in `git_ops.py` to prevent automatic acceptance of unknown SSH host keys (MITM protection)
- **SSH key isolation**: SSH key path is now written to a temporary SSH config file (`~/.ssh/odoodev_config`) instead of being exposed in `GIT_SSH_COMMAND` environment variable (visible via `ps aux`)
- **PostgreSQL credentials**: Replaced `PGPASSWORD` environment variable with `.pgpass` file authentication in `start.py` and `database.py` — passwords no longer visible in process environment
- **Temp file race conditions**: Fixed TOCTOU vulnerabilities in `start.py` — temporary shell config files are now created with correct permissions atomically via `os.open()` with mode flags instead of post-creation `chmod()`
- **Temp cleanup logging**: Replaced `shutil.rmtree(ignore_errors=True)` with explicit error logging in `automation.py` and `db.py` — failed cleanup of temp directories containing sensitive data (SQL dumps) is now visible

### Added
- Database name validation: `db restore` now validates names against PostgreSQL naming rules (letters, digits, underscores; must not start with digit)
- `types-click` added to dev dependencies for improved mypy type checking of Click decorators
- pytest-cov integration: Coverage tracking enabled by default with 45% minimum threshold

## Version 0.4.16 (11.03.2026)

### Changed
- **Rename `commented` → `use` in repos.yaml**: The `commented` field (inverted logic: `true` = disabled) is replaced by the self-documenting `use` field (`true` = active, `false` = disabled). Legacy `commented` field is still supported for backwards compatibility.

## Version 0.4.15 (11.03.2026)

### Changed
- **Dynamic sections for addons_path**: Removed hardcoded `SECTION_ORDER` list from `odoo_config.py` — sections in the generated `odoo.conf` now follow the insertion order from `repos.yaml`. Any section name (e.g. "DACH", "Design", "Chatbot", "fast-report") is supported; previously only 8 fixed names were recognized and all others were silently dropped.

## Version 0.4.14 (11.03.2026)

### Added
- **Interpreter health check**: Detects broken UV tool environments where Python versions have been removed by `uv python` updates
  - `check_interpreter_health()`: Validates the running Python interpreter's symlink chain at CLI startup; exits with clear fix instruction (`uv tool upgrade --all`) if broken
  - `check_venv_interpreter()`: Validates Odoo venv Python symlink chains before `odoodev start`; suggests `odoodev venv setup <version> --force` if broken
  - `_resolve_symlink_chain()`: Utility to follow and report multi-level symlink chains with broken-link detection
- **Shell wrapper pre-flight checks**: `odoodev-activate` (Fish/Bash/Zsh) now verifies the odoodev interpreter is functional before calling it — catches the case where `odoodev` itself cannot start at all
- 14 new tests for interpreter health checks (symlink chain resolution, broken venvs, UV tool directory detection)

## Version 0.4.13 (11.03.2026)

### Added
- System dependency checks for `odoodev init`: Node.js, npm, Node packages (rtlcss, less, less-plugin-clean-css), and system libraries (libldap, libxml2, libxslt, libjpeg, cairo, fontconfig)
- Platform-specific install instructions: Homebrew (macOS) and apt-get (Linux/Debian)
- `check_node()`: Detects Node.js with version warning (< 20) and npm availability check
- `check_node_packages()`: Verifies rtlcss/lessc binaries and less-plugin-clean-css via npm
- `check_system_libs()`: Checks C-extension build dependencies via `brew --prefix` (macOS) or `dpkg -l` (Linux)
- 17 new tests for all prerequisite checks

### Changed
- All new checks are WARNING-level (non-blocking) — pre-built wheels don't need system libs

## Version 0.4.12 (09.03.2026)

### Added
- `odoodev pull`: Automatic Odoo config regeneration (`odoo_YYMMDD.conf`) after pulling repositories, so the `addons_path` stays up-to-date when new modules arrive via pull
- `odoodev pull --no-config`: Opt-out flag to skip config regeneration when only a quick pull is needed

## Version 0.4.11 (06.03.2026)

### Fixed
- **Security hardening**: Eliminated all `shell=True` subprocess calls in `database.py` and `git_ops.py` to prevent command injection via user-supplied database names, git URLs, and branch names
- `database.py`: All PostgreSQL commands (`psql`, `createdb`, `dropdb`, `pg_dump`) now use safe argument lists instead of shell string interpolation
- `git_ops.py`: `run_git_command()` signature changed from `str` to `list[str]`; all git operations (`clone`, `checkout`, `pull`, `ls-remote`) and `find` commands use argument lists
- `backup_database_sql()` and `extract_backup()` gz: Shell output redirects replaced with Python file handles
- Removed obsolete `S602` ruff ignores from `pyproject.toml`

## Version 0.4.10 (05.03.2026)

### Fixed
- `odoodev venv check`: Patch version upgrade now correctly passes the full Python version (e.g. `3.13.12`) to `venv setup`, so UV creates the venv with the exact detected version instead of the latest for the major.minor
- `odoodev venv setup`: Uses `--clear` flag when recreating an existing venv, preventing UV's interactive "replace?" prompt
- `odoodev core/venv_manager.py`: `create_venv()` now appends `--clear` when target directory exists

## Version 0.4.9 (05.03.2026)

### Fixed
- Fish shell: `odoodev-activate` used reserved `$version` variable (Fish built-in = Fish version e.g. `4.5.0`), causing all commands to receive wrong version. Renamed to `$_odoo_ver`.

## Version 0.4.8 (05.03.2026)

### Added
- Fish shell completions for all `odoodev` commands, subcommands, and flags via Click's built-in completion
- Dynamic version completions for `odoodev-activate` (Tab shows available versions like 16, 17, 18, 19)
- Fish abbreviations: `oda` -> `odoodev-activate`, `odev` -> `odoodev`
- Bash/Zsh completions for `odoodev` (via `eval`) and `odoodev-activate`
- Bash/Zsh aliases: `oda` -> `odoodev-activate`, `odev` -> `odoodev`
- `odoodev config versions --plain` flag for script-friendly output (one version per line)
- Python patch version advisory: `odoodev start` and `odoodev venv check` warn when a newer Python patch version is available on the system
- `get_full_python_version()` and `get_system_python_version()` in `venv_manager.py`
- Zsh now has its own completion block (using `compdef`) instead of sharing Bash's function
- 27 new tests for shell integration (completions, abbreviations, installation, `--plain` flag)

### Changed
- `odoodev shell-setup` now installs completions, abbreviations/aliases alongside the `odoodev-activate` function
- Shell setup output shows what was installed (completions, abbreviations/aliases)
- `tests/**` excluded from ruff S101 rule (assert is standard in pytest)
- README.md refactored: compact main README with links to `usage/` documentation files
- Separate bilingual docs (DE/EN) in `usage/` for: setup, start, db, repos, venv, docker, run, shell, config

## Version 0.4.7 (05.03.2026)

### Changed
- All commands now interactive when flags are omitted — "prompt if not provided" pattern
- `odoodev db drop` without `-n`: interactive database selection via `_select_database()`
- `odoodev db restore` without `-n`/`-z`: interactive file path and database name prompts with smart name suggestion from filename
- `odoodev run` without args: interactive mode selection (YAML playbook or inline step checkbox)
- `odoodev start` prerequisite checks: missing `.env`, `.venv`, `odoo-bin`, `odoo_*.conf` now offer to create/clone via `confirm()` + `ctx.invoke()` instead of showing error
- `odoodev env check`/`env show`: missing `.env` offers creation via `confirm()` + `ctx.invoke(env_setup)`
- `odoodev venv check`/`venv activate`: missing `.venv` offers creation via `confirm()` + `ctx.invoke(venv_setup)`
- `odoodev repos`/`pull`: missing `repos.yaml` copies example template and shows guidance instead of bare error
- New output helpers: `text_input()`, `path_input()`, `checkbox()` in `output.py`
- All commands remain fully scriptable — explicit flags skip interactive prompts

## Version 0.4.6 (05.03.2026)

### Changed
- Questionary as unified prompt system across all commands

## Version 0.4.5 (05.03.2026)

### Changed
- `odoodev db drop` now also removes the filestore directory (`~/odoo-share/vXX/filestore/{db_name}/`) when dropping a database
- Confirmation prompt includes filestore notice when a filestore exists
- `odoodev db restore` now shows a hint to run `odoodev start -- -d {name} -u all` after restore

## Version 0.4.4 (04.03.2026)

### Changed
- `odoodev pull` now shows detailed error messages when repository updates fail (e.g. branch not found, merge conflicts)
- `update_repo()` returns `tuple[bool, str]` instead of `bool` to propagate git error messages
- `--verbose` flag now produces debug logs per repository (updating, success/failure)
- Summary table displays error details below the table for each failed repository

## Version 0.4.0 (27.02.2026)

### Added
- `odoodev run` command — YAML-driven playbook automation for AI agents and scripted workflows
- Two execution modes: YAML playbook files (`odoodev run playbook.yaml`) and inline steps (`odoodev run --step docker.up --step pull -V 18`)
- 15 non-interactive command handlers: `docker.up`, `docker.down`, `docker.status`, `pull`, `repos`, `start`, `stop`, `db.list`, `db.backup`, `db.restore`, `db.drop`, `env.check`, `venv.check`, `venv.setup`
- `--dry-run` flag for previewing playbook steps without execution
- `--output json` for NDJSON machine-readable output (one JSON event per line)
- Per-step `on_error` override (stop/continue) with playbook-level default
- Non-blocking `start` handler — launches Odoo as background subprocess
- `--yes` flag for `odoodev db drop` to skip confirmation prompt
- 4 bundled example playbooks in `odoodev/data/examples/playbooks/`: daily-update, start-dev, full-refresh, restore-db
- `odoodev/core/playbook.py` — frozen dataclasses (`StepConfig`, `PlaybookConfig`, `StepResult`, `PlaybookResult`), YAML loader with validation, `PlaybookRunner`
- `odoodev/core/automation.py` — handler registry (`COMMAND_HANDLERS`) with non-interactive wrappers around core functions
- 69 new tests covering playbook engine, automation handlers, and CLI integration

### Fixed
- `odoodev start --no-confirm` now also skips the Docker start confirmation prompt

## Version 0.3.4 (27.02.2026)

### Fixed
- Odoo config templates (v16-v19): replaced deprecated `longpolling_port` with `gevent_port`
- Odoo config templates (v16-v19): corrected `limit_request` from `8192` to `65536` (official default)
- v16 template: replaced deprecated `osv_memory_age_limit` with `transient_age_limit = 1.0`
- v19 template: replaced `without_demo` with `with_demo` (new v19 parameter)
- Removed invalid parameters from all templates: `demo = {}`, `translate_modules`

### Changed
- Removed unused Jinja2 master template `odoo_template.conf.j2` (not version-specific, never used by repos command)
- Credentials in all example templates now use project standard (`ownerp`/`CHANGE_AT_FIRST`)

### Security
- Default password replaced with `CHANGE_AT_FIRST` across all source files, templates, and documentation
- Git history cleaned via `git filter-repo` to remove hardcoded credentials from all historical commits

## Version 0.3.3 (26.02.2026)

### Added
- `odoodev pull [VERSION]` command — quick `git pull` across all existing repositories without cloning, SSH access checks, or config regeneration
- `odoodev db backup [VERSION]` subcommand — create database backups as SQL dump (`pg_dump`) or ZIP with filestore (Odoo standard format)
- Interactive database and backup type selection when options are omitted
- Core functions `backup_database_sql()` and `create_backup_zip()` in `database.py`
- Rich summary table for pull results (Updated/Skipped/Failed)
- Tests for pull command (6 tests) and db backup (7 tests)

## Version 0.3.2 (26.02.2026)

### Added
- `odoodev stop [VERSION]` command — stops running Odoo process (via port-based process discovery) and Docker services
- `odoodev/core/process_manager.py` — reusable core module for process discovery via `lsof` and graceful termination (SIGTERM → SIGKILL)
- `--keep-docker` flag for `stop` — keeps PostgreSQL/Mailpit running while stopping Odoo
- `--force` flag for `stop` — immediate SIGKILL without graceful shutdown
- `odoodev init` now checks for `wkhtmltopdf` at startup — shows install hint if missing (non-blocking warning)
- Start modes overview table in README (DE + EN) documenting all `--dev`, `--shell`, `--test`, `--prepare` flags

### Changed
- Start prompt improved: "Start Odoo v18 server?" instead of unclear "in normal mode"; descriptive labels for dev/shell/test modes
- When declining start prompt, alternative modes (`--dev`, `--shell`, `--test`, `--prepare`) are now shown with descriptions

### Fixed
- Mailpit URL in start banner is now only displayed when the Mailpit service is actually reachable (port check via `check_port()`)
- `wkhtmltopdf` install hint now recommends the 'patched qt' binary from wkhtmltopdf.org instead of `brew install wkhtmltopdf` — Homebrew's version lacks patched Qt and may not render Odoo PDF reports correctly
- README installation instructions corrected accordingly (both DE and EN sections)

## Version 0.2.0 (24.02.2026)

### Added
- Interactive setup wizard (`odoodev setup`) with questionary-based prompts for base directory, active versions, and database credentials
- Global configuration infrastructure (`global_config.py`) with `GlobalConfig` and `DatabaseConfig` frozen dataclasses, YAML persistence, and module-level caching
- First-run detection hint when no configuration exists
- `--non-interactive` flag for automated setup with defaults
- `--reset` flag to restore default configuration
- Global Configuration section in `config show` output
- Dynamic base directory support — version paths automatically rebase when global config has custom `base_dir`

### Changed
- Database credentials in `.env` template are now parametrized via global config instead of hardcoded
- `database.py` reads credentials from global config at runtime with fallback to module constants
- `version_registry.py` uses global config `base_dir` for version auto-detection and path resolution
- README.md restructured with setup wizard documentation at prominent position
- Version bump to 0.2.0

### Fixed
- Version path rebasing respects explicit user overrides from `versions-override.yaml`

## Version 0.1.0

- Initial release with CLI commands: init, start, repos, db, env, venv, docker, config, shell-setup
- Version registry with frozen dataclasses and user override support
- Jinja2 template system for .env, docker-compose.yml, and odoo.conf generation
- UV-based virtual environment management with requirements hash tracking
- Rich console output helpers
