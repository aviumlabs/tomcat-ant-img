# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

This project is versioned by the bundled Apache Tomcat release (see the git tags
below). The version number in each changelog entry is the Tomcat version shipped
in the image.

## [9.0.123] - 2026-11-18

### Added
- Consolidated all internal command execution in `deptools.py` behind a single
  generic `run_command(cmd, description, cwd, fail_marker)` helper. Every command
  now streams its output to the terminal and log and can be marked as a build
  failure via `fail_marker`.
- Added `CommandFailedError`, raised when a command exits non-zero or when a
  `fail_marker` appears in its output, so callers can surface failures with a
  non-zero exit code.

### Changed
- `backup_db`, `create_database`, and `load_sql_file` now route their
  `subprocess.Popen` calls through `run_command` for consistent logging and error
  handling across the whole script.
- `get_postgresql_url()` now uses `os.environ.get()` with `localhost:5432/postgres`
  defaults, raises `FileNotFoundError` when the password file is missing, and
  omits the password from the URL when `POSTGRES_PASSWORD_FILE` is named
  `*.pgpass` (read via `PGPASSFILE` instead).
- `get_tomcat_mgr_url()` now honors the `HOSTNAME_FQDN` environment variable so
  the Tomcat Manager URL can target a fully-qualified pod name. The variable is
  the same one the parent image's `entrypoint.sh` uses to name the instance, so
  the Manager URL targets the same virtual host (defaults to
  `socket.getfqdn()`).
- `install_db_schema()` simplified to an existence check followed by
  `load_sql_file`.

### CI
- Added a build/test pipeline (`.github/workflows/ci.yml`, `tests/build.sh`,
  `tests/run_tests.py`) that builds the image and runs unit tests for `deptools.py`
  (Manager URL resolution via `HOSTNAME_FQDN`).

## [9.0.122] - 2026-11-08

### Changed
- Updated to Apache Tomcat 9.0.122.

## [9.0.121] - 2026-09-03

### Changed
- Updated to base image Apache Tomcat 9.0.121.

## [9.0.119] - 2026-07-01

### Added
- Added support for additional Tomcat Manager text-interface commands in 
  `deptools.py`.

### Changed
- Generalized `deptools.py` as a reusable utility for deploying any WAR file 
  to Apache Tomcat.

## [9.0.118] - 2026-06-24

### Changed
- Updated to Apache Tomcat 9.0.118.

## [9.0.117] - 2026-04-19

### Changed
- Updated base image to Apache Tomcat 9.0.117.

## [9.0.116] - 2026-03-21

### Added
- Initial release of Apache Tomcat 9, OpenJDK 21 with Apache Ant, including the
  bundled generic deployment helper `deptools.py`.
