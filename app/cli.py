"""Commands for the person who runs the server, and for the ./joyshare script.

    docker compose exec web python -m app.cli setup-code
    docker compose exec web python -m app.cli busy
    docker compose exec web python -m app.cli update-failed "REASON"

setup-code     Prints a one-time code that registers a new device for the admin.
               Use it for the very first device, or to get back in if every passkey is lost.
busy           Prints how many videos are waiting or being made. Exits 0 if any are, 1 if none.
               "./joyshare self-update" uses it to wait instead of cutting someone's video off.
update-failed  Sends the admin an alert that new code was not put live, with the reason.
update-check VERSION SUBJECT MODE EVERY
               The update helper checking in (see app/codeupdate.py). Exits 0 when the admin asked for an update.
update-status STATUS [VERSION] [DETAIL]
               The update helper reporting a step: found, waiting, started, finished, failed, blocked, current.
alert-config HOST
               Prints the ntfy address, token and a ready "joyshare is down" alert, one per line, for the update
               helper to keep. While joyshare is down the app (and its database) can't be reached, so the helper
               sends that alert by itself. Exits 3 and prints nothing when alerts, or this one, are off.
docker-back HOST MINUTES
               Tells the admin joyshare is running again after the helper started it (or Docker).
"""
import json
import sys

from . import auth, codeupdate, config, db, notify
from .i18n import T


DOCKER_TRIES = 2   # how many times ./joyshare self-update tries to repair it before asking the admin


def docker_down_alert(host: str) -> tuple:
    return ("joyshare is down",
            T("joyshare stopped on {host} and didn't start again after {tries} tries. On that computer, check that "
              "the disk isn't full, then restart Docker: on a Mac quit and open Docker Desktop, on Linux run: "
              "sudo systemctl restart docker",
              host=host, tries=DOCKER_TRIES))


def busy(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued', 'running')").fetchone()[0]


def main(argv: list[str]) -> int:
    command, rest = (argv[1] if len(argv) > 1 else ""), argv[2:]
    wrong = (command not in ("setup-code", "busy", "update-failed", "update-check", "update-status",
                             "alert-config", "docker-back")
             or (command == "update-failed" and not rest)
             or (command == "alert-config" and len(rest) != 1)
             or (command == "docker-back" and not (len(rest) == 2 and rest[1].isdigit()))
             or (command == "update-check" and len(rest) != 4)
             or (command == "update-status" and not (1 <= len(rest) <= 3 and rest[0] in codeupdate.STATUSES)))
    if wrong:
        print(__doc__)
        return 2
    db.init()
    conn = db.connect()
    try:
        if command == "busy":
            count = busy(conn)
            print(count)
            return 0 if count else 1
        if command == "update-check":
            version, subject, mode, every = rest
            asked = codeupdate.check_in(conn, version, subject, mode, int(every) if every.isdigit() else 0)
            print("asked" if asked else "not asked")
            return 0 if asked else 1
        if command == "update-status":
            codeupdate.report(conn, rest[0], *rest[1:])
            return 0
        if command == "alert-config":
            ready = notify.prepare(conn, "docker_down", *docker_down_alert(rest[0][:60]))
            if not ready:
                return 3
            url, payload, token = ready
            print(url, token or "", json.dumps(payload, ensure_ascii=False), sep="\n")
            return 0
        if command == "docker-back":
            host, minutes = rest[0][:60], int(rest[1])
            notify.send(conn, "docker_down", "joyshare is back",
                        T("joyshare was down on {host} for about {minutes} minutes. "
                          "It was started again by itself and is running.", host=host, minutes=max(1, minutes)))
            return 0
        if command == "update-failed":
            sent = notify.send(conn, "update_failed", "Update not put live",
                               T("joyshare stayed on the running version: {reason}", reason=" ".join(rest)[:300]))
            print("Alert sent." if sent else "No alert sent (alerts are off, or ntfy could not be reached).")
            return 0
        code = auth.recovery_code(conn)
    finally:
        conn.close()
    print(f"\n  One-time code:  {code}\n  Open {config.PUBLIC_URL} and enter it to register a device.\n"
          "  It works once and expires in 30 minutes.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
