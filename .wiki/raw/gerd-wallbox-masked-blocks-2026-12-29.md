# gerd's wallbox: the two masked blocks read raw, 2026-12-29

Read-only, 00:41 CET, over the site's tunnel at the wallbox's own address (TLS, port 516, unit 248), identified by its
stand-in `anon-413469` first. An AC22E-01, firmware `LE-01.1E1.001.901.25`. For T-040 (Wallbox unit identity).

| Registers | Read | What it says |
| --- | --- | --- |
| input 21211-21214 | `0x4150 0x3030 0x3130 0x3231`, the text `AP001021` | its stand-in is `anon-944326`, the one Omar's and Maximo101's documents carry too: three wallboxes, one code |
| holding 21250-21259 | twenty ASCII digits, not written here | stand-ins `anon-600571` (gerd), `anon-471605` (Omar), `anon-198201` (Maximo101): different on each. The ten digits of the serial are not in it, and it shares no run longer than two digits with them. Read as one number it is larger than 64 bits hold |
| holding 21282-21285 | `20240115` | the date read before |

Input 21207-21210 and holding 21260-21281, read in one block each, timed out: not a data point's first register.

## What the manual says

AC22E-01 user manual Ver18, *Plug & Play Setup for Third-Party Platforms*: "Set idTag for Plug & Play: Set key value
'FreeVendModeIdTag' = 'the charger's Charger Code' to set the idTag for Plug & Play during OCPP connection." OCPP 1.6
limits an idTag to twenty characters (from memory, not looked up). So the twenty digits may be that Charger Code. Not shown: nobody has
compared them with the code the app shows.

## The labels

Two photographs of the same wallbox, by the maintainer; the serial matches the one read. Neither label carries the twenty digits:

- the QR code (*Scan By APP*) is a link to Sungrow's support page with a product directory number, the serial and `gun=1`;
- the type plate's barcode is `A0CH1085`, a space and the serial. `A0CH1085` has the shape of `AP001021`, a letter
  code of eight characters, and is not the same; the plate does not print it;
- the plate's date of manufacture is later than the 2024-01-15 at holding 21282-21285, so that date is not the unit's.

`AP001021` appears in none of Sungrow's manuals at hand and in no web search result.
