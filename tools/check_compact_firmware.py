#!/usr/bin/env python3
"""Compact netlist against the GaggiMate Pro Rev 1.1 profile (ID=4) of the official controller firmware."""
from pathlib import Path
import itertools, json, re, sys
import sexpdata as s

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gaggimate_profile import BoardId, detect_board_body, detect_pins, pin_fields, profile

R = Path(__file__).resolve().parents[1]
H = R / 'hardware/shield-compact'
BOARD_ID = 4
MARGIN_MV = 15
PULLDOWN_OHMS = (30000, 45000, 60000)

# ESP32-S3-WROOM-1 datasheet pin table, written out literally rather than taken from the generator.
WROOM1_GPIO = {4: 4, 5: 5, 6: 6, 7: 7, 8: 15, 9: 16, 10: 17, 11: 18, 12: 8, 13: 19, 14: 20, 15: 3, 16: 46,
               17: 9, 18: 10, 19: 11, 20: 12, 21: 13, 22: 14, 23: 21, 24: 47, 25: 48, 26: 45, 27: 0,
               28: 35, 29: 36, 30: 37, 31: 38, 32: 39, 33: 40, 34: 41, 35: 42, 36: 44, 37: 43, 38: 2, 39: 1}

# Profile field or detection constant -> Compact net.
FUNCTIONS = {
    'heaterPin': 'HEATER', 'altPin': 'ALT', 'pumpPin': 'PUMP_PWM', 'pumpSensePin': 'PUMP_ZC', 'valvePin': 'VALVE',
    'pressureScl': 'SCL_3V3', 'pressureSda': 'SDA_3V3',
    'maxSckPin': 'TC_SCK', 'maxCsPin': 'TC_CS', 'maxMisoPin': 'TC_DO',
    'brewButtonPin': 'BREW', 'steamButtonPin': 'STEAM',
    'scaleClkPin': 'SCALE_CLK', 'scaleDat0Pin': 'SCALE_DAT0', 'scaleDat1Pin': 'SCALE_DAT1',
    'sunriseSclPin': 'ALBA_SCL', 'sunriseSdaPin': 'ALBA_SDA',
    'ext1Pin': 'EXT1', 'ext2Pin': 'EXT2', 'ext3Pin': 'EXT3', 'ext4Pin': 'EXT4', 'ext5Pin': 'EXT5',
}
# GemilaiMate-Firmware only: stock bus and changeover relay, with their J18 contacts.
OPTIONAL = {'stockSdaPin': ('GPIO15', '4'), 'stockSclPin': ('GPIO16', '5'), 'stockRelayPin': ('GPIO5', '3')}
DETECT = {'DETECT_EN_PIN': 'DETECT_EN', 'DETECT_VALUE_PIN': 'BOARD_ID'}


def children(node, key):
    return [x for x in node if isinstance(x, list) and str(x[0]) == key]


def value(node, key):
    return children(node, key)[0][1]


def ohms(text):
    m = re.fullmatch(r'([\d.]+)([RkM]?)\s+(\d+(?:\.\d+)?)%', text)
    return float(m[1]) * {'': 1, 'R': 1, 'k': 1e3, 'M': 1e6}[m[2]], float(m[3]) / 100


def main():
    netlist = s.loads((H / 'gemilaimate-compact.net').read_text())
    gpio_of_net = {}
    j18_nets = {}
    for net in children(netlist, 'nets')[0][1:]:
        net_name = str(value(net, 'name')).lstrip('/')
        for node in children(net, 'node'):
            ref, pin = str(value(node, 'ref')), str(value(node, 'pin'))
            if ref == 'U1' and int(pin) in WROOM1_GPIO:
                gpio_of_net.setdefault(net_name, set()).add(WROOM1_GPIO[int(pin)])
            if ref == 'J18':
                j18_nets[pin] = net_name
    design = json.loads((H / 'design.json').read_text())
    parts = {c['ref']: c for c in design['parts']}
    for pin in parts['U1']['pins']:
        if int(pin['number']) in WROOM1_GPIO:
            assert pin['name'] == f'GPIO{WROOM1_GPIO[int(pin["number"])]}', ('WROOM-1 pin table', pin)

    config = profile('GM_PRO_REV_11')
    assert config['autodetectValue'] == BOARD_ID, config['autodetectValue']
    assigned = pin_fields(config)
    known = {**FUNCTIONS, **{field: net for field, (net, _) in OPTIONAL.items()}}
    assert set(FUNCTIONS) <= set(assigned) <= set(known), (
        'profile pin fields changed', sorted(set(FUNCTIONS) - set(assigned)), sorted(set(assigned) - set(known)))
    for field in assigned.keys() & OPTIONAL.keys():
        net, j18_pin = OPTIONAL[field]
        assert j18_nets.get(j18_pin) == net, (field, f'J18.{j18_pin}', net, j18_nets.get(j18_pin))
    wanted = {**{known[k]: v for k, v in assigned.items()}, **{DETECT[k]: v for k, v in detect_pins().items()}}
    for net, gpio in wanted.items():
        assert gpio_of_net.get(net) == {gpio}, (net, 'firmware GPIO', gpio, 'netlist GPIO', gpio_of_net.get(net))

    body = detect_board_body()
    assert (body.index('pinMode(DETECT_VALUE_PIN, INPUT_PULLDOWN)') < body.index('digitalWrite(DETECT_EN_PIN, HIGH)')
            < body.index('delay(10)') < body.index('analogReadMilliVolts(DETECT_VALUE_PIN)'))
    board_id = BoardId()
    low, high = board_id.window(BOARD_ID)
    (top, top_tol), (bottom, bottom_tol) = ohms(parts['R_ID_TOP']['value']), ohms(parts['R_ID_LOW']['value'])
    corners = list(itertools.product([3.3 * .95, 3.3 * 1.05], [top * (1 - top_tol), top * (1 + top_tol)],
                                     [bottom * (1 - bottom_tol), bottom * (1 + bottom_tol)]))
    unloaded = [1000 * v * b / (t + b) for v, t, b in corners]
    # detectBoard() sets INPUT_PULLDOWN before the read. If the pull stays on during the ADC sample, it sits in
    # parallel with the low resistor; 30-60 kOhm are stress values, as for carrier/shield, not datasheet limits.
    pulldown = [1000 * v * e / (t + e) for (v, t, b), pull in itertools.product(corners, PULLDOWN_OHMS)
                for e in [1 / (1 / b + 1 / pull)]]
    for name, values in (('unloaded', unloaded), ('INPUT_PULLDOWN', pulldown)):
        ids = sorted({board_id(mv) for mv in values})
        assert ids == [BOARD_ID], (name, 'divider reads as', ids, min(values), max(values))
    # Vout = Vhigh/(1 + R7/R8 + R7/Rpull). The maximum follows the selection
    # boundary, not a corner of the original tolerance rectangle. The minimum
    # still occurs at maximum R7, minimum R8 and the strongest pull-down.
    ratio = json.loads((H / 'revision.json').read_text())['id_pair_min_ratio']
    top_max = top * (1 + top_tol)
    assert top / bottom < ratio <= top_max / (bottom * (1 - bottom_tol)), 'Invalid pair selection'
    selected_max = 1000 * 3.3 * 1.05 / (1 + ratio)
    selected_min = min(pulldown)
    assert low + MARGIN_MV < selected_min < selected_max < high - MARGIN_MV, (low, high, selected_min, selected_max)
    print(f'PASS compact firmware profile: {len(wanted)} GPIO match GM_PRO_REV_11, ID={BOARD_ID} '
          f'(window {low}-{high} mV), selected R7/R8 >= {ratio}, including 30-60 kOhm stress: '
          f'{selected_min:.2f}-{selected_max:.2f} mV')
    print(f'REQUIRED before placement: measure each pair. Unselected parts reach {max(unloaded):.2f} mV '
          f'and do not guarantee the {MARGIN_MV} mV margin.')


if __name__ == '__main__':
    main()
