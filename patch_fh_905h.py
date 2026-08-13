#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_fh_905h.py  --  binary patcher for Funhouse, ROM L-9.05H
                      (Williams WPC / game ROM "fh_905h.rom", 524288 bytes)

Applies the home-brew BALL SAVER patch to an *unmodified* L-9.05H game ROM and writes a
new, checksum-corrected ROM:

  Operator-configurable BALL SAVER.  Adds a "BALL SAVE TIME" adjustment (A.2 Feature
  Adjustments, item 24, Off / 1..45 s, default Off), stored in the battery-backed CMOS
  and shown as "OFF" or a plain number.  The save window starts when the ball actually
  reaches the playfield -- not while it is still sitting in the shooter lane -- and while
  it runs the SHOOT AGAIN lamp blinks, returning to its real state (lit only if the player
  holds an extra ball) 2 s before the window closes.  If the ball drains inside the window
  the SAME ball is served again: no end-of-ball bonus, no ball-count change, the bonus
  collected so far stays on the ball, and the stock SHOOT AGAIN display effect is played.
  One save per real ball; a ball that drains without ever reaching the playfield is handled
  by the machine's own 0-point ball save and keeps its ball-saver time; starting multiball
  cancels the window.

Unlike the equivalent patchers for other WPC titles there is no "--noghost" option here:
the L-9.05H ROM already contains the no-ghost LED fix.

Usage:
    python3 patch_fh_905h.py INPUT.rom OUTPUT.rom

The input must be the exact, unmodified L-9.05H game ROM (524288 bytes); it is verified by
SHA-256 before anything is written.  This is an unofficial fan modification for personal
use; it is not affiliated with, authorised by, or endorsed by Bally/Williams, Scientific
Games, or any other rights holder.  All trademarks belong to their respective owners.

                        ~ brought to you by redball ~

======================================================================================
 !!  IMPORTANT SAFETY & LIABILITY NOTICE -- READ BEFORE USE  !!
======================================================================================
This program only rewrites a ROM *image file* on your computer.  Programming that image
into an EPROM/flash device and installing it in a pinball machine is done ENTIRELY AT
YOUR OWN RISK.

  * Flashing firmware, opening a machine, and handling its boards can DAMAGE HARDWARE,
    ERASE DATA (settings, audits, high scores), and expose you to MAINS VOLTAGE.
  * A wrong, corrupted, or incompatible ROM can leave the machine non-booting.
  * You are solely responsible for verifying that this ROM is correct and legal to use
    on your machine, for making backups, and for working safely.

TO THE MAXIMUM EXTENT PERMITTED BY LAW, THE AUTHORS AND CONTRIBUTORS ACCEPT NO LIABILITY
WHATSOEVER FOR ANY DAMAGE, LOSS, INJURY, OR CONSEQUENTIAL DAMAGES OF ANY KIND ARISING
FROM THE USE OF -- OR INABILITY TO USE -- THIS SOFTWARE OR ANY ROM IT PRODUCES, INCLUDING
BUT NOT LIMITED TO DAMAGE TO PINBALL MACHINES, BOARDS, EPROMS, OR OTHER EQUIPMENT.  THERE
IS NO WARRANTY OF ANY KIND.  IF YOU DO NOT ACCEPT THIS, DO NOT USE THIS SOFTWARE.

======================================================================================
 LICENSE -- MIT
======================================================================================
Copyright (c) 2026 redball

Permission is hereby granted, free of charge, to any person obtaining a copy of this
software and associated documentation files (the "Software"), to deal in the Software
without restriction, including without limitation the rights to use, copy, modify, merge,
publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons
to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or
substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
PURPOSE AND NONINFRINGEMENT.  IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE
FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.

Note: the MIT license above covers this patcher tool and the original modifications it
applies.  It does NOT grant any rights to the underlying game ROM, its code, or its
assets, which remain the property of their respective rights holders; you must supply
your own legally-obtained L-9.05H ROM as input.
"""

import argparse
import hashlib
import sys

ROM_SIZE = 0x80000  # 512 KiB

# SHA-256 of the required, unmodified input ROM (fh_905h.rom).
ORIG_SHA256 = "816a18e9c314a8afd57219aa3623355bb744503e96960e5ece6053545eaa1280"

# --------------------------------------------------------------------------------------
# WPC game-ROM checksum
#
# The game verifies:  (sum of all 524288 bytes) & 0xFFFF  ==  the 16-bit big-endian word
# stored at file offset 0x7FFEE.  A 2-byte "delta" correction word lives at 0x7FFEC.
# After the data patches are applied we recompute these 4 bytes so the sum matches again.
# --------------------------------------------------------------------------------------
CK_DELTA = 0x7FFEC   # correction word (2 bytes, big-endian)
CK_STORE = 0x7FFEE   # stored checksum (2 bytes, big-endian) = sum(all) & 0xFFFF


def fix_checksum(rom):
    """Rewrite the 4 correction bytes so sum(all) & 0xFFFF == word@CK_STORE."""
    for a in (CK_DELTA, CK_DELTA + 1, CK_STORE, CK_STORE + 1):
        rom[a] = 0x00
    base = sum(rom) & 0xFFFF  # sum with the 4 correction bytes zeroed
    # Need:  base + Dhi + Dlo == Shi*256 + Slo  and  stored == Shi*256 + Slo
    #   ->   base + Dhi + Dlo == Shi*255   (mod 0x10000);  Slo is free, keep it 0.
    for shi in range(256):
        delta_sum = (shi * 255 - base) & 0xFFFF
        if delta_sum <= 510:                       # splittable into two bytes
            # Fill the low correction byte first (matches the apexmeta --fix convention, so
            # the output is byte-identical to the tool-built, hardware-tested ROM).
            dlo = min(delta_sum, 255)
            rom[CK_DELTA] = delta_sum - dlo
            rom[CK_DELTA + 1] = dlo
            rom[CK_STORE] = shi
            rom[CK_STORE + 1] = 0x00
            assert (sum(rom) & 0xFFFF) == ((shi << 8) | 0x00)
            return
    raise RuntimeError("no checksum solution found (should be impossible)")


# --------------------------------------------------------------------------------------
# Patch data.  Each patch is a list of (file_offset, replacement_bytes) runs taken from
# the finished ROM.  The checksum bytes are NOT stored here -- they are recomputed above.
#
# What the runs cover:
#   +004001  new ball-saver code in the otherwise blank ROM bank 0x21
#   +05A010  three replacement A.2 feature-adjustment name tables (25 rows each)
#   +05A0D0  the three new "BALL SAVE TIME" name strings and the 25-row descriptor table
#   +05C28C  ball-start detour and the end-of-ball ball-save decision, in bank 0x37
#   +078234  the feature-adjustment descriptor / name-table far pointers in the system bank
#   +07E8CE  the multiball-start far call, redirected so multiball cancels the window
# --------------------------------------------------------------------------------------

# BALL SAVER patch -- 10 runs, 706 bytes.
BALLSAVER_PATCH = [
    (0x004001, bytes.fromhex(  # 171 bytes
        "b6177e2703bdb4af7f177d7f177ebdb4c4bda284bd838b184d2710b7177d8601b7177ebd"
        "8c890b5a402d2139bd83d20ab6177d2732b6041827f2b6177d81022308bdb4d32503bda0"
        "bcbd83d23cb6177d27154ab7177d2709810226edbdb4af20e87f177ebdb4af7e9a13b617"
        "7e271eb6177d2719b6041827147f177d7f177ebdb4afbd86c08076bd85f2112005bdb33e"
        "2406bdb3691a01391cfe397f177d7f177ebdb4afbd89a85b8d3639")),
    (0x05a010, bytes.fromhex(  # 53 bytes
        "00190243f743f94409441a442844364444445344664479448b449e44ad44be44cd44db44"
        "ec44fa450b451c452945394549455960d0")),
    (0x05a050, bytes.fromhex(  # 53 bytes
        "00190243f747b247be441a4428443647cf47e047f348064819482b483b44be484c485b48"
        "6c487b488a489c452945394549455960e0")),
    (0x05a090, bytes.fromhex(  # 53 bytes
        "00190243f74a9d4aad4abe4ad04ae24af14b014b154b294b3c4b4f4b5f4b714b834b924b"
        "a54bb64bc34bd3452945394549455960f0")),
    (0x05a0d0, bytes.fromhex(  # 351 bytes
        "42414c4c20534156452054494d4500ff42414c4c2053415645205a45495400ff54454d50"
        "532042414c4c20534156450000190c0000000000000001008fbdff00080001000a000100"
        "52cc3500050001000a00010052cc3500010000000152fe3543293b00000000000152fe35"
        "43293b00020000000453023543293b00010000000145303b43293b00010000000145303b"
        "43293b00010000000145303b43293b00000000000145303b43293b000100000004000100"
        "43323b00000000000145303b43293b00020001000400010052e13500010000000145303b"
        "43293b00000000000352f63543293b00010000000145303b43293b00010000000145303b"
        "43293b00000000000145303b43293b00000000000145303b43293b00000000000145303b"
        "43293b00000000000145303b43293b00000000000145303b43293b00000000000145303b"
        "43293b00010000000145343b43293b00000000002d00010042af3b")),
    (0x05c28c, bytes.fromhex(  # 5 bytes
        "89a8400121")),
    (0x05c2b3, bytes.fromhex(  # 7 bytes
        "89a8406b212402")),
    (0x078234, bytes.fromhex(  # 2 bytes
        "6100")),
    (0x0782b8, bytes.fromhex(  # 8 bytes
        "6010366050366090")),
    (0x07e8ce, bytes.fromhex(  # 3 bytes
        "409c21")),
]


def apply_runs(rom, patch):
    for off, data in patch:
        rom[off:off + len(data)] = data


def main():
    ap = argparse.ArgumentParser(
        description="Patch an unmodified Funhouse L-9.05H game ROM with the Ball Saver.")
    ap.add_argument("input", help="unmodified L-9.05H game ROM (524288 bytes)")
    ap.add_argument("output", help="file to write the patched ROM to")
    args = ap.parse_args()

    rom = bytearray(open(args.input, "rb").read())

    if len(rom) != ROM_SIZE:
        sys.exit("error: input is %d bytes, expected %d (not an L-9.05H game ROM?)"
                 % (len(rom), ROM_SIZE))

    got = hashlib.sha256(rom).hexdigest()
    if got != ORIG_SHA256:
        sys.exit("error: input SHA-256 mismatch -- this is not the unmodified L-9.05H ROM.\n"
                 "  expected %s\n  got      %s" % (ORIG_SHA256, got))

    apply_runs(rom, BALLSAVER_PATCH)
    fix_checksum(rom)

    open(args.output, "wb").write(rom)
    print("wrote %s  (ballsaver; checksum 0x%04x)"
          % (args.output, (rom[CK_STORE] << 8) | rom[CK_STORE + 1]))


if __name__ == "__main__":
    main()
