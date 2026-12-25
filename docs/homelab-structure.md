# Homelab structure

A short overview of what runs in the homelab and where. Everything on the Proxmox hosts and in the guests is managed by this repository; the network map at the end lists the addresses.

## Overview

The homelab is built around two Proxmox VE hosts, **vega** and **altair**. All services run in LXC containers or KVM virtual machines on top of them, grouped by function:

| Function | Guest | Type | Runs on | What it does |
|---|---|---|---|---|
| DNS | `mercury-dns` | LXC | vega | AdGuard Home, DNS server and ad blocking for the LAN |
| Reverse proxy | `mars-proxy` | LXC | vega | Caddy, terminates HTTPS for every service (certificates via ACME DNS challenge) |
| Docker apps | `earth-docker` | KVM | vega | All services running on docker |
| Docker apps | `jupiter-docker` | KVM | altair | All services running on docker |
| Metrics | `neptune-metrics` | LXC | vega | Prometheus, Alertmanager and Blackbox exporter |
| Dashboards | `uranus-dashboard` | LXC | vega | Grafana |
| Media | `saturn-media` | LXC | altair | Jellyfin, with Intel GPU transcoding |
| Backup | `venus-backup` | LXC | altair | Proxmox Backup Server |

### Proxmox hosts

- **vega** runs most of the guests. It is also the NUT server for the UPS: it shuts everything down cleanly when the battery runs low, and altair follows as a NUT client.
- **altair** holds the storage. A ZFS pool (`tank`) is shared over NFS (to Immich) and Samba (to the personal devices), and it also stores the backups. It runs the media, photo and backup guests.

### Storage and backups

Photos and shared files live on altair's ZFS pool. Every guest is backed up daily by Proxmox to the Proxmox Backup Server (`venus-backup`), whose datastore is on the same pool.

### Monitoring

Every host and guest exports metrics (node exporter, plus the Proxmox, ZFS, NUT and Docker exporters where they apply). Prometheus scrapes them, Grafana shows them, and Alertmanager sends the alerts by email. Proxmox itself also sends its notifications by email.

### Other devices

Besides the servers there are the router, the printer, the IP cameras and the personal devices (phones, PCs, TVs, ...).

## Network

The LAN is `10.0.0.0/24`, hosts are grouped by function in blocks of 10, so the function of a guest can be read from its address:

| Range | Purpose | Assigned |
|---|---|--|
| `.1` | Router ||
| `.2 – .9` | Physical hosts (Proxmox, ...) | `.2` vega, `.3` altair |
| `.10 – .19` | Infrastructure | `.10` mercury-dns |
| `.20 – .29` | Network / proxy | `.20` mars-proxy |
| `.30 – .39` | Docker apps | `.30` earth-docker, `.31` jupiter-docker |
| `.40 – .49` | Monitoring | `.40` neptune-metrics, `.41` uranus-dashboard |
| `.50 – .59` | Automation / IoT | free |
| `.60 – .69` | Media | `.60` saturn-media |
| `.70 – .79` | Backup | `.70` venus-backup |
| `.80 – .89` | Kubernetes | free |
| `.90 – .99` | Spare | free |
| `.100 – .149` | Other static devices (printer, cameras, ...) | `.100` printer, `.110 – .112` cameras |
| `.150 – .250` | DHCP | |
| `.251 - .254` | Unused | |
| `.255` | Broadcast | |
