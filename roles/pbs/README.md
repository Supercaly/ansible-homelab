# Ansible Role: pbs

An Ansible Role that installs and configures [Proxmox Backup Server](https://www.proxmox.com/en/products/proxmox-backup-server) on Debian.

*The role is available only on Debian 13 (trixie), which is the base of Proxmox Backup Server 4.*

The role manages:

- Proxmox Backup Server APT repository (no-subscription) and installation
- Datastores
- Users of the `pbs` realm and their permissions
- Prune and verify jobs
- Display of the certificate fingerprint, needed by the Proxmox VE hosts

Backup jobs, retention and storage on the Proxmox VE hosts are not part of the role: the Proxmox VE side is configured separately, see [Using the server from Proxmox VE](#using-the-server-from-proxmox-ve).

## Requirements

None.

## Role Variables

Available variables are listed below, along with default values (see `defaults/main.yml` for a complete list).

| Name | Default | Description |
| - | - | - |
| `pbs_apt_url` | `http://download.proxmox.com/debian/pbs` | Base URL of the APT repository. |
| `pbs_apt_suites` | distribution codename | APT suite. |
| `pbs_apt_components` | `pbs-no-subscription` | APT component. |
| `pbs_apt_gpg_key` | Proxmox keyring for the distribution | URL of the APT signing key. |
| `pbs_apt_key_path` | `/usr/share/keyrings/proxmox-archive-keyring.gpg` | Destination path for the signing key. |
| `pbs_packages` | `[proxmox-backup-server]` | Packages to install. |
| `pbs_services` | `[proxmox-backup, proxmox-backup-proxy]` | Services to enable and start. |
| `pbs_masked_services` | ZFS units | Units to mask when running in an LXC container. The package depends on ZFS, which does not work in a container. |
| `pbs_datastores` | `[]` | Datastores, see [Objects](#objects). |
| `pbs_users` | `[]` | Users of the `pbs` realm, see [Objects](#objects). |
| `pbs_users_update_passwords` | `false` | Set the password of existing users too. |
| `pbs_acls` | `[]` | Permissions, see [Permissions](#permissions). |
| `pbs_prune_jobs` | `[]` | Prune jobs, see [Objects](#objects). |
| `pbs_verify_jobs` | `[]` | Verify jobs, see [Objects](#objects). |
| `pbs_notification_targets` | `[]` | SMTP targets, see [Notifications](#notifications). |
| `pbs_notification_update_passwords` | `false` | Set the password of existing targets too. |
| `pbs_notification_matchers` | `[]` | Notification matchers, see [Notifications](#notifications). |

### Objects

Datastores, users, prune jobs and verify jobs are created when missing and updated when an option differs. Nothing is ever deleted. Each object has an identifier and an `options` dictionary: keys are the `proxmox-backup-manager` options of the object (see `proxmox-backup-manager <type> create --help`), without the leading `--`.

| Object | Identifier | Other keys |
| - | - | - |
| Datastore | `name` | `path` (required, created if missing, set only on creation) |
| User | `name` (e.g. `pve-host1@pbs`, or `admin@pam` for a Linux user: it must be listed to get permissions, without a password) | `password` (`pbs` realm only, set on creation only, see `pbs_users_update_passwords`) |
| Prune job | `id` | |
| Verify job | `id` | |

```yaml
pbs_datastores:
  - name: main
    path: /mnt/datastore/main
    options:
      comment: Main datastore
      gc-schedule: "sat 03:00"

pbs_users:
  - name: pve-host1@pbs
    password: "{{ vault_pbs_password }}"

pbs_prune_jobs:
  - id: main-prune
    options:
      store: main
      schedule: daily
      keep-daily: 7
      keep-weekly: 4

pbs_verify_jobs:
  - id: main-verify
    options:
      store: main
      schedule: weekly
      ignore-verified: true
```

### Permissions

Each item of `pbs_acls` grants a role to a user or an API token on a path.

| Name | Required | Description |
| - | - | - |
| `path` | Yes | Path of the permission, e.g. `/` or `/datastore/main`. |
| `role` | Yes | Role, e.g. `Admin` or `DatastoreBackup`. |
| `auth_id` | Yes | User or token, e.g. `pve-host1@pbs` or `admin@pam`. |

### Notifications

The server sends a notification for each prune, garbage collection, verify and sync job, and for the updates of the packages.

`pbs_notification_targets` are SMTP servers and `pbs_notification_matchers` choose what each one receives. Both are objects like the ones above (identifier `name`, options of `proxmox-backup-manager notification endpoint smtp|matcher create --help`). A target also has a `password`, set on creation only (see `pbs_notification_update_passwords`). In `options` a list repeats the option, and `null` deletes the property (e.g. `match-field` of the builtin matcher). Targets are created before matchers.

```yaml
pbs_notification_targets:
  - name: smtp
    password: "{{ vault_smtp_password }}"
    options:
      server: mail.example.com
      port: 587
      mode: starttls
      username: user@example.com
      from-address: user@example.com
      mailto: [admin@example.com]

# Only warnings and errors, instead of everything.
pbs_notification_matchers:
  - name: default-matcher
    options:
      match-severity: [warning, error]
      match-field: null
      invert-match: null
      target: [smtp]
```

## Using the server from Proxmox VE

Each Proxmox VE host needs a storage of type Proxmox Backup Server (Datacenter → Storage → Add, or `pvesm add pbs`) with:

| Setting | Value |
| - | - |
| Server | Address of the server (port 8007). |
| Datastore | Name of the datastore. |
| Username and password | A user of the `pbs` realm with the `DatastoreBackup` role on the datastore, e.g. `pve-host1@pbs`. |
| Fingerprint | Fingerprint of the certificate of the server, needed because it is self-signed. |
| Encryption key | Optional, see [Client-side encryption](#client-side-encryption). |

At the end of a run the role prints the certificate fingerprint. It is public, so it does not need to be kept secret.

First setup:

1. Create the dataset and the container, and run the role.
2. Take note of the printed fingerprint.
3. Add the storage to the Proxmox VE hosts with the fingerprint, the user and the password configured in the role.

When the server is recreated its certificate changes: update the fingerprint of the storage on the Proxmox VE hosts. If it is forgotten the storage becomes inactive and the backup jobs fail.

### Client-side encryption

The key does not depend on the server nor on the Proxmox VE hosts: it does not change when they are recreated, as long as it is kept and set again on the storage. Generate it once, before the first backup, on any machine with `proxmox-backup-client` (a Proxmox VE host or the server):

```bash
proxmox-backup-client key create --kdf none /root/pbs-key.json
```

Use the same key for all the Proxmox VE hosts, so that deduplication works across them and a backup can be restored anywhere. Keep a copy in a safe place: without the key the encrypted backups cannot be restored. If the key is changed, keep the old one for the backups made with it. Do not let each host generate its own key (`autogen`): the keys would be different and stored only on that host.

As a safety net, a master RSA key can be set on the storage (`pvesm set <storage> --master-pubkey <key>`): a copy of the encryption key is stored in every backup and can be recovered with the private key, which must be kept offline.

## Dependencies

None.

## Example Playbook

```yaml
- name: Configure Proxmox Backup Server.
  hosts: backup
  roles:
    - role: pbs
```

## License

MIT

## Author Information

This role was created in 2026 by Lorenzo Calisti.
