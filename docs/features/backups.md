# Backups

Every day at 03:30 the VPS sends the stacks' data to Google Drive, encrypted by
[restic](https://restic.net) before it leaves the server.

- **What:** the volumes in `backup_live_volumes` and `backup_offline_volumes`
  (`ansible/group_vars/all.yml`) and `/opt/stacks`, `.env` files included. A new stack with data
  must be added to the list.
- **How:** SQLite files are copied with SQLite's backup API, so nothing stops. Overleaf's MongoDB has
  no such copy here: it is backed up only while stopped, and if it runs the backup reports failure
  (everything else is still saved).
- **History:** 7 daily, 4 weekly and 6 monthly snapshots. Losing the VPS loses at most one day.
- **Alert:** each run pushes to the "backup" Push monitor in Uptime Kuma. A failure, or no push for
  26 hours, sends the alert. Kuma lives on the same VPS, so it does not cover the VPS itself going down.
- **Access:** the Drive token has the `drive.file` scope: it only reaches files this backup created.
- **Not covered:** `pathoxp` (work project, deployed from its own repository).

## Setup

In `~/.config/infra/secrets.env`:

- `BACKUP_RESTIC_PASSWORD`: long and random. **Keep a copy in a password manager: without it the
  backup cannot be opened.**
- `BACKUP_DRIVE_CLIENT_ID` and `BACKUP_DRIVE_CLIENT_SECRET`: an own OAuth client
  ([rclone's steps](https://rclone.org/drive/#making-your-own-client-id)); rclone's shared one is
  rate limited (403) and being retired. Publish the app: in "Testing", Google expires the token
  after 7 days. **Never delete this Google Cloud project:** `drive.file` ties the files to it.
- `BACKUP_DRIVE_TOKEN`: run `rclone config create gdrive drive scope=drive.file client_id=...
  client_secret=... --config drive.conf`, copy the JSON after `token =` in `drive.conf`, in single quotes, and delete the file.
- `UPTIME_KUMA_BACKUP_PUSH_TOKEN`: in Uptime Kuma, add a *Push* monitor called "backup" with a
  heartbeat interval of 93600 s (26 h); the token is the last part of its push URL.

Restic needs the repository created once, after `make configure`, on the VPS:

```sh
sudo systemd-run --pipe --wait -p EnvironmentFile=/etc/vps-backup.env -E HOME=/root restic init
sudo systemctl start vps-backup      # first backup; logs: journalctl -u vps-backup
```

## Restore

On the VPS, into an empty directory, then copy what is needed back into the (stopped) stack's volume:

```sh
sudo systemd-run --pipe --wait -p EnvironmentFile=/etc/vps-backup.env -E HOME=/root restic snapshots
sudo systemd-run --pipe --wait -p EnvironmentFile=/etc/vps-backup.env -E HOME=/root \
  restic restore latest --target /var/tmp/restore
```

The restored files belong to root: `chown -R` them to the owner of the volume's `_data` directory
before starting the stack.

If the VPS is gone, any machine with restic and rclone works: export the `RCLONE_CONFIG_GDRIVE_*`,
`RESTIC_REPOSITORY` and `RESTIC_PASSWORD` values from `vps-backup.env.j2` and run the same commands.
