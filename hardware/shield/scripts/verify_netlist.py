import argparse,json,re,sys
from pathlib import Path
import sexpdata
out=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(out.parents[1]/'tools'))
from gaggimate_profile import BoardId,detect_board_body,detect_pins,profile
parser = argparse.ArgumentParser(description='Verify the netlist against the GaggiMate Pro LEGO profile')
parser.add_argument('--check', action='store_true', help='Compare reports without writing them')
args = parser.parse_args()
spec=json.loads((out/'design.json').read_text())
t=sexpdata.loads((out/'gemilaimate-shield.net').read_text())
get=lambda x,k:next((a[1:] for a in x if isinstance(a,list) and str(a[0])==k),[])
netnodes={}; mapping={}
for n in get(t,'nets'):
 name=get(n,'name')[0];nodes=[]
 for a in n:
  if isinstance(a,list) and str(a[0])=='node':
   ref=get(a,'ref')[0];pin=str(get(a,'pin')[0]);nodes.append((ref,pin));mapping[ref+'.'+pin]=name
 netnodes[name]=set(nodes)
expected={}
for c in spec['parts']:
 for pin in c['pins']:
  if pin['net']:expected.setdefault('/'+pin['net'],set()).add((c['ref'],pin['number']))
assert {k:v for k,v in netnodes.items() if not k.startswith('unconnected-')}==expected
assert all(len(v)==1 for k,v in netnodes.items() if k.startswith('unconnected-'))

# Independent comparison against the GaggiMate firmware configuration, rather
# than merely comparing two files generated from the same placement data.
actual=profile('GM_PRO_LEGO')
assert actual['autodetectValue'] == 3
functions={'pumpPin':'PUMP_PWM','pumpSensePin':'PUMP_ZC','valvePin':'VALVE_3V3','heaterPin':'HEATER_3V3','pressureScl':'SCL_3V3','pressureSda':'SDA_3V3','maxSckPin':'TC_SCK','maxCsPin':'TC_CS','maxMisoPin':'TC_DO','brewButtonPin':'BREW','steamButtonPin':'STEAM'}
mcu=next(x for x in spec['parts'] if x['ref']=='U1')
verified={}
for field,nn in functions.items():
 pin=next(x for x in mcu['pins'] if x['net']==nn)
 number=int(pin['name'].replace('GPIO',''))
 assert number==actual[field],(field,number,actual[field])
 verified[field]={'gpio':number,'carrier_pin':'U1.'+pin['number'],'net':nn}
assert all(x['net'] is None for x in mcu['pins'] if x['name'].endswith('_RESERVED'))
detect=detect_pins()
for field,nn in [('DETECT_EN_PIN','DETECT_EN'),('DETECT_VALUE_PIN','BOARD_ID')]:
 pin=next(x for x in mcu['pins'] if x['net']==nn)
 number=int(pin['name'].replace('GPIO',''))
 assert number==detect[field],(field,number,detect[field])
 verified[field]={'gpio':number,'carrier_pin':'U1.'+pin['number'],'net':nn}

# DC and settling analysis: the 30-60k pull values are stress scenarios, not datasheet limits.
import math,itertools
rt,rb=10000,1200
unloaded=[];loaded=[];settled=[]
for supply,top,bottom,cap,pull in itertools.product([3.3*.95,3.3*1.05],[rt*.99,rt*1.01],[rb*.99,rb*1.01],[100e-9*.8,100e-9*1.2],[30000,45000,60000]):
 inf=supply*bottom/(top+bottom);eff=1/(1/bottom+1/pull)
 unloaded.append(inf*1000);loaded.append(supply*eff/(top+eff)*1000)
 tau=1/(1/top+1/bottom)*cap
 settled.append(inf*(1-math.exp(-.010/tau))*1000)
report_values={'top_ohm':rt,'bottom_ohm':rb,'unloaded_mv':[min(unloaded),max(unloaded)],'pulldown_scenario_30k_to_60k_mv':[min(loaded),max(loaded)],'settled_10ms_from_zero_mv':[min(settled),max(settled)]}
# The window comes from the firmware formula, so a changed step or offset fails here.
board_id=BoardId();window=board_id.window(actual['autodetectValue'])
for key in ['unloaded_mv','pulldown_scenario_30k_to_60k_mv','settled_10ms_from_zero_mv']:
 assert all(board_id(x)==actual['autodetectValue'] and window[0]<x<window[1] for x in report_values[key]),(key,report_values[key],window,[board_id(x) for x in report_values[key]])
cpp=detect_board_body()
assert (cpp.index('pinMode(DETECT_VALUE_PIN, INPUT_PULLDOWN)')
        < cpp.index('digitalWrite(DETECT_EN_PIN, HIGH)') < cpp.index('delay(10)')
        < cpp.index('analogReadMilliVolts(DETECT_VALUE_PIN)'))
byref={x['ref']:x for x in spec['parts']}
assert byref['R1']['value'].startswith('10k') and byref['R2']['value'].startswith('1.2k')
assert [x['net'] for x in byref['U3']['pins']]==[None,'ZC_SCHMITT_IN','GND','PUMP_ZC','+3V3']
assert not any(x['ref']=='J11' for x in spec['parts'])
assert spec['size_mm']==[90,75]
# Closed-contact LOW with 1k series and 10k || internal pull-up: safely below 0.25 VDD for the stated stress range.
button_ratio=max(1000*1.01/(1000*1.01+1/(1/(10000*.99)+1/pull)) for pull in [30000,45000,60000])
assert button_ratio<.25
report={'schematic_connectivity_matches_design':True,'connected_nets':len(expected),'firmware_profile':'GaggiMate Pro LEGO (ID 3)','firmware_pin_checks':verified,'gpio35_36_37_unused':True,'divider':report_values,'adc_input_mode':'INPUT_PULLDOWN','adc_settling_ms':10,'board_id_window_mv':window,'button_closed_low_ratio_vdd_worst_scenario':button_ratio,'zc_interface':'SN74LVC1G17DBV at 3V3, 5.5V-tolerant input; no TXS on ZC','mechanical_reference_size_mm':spec['size_mm'],'mechanical_clone_and_mounts_not_verified':True,'electrical_limits':['30-60kohm internal pulls are scenario values, not guaranteed component limits.','ADC error, GPIO source impedance and physical variation still need bench measurement.','ERC does not model module internals or certify mains isolation.','The netlist check does not exercise the physical assembly.']}
for name, data in [('schematic-pad-nets.json', mapping), ('verification.json', report)]:
    path = out / name
    if args.check:
        assert json.loads(path.read_text()) == data, f'{path.name} is stale'
    else:
        path.write_text(json.dumps(data, indent=2))
print('Connectivity and 13 GPIO checks pass; current divider:',report_values)
