CHIP-8 / S-CHIP / XO-CHIP for Thumby Color

-----ROMS------
Put ROMs in the roms folder. Accepts .ch8 .sc8 .xo8 and .c8.

------USER INTERFACE------
Game list   A select
            B back/quit
            D-pad up/down scroll
            R favorite/unfavorite

Ingame      Short press MENU toggle Fn mode
            Long press MENU return to list

Fn Mode     D-pad up/down increase/decrease tickrate
            D-pad left/right cycle palette
            A toggle performance counter
            Toggle Fn mode again to return to game

------CONFIG FILES------
One file for each ROM: foo.ch8.json applies to foo.ch8. Every value (and
the config file itself) is optional.
See REFERENCE for a sample config file.

------CONFIG FILE VALUES------
title     Name in the list. Default: file name.

platform  Auto, CHIP-8 Classic, CHIP-8 Modern, S-CHIP Classic, S-CHIP
          Modern or XO-CHIP.
          Modern games and XO-CHIP games target the Octo IDE. Classic
          games target real hardware.
          CHIP-8 games and low-res mode of S-CHIP and XO-CHIP have 2x
          scaling so they fill the screen.
          Auto attempts to detect what platform the game is intended for
          based on the presence of extended opcodes and ROM size. Games
          that precompute their jumps can fool it; use manual selection
          in this case.
          Auto cannot detect if a game is Classic or Modern; it defaults
          to Classic for CHIP-8 games and Modern for S-CHIP games. If a
          game is not running correctly, try switching from Classic to
          Modern or vice versa. See settings.txt for games known to need
          manual platform selection.
          Default: Auto

desc      Text for the details page. \n starts a new line. Escape quotes
          with backslashes (\"). Plain ASCII only.
          Default: "No information available."

tickrate  Instructions per frame (60 frames/s).
          These are reasonable defaults for each platform but may need
          adjustment. See FN MODE.
              Platform        |Default
              ----------------|-------
              CHIP-8 Classic  |15
              CHIP-8 Modern   |15
              S-CHIP Classic  |30
              S-CHIP Modern   |100
              XO-CHIP         |1000

keys      Buttons: up down left right a b l r. Values are keypad keys:
          0-15 ("a"-"f" in quotes also works).
          These defaults work with many games, especially Modern ones,
          but it's recommended that they're set manually. If "keys" is
          given, these defaults are disabled. Only the buttons listed in
          it do anything.
              Name  |Default
              ------|-------
              up    |5
              down  |8
              left  |7
              right |9
              a     |4
              b     |6
              l     |1
              r     |2

palette   Select from six preset palettes. Accepts octoclassic, lcd,
          hotdog, gray, cga0 and cga1.
          Default: None.

colors    "#RRGGBB" values. Give any or all of them. Screen border shows
          bordersound while a sound is playing and borderquiet
          otherwise.
          If a palette is set, set colors selectively override it.
          CHIP-8 and S-CHIP ignore foreground2 and foreground3.
          Many XO-CHIP games use custom colors; they may look ugly with
          the defaults.
          These default colors are from Octo Classic.
              Name        |Default
              ------------|-------
              background  |#996600
              foreground  |#FFCC00
              foreground2 |#FF6600
              foreground3 |#662200
              borderquiet |#000000
              bordersound |#FFAA00

quirks    Over the years some games were built against interpreters that
          had bugs, undocumented behavior, or unusual implementation
          choices. Quirks are essentially a way of selecting which
          historical interpretation a particular game expects. See
          settings.txt for games known to need quirks set.
          Default: the platform's quirks (see QUIRKS).

font      Which system font to use. Accepts octo, vip, hp48 or fish.
          fish is a font from a Windows interpreter called Fish 'N'
          Chips; a few games call for it. See settings.txt for which
          ones.
              Platform        |Default
              ----------------|-------
              CHIP-8 Classic  |vip
              CHIP-8 Modern   |octo
              S-CHIP Classic  |hp48
              S-CHIP Modern   |octo
              XO-CHIP         |octo

------FN MODE------
In Fn mode, A toggles the performance counter. This is useful for
dialing in a tickrate for a given game.

FPS   Frames per second. If this goes below 60, the RP2350 is maxed out.
      Decrease tickrate.

CPU   CPU usage. This shows you how much headroom you have to increase
      tickrate. If it's approaching 100%, you are running out of
      available processing power.

IDLE  Percent of the busiest frame of each second that the game spends
      waiting, on the delay timer or for a key. If this is zero, the
      game is using every cycle it can get and wants more. Increase
      tickrate.
      If IDLE is above ~50%, you can lower tickrate if you want. It will
      save some battery.
      Games that are synced to framerate (the vblank quirk) will show
      NN% SYNC. If a vblank game is slow and SYNC is high, more tickrate
      won't help. That's just how the game is.
      Older games that don't wait at all will show N/A IDLE. For these
      games, the tickrate *is* the game speed. Set to user taste, or
      leave at the default.

In Fn mode, D-pad up and D-pad down increase and decrease the tickrate.
Starts at what's in the config file, or the platform default if there
isn't one. Setting lost on game exit; this feature is intended for
testing. To keep a tickrate, put it in the config file.
Use gameplay to test tickrate; title screens or the game waiting on user
input will not be accurate.

In Fn mode, D-pad left/right cycles through palette presets and the game's
config colors if it has any. Not saved.

------SAVES------
Data that an S-CHIP or XO-CHIP game stores in the flag registers is kept
in roms/foo.ch8.sav. Delete that file to clear it.

Favorites are kept in c8app.sav. Invalid or missing ROMs are removed.

------QUIRKS------
Only set these if you know what you're doing. Try changing "platform"
first before setting quirks. For more information, see Octo's
documentation.
  Quirk     |true
  ----------|-----------------------------------------------------
  clip      |sprites are cut off at the screen edge
  jump      |BNNN jumps to NNN + VX, where X is the first digit of
            |NNN
  loadstore |FX55/FX65 leaves I unchanged
  logic     |8XY1/8XY2/8XY3 sets VF to 0
  shift     |8XY6/8XYE shifts VX in place, ignores VY
  vblank    |a sprite draw waits for the next frame, so one draw
            |per frame
  vforder   |the arithmetic result wins when the destination is VF

  Quirk     |false
  ----------|-----------------------------------------------------
  clip      |sprites wrap around the screen edge
  jump      |BNNN jumps to NNN + V0
  loadstore |FX55/FX65 advances I
  logic     |8XY1/8XY2/8XY3 leaves VF unchanged
  shift     |8XY6/8XYE shifts VY into VX
  vblank    |no display wait
  vforder   |the carry or borrow flag wins when the destination is
            |VF

Only the Classic platforms have any of the quirks set by default.
These are their settings:
  Setting   |CHIP-8 Classic |S-CHIP Classic
  ----------|---------------|--------------
  clip      |true           |true
  jump      |false          |true
  loadstore |false          |true
  logic     |true           |false
  shift     |false          |true
  vblank    |true           |false
  vforder   |false          |false

------REFERENCE------
Here is Octo's keymap compared to the CHIP-8's hexadecimal keypad and
its decimal equivalent. This is useful for writing config files if the
game or instructions reference Octo keys.
  Octo    |CHIP-8   |Decimal
  --------|---------|-----------
  1 2 3 4 | 1 2 3 C | 1  2  3 12
  Q W E R | 4 5 6 D | 4  5  6 13
  A S D F | 7 8 9 E | 7  8  9 14
  Z X C V | A 0 B F | 10 0 11 15

Sample config file:

{
  "title": "Title",
  "platform": "S-CHIP Classic",
  "desc": "Author\nYYYY-MM-DD\n\nWhat it is\n\nControls\n\netc...",
  "tickrate": 50,
  "keys": {
    "left": 7,
    "right": 9,
    "l": 7,
    "r": 9
  },
  "colors": {
    "background": "#787878",
    "foreground": "#FF6600",
    "borderquiet": "#787878",
    "bordersound": "#FFFFFF"
  },
  "quirks": {
    "loadstore": true
  },
  "font": "fish"
}
