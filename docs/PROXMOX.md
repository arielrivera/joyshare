# joyshare on a Proxmox server at home

Run joyshare in a virtual machine (VM) on Proxmox: an Ubuntu server with Docker, like a cloud server but on your own network. With Ansible it takes three commands and about 15 minutes; by hand, about 45.

> **Done for real** on Proxmox 9.2 (17 Dec 2026): `proxmox-vm.yml` made the VM in about 3 minutes, and `joyshare.yml` prepared it; running either again changes nothing. `./joyshare move` was tested between two Linux servers, not yet onto this VM. The by-hand steps further down haven't been tried. If something doesn't match, tell me what you see.

## Why a VM, and not a Proxmox container (LXC)

Docker inside a Proxmox container needs special settings, some Docker features misbehave there, and a Proxmox update can break it. Proxmox itself recommends a VM for Docker. A VM costs about half a gigabyte of extra memory and behaves exactly like a cloud server, so the same tools and steps work for both.

## Why it's a good home for joyshare

- **It starts by itself** after a restart or a power cut. No sign-in, no Docker Desktop.
- **Nothing else fills its disk or memory.** joyshare uses about 0.6 GB of memory and very little disk besides videos.
- **Snapshots:** Proxmox can capture the whole VM before a risky change and go back in seconds.
- **The home internet connection stays.** Video platforms trust home addresses far more than cloud servers.

What to watch: the server's power use and noise (an old tower can draw 60–150 W all day), and its disks. Joyshare's own nightly backups go to R2, so the data is safe even if the server fails.

## The quick way: three commands

Ansible creates the VM from Ubuntu's ready-made cloud image, so there's no installer to click through.

**Once, on your Mac:** make a key for your home servers. It has no passphrase, so Ansible and `./joyshare move` can use it unattended:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_homelab -N "" -C "homelab"
```

Put it on the Proxmox server (this asks for the root password one last time):

```bash
ssh-copy-id -i ~/.ssh/id_ed25519_homelab.pub root@192.168.1.10
```

Tell SSH to use it for every computer on your home network, by adding these lines to `~/.ssh/config` (with your network's first three numbers):

```
Host 192.168.1.*
  IdentityFile ~/.ssh/id_ed25519_homelab
```

Set up `ansible/inventory.ini` as described in [ANSIBLE.md](ANSIBLE.md): the example already has a `[proxmox]` group and uses this key. Then, from the `ansible` folder:

1. **Create the VM.** It downloads Ubuntu once, makes the VM (2 cores, 4 GB, 40 GB, starts at boot, guest agent), adds your user and SSH key, starts it, and prints its address:

```bash
ansible-playbook proxmox-vm.yml
```

2. **Prepare it:** add the line it printed to `inventory.ini` under `[joyshare]`, then:

```bash
ansible-playbook joyshare.yml -l joyshare-vm
```

3. **Move joyshare there,** in the joyshare folder on the computer that runs it now:

```bash
./joyshare move arielrivera@ADDRESS
```

Then do step 4 below (the BIOS setting), give the VM a fixed address in your router, and read step 6.

**Signing in to the VM:** `ssh arielrivera@ADDRESS` from your Mac. The VM has no password: you sign in with your SSH key, and `sudo` doesn't ask for one either. The Proxmox console (the VM's **Console** in the web interface) does ask for a password, so if you want to use it, set one once from an SSH session with `sudo passwd arielrivera`.

**Same address when you recreate it:** the VM keeps the same network card address (MAC) every time it's made, and asks your router for an address by that MAC. So a recreated VM normally gets its old address back. If the router gave that address to something else in the meantime, it simply hands out another one, and the playbook says so and shows the new `inventory.ini` line. A reservation in your router makes it certain, and keeps working after you recreate the VM.

Settings live in `ansible/group_vars/proxmox.yml`. Change one for your server in `inventory.ini` (for example `vm_cores=4` after its address) or for one run with `-e`, for example `-e vm_memory=6144`: `vm_id` (the VM's number, default 200), `vm_name`, `vm_cores`, `vm_memory` (MB), `vm_disk`, `vm_storage`, `vm_bridge`, `vm_mac` (the network card address; normally worked out from the name). For a fixed address from the start: `-e vm_ip=192.168.1.120/24 -e vm_gateway=192.168.1.1` (an address your router doesn't hand out to others).

The rest of this page does the same by hand.

## 1. Get Ubuntu onto Proxmox

1. Download **Ubuntu Server 24.04 LTS** (the ISO file) from ubuntu.com.
2. In Proxmox: your node → **local** storage → **ISO Images** → **Upload**, and pick the file.

## 2. Create the VM

**Create VM** (top right), then:

| Tab | Setting |
|---|---|
| General | Name: `joyshare`. Tick **Start at boot**. |
| OS | The Ubuntu ISO. Type: Linux. |
| System | Tick **Qemu Agent**. The rest as it is. |
| Disks | **40 GB**, bus **VirtIO SCSI single**. Tick **Discard**, and **SSD emulation** if the disk is an SSD. |
| CPU | **2–4 cores**, type **host** (faster video converting). |
| Memory | **4096 MB**. |
| Network | Bridge `vmbr0`, model **VirtIO**. |

Then **Finish**, select the VM, **Start**, and open its **Console**.

## 3. Install Ubuntu

Follow the installer with the defaults, except:

- **Your name and user:** pick a user name, for example `ariel`. This user runs joyshare.
- **SSH:** tick **Install OpenSSH server**. If your SSH key is on GitHub, choose **Import SSH key from GitHub**: you can then sign in from your Mac without a password right away.
- **Featured snaps:** pick none. In particular not Docker: the snap version is packaged differently from the one joyshare is tested with. Ansible installs Docker's own.

After it restarts, sign in on the console and install the agent that lets Proxmox shut the VM down cleanly:

```bash
sudo apt install -y qemu-guest-agent && sudo systemctl enable --now qemu-guest-agent
```

Find its address on your network:

```bash
hostname -I
```

**Give it a fixed address:** in your router, reserve that address for the VM (often called "DHCP reservation" or "static lease"). Otherwise it may change after a restart and SSH stops finding it.

## 4. Coming back after a power cut

- **The VM:** **Start at boot** (step 2) starts it whenever Proxmox starts. Docker and joyshare then start by themselves inside it.
- **The server itself:** in its BIOS, set **AC Power Recovery** to **On** (on most Dell PowerEdge servers: press F2 at start-up → System BIOS → System Security). Older models may call it "AC Power Recovery Mode" or put it under Power Management. Then it switches itself on when the power comes back.

## 5. Prepare it and move joyshare

From your Mac:

1. **Sign in without a password** (skip this if you imported your key from GitHub in step 3):

```bash
ssh-copy-id ariel@192.168.1.50
```

2. **Prepare it with Ansible:** Docker, git, the code, security updates. See [ANSIBLE.md](ANSIBLE.md). Or by hand: Step 1 of [MOVING-LINUX.md](MOVING-LINUX.md).

3. **Move joyshare,** in the joyshare folder on the computer that runs it now. Check first, then move:

```bash
./joyshare move ariel@192.168.1.50 --check
```

```bash
./joyshare move ariel@192.168.1.50
```

Everything about `move` is in [MOVING.md](MOVING.md). With the Cloudflare Tunnel nothing else changes: no ports to open, no DNS to edit.

## 6. Keeping it safe

- **Before a risky change** (a big update, an experiment): the VM → **Snapshots** → **Take Snapshot**. To go back: select it → **Rollback**. Delete old snapshots after a few days: they grow.
- **Whole-VM backups:** Datacenter → **Backup** → **Add**: the VM, every night, mode **Snapshot**. Keep them on a different disk than the VM if the server has one. joyshare's own nightly database backups to R2 continue as before.
- **Updates:** Ubuntu installs security updates by itself (the Ansible playbook turns that on). Restart the VM now and then when it asks (`ssh` greets you with "System restart required"); joyshare comes back by itself. Update Proxmox from its web page (node → **Updates**).
- **Uptime Kuma** on the cloud server keeps watching the address, wherever joyshare runs.
