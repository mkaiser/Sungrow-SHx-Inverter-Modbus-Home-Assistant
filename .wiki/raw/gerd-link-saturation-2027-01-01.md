# gerd: a backup download fills the link to the Pi (2027-01-01)

Measured from the dev container over the WireGuard tunnel to gerd's LAN, read only.

- A one-stream SSH download of a backup file from the Home Assistant Pi (25 MiB `dd` chunks) ran at about
  60 KB/s through 2026-12-31; from about 00:10 CET it fell to about 12 KB/s (chunks taking 27-36 min
  instead of 6-7), with SSH connection timeouts to the Pi in between.
- While it ran, another session found the Pi slow to accept a connection, 6-8 s on ports 22 and 8123
  (01:57-02:01 CET), while the router behind the same tunnel answered in 0.02 s; a Modbus reading through
  the Pi's modbus-proxy add-on (ports 502 and 503) slowed with it.
- The Pi itself was idle at 02:01 CET: load 0.24, CPU 95 % idle, no I/O wait, 2.1 GB memory available.
- So the bottleneck is the router-to-Pi hop (see gerd-remote-throughput-2026-12-30), which one bulk
  stream fills; readings through the proxy wait behind it. The download was stopped at 02:16 CET so the
  reading could run.
