"""Board profiles and board-ID detection read from the GaggiMate controller sources.

The boards run the official GaggiMate controller firmware. CI points
GEMILAIMATE_FIRMWARE at the official release sources; locally the sibling
GemilaiMate-Firmware checkout is used; its Pro Rev 1.1 profile adds the stock-board I2C pins on J18.
"""
from pathlib import Path
import math, os, re

R = Path(__file__).resolve().parents[1]


def sources():
    root = Path(os.environ.get('GEMILAIMATE_FIRMWARE', str(R.parent / 'GemilaiMate-Firmware')))
    path = root / 'lib/GaggiMateController/src'
    assert path.is_dir(), f'GaggiMate controller sources not found at {path}; set GEMILAIMATE_FIRMWARE'
    return path


def profile(name):
    """Integer fields of one ControllerConfig in ControllerConfig.h."""
    text = (sources() / 'ControllerConfig.h').read_text()
    block = text.split(f'const ControllerConfig {name} =', 1)[1].split('const ControllerConfig', 1)[0]
    return {k: int(v) for k, v in re.findall(r'\.(\w+)\s*=\s*(\d+)', block)}


def pin_fields(config):
    """GPIO assignments of a profile; zero means the profile leaves the function unconnected."""
    return {k: v for k, v in config.items() if v and (k.endswith('Pin') or k in ('pressureScl', 'pressureSda'))}


def detect_pins():
    header = (sources() / 'GaggiMateController.h').read_text()
    return {k: int(re.search(rf'constexpr int {k}\s*=\s*(\d+)', header).group(1))
            for k in ('DETECT_EN_PIN', 'DETECT_VALUE_PIN')}


def detect_board_body():
    cpp = (sources() / 'GaggiMateController.cpp').read_text()
    return cpp.split('void GaggiMateController::detectBoard()', 1)[1].split('\nvoid ', 1)[0]


class BoardId:
    """detectBoard(): boardId = round(millivolts / STEP - OFFSET), C round() halves away from zero."""

    def __init__(self):
        m = re.search(r'int boardId = round\(\(\(float\)\s*millivolts\)\s*/\s*([\d.]+)f?\s*-\s*([\d.]+)f?\);',
                      detect_board_body())
        assert m, 'board ID formula in detectBoard() changed: review the divider windows of every board'
        self.step, self.offset = float(m[1]), float(m[2])

    def __call__(self, millivolts):
        x = millivolts / self.step - self.offset
        return int(math.copysign(math.floor(abs(x) + .5), x))

    def window(self, board_id):
        """Half-open millivolt range [low, high) that the firmware maps to board_id."""
        low, high = ((board_id + d + self.offset) * self.step for d in (-.5, .5))
        return [int(v) if v == int(v) else v for v in (low, high)]
