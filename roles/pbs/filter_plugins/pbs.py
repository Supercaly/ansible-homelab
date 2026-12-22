"""Filters used by the pbs role to drive `proxmox-backup-manager`."""

from __future__ import annotations


def _scalar(value):
    """Print a value the way the CLI does (booleans in lowercase)."""
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value).strip()


def _normalize(value):
    """Compare values the way the CLI prints them, lists regardless of the order."""
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple)) else [value]
    return sorted(_scalar(item).lower() for item in items)


def pbs_cli_args(options):
    """Convert an options dict into a list of `--key value` arguments.

    Options set to None are skipped and lists repeat the option.
    """
    args = []
    for key, value in (options or {}).items():
        if value is None:
            continue
        for item in value if isinstance(value, (list, tuple)) else [value]:
            args.extend([f"--{key}", _scalar(item)])
    return args


def pbs_changed_options(desired, current):
    """Return the options of `desired` whose value differs from `current`."""
    current = current or {}
    return {
        key: value
        for key, value in (desired or {}).items()
        if value is not None and _normalize(current.get(key)) != _normalize(value)
    }


def pbs_deleted_options(desired, current):
    """Return the options set to None in `desired` that exist in `current`."""
    current = current or {}
    return [
        key
        for key, value in (desired or {}).items()
        if value is None and current.get(key) not in (None, [], "")
    ]


def pbs_delete_args(keys):
    """Convert a list of properties into `--delete key` arguments."""
    return [arg for key in keys for arg in ("--delete", key)]


class FilterModule:
    """Ansible filter plugin entry point."""

    def filters(self):
        return {
            "pbs_cli_args": pbs_cli_args,
            "pbs_changed_options": pbs_changed_options,
            "pbs_deleted_options": pbs_deleted_options,
            "pbs_delete_args": pbs_delete_args,
        }
