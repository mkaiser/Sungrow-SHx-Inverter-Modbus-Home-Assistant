#!/usr/bin/env python3
"""Keep real serials and public addresses out of what a push publishes.

The two halves of the rule in `AGENTS.md`, in one place: what counts as a
device serial (and a stand-in as long as one) and what counts as an address
nobody may publish (IPv4, IPv6, a MAC address, a DynDNS name), with the lists
of strings known to be neither.
Not seen: any other hostname. An image is refused until somebody has looked at
it: `--reviewed FILE...` records that in `reviewed_images.txt`.
`tests/test_no_real_serials.py` and `tests/test_no_real_addresses.py` hold the
whole tracked tree to it; the hooks call this file, because the tests run only
in the gate, and by then the commit exists:

    check_privacy.py --staged          the staged files (.githooks/pre-commit)
    check_privacy.py --message FILE    a commit message (.githooks/commit-msg)
    check_privacy.py --push            the commits a push adds, their messages
                                       and its annotated tags' messages
                                       included; git's ref lines on stdin
                                       (.githooks/pre-push)
    check_privacy.py --all             every tracked file

It embeds no real serial and no real address: that would be the thing it
prevents. It matches the shape of one and requires each hit to be on a list
with a reason. A new one therefore fails until somebody adds it deliberately,
which is the moment to ask whether it was copied from a reading.
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
from pathlib import Path
import re
import subprocess
import sys

REPO = Path(__file__).resolve().parent.parent.parent

# --- serials ---------------------------------------------------------------

#: What a Sungrow serial looks like: `A`, then ten upper-case alphanumerics.
#:
#: Matched by shape rather than by value, because the alternative is a list of
#: the real ones, in the file whose job is to keep them out. Every device
#: serial the diagnoses have read has this shape (the letter and ten digits, or
#: a second letter at the fourth place); no other prefix or length is matched,
#: because none has been seen.
SERIAL_SHAPE = re.compile(r"\bA[0-9A-Z]{10}\b")

#: The same serial where `\b` does not see it: in lower case, or glued to a
#: lower-case word or an underscore (`serial_...`, `sn...`). Looser borders
#: match words too (an eleven-letter constant after an underscore), so a hit
#: counts only with `SERIAL_DIGITS` digits, which every serial read so far has
#: and no word does.
SERIAL_LOOSE = re.compile(
    r"(?<![0-9A-Z])A[0-9A-Z]{10}(?![0-9A-Z])"
    r"|(?<![0-9A-Za-z])a[0-9a-z]{10}(?![0-9A-Za-z])"
)
SERIAL_DIGITS = 7

#: Serial-shaped strings that are known to be invented, and why each exists.
#:
#: Adding to this list is a deliberate act. If a new one appears because a
#: real device was read, it does not belong here: it belongs in `.testdata/`.
#: One placeholder is reused everywhere on purpose: a reader cannot tell an
#: invented serial from a real one when it is shaped like a real one, and
#: nothing in this project depends on a serial being plausible. (Naming an
#: example of a real-looking one here would fail the guard, which is the guard
#: working.)
FABRICATED = {
    "A123456789": "the placeholder serial, everywhere one is needed",
    # A second one, because several tests assert that two devices differ.
    "A987654321": "a distinct second serial, for the 'not equal' assertions",
    # Not a device serial at all: what the abandoned letter-preserving
    # anonymiser produced from a serial, kept as the illustration of why it
    # was abandoned.
    "A5155200572": "the wrong stand-in the `anon-` prefix replaced",
}

#: A stand-in as long as a serial: `anon-` and seven or more digits.
#:
#: Until the conversion to six digits a stand-in was as long as its serial,
#: and that length leaves one or two serials to anyone who hashes them all
#: (`.wiki/wiki/concepts/serial-anonymization.md`). Git history keeps the old
#: ones by the maintainer's decision; the tree must not, so a long one counts
#: only on `SYNTHETIC_STAND_INS`. Digits are matched to the end, so a real one
#: that merely starts with a synthetic one is still found.
LONG_STAND_IN = re.compile(r"anon-[0-9]{7,}", re.IGNORECASE)

#: Long stand-ins known to be invented, and why each exists. Its first six
#: digits are nobody's: `anon-123456` is the tests' synthetic short one.
SYNTHETIC_STAND_INS = {
    "anon-12345678901": "an older document's long form, for the tests that cut it",
}

#: An integer that could be a register word: four or five decimal digits, or
#: four hex digits after `0x`, not part of a longer number, and not a key --
#: `"21200": 16689` and `{21200: 16689}` carry the address as a key, and
#: decoding it would split every value from the next one.
WORD = re.compile(r"""(?<![\w."'])(0[xX][0-9A-Fa-f]{4}|\d{4,5})(?![\w."']|\s*:)""")

#: What may stand between two words of one value: a comma, whitespace, and
#: at most the next address as a key. Anything else -- a bracket closing, a
#: line of code -- ends the run, so words from different places in a file
#: never join into one string.
SEPARATOR = re.compile(r"""[\s,]*(?:["']?\d+["']?\s*:\s*)?""")


def words_as_text(text: str) -> str:
    """Read every run of integers in a text as the ASCII it would spell.

    A Sungrow register holds two characters, high byte first. A word that is
    not two printable characters -- or one followed by 0x00, the padding at
    the end of a string -- ends a run, and so does anything between two
    words that is not a list or dict separator.
    """
    out: list[str] = []
    end = None
    for match in WORD.finditer(text):
        if end is not None and not SEPARATOR.fullmatch(text, end, match.start()):
            out.append(" ")
        end = match.end()
        found = match.group(1)
        word = int(found, 16) if found[:2] in {"0x", "0X"} else int(found)
        high, low = word >> 8, word & 0xFF
        if not 0x20 < high < 0x7F or word > 0xFFFF:
            out.append(" ")
        elif low == 0:
            out.append(chr(high) + " ")
        elif 0x20 < low < 0x7F:
            out.append(chr(high) + chr(low))
        else:
            out.append(" ")
    return "".join(out)


def serial_shaped(text: str) -> set[str]:
    """Return every serial-shaped string in `text`, in upper case."""
    found = set(SERIAL_SHAPE.findall(text))
    for match in SERIAL_LOOSE.findall(text):
        if sum(char.isdigit() for char in match) >= SERIAL_DIGITS:
            found.add(match.upper())
    return found


def unknown_serials(text: str) -> set[str]:
    """Return the serial-shaped strings in `text` nobody declared invented."""
    return serial_shaped(text) - FABRICATED.keys()


def unknown_serials_in_words(text: str) -> set[str]:
    """Return the same for a serial written as the words a device answered."""
    return serial_shaped(words_as_text(text)) - FABRICATED.keys()


def unknown_long_stand_ins(text: str) -> set[str]:
    """Return the long stand-ins in `text` nobody declared invented."""
    found = {match.lower() for match in LONG_STAND_IN.findall(text)}
    return found - SYNTHETIC_STAND_INS.keys()


# --- addresses -------------------------------------------------------------

#: A dotted quad, not part of a longer dotted run (a version, an OID).
DOTTED_QUAD = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.]*\d)")

#: Addresses that name no house. RFC 1918's three ranges are every home
#: network's: a contributor may give one so a device (the LAN port, or a
#: WiNet-S) can be told apart later, and it says nothing of where the house is.
#: 100.64.0.0/10 is deliberately not here: a Tailscale or carrier-NAT address
#: names one node.
NOBODYS = tuple(
    ipaddress.ip_network(network)
    for network in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "127.0.0.0/8",  # loopback
        "169.254.0.0/16",  # link-local: the same on every unconfigured device
        "192.0.2.0/24",  # documentation, the stand-in of choice
        "198.51.100.0/24",  # documentation
        "203.0.113.0/24",  # documentation
        "224.0.0.0/4",  # multicast
        "240.0.0.0/4",  # reserved; netmasks and broadcast
        "0.0.0.0/8",
    )
)

#: Dotted quads outside those ranges that are known not to be a house's, and
#: why each is here.
#:
#: Adding to this list is a deliberate act. An address copied from a reading
#: does not belong here: replace it with one from `192.0.2.0/24`.
ALLOWED_ADDRESSES = {
    "1.0.2.5": "a version of Sungrow's Logger Communication Protocol",
    "1.0.2.7": "a version of Sungrow's Logger Communication Protocol",
    "1.0.2.9": "a version of Sungrow's Logger Communication Protocol",
    "4.2.1.3": "a section number in the WiNet-S manual",
    "8.8.8.8": "a public DNS server, named to find the local interface",
    "11.11.11.1": "the WiFi module's hotspot address, the same on every one",
    "12.12.12.12": "a Logger's factory address, from the manufacturer's document",
    "13.13.13.13": "a Logger's factory address, from the manufacturer's document",
    "14.14.14.14": "a Logger's factory address, from the manufacturer's document",
}

#: Something that may be an IPv6 address; `ipaddress` decides.
IPV6 = re.compile(r"(?<![\w:.])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?![\w:])")

#: Six pairs of hex digits with one separator. A MAC address names one device,
#: and an access point's can be looked up on a map.
MAC = re.compile(
    r"(?<![\w:-])[0-9A-Fa-f]{2}([:-])(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}(?![\w:-])"
)

#: MAC addresses known to be invented, in lower case with colons.
FABRICATED_MACS = {
    "00:00:00:00:00:00": "no address",
    "11:22:33:44:55:66": "invented, for a test",
    "aa:bb:cc:dd:ee:ff": "invented, for a test",
    "a4:cf:12:01:02:03": "a vendor's prefix and invented digits, for a test",
    "ac:19:9f:12:34:56": "a vendor's prefix and invented digits, for a test",
}

#: A name under a service that gives a house a public name. Any other hostname
#: is left to the reviewer: the tree is full of names that are nobody's.
DYNAMIC_NAME = re.compile(
    r"\b(?:[a-z0-9-]+\.)+(?:"
    r"(?:dyndns|ddns|no-ip|noip|homeip|dnsalias|selfhost|spdns|goip|dnshome"
    r"|feste-ip|synology|myds|freeddns|dynu|mywire|cloudns|hopto|zapto|sytes"
    r"|ddnss|nsupdate|tplinkdns|asuscomm|quickconnect)\.[a-z]{2,4}"
    r"|duckdns\.org|myfritz\.net|dynv6\.net|dedyn\.io|ipv64\.net|mooo\.com"
    r"|ui\.nabu\.casa|ts\.net|cfargotunnel\.com|trycloudflare\.com"
    r"|ngrok\.io|ngrok-free\.app)\b",
    re.IGNORECASE,
)

#: Files whose text is the guard's own examples.
EXAMPLES = frozenset({"tests/test_no_real_addresses.py"})


def public_addresses(text: str) -> set[str]:
    """Return the host addresses in `text` that could be somebody's.

    A dotted quad ending in 0 is a network, not a host.
    """
    found = set()
    for match in DOTTED_QUAD.findall(text):
        try:
            address = ipaddress.IPv4Address(match)
        except ValueError:
            continue
        if match.split(".")[3] == "0":
            continue
        if not any(address in network for network in NOBODYS):
            found.add(match)
    return found


def _ipv6_of_a_house(text: str) -> bool:
    """Return whether `text` is an IPv6 address that could name one house.

    Loopback, multicast, documentation and link-local ones do not, except a
    link-local one built from the device's MAC address. A unique local one
    (the first byte 0xFC or 0xFD) does: unlike a LAN range, its prefix is one
    network's own.
    """
    try:
        address = ipaddress.IPv6Address(text)
    except ValueError:
        return False
    if address.is_multicast:
        return False
    if address.is_link_local:
        return address.packed[11:13] == b"\xff\xfe"
    return address.is_global or address.packed[0] & 0xFE == 0xFC


def names_of_a_house(text: str) -> set[str]:
    """Return the IPv6 and MAC addresses and DynDNS names in `text`."""
    found = {m.group() for m in IPV6.finditer(text) if _ipv6_of_a_house(m.group())}
    found |= {
        m.group()
        for m in MAC.finditer(text)
        if m.group().lower().replace("-", ":") not in FABRICATED_MACS
    }
    return found | {m.group() for m in DYNAMIC_NAME.finditer(text)}


def unknown_addresses(text: str) -> set[str]:
    """Return what in `text` could name a house and nobody declared."""
    return (public_addresses(text) - ALLOWED_ADDRESSES.keys()) | names_of_a_house(text)


# --- images ----------------------------------------------------------------

#: Files a person has to look at, because no pattern reads them.
IMAGE_SUFFIXES = frozenset(
    {".bmp", ".gif", ".ico", ".jpeg", ".jpg", ".pdf", ".png", ".webp"}
)

#: The images somebody has looked at for a serial, an address or a name: a
#: line each, the SHA-256 and the path it had. A line stays when its image
#: changes, because a push reads every commit it adds, the older ones too.
REVIEWED = Path(__file__).resolve().parent / "reviewed_images.txt"


def reviewed_images() -> set[str]:
    """Return the hash of every image somebody has looked at."""
    lines = REVIEWED.read_text(encoding="utf-8").splitlines()
    return {line.split()[0] for line in lines if line and not line.startswith("#")}


def record_reviewed(paths: list[Path]) -> None:
    """Add a line for each image that has none yet."""
    known = reviewed_images()
    with REVIEWED.open("a", encoding="utf-8") as out:
        for path in paths:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest not in known:
                name = path.resolve().relative_to(REPO).as_posix()
                out.write(f"{digest}  {name}\n")


# --- one text --------------------------------------------------------------


def _strict(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return ""


def findings(name: str, data: bytes, *, before: bytes | None = None) -> list[str]:
    """Return what `data`, the content of `name`, must not carry.

    `before` is set when `data` is a file as a pushed commit holds it: the
    file's version in that commit's parents (empty where it had none). What
    that already carried was read when it got there, under the lists of the
    day, so only what the commit adds counts. A long stand-in there does not
    count at all: history keeps them by the maintainer's decision, and the
    tree is read for them (`--staged`, `--all`).
    """
    history = before is not None
    old = (before or b"").decode("utf-8", errors="ignore")
    found = []
    if not history and (long := sorted(unknown_long_stand_ins(name))):
        found.append(
            f"{name}: its name carries {', '.join(long)}, a stand-in as long "
            "as a serial, not on SYNTHETIC_STAND_INS"
        )
    if Path(name).suffix.lower() in IMAGE_SUFFIXES:
        if hashlib.sha256(data).hexdigest() in reviewed_images():
            return found
        return [
            *found,
            f"{name}: an image nobody has looked at yet. Look for a serial, an "
            "address or a name in it, then run "
            f"python3 scripts/dev/check_privacy.py --reviewed {name}",
        ]
    text = data.decode("utf-8", errors="ignore")
    if not history and (long := sorted(unknown_long_stand_ins(text))):
        found.append(
            f"{name}: {', '.join(long)} is a stand-in as long as a serial and "
            "is not on SYNTHETIC_STAND_INS; cut it to six digits "
            "(scripts/helpers/shorten_stand_ins.py)"
        )
    if serials := sorted(unknown_serials(text) - unknown_serials(old)):
        found.append(
            f"{name}: {', '.join(serials)} looks like a device serial and is "
            "not on FABRICATED"
        )
    words = unknown_serials_in_words(text) - unknown_serials_in_words(old)
    if serials := sorted(words):
        found.append(
            f"{name}: register words spell {', '.join(serials)}, which looks "
            "like a device serial and is not on FABRICATED"
        )
    if name not in EXAMPLES:
        strict = _strict(data)
        added = unknown_addresses(strict) - unknown_addresses(_strict(before or b""))
        if addresses := sorted(added):
            found.append(
                f"{name}: {', '.join(addresses)} could name somebody's "
                "house or device and is not on ALLOWED_ADDRESSES or "
                "FABRICATED_MACS"
            )
    return found


# --- what to read ----------------------------------------------------------


def _git(*args: str, stdin: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, check=True, input=stdin
    ).stdout


def _names(out: bytes) -> list[str]:
    return [name.decode() for name in out.split(b"\0") if name]


def tracked() -> list[tuple[str, bytes]]:
    """Return every tracked file with its content in the worktree."""
    files = []
    for name in _names(_git("ls-files", "-z")):
        try:
            files.append((name, (REPO / name).read_bytes()))
        except OSError:
            continue
    return files


def staged() -> list[tuple[str, bytes]]:
    """Return the files a commit is about to add or change, as staged."""
    names = _names(_git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"))
    return [(name, _git("show", f":{name}")) for name in names]


def _before(commit: str, name: str) -> bytes:
    """Return `name` as `commit`'s parents held it, empty where none did."""
    parents = _git("rev-list", "--parents", "-n", "1", commit).split()[1:]
    versions = []
    for parent in (sha.decode() for sha in parents):
        try:
            versions.append(_git("show", f"{parent}:{name}"))
        except subprocess.CalledProcessError:
            continue
    return b"\n--\n".join(versions)


def pushed(ref_lines: str) -> list[tuple[str, bytes, bytes | None]]:
    """Return what a push adds: its commits' files and messages, its tags' messages.

    Each with what `findings` reads as `before`: a file's version in its
    commit's parents, and None for a message, all of which is new. An
    annotated tag's message is the release note `release.yml` publishes, and
    a tag of a commit already pushed adds no commit to read.
    """
    files: list[tuple[str, bytes, bytes | None]] = []
    for line in ref_lines.splitlines():
        parts = line.split()
        if len(parts) != 4 or not parts[1].strip("0"):
            continue  # a deleted ref pushes nothing
        if _git("cat-file", "-t", parts[1]).strip() == b"tag":
            tag = _git("cat-file", "tag", parts[1])
            name = parts[0].removeprefix("refs/tags/")
            message = tag.partition(b"\n\n")[2]
            files.append((f"the tag {name}'s message", message, None))
        commits = _git("rev-list", parts[1], "--not", "--remotes").split()
        for commit in (sha.decode() for sha in commits):
            label = commit[:7]
            message = _git("log", "-1", "--format=%B", commit)
            files.append((f"{label}'s message", message, None))
            names = _names(
                _git(
                    "diff-tree",
                    "-r",
                    "-m",
                    "--root",
                    "--no-commit-id",
                    "--name-only",
                    "-z",
                    "--diff-filter=ACMR",
                    commit,
                )
            )
            for name in dict.fromkeys(names):
                blob = _git("show", f"{commit}:{name}")
                files.append((name, blob, _before(commit, name)))
    return files


def main(argv: list[str] | None = None) -> int:
    """Read what the chosen mode names; 1 if it holds something to keep out."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--message", type=Path)
    mode.add_argument("--push", action="store_true")
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--reviewed", nargs="+", type=Path, metavar="IMAGE")
    args = parser.parse_args(argv)

    if args.reviewed:
        record_reviewed(args.reviewed)
        return 0

    if args.push:
        files = pushed(sys.stdin.read())
    elif args.staged:
        files = [(name, data, None) for name, data in staged()]
    elif args.message:
        files = [("the commit message", args.message.read_bytes(), None)]
    else:
        files = [(name, data, None) for name, data in tracked()]

    found = [
        line
        for name, data, before in files
        for line in findings(name, data, before=before)
    ]
    if not found:
        return 0
    print("check_privacy: this must not be published:", file=sys.stderr)
    for line in dict.fromkeys(found):
        print(f"  {line}", file=sys.stderr)
    print(
        "  A value read from a device stays in .testdata/: use the placeholder\n"
        "  serial, the stand-in, or an address from 192.0.2.0/24. If you\n"
        "  invented it, add it to the list in scripts/dev/check_privacy.py\n"
        "  with its reason.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
