# Ball Saver for Funhouse

Home-brew patch for the Williams WPC game **Funhouse**
(Filename: fh_905h.rom, Game Number: 50003, Date: 4-18-96, SHA-256: 816a18e9c314a8afd57219aa3623355bb744503e96960e5ece6053545eaa1280)

Ships as `patch_fh_905h.py` a small dependency-free patcher you can run on your own ROM.


> ⚠️ **Read the safety & liability notice** at the top of `patch_fh_905h.py` and in
> [`LICENSE`](LICENSE) before use. Flashing a modified ROM into a pinball machine is done
> **entirely at your own risk**. This is an unofficial fan modification, not affiliated
> with or endorsed by the rights holders.

## What it does

- **`--ballsaver`** — adds an operator-configurable **Ball Saver**.
  - New menu item **"BALL SAVER"** as the last entry under *A.2 Feature Adjustments*
    (**OFF**, or **1–45 SEC.**; default **OFF**), in English, German and French.
  - The window starts when the ball actually **reaches the playfield** (first switch
    contact), not while it is still waiting in the shooter lane.
  - The **PLAY AGAIN** lamp blinks while the save window is open and returns to its real
    state (lit if an extra ball is pending, otherwise off) **2 seconds** before the window
    closes, so the player sees the window running out.
  - If the ball drains inside the window, the **same ball is served again** — no end-of-ball
    bonus, no ball-count change, and the bonus collected so far stays on the ball. The save
    re-uses the game's own built-in 0-point ball-save path, and the game's own **SHOOT
    AGAIN** animation is played — the very same display the machine shows
    when an awarded extra ball is served.
  - **One save per real ball.** Every new ball opens a new window; **locking a ball**
    re-arms the window for the replacement ball fed to the shooter lane; a starting
    **multiball closes** it (no ball save while several balls are in play).

## Patching your own ROM

### Requirements

- **Python 3** (standard library only — no packages to install).
- Your own, legally obtained, **unmodified game ROM** (see above). The tool verifies it by SHA-256 before writing anything and
  refuses to run on anything else.

### Usage

```bash
# pyhton3 patch_fh_905h.py INPUT.rom OUTPUT.rom
pyhton3 patch_fh_905h.py fh_905h.rom fh_905h-bs.rom
```

`INPUT.rom` must be the unmodified Funhouse ROM; `OUTPUT.rom` is the patched ROM to write.
Program the resulting file to your game EPROM as usual (27C040 / equivalent), or run it in PinMAME.

## Installing / configuring

- Open the coin door, press **Begin Test**, go to **A. Adjustments → A.2 Feature Adj.** and
  scroll to the last entry, **BALL SAVER**. `OFF` disables the feature entirely; `1 SEC.` …
  `45 SEC.` is the length of the save window. The setting is stored in the battery-backed
  CMOS like every other adjustment and survives a power cycle; a factory reset returns it
  to `OFF`.

## License

Released under the **MIT License** — © 2026 redball. See [`LICENSE`](LICENSE).

The MIT grant covers **only** this patcher tool and the original modifications it applies.
It grants **no** rights to the underlying game ROM, its code, or its assets, which remain
the property of their respective rights holders; you must supply your own legally obtained
L-2 ROM as input.

*~ brought to you by redball ~*
