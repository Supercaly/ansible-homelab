# Proxmox VE host setup

These are the manual steps required to prepare a new Proxmox VE host before Ansible can manage it.
All commands are run directly on the Proxmox node as `root` unless stated otherwise.

## 1. Update the system and disable enterprise repositories

The enterprise repositories require a valid subscription: without one `apt update` fails (`401 Unauthorized`) and nothing can be installed, including `sudo` (step 4). Disable them and enable the no-subscription repository instead.

Proxmox VE 9 (Debian 13, `.sources` files):

```bash
rm /etc/apt/sources.list.d/pve-enterprise.sources /etc/apt/sources.list.d/ceph.sources
cat > /etc/apt/sources.list.d/pve-no-subscription.sources <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

Proxmox VE 8 (Debian 12, `.list` files):

```bash
rm /etc/apt/sources.list.d/pve-enterprise.list /etc/apt/sources.list.d/ceph.list
echo "deb http://download.proxmox.com/debian/pve bookworm pve-no-subscription" \
  > /etc/apt/sources.list.d/pve-no-subscription.list
```

Alternatively, the web interface does the same in **Node → Updates → Repositories** (disable the enterprise ones, add *No-Subscription*). The names of the files can differ: check them with `ls /etc/apt/sources.list.d/`.

Then update the system:

```bash
apt update && apt full-upgrade -y
```

The Proxmox Ansible role manages the repositories afterwards, so this is only needed to bootstrap the host.

## 2. Create the `ansible` management user

Ansible connects to the host with a dedicated `ansible` Linux user. The account has no password — access is SSH-key only.

```bash
useradd -m -s /bin/bash ansible
passwd -l ansible   # lock password login
```

## 3. Copy the SSH public key from the controller

Add the public key directly as `root` on the Proxmox node:

```bash
mkdir -p /home/ansible/.ssh
chmod 700 /home/ansible/.ssh
echo "<your-controller-public-key>" >> /home/ansible/.ssh/authorized_keys
chmod 600 /home/ansible/.ssh/authorized_keys
chown -R ansible:ansible /home/ansible/.ssh
```

Your public key is usually in `~/.ssh/id_ed25519.pub` (or `id_rsa.pub`) on the controller.

Verify the connection from the controller:

```bash
ssh ansible@<host-ip> echo ok
```

## 4. Install `sudo` and grant `ansible` passwordless sudo

A fresh Proxmox VE installation does **not** include `sudo`: without it every Ansible task fails with `sudo: not found`. Install it first, then grant the permission:

```bash
apt install -y sudo
echo "ansible ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/users
chmod 440 /etc/sudoers.d/users
```

## 5. Create the Proxmox API tokens and add them to the inventory

1. Log in to the Proxmox web UI as an administrator.
2. Go to **Datacenter → Permissions → API Tokens**.
3. Click **Add**, select the user (e.g. `root@pam`), choose a token ID (e.g. `ansible-token`), and **uncheck** *Privilege Separation* so the token inherits full permissions.
4. Copy the displayed token secret — it is shown **only once**.
5. Add the token to the Ansible inventory, in the vault file of the host (`proxmox_api_token_id` and `proxmox_api_token_secret`). If the host also runs the Prometheus PVE Exporter, create its token the same way (`pve_exporter_pve_token_name` and `pve_exporter_pve_token_value`).

## Reinstalling an existing host

When a host is reinstalled with the same name and address, keys from the previous installation are no longer valid. Besides the steps above:

1. **SSH host key.** The host has a new one, so SSH refuses to connect (`REMOTE HOST IDENTIFICATION HAS CHANGED`). Remove the old entry from the controller:

   ```bash
   ssh-keygen -R <host-ip>
   ```

2. **API tokens.** The tokens live in the Proxmox database, which the installation erased: create them again (step 5) and **replace** the old values in the vault, because the secret of a new token is different even with the same ID. The same applies to the token of the Prometheus PVE Exporter.
3. **Other secrets generated on the host.** Anything that Ansible generates once and keeps on the host (e.g. an SSH key pair of a user) is regenerated: copy the new public keys where they are needed.

Keys that live in the vault and not on the host (such as the client-side encryption key of Proxmox Backup Server) do not change, and the reinstalled host picks them up from there.

## Verification

Once the steps above are complete, verify that Ansible can reach the host:

```bash
ansible -i inventory/production/inventory.yml <hostname> -m ping
```

You should see a `pong` response. The host is now ready for playbook execution.
