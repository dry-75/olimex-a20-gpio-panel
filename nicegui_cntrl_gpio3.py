#!/usr/bin/env python3
from __future__ import annotations

import atexit
import errno
import platform
import socket
import time
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

import gpiod
from nicegui import ui

GPIO3_ROWS = [
    {'pin': 1,  'name': '5V',                 'chip': '-',          'line': None, 'note': 'power'},
    {'pin': 3,  'name': '3.3V',               'chip': '-',          'line': None, 'note': 'power'},
    {'pin': 5,  'name': 'PH0',                'chip': 'gpiochip0',  'line': 224,  'note': ''},
    {'pin': 7,  'name': 'PH2 / LED',          'chip': 'gpiochip0',  'line': 226,  'note': 'muxed: PH2 / LED'},
    {'pin': 9,  'name': 'PH7',                'chip': 'gpiochip0',  'line': 231,  'note': ''},
    {'pin': 11, 'name': 'PH9',                'chip': 'gpiochip0',  'line': 233,  'note': ''},
    {'pin': 13, 'name': 'PH10',               'chip': 'gpiochip0',  'line': 234,  'note': ''},
    {'pin': 15, 'name': 'PH11 / SDC3-DET#',   'chip': 'gpiochip0',  'line': 235,  'note': 'muxed: PH11 / SDC3-DET#'},
    {'pin': 17, 'name': 'PH12',               'chip': 'gpiochip0',  'line': 236,  'note': ''},
    {'pin': 19, 'name': 'PH13',               'chip': 'gpiochip0',  'line': 237,  'note': ''},
    {'pin': 21, 'name': 'PH14',               'chip': 'gpiochip0',  'line': 238,  'note': ''},
    {'pin': 23, 'name': 'PH15',               'chip': 'gpiochip0',  'line': 239,  'note': ''},
    {'pin': 25, 'name': 'PH16',               'chip': 'gpiochip0',  'line': 240,  'note': ''},
    {'pin': 27, 'name': 'PH17',               'chip': 'gpiochip0',  'line': 241,  'note': ''},
    {'pin': 29, 'name': 'PH18',               'chip': 'gpiochip0',  'line': 242,  'note': ''},
    {'pin': 31, 'name': 'PH19',               'chip': 'gpiochip0',  'line': 243,  'note': ''},
    {'pin': 33, 'name': 'PH20',               'chip': 'gpiochip0',  'line': 244,  'note': ''},
    {'pin': 35, 'name': 'PH21',               'chip': 'gpiochip0',  'line': 245,  'note': ''},
    {'pin': 37, 'name': 'PH22',               'chip': 'gpiochip0',  'line': 246,  'note': ''},
    {'pin': 39, 'name': 'PH23',               'chip': 'gpiochip0',  'line': 247,  'note': ''},

    {'pin': 2,  'name': 'GND',                'chip': '-',          'line': None, 'note': 'ground'},
    {'pin': 4,  'name': 'GND',                'chip': '-',          'line': None, 'note': 'ground'},
    {'pin': 6,  'name': 'PB3',                'chip': 'gpiochip0',  'line': 35,   'note': ''},
    {'pin': 8,  'name': 'PB4',                'chip': 'gpiochip0',  'line': 36,   'note': ''},
    {'pin': 10, 'name': 'PB5',                'chip': 'gpiochip0',  'line': 37,   'note': ''},
    {'pin': 12, 'name': 'PB6',                'chip': 'gpiochip0',  'line': 38,   'note': ''},
    {'pin': 14, 'name': 'PB7',                'chip': 'gpiochip0',  'line': 39,   'note': ''},
    {'pin': 16, 'name': 'PB8 / SATA-PWR-EN',  'chip': 'gpiochip0',  'line': 40,   'note': 'muxed: PB8 / SATA-PWR-EN'},
    {'pin': 18, 'name': 'PB10',               'chip': 'gpiochip0',  'line': 42,   'note': ''},
    {'pin': 20, 'name': 'PB11',               'chip': 'gpiochip0',  'line': 43,   'note': ''},
    {'pin': 22, 'name': 'PB12',               'chip': 'gpiochip0',  'line': 44,   'note': ''},
    {'pin': 24, 'name': 'PB13',               'chip': 'gpiochip0',  'line': 45,   'note': ''},
    {'pin': 26, 'name': 'PB14',               'chip': 'gpiochip0',  'line': 46,   'note': 'JTAG: PB14'},
    {'pin': 28, 'name': 'PB15',               'chip': 'gpiochip0',  'line': 47,   'note': 'JTAG: PB15'},
    {'pin': 30, 'name': 'PB16',               'chip': 'gpiochip0',  'line': 48,   'note': 'JTAG: PB16'},
    {'pin': 32, 'name': 'PB17',               'chip': 'gpiochip0',  'line': 49,   'note': 'JTAG: PB17'},
    {'pin': 34, 'name': 'PH24',               'chip': 'gpiochip0',  'line': 248,  'note': ''},
    {'pin': 36, 'name': 'PH25',               'chip': 'gpiochip0',  'line': 249,  'note': ''},
    {'pin': 38, 'name': 'PH26',               'chip': 'gpiochip0',  'line': 250,  'note': ''},
    {'pin': 40, 'name': 'PH27',               'chip': 'gpiochip0',  'line': 251,  'note': ''},
]

LEFT_ROWS = [r for r in GPIO3_ROWS if r['pin'] % 2 == 1]
RIGHT_ROWS = [r for r in GPIO3_ROWS if r['pin'] % 2 == 0]

@dataclass
class HeldOutput:
    chip: gpiod.Chip
    request: Any
    level: bool

@dataclass
class RowWidgets:
    spec: dict[str, Any]
    value_label: ui.label
    read_button: ui.button
    output_checkbox: ui.checkbox
    lock_checkbox: ui.checkbox

row_widgets: dict[int, RowWidgets] = {}
held_outputs: dict[int, HeldOutput] = {}
status_label: ui.label | None = None
last_read_label: ui.label | None = None
time_label: ui.label | None = None
suppress_output_callback = False
suppress_lock_callback = False

def release_held_output(pin: int) -> None:
    held = held_outputs.pop(pin, None)
    if not held:
        return
    with suppress(Exception):
        held.request.release()
    with suppress(Exception):
        held.chip.close()

def release_all_held_outputs() -> None:
    for pin in list(held_outputs.keys()):
        release_held_output(pin)

atexit.register(release_all_held_outputs)

def make_socket_svg() -> str:
    width = 420
    height = 780
    body_x = 120
    body_y = 40
    body_w = 170
    body_h = 670
    pin_w = 18
    pin_h = 22
    left_x = body_x + 42
    right_x = body_x + 110
    start_y = body_y + 22
    step_y = 32
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">',
        '<style>',
        '.sock-body { fill:#20242c; stroke:#11151a; stroke-width:2; }',
        '.sock-inner { fill:#11151a; stroke:#39414f; stroke-width:1.2; }',
        '.sock-pin { fill:#c6cbd4; stroke:#5b6578; stroke-width:1; rx:3; ry:3; transition:fill 0.12s ease, stroke 0.12s ease, filter 0.12s ease; cursor:pointer; }',
        '.sock-pin.power { fill:#d84a4a; stroke:#8a2f2f; }',
        '.sock-pin.ground { fill:#626b79; stroke:#3f4652; }',
        '.sock-pin.signal { fill:#dadfe7; stroke:#657084; }',
        '.sock-pin.active { fill:#ffda47 !important; stroke:#a86e00 !important; filter: drop-shadow(0 0 6px rgba(255, 205, 0, 0.85)); }',
        '.sock-num { font-family: Arial, sans-serif; font-size: 18px; font-weight:800; fill:#111111; dominant-baseline:middle; }',
        '.sock-title { font-family: Arial, sans-serif; font-size: 18px; font-weight:700; fill:#2f5fbe; }',
        '.sock-note { font-family: Arial, sans-serif; font-size: 12px; fill:#4a556d; }',
        '</style>',
        '<text x="210" y="22" text-anchor="middle" class="sock-title">GPIO-3 socket</text>',
        f'<rect x="{body_x}" y="{body_y}" width="{body_w}" height="{body_h}" rx="14" class="sock-body"/>',
        f'<rect x="{body_x + 18}" y="{body_y + 10}" width="{body_w - 36}" height="{body_h - 20}" rx="8" class="sock-inner"/>',
    ]
    pin_lookup = {r['pin']: r for r in GPIO3_ROWS}
    def pin_class(spec: dict[str, Any]) -> str:
        if spec['name'] in ('5V', '3.3V'):
            return 'power'
        if spec['name'] == 'GND':
            return 'ground'
        return 'signal'
    for i in range(20):
        odd_pin = 1 + i * 2
        even_pin = 2 + i * 2
        y = start_y + i * step_y
        odd_spec = pin_lookup[odd_pin]
        even_spec = pin_lookup[even_pin]
        parts.append(f'<rect id="pin-{odd_pin}" data-pin="{odd_pin}" class="sock-pin {pin_class(odd_spec)}" x="{left_x}" y="{y}" width="{pin_w}" height="{pin_h}"/>')
        parts.append(f'<rect id="pin-{even_pin}" data-pin="{even_pin}" class="sock-pin {pin_class(even_spec)}" x="{right_x}" y="{y}" width="{pin_w}" height="{pin_h}"/>')
        left_num_x = body_x - 14
        right_num_x = body_x + body_w + 14
        num_y = y + pin_h / 2
        parts.append(f'<text x="{left_num_x}" y="{num_y}" text-anchor="end" class="sock-num">{odd_pin}</text>')
        parts.append(f'<text x="{right_num_x}" y="{num_y}" text-anchor="start" class="sock-num">{even_pin}</text>')
    parts.append('<text x="210" y="752" text-anchor="middle" class="sock-note">Hover a table row or socket pin to cross-highlight</text>')
    parts.append('</svg>')
    return ''.join(parts)

ui.add_head_html("""
<style>
body { background: #eef1f7; }
.gpio3-page { max-width: 1600px; margin: 20px 0 0 20px; padding: 8px 12px 16px 12px; }
.gpio3-banner { background: #2f5fbe; color: white; border-radius: 14px; padding: 12px 0; text-align: center; font-size: 2.0rem; font-weight: 800; letter-spacing: 0.02em; box-shadow: 0 1px 0 rgba(0,0,0,0.15) inset; margin-bottom: 18px; }
.sysinfo-block { margin: 0 0 16px 0; padding: 2px 2px 6px 2px; }
.sysinfo-line { color: #273043; font-size: 1.02rem; line-height: 1.5; }
.main-split { width: 100%; align-items: flex-start; justify-content: flex-start; gap: 22px; flex-wrap: nowrap; }
.gpio3-panel { background: white; border: 1px solid #98a9c9; border-radius: 18px; padding: 18px 14px 14px 14px; flex: 0 0 auto; }
.socket-panel { background: white; border: 1px solid #98a9c9; border-radius: 18px; padding: 14px 14px 12px 14px; width: 430px; flex: 0 0 430px; }
.table-title { color: #2f5fbe; font-size: 1.55rem; font-weight: 800; line-height: 1.2; margin: 0 0 6px 2px; }
.table-toolbar { width: 100%; display: flex; justify-content: flex-start; margin-bottom: 4px; }
.gpio3-table { border: 1px solid #9aa9c6; overflow: hidden; background: #fff; }
.gpio3-header, .gpio3-row { display: grid; grid-template-columns: 54px 132px 150px 66px 62px 72px 72px; align-items: center; }
.gpio3-header { background: #eef2fb; font-weight: 800; color: #273043; font-size: 0.90rem; }
.gpio3-row { min-height: 34px; }
.gpio3-cell { border-right: 1px solid #b9c5db; border-bottom: 1px solid #b9c5db; padding: 4px 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 0.90rem; color: #273043; }
.gpio3-header .gpio3-cell { padding-top: 7px; padding-bottom: 7px; font-size: 1.02rem; }
.gpio3-header .gpio3-cell:last-child, .gpio3-row .gpio3-cell:last-child { border-right: none; }
.gpio3-row:last-child .gpio3-cell { border-bottom: none; }
.gpio3-cell.center, .gpio3-cell.pin { text-align: center; }
.pin-highlight { background: #fff3b0 !important; }
.value-box { display: inline-flex; align-items: center; justify-content: center; min-width: 34px; height: 22px; padding: 0 7px; border-radius: 4px; color: white; font-weight: 700; font-size: 0.95rem; line-height: 1; }
.value-unread { background: #4d5870; }
.value-ok-high { background: #2e7d32; }
.value-ok-low { background: #14181f; }
.value-error { background: #8b2f2f; }
.read-btn .q-btn { min-height: 24px; padding: 0 8px; font-size: 0.84rem; line-height: 1.2; }
.out-cell, .lock-cell { display: flex; justify-content: center; }
.footer-note { color: #46506a; font-size: 0.92rem; }
.socket-wrap { width: 100%; }
</style>
<script>
function clearAllHighlights() {
    document.querySelectorAll('.sock-pin').forEach(e => e.classList.remove('active'));
    document.querySelectorAll('.pin-highlight').forEach(e => e.classList.remove('pin-highlight'));
}
function highlightTableRowByPin(pin) {
    const pinText = String(pin);
    document.querySelectorAll('.gpio3-row').forEach(row => {
        const pinCell = row.querySelector('.gpio3-cell.pin');
        if (pinCell && pinCell.textContent.trim() === pinText) {
            row.querySelectorAll('.gpio3-cell').forEach(cell => cell.classList.add('pin-highlight'));
        }
    });
}
function highlightSocketPin(pin) {
    const pinEl = document.getElementById('pin-' + pin);
    if (pinEl) pinEl.classList.add('active');
}
function gpio3HighlightPin(pin) {
    clearAllHighlights();
    highlightSocketPin(pin);
    highlightTableRowByPin(pin);
}
function gpio3ClearPin() { clearAllHighlights(); }
function bindSocketHoverHandlers() {
    document.querySelectorAll('.sock-pin').forEach(pinEl => {
        if (pinEl.dataset.bound === '1') return;
        const pin = pinEl.getAttribute('data-pin');
        if (!pin) return;
        pinEl.addEventListener('mouseenter', () => gpio3HighlightPin(pin));
        pinEl.addEventListener('mouseleave', () => gpio3ClearPin());
        pinEl.dataset.bound = '1';
    });
}
window.addEventListener('load', bindSocketHoverHandlers);
setTimeout(bindSocketHoverHandlers, 300);
setTimeout(bindSocketHoverHandlers, 1000);
</script>
""")

def linux_text(spec: dict[str, Any]) -> str:
    if spec['line'] is None:
        return '-'
    return f"{spec['chip']}/{spec['line']}"

def kernel_text() -> str:
    u = platform.uname()
    return f'{u.system} {u.release} ({u.machine})'

def now_text() -> str:
    return time.strftime('%Y-%m-%d %H:%M:%S')

def set_status(text: str) -> None:
    assert status_label is not None
    status_label.text = text

def set_last_read(text: str) -> None:
    assert last_read_label is not None
    last_read_label.text = text

def update_clock() -> None:
    assert time_label is not None
    time_label.text = f'Time: {now_text()}'

def set_value_visual(label: ui.label, text: str, style: str) -> None:
    label.text = text
    label.classes(remove='value-unread value-ok-high value-ok-low value-error')
    if style:
        label.classes(add=style)

def sync_value_only(widgets: RowWidgets, level: bool) -> None:
    set_value_visual(widgets.value_label, '1' if level else '0', 'value-ok-high' if level else 'value-ok-low')

def set_output_checkbox_safely(widgets: RowWidgets, level: bool) -> None:
    global suppress_output_callback
    suppress_output_callback = True
    try:
        widgets.output_checkbox.value = level
    finally:
        suppress_output_callback = False

def set_lock_checkbox_safely(widgets: RowWidgets, level: bool) -> None:
    global suppress_lock_callback
    suppress_lock_callback = True
    try:
        widgets.lock_checkbox.value = level
    finally:
        suppress_lock_callback = False

def read_gpio_line(spec: dict[str, Any], widgets: RowWidgets) -> None:
    pin = spec['pin']
    name = spec['name']
    if spec['line'] is None:
        set_status(f'Pin {pin} ({name}) is not a GPIO line.')
        return
    if pin in held_outputs:
        level = held_outputs[pin].level
        sync_value_only(widgets, level)
        stamp = now_text()
        set_status(f'Pin {pin} ({name}) is locked and held at {"1" if level else "0"}.')
        set_last_read(f'Last read: {stamp}')
        return
    chip_path = f'/dev/{spec["chip"]}'
    req = None
    try:
        with gpiod.Chip(chip_path) as chip:
            settings = gpiod.LineSettings(direction=gpiod.line.Direction.INPUT)
            req = chip.request_lines(consumer='gpio3-mon', config={spec['line']: settings})
            value = req.get_value(spec['line'])
            level = value == gpiod.line.Value.ACTIVE
            sync_value_only(widgets, level)
            stamp = now_text()
            set_status(f'Pin {pin} ({name}) read {"1" if level else "0"}.')
            set_last_read(f'Last read: {stamp}')
    except OSError as e:
        if e.errno == errno.EBUSY:
            set_value_visual(widgets.value_label, '?', 'value-error')
            set_status(f'Pin {pin} ({name}) is busy. It is likely claimed by a driver or another process.')
        elif e.errno in (errno.EPERM, errno.EACCES):
            set_value_visual(widgets.value_label, '?', 'value-error')
            set_status(f'Permission denied reading pin {pin} ({name}).')
        else:
            set_value_visual(widgets.value_label, '?', 'value-error')
            set_status(f'Pin {pin} ({name}) read failed: {e}')
    except Exception as e:
        set_value_visual(widgets.value_label, '?', 'value-error')
        set_status(f'Pin {pin} ({name}) read failed: {e}')
    finally:
        if req is not None:
            with suppress(Exception):
                req.release()

def hold_output_level(spec: dict[str, Any], level: bool) -> None:
    pin = spec['pin']
    release_held_output(pin)
    chip_path = f'/dev/{spec["chip"]}'
    chip = gpiod.Chip(chip_path)
    try:
        value = gpiod.line.Value.ACTIVE if level else gpiod.line.Value.INACTIVE
        settings = gpiod.LineSettings(direction=gpiod.line.Direction.OUTPUT, output_value=value)
        req = chip.request_lines(consumer='gpio3-mon-lock', config={spec['line']: settings})
        held_outputs[pin] = HeldOutput(chip=chip, request=req, level=level)
    except Exception:
        with suppress(Exception):
            chip.close()
        raise

def set_gpio_output(spec: dict[str, Any], widgets: RowWidgets, checked: bool) -> None:
    pin = spec['pin']
    name = spec['name']
    if spec['line'] is None:
        set_output_checkbox_safely(widgets, False)
        set_status(f'Pin {pin} ({name}) is not a GPIO line.')
        return
    try:
        if widgets.lock_checkbox.value:
            if pin in held_outputs:
                held = held_outputs[pin]
                value = gpiod.line.Value.ACTIVE if checked else gpiod.line.Value.INACTIVE
                held.request.set_value(spec['line'], value)
                held.level = checked
            else:
                hold_output_level(spec, checked)
            sync_value_only(widgets, checked)
            set_output_checkbox_safely(widgets, checked)
            stamp = now_text()
            set_status(f'Pin {pin} ({name}) locked and held at {"1" if checked else "0"}.')
            set_last_read(f'Last write: {stamp}')
            return
        req = None
        chip_path = f'/dev/{spec["chip"]}'
        with gpiod.Chip(chip_path) as chip:
            value = gpiod.line.Value.ACTIVE if checked else gpiod.line.Value.INACTIVE
            settings = gpiod.LineSettings(direction=gpiod.line.Direction.OUTPUT, output_value=value)
            req = chip.request_lines(consumer='gpio3-mon-out', config={spec['line']: settings})
            sync_value_only(widgets, checked)
            set_output_checkbox_safely(widgets, checked)
            stamp = now_text()
            set_status(f'Pin {pin} ({name}) pulsed to {"1" if checked else "0"} (not locked).')
            set_last_read(f'Last write: {stamp}')
            if req is not None:
                with suppress(Exception):
                    req.release()
    except OSError as e:
        set_output_checkbox_safely(widgets, not checked)
        if e.errno == errno.EBUSY:
            set_status(f'Pin {pin} ({name}) is busy. It is likely claimed by a driver or another process.')
        elif e.errno in (errno.EPERM, errno.EACCES):
            set_status(f'Permission denied writing pin {pin} ({name}).')
        else:
            set_status(f'Pin {pin} ({name}) write failed: {e}')
    except Exception as e:
        set_output_checkbox_safely(widgets, not checked)
        set_status(f'Pin {pin} ({name}) write failed: {e}')

def on_output_change(spec: dict[str, Any], widgets: RowWidgets, event) -> None:
    if suppress_output_callback:
        return
    set_gpio_output(spec, widgets, bool(event.value))

def on_lock_change(spec: dict[str, Any], widgets: RowWidgets, event) -> None:
    if suppress_lock_callback:
        return
    pin = spec['pin']
    name = spec['name']
    want_lock = bool(event.value)
    if spec['line'] is None:
        set_lock_checkbox_safely(widgets, False)
        set_status(f'Pin {pin} ({name}) is not a GPIO line.')
        return
    try:
        if want_lock:
            level = bool(widgets.output_checkbox.value)
            hold_output_level(spec, level)
            sync_value_only(widgets, level)
            set_lock_checkbox_safely(widgets, True)
            set_output_checkbox_safely(widgets, level)
            set_status(f'Pin {pin} ({name}) locked at {"1" if level else "0"}.')
            set_last_read(f'Last write: {now_text()}')
        else:
            release_held_output(pin)
            set_lock_checkbox_safely(widgets, False)
            set_status(f'Pin {pin} ({name}) unlocked.')
            set_last_read(f'Last write: {now_text()}')
    except OSError as e:
        set_lock_checkbox_safely(widgets, not want_lock)
        if e.errno == errno.EBUSY:
            set_status(f'Pin {pin} ({name}) could not be locked because the line is busy.')
        elif e.errno in (errno.EPERM, errno.EACCES):
            set_status(f'Permission denied locking pin {pin} ({name}).')
        else:
            set_status(f'Pin {pin} ({name}) lock operation failed: {e}')
    except Exception as e:
        set_lock_checkbox_safely(widgets, not want_lock)
        set_status(f'Pin {pin} ({name}) lock operation failed: {e}')

def read_all() -> None:
    for spec in LEFT_ROWS + RIGHT_ROWS:
        if spec['line'] is None:
            continue
        widgets = row_widgets[spec['pin']]
        read_gpio_line(spec, widgets)
    set_status('Read-all finished. Some lines may show ? if busy or unavailable.')
    set_last_read(f'Last read: {now_text()}')

def make_value_box(initial: str = '') -> ui.label:
    lbl = ui.label(initial).classes('value-box value-unread')
    if initial == '':
        lbl.text = ''
    return lbl

def bind_hover(row, pin: int) -> None:
    row.on('mouseenter', lambda pin=pin: ui.run_javascript(f'gpio3HighlightPin({pin})'))
    row.on('mouseleave', lambda: ui.run_javascript('gpio3ClearPin()'))

ui.page_title('GPIO-3 Monitor')
with ui.column().classes('gpio3-page w-full gap-0'):
    ui.html('<div class="gpio3-banner">Olimex A20-OLinuXino-MICRO GPIO control</div>')
    with ui.column().classes('sysinfo-block gap-0'):
        ui.label(f'Host: {socket.gethostname()}').classes('sysinfo-line')
        ui.label(f'Kernel: {kernel_text()}').classes('sysinfo-line')
        time_label = ui.label(f'Time: {now_text()}').classes('sysinfo-line')
    with ui.row().classes('main-split'):
        with ui.column().classes('gpio3-panel gap-3'):
            ui.label('GPIO-3').classes('table-title')
            with ui.row().classes('table-toolbar'):
                ui.button('Read all', on_click=read_all).props('outline color=primary')
            with ui.row().classes('w-full no-wrap items-start justify-center gap-4'):
                for side_rows in (LEFT_ROWS, RIGHT_ROWS):
                    with ui.column().classes('gpio3-table gap-0'):
                        with ui.row().classes('gpio3-header gap-0'):
                            ui.html('<div class="gpio3-cell pin">Pin</div>')
                            ui.html('<div class="gpio3-cell">Name</div>')
                            ui.html('<div class="gpio3-cell">Linux</div>')
                            ui.html('<div class="gpio3-cell center">Value</div>')
                            ui.html('<div class="gpio3-cell center">Read</div>')
                            ui.html('<div class="gpio3-cell center">Output</div>')
                            ui.html('<div class="gpio3-cell center">Locked</div>')
                        for spec in side_rows:
                            with ui.element('div').classes('gpio3-row') as row:
                                bind_hover(row, spec['pin'])
                                ui.html(f'<div class="gpio3-cell pin">{spec["pin"]}</div>')
                                name_title = f' title="{spec["note"]}"' if spec['note'] else ''
                                ui.html(f'<div class="gpio3-cell"{name_title}>{spec["name"]}</div>')
                                ui.html(f'<div class="gpio3-cell">{linux_text(spec)}</div>')
                                with ui.element('div').classes('gpio3-cell center'):
                                    value_label = make_value_box('' if spec['line'] is None else '0')
                                    if spec['line'] is None:
                                        value_label.text = ''
                                        value_label.classes(remove='value-unread')
                                with ui.element('div').classes('gpio3-cell center read-btn'):
                                    read_button = ui.button('Read')
                                    if spec['line'] is None:
                                        read_button.disable()
                                with ui.element('div').classes('gpio3-cell out-cell'):
                                    output_checkbox = ui.checkbox(value=False)
                                    if spec['line'] is None:
                                        output_checkbox.disable()
                                with ui.element('div').classes('gpio3-cell lock-cell'):
                                    lock_checkbox = ui.checkbox(value=False)
                                    if spec['line'] is None:
                                        lock_checkbox.disable()
                                widgets = RowWidgets(
                                    spec=spec,
                                    value_label=value_label,
                                    read_button=read_button,
                                    output_checkbox=output_checkbox,
                                    lock_checkbox=lock_checkbox,
                                )
                                row_widgets[spec['pin']] = widgets
                                if spec['line'] is not None:
                                    read_button.on_click(lambda s=spec, w=widgets: read_gpio_line(s, w))
                                    output_checkbox.on_value_change(lambda e, s=spec, w=widgets: on_output_change(s, w, e))
                                    lock_checkbox.on_value_change(lambda e, s=spec, w=widgets: on_lock_change(s, w, e))
            with ui.row().classes('w-full items-center justify-between mt-2'):
                status_label = ui.label('Ready. Locked keeps an output line requested and driven until you untick Locked.').classes('footer-note')
                last_read_label = ui.label('Last read: -').classes('footer-note')
        with ui.column().classes('socket-panel gap-2'):
            ui.label('GPIO-3 physical socket').classes('table-title')
            ui.html(f'<div class="socket-wrap">{make_socket_svg()}</div>')

ui.timer(1.0, update_clock)
ui.run(host='0.0.0.0', port=8080, title='GPIO-3 Monitor', show=False)
