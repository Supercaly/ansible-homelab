# Scoped list variables

Ansible does not merge a variable defined at several inventory levels: the most specific one replaces the others. This is a problem for lists that every level should contribute to, like users, reverse proxy sites or Prometheus targets.

To solve it, each level defines its own **fragment** of the variable, and a filter combines them. The final variable is defined by the play that needs it, never in the inventory.

## Fragments

For a variable `<name>`, define any of these:

| Variable | Defined in | Contains |
| - | - | - |
| `<name>__all` | `group_vars/all/` | values for every host |
| `<name>__<group>` | `group_vars/<group>/` | values for the hosts of the group (dashes in the group name become underscores) |
| `<name>__host` | `host_vars/<host>/` | values for a single host |

Fragments are combined in this order: `all`, groups sorted by name, `host`. Missing fragments are ignored and a fragment of the wrong type is an error.

Do not define the plain `<name>` in the inventory: it is set by the play, and a value found in `host_vars` would silently replace the combined one.

## Filters

Defined in `playbooks/filter_plugins/scoped_vars.py`. Both take a list of host names (or a single one), `hostvars` and the variable name, and return one result for all the hosts.

| Filter | Fragments | Result |
| - | - | - |
| `concat_scoped_lists` | lists | the lists concatenated |
| `merge_scoped_dicts` | dictionaries | the dictionaries merged, lists under the same key concatenated |

```yaml
# One host: its own fragments.
system_users: "{{ [inventory_hostname] | concat_scoped_lists(hostvars, 'system_users') }}"

# Many hosts: everything the hosts and their groups define.
caddy_sites: "{{ groups['all'] | concat_scoped_lists(hostvars, 'caddy_sites') }}"
prometheus_targets: "{{ groups['exporter'] | merge_scoped_dicts(hostvars, 'prometheus_file_sd') }}"
```

## Where it is used

| Variable | Play | Type |
| - | - | - |
| `system_groups`, `system_users` | `playbooks/linux.yml` | list |
| `caddy_sites` | `playbooks/networking.yml` | list |
| `nfs_mounts` | `playbooks/storage.yml` | list |
| `prometheus_file_sd` | `playbooks/monitoring.yml` | dictionary |

Example: `system_users__all` in `group_vars/all/users.yml` defines the users of every host, and `system_users__host` in `host_vars/altair/users.yml` adds the users that exist only on `altair`.

## Adding a new variable

1. Define the fragments in the inventory.
2. Set the plain variable in the play with the right filter.
3. If the variable is also used by a role, the role keeps reading the plain name.
