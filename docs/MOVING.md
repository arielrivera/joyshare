# Moving joyshare with one command

`./joyshare move` moves joyshare from the computer it runs on now to another one, over SSH: the code, your `.env` and all the data. It starts joyshare there, waits until it answers, and only then retires this computer. The site is down for about a minute.

It works between any two computers that run Docker: this Mac, a Linux VM on the Proxmox server at home ([PROXMOX.md](PROXMOX.md)), or a cloud server. Moving back is the same command, run from the other side.

> **Tested** between two Linux machines (an Ubuntu 24.04 server prepared with the Ansible playbook, and a server running joyshare), in both directions. Not yet tried with a Mac or a real Proxmox VM on either end. If a step doesn't match what you see, tell me what the screen shows.

## Before you move

**1. The other computer is ready.** It needs Docker (with the compose plugin) and git, for the user you sign in as. Two ways:

- **Linux, with Ansible** (recommended): one command from your Mac prepares it. See [ANSIBLE.md](ANSIBLE.md).
- **Linux, by hand:** Step 1 of [MOVING-LINUX.md](MOVING-LINUX.md). You don't need to clone the code: `move` brings it.
- **A Mac:** install Docker Desktop, and turn on **System Settings → General → Sharing → Remote Login**.

**2. You can sign in to it without a password.** `move` runs many steps over SSH and can't stop to ask. Set up a key once, from the computer that runs joyshare now:

```bash
ssh-copy-id USER@HOST
```

`USER@HOST` is how you'd sign in to the other computer, for example `ariel@192.168.1.50`.

**3. See if anything is missing.** This only looks; it changes nothing:

```bash
./joyshare move USER@HOST --check
```

It shows where joyshare moves from and to, whether there's already a copy there, what happens to `.env`, and anything that must be fixed first.

## Move

```bash
./joyshare move USER@HOST
```

Type `yes`. What happens, in order:

| Step | While this computer… |
|---|---|
| Sends exactly the code that runs here (as a git bundle, so the other computer needs no GitHub access for it) | still runs joyshare |
| Copies `.env` (a different one already there is kept as `.env.before-move`) | still runs it |
| Builds the app there (a few minutes the first time) | still runs it |
| Stops joyshare here, packs the data, sends it | is stopped |
| Restores the data there and starts it, then waits until the website and the worker answer | is stopped |
| Retires this computer and hands the update helper over (same mode, on there, off here) | is retired |

If anything fails **before** joyshare stops here, nothing here changed. If it fails **after**, joyshare stays stopped here and the message says so; start it again with `./joyshare start`.

Nobody has to register again: passkeys are tied to the address, and the address doesn't change. The Cloudflare Tunnel moves with `.env`, so visitors follow automatically: nothing changes in the Cloudflare dashboard, because the tunnel sends visitors to `http://web:8080`, the app next to it, wherever that runs.

At the end, `move` checks that visitors really get there: that the tunnel on the other computer is connected to Cloudflare, and that your public address (`JOYSHARE_PUBLIC_URL`) is answered by the copy there, not by some other one (each running copy has its own id in `/api/health`). If either fails, the last lines say so and what to look at.

## Options

| Option | What it does |
|---|---|
| `--check` | Only look. Changes nothing anywhere. |
| `--with-videos` | Move the current videos too. Without it they stay behind: they are temporary anyway. |
| `--keep-env` | Keep the `.env` that is already there, instead of copying this one. Use it when the other computer must be set up differently, for example a cloud server with Caddy instead of the tunnel. |
| `--dir FOLDER` | Where joyshare goes there, from the home folder (default `joyshare`). The last part must be called `joyshare`: Docker names the data after it. |

## Moving back

On the computer joyshare moved to:

```bash
./joyshare move USER@OLDHOST
```

The old computer still has its data from the day you moved; the move replaces it with the current one. It doesn't need to be un-retired first.

## Good to know

- **On Linux, keep the update helper running while nobody is signed in:** `sudo loginctl enable-linger $USER` there, once. The Ansible playbook does this already.
- **On a Mac as the target,** turning the update helper on over SSH can fail, because macOS only allows it for the person signed in at the screen. `move` says so; then run `./joyshare autoupdate on` on that Mac yourself.
- **Files changed by hand don't move,** only the committed code. `--check` warns about them.
- **The backup that moved stays** in `backups/` on both computers, as `joyshare-move-….tar.gz`.
- **Two copies never run at once:** this computer stops before the other one starts, and stays retired. `./joyshare unretire` undoes that, but use `move` instead to go back.
