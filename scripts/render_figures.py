"""Regenerates the prototype overview SVG from the saved CSV tables only.

No notebook is executed and no ratio is recalculated. Panel A plots the saved
shell-3 mean intensity profiles of FDI 11; panel B plots the saved
millimetre-based crown-root ratios of all sixteen teeth. The output is
deterministic: the same CSVs always give the same bytes.

Usage:
    python scripts/render_figures.py
"""

import csv
import pathlib
import re

_RESULTS = pathlib.Path(__file__).resolve().parents[1] / 'results'
_OUT = _RESULTS / 'figures' / 'prototype-overview.svg'
_TEAL, _ORANGE = '#168B8A', '#D17845'
_GRID = 'stroke="#D5DEE5" stroke-opacity=".55"'

# Panel A geometry (pixels) and data range (mean shell intensity).
_A_LEFT, _A_RIGHT, _TOP, _BOTTOM = 75, 605, 155, 475
_HU_MIN, _HU_MAX = 100, 2050
_HU_TICKS = range(250, 2001, 250)
_Z_TICKS = range(0, 21, 5)
# Panel B geometry (pixels) and ratio axis.
_B_LEFT, _B_RIGHT = 735, 1125
_RATIO_MAX = 4
_FIRST_ROW, _LAST_ROW = 169, 461

_HEADER = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="600" \
viewBox="0 0 1200 600">
<style>
text{font-family:Arial,Helvetica,sans-serif;fill:#17324D} .tick{font-size:15px} \
.small{font-size:14px;fill:#586777}
.axis{stroke:#111;stroke-width:1.2}.title{font-size:29px;font-weight:700}\
.subtitle{font-size:18px;fill:#586777}
.panel{font-size:17px;font-weight:700}.label{font-size:16px}
</style>
<rect width="100%" height="100%" fill="white"/>
<text x="75" y="45" class="title">Exploring crown–root transition from tooth \
intensity profiles</text>
<text x="75" y="76" class="subtitle">Exploratory prototype • shell-intensity \
profiles and saved crown–root ratios in two cases</text>
<text x="75" y="128" class="panel">A  Example shell-intensity profile · \
FDI 11</text>"""

_PANEL_A_LABELS = """<text x="593" y="178" text-anchor="end" class="small">\
3-voxel shell • profiles zero-shifted independently</text>
<text x="340" y="527" text-anchor="middle" class="label">Saved z_mm offset \
(zero-shifted)</text>
<text x="24" y="315" text-anchor="middle" class="label" \
transform="rotate(-90 24 315)">Mean shell intensity</text>
<line x1="495" y1="427" x2="530" y2="427" stroke="#168B8A" stroke-width="3"/>\
<text x="540" y="432" class="small">Person1</text>
<line x1="495" y1="451" x2="530" y2="451" stroke="#D17845" stroke-width="3"/>\
<text x="540" y="456" class="small">Person2</text>
<text x="735" y="128" class="panel">B  Sixteen teeth per case</text>"""

_FOOTER = """<text x="930" y="527" text-anchor="middle" class="label">\
Exploratory crown–root ratio</text>
<text x="677" y="315" text-anchor="middle" class="label" \
transform="rotate(-90 677 315)">FDI tooth number</text>
<circle cx="940" cy="545" r="5.5" fill="#168B8A"/><text x="957" y="550" \
class="small">Person1</text>
<rect x="1035" y="540" width="10" height="10" rx="1" fill="#D17845"/>\
<text x="1052" y="550" class="small">Person2</text>
<text x="75" y="582" class="small">Sources: selected shell-3 intensity CSVs \
and published ratio tables. All 16 teeth shown; cases are not paired; no CEJ \
recalculation.</text>
</svg>"""


def _read_rows(name):
    """Returns the rows of a saved CSV as dictionaries."""
    with (_RESULTS / name).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def _profile(name):
    """Returns zero-shifted z offsets and mean intensities of one profile."""
    rows = _read_rows(name)
    z_values = [float(row['z_mm']) for row in rows]
    offsets = [z - z_values[0] for z in z_values]
    return offsets, [float(row['mean_HU']) for row in rows]


def _num(value):
    """Formats a coordinate: integral values without a decimal point."""
    return str(int(value)) if value == int(value) else repr(value)


def _hu_to_y(value):
    fraction = (value - _HU_MIN) / (_HU_MAX - _HU_MIN)
    return _BOTTOM - fraction * (_BOTTOM - _TOP)


def _panel_a(profiles):
    """Returns the grid, tick and profile lines of panel A."""
    z_max = max(offsets[-1] for offsets, _ in profiles)

    def z_to_x(z):
        return _A_LEFT + z / z_max * (_A_RIGHT - _A_LEFT)

    grid = ''.join(
        f'<line x1="{_A_LEFT}" y1="{_num(_hu_to_y(tick))}" x2="{_A_RIGHT}" '
        f'y2="{_num(_hu_to_y(tick))}" {_GRID}/>' for tick in _HU_TICKS)
    grid += (f'<line x1="{_A_LEFT}" y1="{_TOP}" x2="{_A_LEFT}" y2="{_BOTTOM}" '
             f'class="axis"/><line x1="{_A_LEFT}" y1="{_BOTTOM}" '
             f'x2="{_A_RIGHT}" y2="{_BOTTOM}" class="axis"/>')
    ticks = ''.join(
        f'<text x="63" y="{_num(_hu_to_y(tick) + 4)}" text-anchor="end" '
        f'class="tick">{tick}</text>' for tick in _HU_TICKS)
    ticks += ''.join(
        f'<text x="{_num(z_to_x(tick))}" y="499" text-anchor="middle" '
        f'class="tick">{tick}</text>' for tick in _Z_TICKS)
    lines = [grid, ticks]
    for (offsets, values), colour in zip(profiles, (_TEAL, _ORANGE)):
        points = ' '.join(
            f'{z_to_x(z):.1f},{_hu_to_y(v):.1f}'
            for z, v in zip(offsets, values))
        lines.append(f'<polyline points="{points}" fill="none" '
                     f'stroke="{colour}" stroke-width="3"/>')
    return lines


def _panel_b(person1, person2):
    """Returns the grid, ticks and per-tooth markers of panel B."""

    def ratio_to_x(ratio):
        return _B_LEFT + ratio / _RATIO_MAX * (_B_RIGHT - _B_LEFT)

    halves = [step / 2 for step in range(2 * _RATIO_MAX + 1)]
    grid = ''.join(
        f'<line x1="{_num(ratio_to_x(half))}" y1="{_TOP}" '
        f'x2="{_num(ratio_to_x(half))}" y2="{_BOTTOM}" {_GRID}/>'
        for half in halves)
    grid += (f'<line x1="{_B_LEFT}" y1="{_TOP}" x2="{_B_LEFT}" y2="{_BOTTOM}" '
             f'class="axis"/><line x1="{_B_LEFT}" y1="{_BOTTOM}" '
             f'x2="{_B_RIGHT}" y2="{_BOTTOM}" class="axis"/>')
    marks = ''.join(
        f'<text x="{_num(ratio_to_x(half))}" y="499" text-anchor="middle" '
        f'class="tick">{half:.1f}</text>' for half in halves)
    lookup = {row['filename']: float(row['crown_root_ratio_mm'])
              for row in person2}
    step = (_LAST_ROW - _FIRST_ROW) / (len(person1) - 1)
    for index, row in enumerate(person1):
        y = _FIRST_ROW + index * step
        tooth = re.search(r'fdi(\d+)', row['filename'])[1]
        first = ratio_to_x(float(row['crown_root_ratio_mm']))
        second = ratio_to_x(lookup[row['filename']])
        marks += (f'<text x="721" y="{_num(y + 4)}" text-anchor="end" '
                  f'class="tick">{tooth}</text>'
                  f'<circle cx="{_num(first)}" cy="{_num(y)}" r="5.5" '
                  f'fill="{_TEAL}"/>'
                  f'<rect x="{_num(second - 5)}" y="{_num(y - 5)}" '
                  f'width="10" height="10" '
                  f'rx="1" fill="{_ORANGE}"/>')
    return [grid, marks]


def render():
    """Returns the overview SVG text built from the saved CSVs."""
    profiles = [_profile('profiles/person1_fdi11_shell3.csv'),
                _profile('profiles/person2_fdi11_shell3.csv')]
    parts = [_HEADER, *_panel_a(profiles), _PANEL_A_LABELS,
             *_panel_b(_read_rows('ratios_person1.csv'),
                       _read_rows('ratios_person2.csv')),
             _FOOTER]
    return '\n'.join(parts)


def main():
    _OUT.write_text(render(), encoding='utf-8')


if __name__ == '__main__':
    main()
