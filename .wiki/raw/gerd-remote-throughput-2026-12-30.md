# gerd: why a backup download over the tunnel is slow (2026-12-30)

Measured from the dev container over the WireGuard tunnel to gerd's LAN, read only.

- Full backup after 1.0.13b2: 6.87 GB. Its download ran at about 60-80 KB/s; a 2-hour cap stopped it at
  451 MB. Home Assistant's `/api/backup/download` refuses to resume (curl `-C -` exits 33), so a broken
  download starts again from zero.
- An ordinary frontend file from the same Home Assistant came at 63-75 KB/s, so it is not the backup
  stream.
- The router (192.168.178.1) through the same tunnel served 190-245 KB files at about 560 KB/s; round trip
  about 95 ms; the tunnel's MTU 1420. So the line and the tunnel carry several times more.
- Home Assistant runs on a Raspberry Pi 4 (Home Assistant OS), cable interface `end0` connected, Wi-Fi
  down, core CPU about 0.5 %.
- So the slow hop lies between the router and the Pi. Not confirmed: whether the Pi's cable goes through a
  repeater or powerline adapter (the house has a smart plug named for a repeater). To check on site: the
  router's mesh overview, what 192.168.178.113 hangs on and at what speed.
- This container's own download from the internet: about 3 MB/s.
