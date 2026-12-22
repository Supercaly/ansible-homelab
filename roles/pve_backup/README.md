# Ansible Role: pve_backup

An Ansible Role that configures the scheduled backup jobs of a Proxmox VE host.

The jobs (the ones of Datacenter → Backup) are managed with the module `pve_backup_job`, shipped with the role, which calls the Proxmox VE API (`/cluster/backup`) through `pvesh`. It runs on the host as root, so it needs no credentials, and Proxmox validates the options.

## Requirements

A storage to save the backups to, e.g. a Proxmox Backup Server one, must exist on the host.

## Role Variables

| Name | Default | Description |
| - | - | - |
| `pve_backup_jobs` | `[]` | Backup jobs, see [Jobs](#jobs). |

### Jobs

The role owns the jobs: **jobs that are not listed in `pve_backup_jobs` are removed**, including the ones created from the web interface. When the list is empty the existing jobs are not touched.

Each item has the following parameters:

| Name | Required | Description |
| - | - | - |
| `id` | Yes | Identifier of the job. |
| `options` | No | Parameters of the job, see `pvesh usage /cluster/backup --command create`. Booleans are sent as `1` and `0`, lists are joined with commas. An option set to `null` is deleted from the job; options that are not listed are left as they are. |

```yaml
pve_backup_jobs:
  - id: daily
    options:
      comment: Daily backup of all the guests
      schedule: "02:00"
      storage: pbs
      mode: snapshot
      all: true
      exclude: [9000, 9001]
      enabled: true
      notes-template: "{% raw %}{{guestname}}{% endraw %}"
```

- With `all` the job backs up the guests that are in the host when it runs, so a guest moved to another host follows the job of that host. `exclude` takes vmids: the ones that do not exist in the host are ignored.
- `notes-template` contains `{{ }}`: it must be escaped with `{% raw %}` or Ansible would try to template it.
- Schedules are in the format of the calendar events of systemd (`02:00`, `sat 03:30`). `daily` means midnight.

The module supports check mode and diff.

## Dependencies

None.

## Example Playbook

```yaml
- name: Configure Proxmox hosts.
  hosts: hypervisor
  roles:
    - role: pve_backup
```

## License

MIT

## Author Information

This role was created in 2026 by Lorenzo Calisti.
