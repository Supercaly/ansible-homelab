# Ansible Role: speedtest_tracker

An Ansible Role that deploys [Speedtest Tracker](https://github.com/alexjustesen/speedtest-tracker) as a Docker Compose stack.

## Requirements

This role assumes that Docker Engine and Docker Compose are present on the system. You can use the well-known `geerlingguy.docker` role to satisfy these requirements.

## Role Variables

Available variables are listed below, along with default values (see `defaults/main.yml` for a complete list):

| Name | Required | Type | Default | Description |
| - | - | - | - | - |
| `speedtest_tracker_root` | | string | `"/opt/speedtest-tracker"` | Root directory where the Speedtest Tracker stack files and configuration are stored. |
| `speedtest_tracker_version` | | string | `"latest"` | Version of the speedtest-tracker container. |
| `speedtest_tracker_restart` | | string | `"unless-stopped"` | Docker container restart policy. |
| `speedtest_tracker_port` | | int | `8080` | Port exposed by the Speedtest Tracker service. |
| `speedtest_tracker_timezone` | | string | `"UTC"` | Timezone used by the container, the application and the dashboard (sets `TZ`, `APP_TIMEZONE` and `DISPLAY_TIMEZONE`). |
| `speedtest_tracker_puid` | | int | `1000` | User ID the container process runs as. |
| `speedtest_tracker_pgid` | | int | `1000` | Group ID the container process runs as. |
| `speedtest_tracker_app_url` | Yes | string | | Public URL of the application (e.g. `"https://speedtest.example.com"`). Also used as `ASSET_URL`. |
| `speedtest_tracker_app_key` | Yes | string | | Laravel application key used for encryption. Generate with `echo "base64:$(openssl rand -base64 32)"`. |
| `speedtest_tracker_app_name` | | string | `"Speedtest Tracker"` | Application name shown in the UI and in notifications. |
| `speedtest_tracker_admin_name` | | string | `""` | Name of the initial admin user. Only used on first start, when the user is created. If empty, the application default (`Admin`) is used. |
| `speedtest_tracker_admin_email` | | string | `""` | Email of the initial admin user, used to log in. Only used on first start, when the user is created. If empty, the application default (`admin@example.com`) is used. |
| `speedtest_tracker_admin_password` | | string | `""` | Password of the initial admin user. Only used on first start, when the user is created. If empty, the application default (`password`) is used: change it from the UI afterwards. |
| `speedtest_tracker_speedtest_schedule` | | string | `""` | Cron expression for scheduled speedtests (e.g. `"0 * * * *"`). Leave empty to disable scheduled tests. |

## Dependencies

This role depends on `docker_compose` for deploying the service as a Docker Compose stack.

## Example Playbook

```yaml
- name: Deploy Speedtest Tracker service.
  hosts: all
  roles:
    - role: speedtest_tracker
      vars:
        speedtest_tracker_timezone: "Europe/Rome"
        speedtest_tracker_app_url: "https://speedtest.example.com"
        speedtest_tracker_app_key: "base64:your_generated_key_here"
        speedtest_tracker_speedtest_schedule: "0 * * * *"
```

## License

MIT

## Author Information

This role was created in 2026 by Lorenzo Calisti.
