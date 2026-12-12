"""Filters to combine variables defined at different inventory scopes.

Ansible replaces a variable defined at several inventory levels instead of
merging it. To let `group_vars/all`, groups and hosts each contribute to the
same list, every level defines its own *fragment* of the variable:

    <name>__all        in group_vars/all
    <name>__<group>    in group_vars/<group> (dashes become underscores)
    <name>__host       in host_vars/<host>

The filters in this file look for exactly these variables, in this order
(`all`, groups sorted by name, `host`), and return the combined value.
Missing fragments are ignored. Defining the final `<name>` variable is left to
the play that needs it.
"""

from __future__ import annotations

from collections.abc import Mapping

from ansible.errors import AnsibleFilterError


def _fragments(hosts, hostvars, name, expected_type, type_name):
    """Yield every fragment of `name` defined for the given hosts."""
    if isinstance(hosts, str):
        hosts = [hosts]

    for host in hosts:
        host_vars = hostvars[host]
        groups = sorted(group.replace("-", "_") for group in host_vars["group_names"])
        scopes = ["all", *groups, "host"]

        for scope in scopes:
            var = f"{name}__{scope}"
            try:
                value = host_vars[var]
            except KeyError:
                continue
            if not isinstance(value, expected_type):
                raise AnsibleFilterError(
                    f"'{var}' of host '{host}' must be a {type_name}, "
                    f"got {type(value).__name__}"
                )
            yield value


def concat_scoped_lists(hosts, hostvars, name):
    """Concatenate the list fragments of `name` of all the given hosts."""
    result = []
    for fragment in _fragments(hosts, hostvars, name, list, "list"):
        result.extend(fragment)
    return result


def merge_scoped_dicts(hosts, hostvars, name):
    """Merge the dict fragments of `name` of all the given hosts.

    Lists under the same key are concatenated, any other value is replaced.
    """
    result = {}
    for fragment in _fragments(hosts, hostvars, name, Mapping, "dict"):
        for key, value in fragment.items():
            if isinstance(value, list) and isinstance(result.get(key), list):
                result[key] = result[key] + value
            else:
                result[key] = list(value) if isinstance(value, list) else value
    return result


class FilterModule:
    """Ansible filter plugin entry point."""

    def filters(self):
        """Return the filters provided by this plugin."""
        return {
            "concat_scoped_lists": concat_scoped_lists,
            "merge_scoped_dicts": merge_scoped_dicts,
        }
