# Preparing a Linux server with Ansible

Two playbooks in [`ansible/`](../ansible), each run with one command from your Mac:

- **`proxmox-vm.yml`** creates a VM for joyshare on your Proxmox server, with Ubuntu already on it. See [PROXMOX.md](PROXMOX.md), "The quick way".
- **`joyshare.yml`** turns a fresh Ubuntu or Debian server (that VM, or a cloud server) into one that's ready for joyshare.

Then `./joyshare move` brings joyshare itself ([MOVING.md](MOVING.md)). The rest of this page is about `joyshare.yml`.

> **Done for real:** `proxmox-vm.yml` made a VM on Proxmox 9.2 and `joyshare.yml` prepared it (17 Dec 2026); a second run of each changed nothing. `./joyshare move` was tested on a fresh Ubuntu 24.04 server. Not yet run against a cloud server.

## What it does

1. Installs git, curl, the firewall tool and automatic security updates.
2. Installs Docker and its compose plugin from Docker's own package source, and starts Docker at every boot.
3. Lets your user run Docker without `sudo`.
4. Keeps your user's timers running while nobody is signed in (joyshare's update helper is one).
5. On a Proxmox VM, installs the guest agent.
6. Gets the code into `~/joyshare` (an existing copy is left alone).
7. Optionally opens ports 80 and 443 and turns the firewall on (only for Caddy, see below).

It doesn't move any data or copy `.env`: `./joyshare move` does that.

## Use it

**1. Install Ansible on your Mac** (once):

```bash
brew install ansible
```

**2. Tell it about your servers.** In the joyshare folder:

```bash
cp ansible/inventory.example.ini ansible/inventory.ini
```

Edit `ansible/inventory.ini`: one line per server, with its address and the user you sign in as. That file stays on your Mac: it's kept out of git.

**3. Make sure you can sign in without a password,** with a user that may use `sudo`. The example inventory uses the key `~/.ssh/id_ed25519_homelab`; [PROXMOX.md](PROXMOX.md), "The quick way", shows how to make it. Then:

```bash
ssh-copy-id -i ~/.ssh/id_ed25519_homelab.pub ariel@192.168.1.50
```

**4. Run it,** from the `ansible` folder:

```bash
cd ansible && ansible-playbook joyshare.yml --ask-become-pass
```

`--ask-become-pass` asks for that user's `sudo` password once. Leave it out on a cloud server where you sign in as `root`, and on a VM made by `proxmox-vm.yml` (its user needs no password for `sudo`). The last lines say what to run next: `./joyshare move …` on the computer that runs joyshare now.

## Learning Ansible with it

The playbook is one file, [`ansible/joyshare.yml`](../ansible/joyshare.yml), with a comment on every part. The ideas worth knowing:

| Idea | What it means here |
|---|---|
| **Inventory** | The list of computers to manage (`inventory.ini`). `[joyshare]` is a group; the playbook runs on that group. |
| **Playbook** | A file describing how the computers should end up. It lists **tasks** in order. |
| **Module** | What a task uses to do its work: `apt` installs packages, `git` gets code, `service` starts things, `user` changes a user. Each one knows how to check first. |
| **Idempotent** | Running it again changes nothing if the server is already right. That's why every task says how things should *be* ("Docker started and enabled"), not what to *do*. The summary shows `changed=0` on a second run. |
| **become** | Doing a step as root through `sudo`. `become_user` does a step as another user instead. |
| **Facts** | What Ansible learns about each server before starting: its system, version, processor. The Docker steps use them to pick the right packages. |
| **Variables** | The settings, in `group_vars/joyshare.yml` and `group_vars/proxmox.yml` (one file per inventory group). A value written after a server in `inventory.ini` beats them, and `-e` on the command line beats everything: `-e joyshare_open_web_ports=true`. Values in a playbook's own `vars:` would beat the inventory, which is why the settings aren't kept there. |

Useful commands:

| Command | What it does |
|---|---|
| `ansible joyshare -m ping` | Can Ansible reach every server? |
| `ansible-playbook joyshare.yml --check --diff` | Show what would change, without changing anything |
| `ansible-playbook joyshare.yml -l proxmox-vm` | Run it on one server only |
| `ansible-playbook joyshare.yml --list-tasks` | List the steps |

Things to try next, if you want to go further: keep `.env` in an encrypted file with `ansible-vault` and add a task that copies it; see how `joyshare.yml` installs the guest agent only on a Proxmox VM (the `when:` line, using facts); look at how `proxmox-vm.yml` keeps a recreated VM's address (a fixed MAC, and `dhcp-identifier: mac` in the network file it gives cloud-init); or compare `proxmox-vm.yml`, which drives Proxmox's own `qm` command, with the `community.general.proxmox_kvm` module, which does the same through Proxmox's web API.

## For a cloud server with Caddy instead of the tunnel

Open the web ports while preparing it:

```bash
ansible-playbook joyshare.yml -l cloud -e joyshare_open_web_ports=true
```

Then set up `.env` for Caddy there (choice B in [MOVING-LINUX.md](MOVING-LINUX.md), step 4), and move with `--keep-env` so that `.env` stays.

## Why not a Mac?

The playbook prepares Ubuntu and Debian only. On a Mac, Docker Desktop must be installed and opened by a person once, so there's little to automate. See [MOVING.md](MOVING.md), "Before you move".
