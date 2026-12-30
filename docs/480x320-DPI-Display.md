# RaspyJack on a 480x320 DPI Display

This fork adds support for running RaspyJack on a **480x320 RGB565 DPI panel**
(developed against the **iUniker MZP351HV00BR**, an ILI9486-class 3.5" display
with ADS7846 resistive touch) on a **Raspberry Pi Zero 2 W**, in place of the
stock Waveshare 1.44" 128x128 SPI screen.

The stock RaspyJack UI and all payloads are written for a 128x128 screen. Rather
than rewrite them, this fork keeps `import LCD_1in44` working by turning that
module into a thin shim over a framebuffer driver, and scales the 128-based
drawing up to 480x320.

---

## 1. Hardware

- Raspberry Pi Zero 2 W (Raspberry Pi OS, kernel 6.12+, `/boot/firmware`).
- iUniker MZP351HV00BR 480x320 DPI panel (parallel RGB565), mounted on the
  40-pin header. Backlight on GPIO18, ADS7846 touch controller.

The panel drives the display over the **DPI** (parallel RGB) interface, not SPI,
so it uses the kernel `vc4-kms-dpi-generic` overlay and shows up as a standard
DRM framebuffer (`/dev/fb0`, `vc4drmfb`, 480x320, 16bpp RGB565).

---

## 2. Boot configuration

`install_raspyjack.sh` does this for you. The details are here for manual setup
and touch tuning.

In `/boot/firmware/config.txt` the KMS driver is enabled and the panel overlay
is included:

```
dtoverlay=vc4-kms-v3d
max_framebuffers=2

# BEGIN MZP351HV00BR MANAGED CONFIG
include mzp351hv00br.txt
# END MZP351HV00BR MANAGED CONFIG
```

`/boot/firmware/mzp351hv00br.txt`:

```
# iUniker MZP351HV00BR
#
# Uses drivers / Device Tree overlays supplied by the OS kernel.
# vc4-kms-v3d must be loaded before this file is included.

# Touch is permanently selected, so free the SPI0 chip-select pins
# for the RGB565 DPI data bus.
dtoverlay=spi0-0cs
dtoverlay=ads7846,penirq=27,swapxy=1,xmin=180,xmax=3900,ymin=180,ymax=3900

# 480x320 RGB565 DPI panel.
dtoverlay=vc4-kms-dpi-generic
dtparam=hactive=480,hfp=20,hsync=10,hbp=10
dtparam=vactive=320,vfp=10,vsync=2,vbp=2
dtparam=clock-frequency=12000000
dtparam=hsync-invert,vsync-invert,pixclk-invert
dtparam=rgb565-padhi

# GPIO18 controls the backlight.
dtparam=backlight-gpio=18
gpio=18=op,dh,pd
```

After a reboot, confirm the framebuffer:

```
fbset -fb /dev/fb0
# mode "480x320"  geometry 480 320 480 320 16  rgba 5/11,6/5,5/0,0/0
cat /sys/class/graphics/fb0/name   # vc4drmfb
```

Leave the `ads7846` line as it is: RaspyJack measures touch direction and range
itself (see below).

### Touch and color setup

The first time RaspyJack starts, `display_setup.py` asks you to tap four crosses,
checks the result with two more, then asks whether the colors match their names.
The answers are saved for that device in `config/display.json`.

To run it again, open **Payloads > Utilities > screen_setup**. If touch is too far
off to get there, clear the settings over SSH and follow the setup on screen:

```bash
sudo python3 /root/Raspyjack/display_setup.py --reset
sudo systemctl restart raspyjack
```

**Tap feel:** the timing and button edges are constants near the top of
`rj_input.py` (`SETTLE_TIME`, `BOUNCE_TIME`, `REPEAT_DELAY`, `BAR_REACH`,
`BUTTON_GAP`).

**Green or tinted background:** something has taken over the panel's GPIO pins.
RaspyJack used to do this itself, because the original HAT had buttons on GPIO 5,
6, 13, 16, 20 and 21. `RPi/GPIO.py` now prevents it. If you updated from an older
version, reboot once to give the pins back to the panel.

---

## 3. How the software side works

| File | Role |
|------|------|
| `LCD_480x320.py` | Framebuffer driver. Writes PIL images to `/dev/fb0` as RGB565, composites the on-screen touch button bar, mirrors each frame as a JPEG for the WebUI. Same public API as the old SPI driver (`LCD()`, `LCD_Init`, `LCD_ShowImage`, `LCD_Clear`). Exposes `LCD_WIDTH=480`, `LCD_HEIGHT=320`, `LCD_SCALE=2.5`. |
| `LCD_1in44.py` | Compatibility **shim** - `from LCD_480x320 import *`. Every payload that does `import LCD_1in44` keeps working unchanged. |
| `payloads/_display_helper.py` | Coordinate scaling for 128-based drawing. `ScaledDraw` (per-axis fill), `UniformDraw` + `square_canvas`/`letterbox` (aspect-correct, centered), `letterbox_fit` (crisp window for pixel/sprite games), `scaled_font()`. |

**Games** (`payloads/games/`) originally rendered a 128x128 image and
`NEAREST`-upscaled it to 480x320 - blocky and horizontally stretched. They now
render natively: vector games draw on a 320x320 square via `UniformDraw` and are
centered with side borders (`letterbox`), and sprite games (firewall_defense,
space_invaders) are crisply windowed (`letterbox_fit`). The result is sharp,
square, and centered.

**Frame mirror.** `LCD_480x320.py` writes a JPEG of each pushed frame to
`$RJ_FRAME_PATH` (default `/dev/shm/raspyjack_last.jpg`); the WebUI reads it, and
it lets you verify rendering headlessly:

```
RJ_FRAME_PATH=/tmp/frame.jpg python3 payloads/games/game_2048.py </dev/null
```

---

## 4. Install

1. Flash Raspberry Pi OS and install RaspyJack as usual (`install_raspyjack.sh`).
   The installer adds the boot configuration from section 2 and enables the
   RaspyJack services.
2. Reboot. The display and touch only work after this.

The installer saves the old file as `config.txt.raspyjack-<date>.bak` and
comments out conflicting settings with the prefix `# RaspyJack DPI:`. An existing
`mzp351hv00br.txt` is kept, so touch tuning survives a re-run.

No userspace SPI display libraries (luma.lcd, spidev for the panel) are needed -
the kernel DPI driver handles the panel and RaspyJack writes to the framebuffer.

---

## 5. Notes

- **`LCD_SCALE`.** Legacy payloads size TrueType fonts as
  `int(N * LCD_1in44.LCD_SCALE)`. It is defined once in `LCD_480x320.py`
  (`min(W,H)/128 = 2.5`); do not remove it or those payloads raise `AttributeError`.
- **auto_update.** `payloads/utilities/auto_update.py` runs
  `git reset --hard origin/main` on KEY1. That discards any uncommitted local
  changes in `/root/Raspyjack` - commit or push your work before using it.
- **Secrets.** Keep real credentials out of git. `.webui_token`,
  `.webui_session_secret`, `.webui_auth.json`, `.tailscale_auth_key` and a real
  `discord_webhook.txt` are gitignored - keep them that way; never commit a live
  Discord webhook or API key.
