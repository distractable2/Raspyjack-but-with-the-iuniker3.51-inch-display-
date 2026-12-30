
> **This fork is for the iUniker 3.5" 480×320 DPI display (MZP351HV00BR)** on a
> Pi Zero 2 W. It is a parallel RGB panel, not one of the common 3.5" SPI
> screens. See [the display section](#dpi-display) for how it differs, and
> [docs/480x320-DPI-Display.md](docs/480x320-DPI-Display.md) for boot
> configuration and setup.

<p align="center">
  <img src="https://img.shields.io/badge/platform-Raspberry%20Pi-red?style=flat-square&logo=raspberry-pi">
  <img src="https://img.shields.io/badge/code-python3-yellow?style=flat-square&logo=python">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square">
  <img src="https://img.shields.io/badge/usage-authorized%20testing%20only-blue?style=flat-square">
</p>

<div align="center">
  <h1>RaspyJack</h1>
  <img src="github-img/logo.jpg" width="240" alt="RaspyJack logo"/>
  <p><strong>Portable Raspberry Pi offensive toolkit</strong> with LCD control, payload launcher, WebUI, and Payload IDE.</p>
</div>

<div align="center">
  <img src="github-img/mpi3501_preview.jpg" width="520" alt="RaspyJack running on MPI3501 3.5 inch 480×320 touchscreen"/>
  <p><em>The 480×320 interface with on-screen virtual buttons. Photo is from the upstream build and shows the MPI3501 SPI screen, not the iUniker DPI panel.</em></p>
</div>

---

## ⚠️ Legal / Safety

RaspyJack is for **authorized security testing, research, and education only**.

- Do **not** use it on networks/systems you do not own or have explicit permission to test.
- You are solely responsible for how you use this project.
- The authors/contributors are not responsible for misuse.

---

## ✨ What RaspyJack includes

- LCD-driven handheld-style interface on the iUniker 3.5" 480×320 DPI touchscreen
- On-screen virtual touch buttons (no physical joystick needed)
- Payload categories (reconnaissance, interception, exfiltration, etc.)
- Loot collection + browsing
- WebUI remote control dashboard
- Payload IDE (browser editor + run flow)
- Responder / DNS spoof tooling integration
- WiFi utilities + optional attack flows (with compatible USB dongle)

Check the WIKI for more ! https://github.com/7h30th3r0n3/Raspyjack/wiki

---

## 🧱 Hardware

## ✅ Required Hardware
<table>
  <tr>
    <th>Item</th>
    <th>Description</th>
    <th>Buy</th>
  </tr>
  <tr>
    <td><strong>iUniker 3.5" DPI display (MZP351HV00BR)</strong></td>
    <td>480×320 parallel RGB565 (DPI) TFT, ~69 Hz refresh, ADS7846 resistive touch. Mounts on the 40-pin header and uses 25 GPIOs</td>
    <td>–</td>
  </tr>
  <tr>
    <td><strong>Raspberry Pi Zero 2 WH</strong></td>
    <td>Quad-core 1 GHz, 512 MB RAM – super compact</td>
    <td><a href="https://s.click.aliexpress.com/e/_omuGisy">Buy</a></td>
  </tr>
  <tr>
    <td><strong>RPI 0W + Waveshare Ethernet/USB HUB HAT</strong></td>
    <td>3 USB + 1 Ethernet</td>
    <td><a href="https://s.click.aliexpress.com/e/_oDK0eYc">Buy</a></td>
  </tr>
  <tr>
    <td><strong>Alternative: Dual Ethernet/USB HUB HAT</strong></td>
    <td>2 USB + 2 Ethernet</td>
    <td><a href="https://s.click.aliexpress.com/e/_oCX3pUA">Buy</a></td>
  </tr>
</table>
<p><em>Note:</em> Raspyjack on RPI 0w1/2 can run headless trough WebUi, but need an ethernet module at least.</p>

---

## ➕ Other Hardware (Not Mandatory)
<table>
  <tr>
    <th>Item</th>
    <th>Description</th>
    <th>Buy</th>
  </tr>
   <tr>
    <td><strong>Raspberry Pi 3 Model B</strong> </td>
    <td>Almost same specs as RPI 0w2</td>
    <td><a href="https://s.click.aliexpress.com/e/_c4k1RESn">Buy</a></td>
  </tr>
  <tr>
    <td><strong>Raspberry Pi 4 Model B</strong> (4 GB)</td>
    <td>Quad-core 1.5 GHz, full-size HDMI, GigE LAN</td>
    <td><a href="https://s.click.aliexpress.com/e/_oFOHQdm">Buy</a></td>
  </tr>
  <tr>
    <td><strong>Raspberry Pi 5</strong> (8 GB)</td>
    <td>Quad-core Cortex-A76 2.4 GHz, PCIe 2.0 x1</td>
    <td><a href="https://s.click.aliexpress.com/e/_oC6NEZe">Buy</a></td>
  </tr>
</table>

<p><em>Note:</em> Raspberry Pi 4/5 is not fully tested yet. It should work through WebUI but screen may need adjustment. The DPI display setup in this fork was developed on a Pi Zero 2 W. Feedback is welcome.</p>

---

## 📡 WiFi Attack Requirements
<strong>Important:</strong> The onboard Raspberry Pi WiFi (Broadcom 43430) cannot be used for WiFi attacks.

<table>
  <tr>
    <th>Dongle</th>
    <th>Chipset</th>
    <th>Monitor Mode</th>
  </tr>
  <tr>
    <td><strong>Alfa AWUS036ACH</strong></td>
    <td>Realtek RTL8812AU</td>
    <td>✅ Full support</td>
  </tr>
  <tr>
    <td><strong>TP-Link TL-WN722N v1</strong></td>
    <td>Atheros AR9271</td>
    <td>✅ Full support</td>
  </tr>
  <tr>
    <td><strong>Panda PAU09</strong></td>
    <td>Realtek RTL8812AU</td>
    <td>✅ Full support</td>
  </tr>
</table>

<ul>
  <li>Deauth attacks on 2.4 GHz and 5 GHz networks</li>
  <li>Multi-target attacks with interface switching</li>
  <li>Automatic USB dongle detection and setup</li>
</ul>

---

## 📡 WiFi attack requirement (important)

The onboard Pi WiFi chipset is limited for monitor/injection workflows.
For WiFi attack payloads, use a **compatible external USB WiFi adapter**.

Examples commonly used:
- Alfa AWUS036ACH (RTL8812AU)
- TP-Link TL-WN722N v1 (AR9271)
- Panda PAU09 (RTL8812AU)

---

<a id="dpi-display"></a>

## 🖥️ iUniker 3.5" DPI Display (480×320)

This fork targets the **iUniker MZP351HV00BR**, a 3.5" 480×320 touchscreen driven over **DPI** (parallel RGB). Most 3.5" Raspberry Pi screens, including the MPI3501 used by the [upstream 3.5" build](https://github.com/FRSname/Raspyjack-rpi4-3.5-LCD), use SPI instead. They look similar, but the drivers and boot configuration are not interchangeable.

### DPI compared with the SPI version

| | iUniker MZP351HV00BR (this fork) | MPI3501 (upstream build) |
|---|---|---|
| **Pixel interface** | Parallel RGB565, 16 data lines plus clock and sync | Serial, over SPI |
| **How frames reach the panel** | The Pi's display hardware scans the framebuffer out continuously | The kernel sends each update over the SPI bus |
| **Refresh** | ~69 Hz (12 MHz pixel clock) | Limited by SPI bus speed |
| **Kernel driver** | `vc4-kms-dpi-generic` | FBTFT, installed by LCD-show |
| **Touch** | ADS7846-compatible, resistive | XPT2046, resistive |

The refresh figure comes from the configured panel timings: 12 MHz ÷ (520 × 334 total pixels per frame). How often the picture actually changes depends on how fast RaspyJack or a payload draws.

### GPIO usage

| Function | GPIOs (BCM) |
|---|---|
| Pixel clock, data enable, vsync, hsync | 0–3 |
| Blue (5 bits) | 4–8 |
| Green (6 bits) | 12–17 |
| Red (5 bits) | 20–24 |
| Touch (SPI0 MISO, MOSI, SCLK) | 9–11 |
| Touch interrupt | 27 |
| Backlight | 18 |

That is 25 of the header's 28 GPIOs, leaving only **19, 25 and 26** free. The usual I²C (2, 3) and UART (14, 15) pins are taken, and the Waveshare 1.44" HAT's buttons conflict with the panel, so other GPIO HATs generally won't work alongside it. USB accessories are unaffected.

### Setup

`install_raspyjack.sh` sets up the panel's boot configuration. It backs up `config.txt` first, then comments out any settings that conflict with the panel, such as I²C, SPI and UART. Reboot when it finishes; the display and touch don't work until then.

To set it up by hand or tune touch, see [docs/480x320-DPI-Display.md](docs/480x320-DPI-Display.md).

### How it works

| Area | Details |
|---|---|
| **Display driver** | `LCD_480x320.py` writes PIL images as RGB565 to the Linux framebuffer (`/dev/fb0`). `LCD_1in44.py` is a shim over it, so existing payloads keep working. |
| **Touch input** | `rj_input.py` reads the touch controller through the kernel `ads7846` overlay using `python3-evdev`. |
| **Virtual buttons** | An 8-button bar is drawn along the bottom of the screen. Each touch presses one button, chosen once the reading settles. Holding an arrow repeats it. Taps just above the bar count too. |
| **Framebuffer claiming** | `_claim_framebuffer()` stops anything else drawing to the screen (getty, display manager, text console) to prevent flashing. |
| **Rotation** | The panel is natively landscape, so no rotation is applied. The driver still rotates automatically if it finds a portrait framebuffer. |
| **Payload compatibility** | `RPi/GPIO.py` keeps RaspyJack and payloads from reusing the panel's pins as buttons, which would tint the screen green. GPIO 19, 25 and 26 still work normally. Touch is released before a payload launches and re-grabbed afterwards. |
| **WebUI** | Canvas elements are 480×320 with a 3:2 aspect ratio. |

### Environment variables

| Variable | Default | Description |
|---|---|---|
| `RJ_FB_DEVICE` | auto-detect | Force a specific framebuffer device, e.g. `/dev/fb1` |
| `RJ_FB_ROTATE` | `auto` | Override rotation: `0`, `90`, `180`, `270`, or `auto` |
| `RJ_TOUCH_SWAP_XY` | from calibration file | `1` to swap X/Y axes, `0` to disable |
| `RJ_TOUCH_CAL` | from calibration file | Comma-separated calibration: `xmin,xmax,ymin,ymax` (e.g. `3936,227,268,3880`) |
| `RJ_PANEL_GUARD` | `1` | `0` lets payloads use the panel's GPIO pins (the display will glitch) |
| `RJ_TOUCH_DEBUG` | `0` | `1` to log raw → calibrated touch coordinates for the first 20 touches |
| `RJ_TOUCH_BUTTONS` | `1` | `0` to hide the on-screen button bar |
| `RJ_TOUCH_ZONES` | `0` | `1` to turn on the invisible buttons above the bar |

### Files added / modified

```text
LCD_480x320.py          NEW   – framebuffer display driver + button bar + rotation
LCD_Config.py           MOD   – simplified (GPIO/SPI managed by kernel)
LCD_1in44.py            MOD   – compatibility shim (re-exports LCD_480x320)
rj_input.py             MOD   – evdev touch + calibration + two-tier zones + grab handoff
raspyjack.py            MOD   – safe GPIO wrapper, payload touch handoff
payloads/_input_helper.py MOD – GPIO monkey-patch, rj_input auto-start in payloads
gui_conf.json           MOD   – MPI3501 / framebuffer / evdev config
install_raspyjack.sh    MOD   – DPI panel boot config, console/desktop disable
web/index.html          MOD   – 480×320 canvas, layout restructured
web/app.js              MOD   – hi-DPI setup with 480×320
index.html              MOD   – 480×320 canvas, layout restructured
```

---

## �🚀 Install

From a fresh Raspberry Pi OS Lite install:

```bash
sudo apt update
sudo apt install -y git
sudo -i
cd /root
git clone https://github.com/distractable2/Raspyjack-but-with-the-iuniker3.51-inch-display-.git Raspyjack
cd Raspyjack
chmod +x install_raspyjack.sh
./install_raspyjack.sh
reboot
```

After the reboot, the screen walks you through a short touch and color setup, then RaspyJack opens. If nobody taps for a minute, it opens anyway and asks again next time. To repeat the setup, run **Payloads → Utilities → screen_setup**.

---

## 🔄 Update

```bash
sudo -i
cd /root
rm -rf Raspyjack
git clone https://github.com/distractable2/Raspyjack-but-with-the-iuniker3.51-inch-display-.git Raspyjack
cd Raspyjack
chmod +x install_raspyjack.sh
./install_raspyjack.sh
reboot
```

Before major updates, back up loot/config you care about.

---

## 🌐 WebUI + Payload IDE

RaspyJack includes a browser UI and IDE in `web/`.

- WebUI docs: `web/README.md`
- Main WebUI: `https://<device-ip>/` (or fallback `http://<device-ip>:8080`)
- Payload IDE: `https://<device-ip>/ide` (or `http://<device-ip>:8080/ide`)

### Local JS sanity check (dev)

```bash
./scripts/check_webui_js.sh
```

This validates syntax for:
- `web/shared.js`
- `web/app.js`
- `web/ide.js`

---

## 🎮 Input mapping

| Control | Action |
|---|---|
| UP / DOWN | Navigate |
| LEFT | Back |
| RIGHT / OK | Enter / Select |
| KEY1 | Context/extra action (varies) |
| KEY2 | Secondary action (varies) |
| KEY3 | Exit / Cancel |

---

## 📦 Project layout (high-level)

```text
Raspyjack/
├── raspyjack.py
├── web_server.py
├── device_server.py
├── rj_input.py
├── web/
│   ├── index.html
│   ├── app.js
│   ├── ide.html
│   ├── ide.js
│   ├── shared.js
│   ├── ui.css
│   ├── device-shell.css
│   └── README.md
├── payloads/
│   ├── reconnaissance/
│   ├── interception/
│   ├── exfiltration/
│   ├── remote_access/
│   ├── general/
│   ├── games/
│   └── examples/
├── loot/
├── DNSSpoof/
├── Responder/
└── wifi/
```

---

## 🤝 Contributing

PRs are welcome.

If you submit UI changes, please include:
- short description + screenshots/gifs,
- any changed routes/workflows,
- output of `./scripts/check_webui_js.sh`.

---

## 🙏 Acknowledgements

- [@dagnazty](https://github.com/dagnazty)
- [@Hosseios](https://github.com/Hosseios)
- [@m0usem0use](https://github.com/m0usem0use)

---

<div align="center">
  Build responsibly. Test ethically. 🧌
</div>
