# olimex-a20-gpio-panel

A small NiceGUI-based GPIO control and inspection panel for the
**Olimex A20-OLinuXino-MICRO** board.

The tool provides a simple web UI for viewing and interacting with GPIO pins
through Linux `libgpiod`.

For now, the UI covers the board's **GPIO-3 header**. Support for the other
GPIO headers can be added later if needed.

## Features

- NiceGUI web interface
- GPIO pin value reading
- GPIO output control
- Optional locked output mode
- Visual layout matching the physical GPIO header
- Basic board/system information display

## Target board

Developed for:

- Olimex A20-OLinuXino-MICRO
- Linux 5.x or newer
- Modern Linux GPIO character device interface: `/dev/gpiochipX`
- `gpiochip0` exposed by the Allwinner A20 pin controller

Example GPIO devices:

```bash
gpiodetect
```

Expected style of output:

```text
gpiochip0 [1c20800.pinctrl] (288 lines)
gpiochip1 [axp20x-gpio] (3 lines)
```

## Kernel / GPIO interface note

This project uses the modern Linux GPIO character device interface through
`libgpiod`, not the older `/sys/class/gpio` interface.

The GPIO character device interface was introduced before Linux 5.x, but this
project targets Linux 5.x or newer because that is the tested environment for
the Olimex A20-OLinuXino-MICRO image used during development.

## Installation / setup

Install the Linux GPIO tools and Python GPIO bindings:

```bash
sudo apt update
sudo apt install -y gpiod python3-libgpiod python3-pip python3-venv
```

Create and activate a Python 3.11 virtual environment:

```bash
python3.11 -m venv --system-site-packages venv311
source venv311/bin/activate
```

Upgrade the basic Python packaging tools:

```bash
python -m pip install --upgrade pip setuptools wheel
```

Install NiceGUI:

```bash
python -m pip install nicegui
```

The `--system-site-packages` option is used so the virtual environment can see
the system-installed `python3-libgpiod` package.

Check that GPIO devices are visible:

```bash
gpiodetect
```

Expected style of output:

```text
gpiochip0 [1c20800.pinctrl] (288 lines)
gpiochip1 [axp20x-gpio] (3 lines)
```

## Running

From the repository directory:

```bash
source venv311/bin/activate
python olimex-a20-gpio-panel.py
```

Then open the displayed local web address in a browser.

Typical NiceGUI address:

```text
http://localhost:8080
```

### Example runtime view

<img width="2121" height="1262" alt="image" src="https://github.com/user-attachments/assets/22a3417a-257b-4718-9ed2-1ba82e51fc49" />


## Notes

This is a development/debugging tool, not a production GPIO safety layer.

Be careful when driving GPIO pins as outputs. Incorrect pin configuration can
conflict with external hardware or board functions.

Depending on your system, GPIO access may require root permissions or membership
in the appropriate GPIO group.

## Repository status

Early experimental version.


### *Last Notes*

ChatGPT wrote & iteratively adjusted stuff to work.. I'm just using it, and happy it does what I want. 
Also, these all notes are done by the bot based on the iterations to create the script.


