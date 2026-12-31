# Sahin

[![Downloads](https://img.shields.io/github/downloads/7tg/sahin/total?label=downloads)](https://github.com/7tg/sahin/releases)
[![Visits](https://hits.sh/github.com/7tg/sahin.svg?label=visits)](https://hits.sh/github.com/7tg/sahin/)
[![ProsperoStore](https://img.shields.io/badge/ProsperoStore-PPSA99404-0070d1?logo=playstation&logoColor=white)](https://prosperostore.net/app/PPSA99404/)

Sahin runs your own copy of the PC game *Blur* (Bizarre Creations, 2010) on a jailbroken
PS5, as a homebrew app with its own Home-screen tile (`PPSA99404`). It runs the PC version
through [prospero-win](https://github.com/mpereiraesaa/prospero-win): Wine, DXVK and the
PS5's Vulkan driver.

Türkçe kılavuz: [docs/KILAVUZ.md](docs/KILAVUZ.md).

**You need your own copy of the game. Nothing here contains it.** Sahin bundles the
runtime, ASI Loader and controller prompts. Fresh installs and repairs can run without internet
when both Amax options and Turkish text are off. Amax multiplayer is on by default, and Turkish
text is on by default on a Turkish console. Sahin is not
affiliated with Activision, Bizarre Creations or Sony.

## What the app does

- Installs Blur from your copy into its Wine prefix. Your copy is never changed.
- Mods from an earlier install in your copy (`dsound.dll`, `scripts/`, `amax/`, …) are left
  out, and the app adds its own:
  - **Ultimate ASI Loader** (ThirteenAG), bundled and installed as `dsound.dll`
  - **Online through Amax** (on by default): `amax-redirect.asi`, so multiplayer goes to the
    [Amax](https://amax-emu.com) community servers
  - **Amax client extras** (off by default): Amax's client, with profile pictures and its Lua
    plugins
  - **Turkish text** (on by default on a console set to Turkish, off on any other):
    [blur-tr](https://github.com/7tg/blur-tr), which shows menus and text in Turkish.
    Voices stay English, and the game uses the English language file when enabled.
- Starts the game straight from its tile. **Hold □ while the tile starts** to open Sahin's
  page instead. The page has the resolution (3840×2160, 2560×1440 or 1920×1080), a
  performance overlay, the Amax and Turkish text options, Repair (△) and Play.
- Blur starts at its title screen: the install leaves out the intro movies (Activision's and
  Bizarre Creations' logos, the attract movie). Your copy keeps them.
- The game's button hints show the DualSense's buttons (✕ ○ □ △, L1/R1, L2/R2) instead of the
  Xbox 360 pad's. The picture is Sahin's own (`art/make-prompts.py`), swapped in by
  [DS2TexInject](https://github.com/sidnei-almeida/dead-space-2-texmod-linux), a texture plugin
  built from source.
- In the game, the touchpad moves the mouse pointer and pressing it clicks. To quit, hold
  Options and the touchpad together for about a second.
- To type in the game (the Amax login, a name), hold the touchpad and press △: the PS5's
  keyboard opens, and what you confirm is typed into the field that has the focus. It types
  the characters of a US keyboard (letters, digits, symbols); others are left out.
- The DualSense rumbles when Blur asks for it. L2 and R2 have no trigger effect.
- Blur plays in the PS5's language when your copy has it. A copy's languages are listed in
  the language file in its folder (`english.txt` in an English copy: English, French and
  Italian); Sahin renames that file as the game starts. Blur has no Turkish; a language
  your copy doesn't have leaves it as it is.
- Sahin's own page is in Turkish on a console set to Turkish, and in English on any other.

## What you need

- A PS5 that runs homebrew: an FTP server and an ELF loader with elfldr on local port 9021,
  and [ShadowMount+](https://github.com/drakmor/ShadowMountPlus) to install apps from
  `/data/homebrew`. Developed for firmware 13.60 with kstuff-lite, ShadowMount+ and Payload
  Manager.
- Firmware 14.00 to 14.42 needs Sahin 01.011.000 or later. I have no 14.xx console to test on,
  but a user has [confirmed it works on 14.xx](https://github.com/7tg/sahin/issues/5#issuecomment-8262218104).
- **Your Blur folder.** Blur's retail exe, from the disc or the old Steam release, carries the
  SecuROM copy protection, which does not run under Wine: such a copy installs, then closes as
  soon as it starts, and the page tells you so on the next start. Sahin does not remove or get
  around SecuROM and does not point to anything that does.

## On the console

1. Copy `release/PPSA99404/` to `/data/homebrew/PPSA99404/` over FTP. ShadowMount+ adds the
   tile; reboot if it doesn't appear.
2. Copy your Blur folder to `/data/sahin/base-games/Blur` over FTP, or put it on a USB drive
   in a folder named `Blur`. A USB copy is copied to the console as part of the install.
3. Open Sahin. For an offline install, turn off both Amax options and Turkish text before you
   press Install. Sahin copies your game into the Wine prefix and adds the bundled mods. Any
   enabled Amax or Turkish text option downloads its files when needed.

For repair without internet, hold □ while launching Sahin, switch both Amax options and
Turkish text off and press Repair (△). This keeps your saves.

To start from a save you have (your own, or a finished one), put Blur's `blursave` file in
`/data/sahin/saves/Blur/` before you install. A fresh install places it where Blur keeps its
save; once Blur has a save of its own, the install never replaces it.

After that, the tile starts the game.

## Building

Everything builds with one script inside a pinned container (Ubuntu 24.04 by digest, apt from
a dated snapshot), from the committed sources. The same commit gives the same bytes.

```sh
git clone --recurse-submodules <this repo> sahin
cd sahin && tools/build.sh
```

You need x86-64 Linux with Docker. The app and its zip land in `release/PPSA99404/` and
`release/PPSA99404.zip`, with `release/SHA256SUMS`. Steps can be run on their own:
`tools/build.sh game-app audit`. The build machine downloads the SHA-256-pinned Ultimate ASI
Loader archive. The `audit` step rejects game data, publisher media and Windows executables
outside the app's allowlist.

Checks on the build machine, without a console:

- `python3 -m pytest tests`: the plan generator, the copy scan, the art and the audit.
- `cd launcher && bash tools/store-test.sh`: the launcher's tests (clang, ASan/UBSan).
- `tools/host-install.sh`: the launcher's own installer run against a copy of your Blur folder
  (`BLUR=…`). Your folder is read only, never changed or linked to.
- `tools/host-run.sh 120`: that install started under the host's Wine with the DXVK the build
  made. `HEADLESS=1920x1080` runs it inside a headless gamescope.

## What is where

| Path | What |
| --- | --- |
| `tools/` | the build (`build.sh`), prospero-win, DXVK, the ps5-opengl SDK, the bare prefix, the bundle, the app's `SOURCES.txt` and `THIRD_PARTY.md` (`make-notices.py`), the app zip, the audit, the host checks |
| `patches/` | changes to prospero-win, PS5_Mesa, PS5_Vulkan and DXVK, from nfs-blackbox-ps5 |
| `launcher/` | the app's launcher (`eboot.bin`): copy check, install, settings page. A fork of nfs-blackbox-launcher. |
| `profile/blur/` | Blur as the install sees it: the plan generator, our config files, the known data files' sizes and hashes (numbers only; `base.json`, written by `scan-copy.py`, is reference data: the launcher uses only `cache/root.pak`'s size and CRC-32, built into `base_game.cpp`) |
| `art/` | the Home-screen art, drawn by `make-art.py` (nothing from the game) |
| `sce_sys/param.json` | a copy of the `param.json` the app ships (written by the build), so the title ID and content version can be read from the repo |
| submodules | prospero-win, PS5_Mesa, PS5_Vulkan, PS5_PayloadSDK, ps5-native-app-boilerplate and ps5-opengl, at pinned commits |

## Credits

- [prospero-win](https://github.com/mpereiraesaa/prospero-win), PS5_Mesa, PS5_Vulkan and the
  [ps5-opengl](https://github.com/mpereiraesaa/ps5-opengl) fork by mpereiraesaa; ps5-opengl,
  the native app boilerplate and the launcher's UI originally by BlackBearReloaded; the PS5
  Payload SDK.
- [nfs-blackbox-ps5](https://github.com/lavavex/nfs-blackbox-ps5) and
  [nfs-blackbox-launcher](https://github.com/lavavex/nfs-blackbox-launcher) by lavavex. Sahin
  is built from their tools, patches and launcher.
- Wine, Mesa, DXVK and LLVM: the stack underneath.
- [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader) (ThirteenAG),
  [amax-redirect](https://github.com/Aib0t/amax-dns-asi) (Aib0t) and the Amax client (the Amax
  team), and [blur-tr](https://github.com/7tg/blur-tr).
- *Blur* is Activision's. Sahin is not affiliated with Activision, Bizarre Creations or Sony.

## License

GPL-3.0 (`LICENSE`). The patches in `patches/` follow the licences of the projects they
change, and the submodules keep their own. The app folder's `THIRD_PARTY.md` says what each
part of it is and under which licence, with the texts in `LICENSES/`, and its `SOURCES.txt`
names the exact source of each part: this repository at the commit the app was built from,
the launcher, DXVK, and prospero-win's own records of Wine, Mesa and the rest.
