# Docker services

Services running on Docker hosts are placed through the inventory: every service has its own group and `playbooks/services.yml` runs the role of each service on the hosts of its group. The `docker` group only means "this host has the Docker engine".

```yaml
# inventory/<env>/inventory.yml
docker:
  hosts:
    earth-docker:
vaultwarden:
  hosts:
    earth-docker:
```

To move a service to another Docker host, change the host under the service group and migrate its data. Settings, secrets, reverse proxy and monitoring fragments are in `group_vars/<service>/` and follow the service by themselves; only what depends on the host stays in `host_vars/`. **The old containers are not removed by Ansible.**

## Adding a service

1. Create the role and add a play in `playbooks/services.yml` targeting the new group.
2. Add the group in every inventory.
3. Define settings, secrets, `caddy_sites__<service>` and `prometheus_file_sd__<service>` in `group_vars/<service>/`.
