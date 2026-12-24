CHIP-8 / S-CHIP / XO-CHIP for Thumby Color

------00. CONTENTS------
  01. ROMS                 06. PERF COUNTER
  02. USER INTERFACE       07. SAVES
  03. CONFIG FILES         08. QUIRKS
  04. CONFIG FILE VALUES   09. REFERENCE
  05. PLATFORMS

------01. ROMS------
Put ROMs in the roms folder. Accepts .ch8 .sc8 .xo8 and .c8. File
extensions aren't read as metadata; ROM type is detected automatically.
See 04. CONFIG FILE VALUES.

------02. USER INTERFACE------
Games are sorted in the library alphabetically. Favorited games always
appear at the top of the list and are sorted separately.

  Button    |Library        |In-game  |Pause Menu
  ----------|---------------|---------|------------
  D-pad u/d |scroll         |game     |scroll
  D-pad l/r |skip 10        |game     |change value
  A         |select/launch  |game     |select
  B         |fav/unfav      |game     |-
  L/R       |-              |game     |-
  MENU      |back/quit      |pause    |back/resume

All pause menu settings apply to the current session only.

------03. CONFIG FILES------
One file for each ROM. For example, foo.ch8.json applies to foo.ch8.
Every value (and the config file itself) is optional. For a sample
config file, see 09. REFERENCE.

------04. CONFIG FILE VALUES------
title     Name in the library. Default: file name.

platform  Auto, CHIP-8 Classic, CHIP-8 Modern, S-CHIP Classic, S-CHIP
          Modern or XO-CHIP.
          Modern games and XO-CHIP games target the Octo IDE. Classic
          games target real hardware. CHIP-8 games and low-res mode of
          S-CHIP and XO-CHIP have 2x scaling so they fill the screen.
          Auto guesses at what platform a game is intended for. It can't
          detect if a game is Classic or Modern; defaults are Classic
          for CHIP-8 games and Modern for S-CHIP games. If a game is not
          running correctly, try switching from Classic to Modern or
          vice versa. See settings.txt for games known to need manual
          platform selection.
          Default: Auto

desc      Text for the details page. \n starts a new line. Escape quotes
          with backslashes (\"). Plain ASCII only.
          Default: "No information available."

tickrate  Instructions per frame (60 frames/s).
          The platform defaults are reasonable estimates but may need
          adjustment. See 06. PERF COUNTER.
          Default: See 05. PLATFORMS.

keys      Buttons: up down left right a b l r. Values are keypad keys:
          0-15 ("a"-"f" in quotes also works).
          See 09. REFERENCE for a table to convert between CHIP-8 keys,
          Octo keys, and decimal keys.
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
          If a palette is set, any colors given here override it.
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

vibration Set to true to enable haptic feedback while bordersound is
          showing. Works even if bordersound and borderquiet are the
          same color. Not recommended for games with music.
          Default: false

quirks    Over the years some games were built against interpreters that
          had bugs, undocumented behavior, or unusual implementation
          choices. Quirks are essentially a way of selecting which
          historical interpretation a particular game expects. See
          settings.txt for games known to need quirks set. Also see
          08. QUIRKS.
          Default: See 05. PLATFORMS.

font      Which system font to use. Accepts octo, vip, hp48 or fish.
          fish is a font from a Windows interpreter called Fish 'N'
          Chips; a few games call for it. See settings.txt for which
          ones.
          Default: See 05. PLATFORMS.

------05. PLATFORMS------
  Platform        |Tickrate |Font |Quirks set to true
  ----------------|---------|-----|-------------------------
  CHIP-8 Classic  |15       |vip  |clip logic vblank
  CHIP-8 Modern   |15       |octo |none
  S-CHIP Classic  |30       |hp48 |clip jump loadstore shift
  S-CHIP Modern   |100      |octo |none
  XO-CHIP         |1000     |octo |none

------06. PERF COUNTER------
Set the performance counter mode from the pause menu. This is useful for
dialing in a tickrate for a given game.

FPS   Frames per second. Below 60, the RP2350 is maxed out.
      Lower tickrate.
CPU   CPU usage: the lower this is, the more headroom you have to
      increase tickrate.
IDLE  How long the game waits on the delay timer or a key, in
      the busiest frame of each second.
        0%       The game wants more speed. Raise tickrate.
        over 50% You can lower tickrate to save battery.
        N% SYNC  Locked to the frame rate (vblank quirk). More
                 tickrate won't help.
        N/A      The game never waits, so tickrate is its
                 speed. Set it to taste.

Setting perf counter to Text shows these values in the upper right
corner. Setting perf counter to Full also graphs the last 5 seconds
along the bottom of the screen: FPS in red, CPU in green, IDLE in blue.

Use gameplay to test tickrate. Title screens or the game waiting on user
input will not be accurate.

------07. SAVES------
Data that an S-CHIP or XO-CHIP game stores in the flag registers is kept
in roms/foo.ch8.sav. Delete that file to clear it.

Favorites are kept in c8app.sav. Invalid or missing ROMs are removed.

------08. QUIRKS------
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

------09. REFERENCE------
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
  "vibration": true,
  "quirks": {
    "loadstore": true
  },
  "font": "fish"
}

Here is Octo's keymap compared to the CHIP-8's hexadecimal keypad and
its decimal equivalent. This is useful for writing config files if the
game or instructions reference Octo keys.
  Octo    |CHIP-8   |Decimal
  --------|---------|-----------
  1 2 3 4 | 1 2 3 C | 1  2  3 12
  Q W E R | 4 5 6 D | 4  5  6 13
  A S D F | 7 8 9 E | 7  8  9 14
  Z X C V | A 0 B F | 10 0 11 15
