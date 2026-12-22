"""Writes the net constraint tables of Artix7_DAQ from the compiled netlist and the parts list.
Every net must be hit by exactly one rule, otherwise the script stops."""
import csv, re, os
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..', '..', 'docs', 'layout')
nets = {}
for l in open(os.path.join(S, 'netlist.txt'), encoding='utf8'):
    if l.strip():
        n, p = l.rstrip('\n').split(': ', 1); nets[n] = p.split()
comp = {}
for l in list(open(os.path.join(S, 'components.txt'), encoding='utf8'))[1:]:
    f = [x.strip() for x in l.rstrip('\n').split(' | ')]
    comp[f[0]] = dict(value=f[1], fitting=f[5], fp=f[6])
rows = {}
def put(names, cls, iface, imp='', pair='', group='', topo='', cur='', sens='neutral', ends='', src='', note=''):
    for n in ([names] if isinstance(names, str) else names):
        if n not in nets: raise SystemExit('unknown net ' + n)
        if n in rows: raise SystemExit('net ruled twice ' + n)
        rows[n] = {'net': n, 'class': cls, 'interface': iface, 'impedance_ohm': imp, 'diff_pair': pair, 'length_group': group,
                   'topology': topo, 'current_class': cur, 'sensitivity': sens, 'pins': ' '.join(nets[n]),
                   'longest_expected_endpoints': ends or ends_of(n), 'source': src, 'note': note}
ANCH = ('U301', 'U401', 'U501', 'U701', 'U201', 'U402', 'J', 'U', 'Y', 'SW', 'L', 'D', 'R', 'FB', 'C', 'TP')
def rank(pin):
    r = pin.split('.')[0]
    for i, a in enumerate(ANCH):
        if r == a or (len(a) < 4 and re.fullmatch(a + r'\d+', r)): return i
    return 99
def ends_of(n):
    p = sorted(nets[n], key=rank)
    if len(p) == 1: return p[0]
    first = p[0]; other = [q for q in p if q.split('.')[0] != first.split('.')[0]]
    return first + ' > ' + (other[0] if other else p[1])
def pin(n, ref):
    q = [p for p in nets[n] if p.split('.')[0] == ref]
    if len(q) != 1: raise SystemExit(f'{n}: {ref} has pins {q}')
    return q[0]
def path(n, *refs): return ' > '.join(pin(n, r) for r in refs)

ARCH = 'docs/Artix7_DAQ_Architecture.md, Stackup'
PT = 'docs/power_tree.md'
SP = 'docs/sheet_specs/'
UG = 'UG586 v4.2 PDF p.'

# ---------------------------------------------------------------- pairs and chains
pairs = []
def pair(name, p, n, imp, chain='', order='', jp='', jn='', across='', note='', src=''):
    pairs.append(dict(pair=name, positive_net=p, negative_net=n, impedance_ohm=imp, chain=chain, chain_order=order,
                      joins_next_P=jp, joins_next_N=jn, parts_across=across, note=note, source=src))
def pol(n):
    for q in pairs:
        if q['positive_net'] == n: return q['pair'] + ' P'
        if q['negative_net'] == n: return q['pair'] + ' N'
    return ''
SWAP = {'ADC_DA0', 'ADC_DA2', 'ADC_DA4', 'ADC_DA6', 'ADC_DA8', 'ADC_DA12'}
LV = ARCH + ' and SBAS533E 9.2.2.3 (PDF p.82)'
for ch in 'AB':
    for b in (0, 2, 4, 6, 8, 10, 12):
        nm = f'ADC_D{ch}{b}'; t = []
        if nm in SWAP: t.append('The legs must cross once at the breakout (03_FPGA_Banks.md, layout notes)')
        if b == 0: t.append('On an ADS4225 the ADC pins of this pair are NC')
        pair(nm, nm + '_P', nm + '_N', 100, src=LV, note='. '.join(t))
pair('ADC_CLKOUT', 'ADC_CLKOUT_P', 'ADC_CLKOUT_N', 100, note='Reference pair of group ADC_LVDS', src=LV)
L6 = SP + '06_Clocking.md, layout notes. '
pair('ADC_CLK_OSC', 'ADC_CLK_OSC_P', 'ADC_CLK_OSC_N', 100, 'ADC_CLK_CHAIN', 1, 'C603', 'C604', 'R601',
     'Long section. The name changes at C603 and C604, which sit at U501 together with R601', L6 + 'SBAS533E Figure 8-11 (PDF p.55)')
pair('ADC_CLK', 'ADC_CLK_P', 'ADC_CLK_N', 100, 'ADC_CLK_CHAIN', 2, note='Short section from the capacitors to U501 pins 25 and 26',
     src=L6 + 'SBAS533E Figure 8-11 (PDF p.55)')
pair('SYSCLK_OSC', 'SYSCLK_OSC_P', 'SYSCLK_OSC_N', 100, 'SYSCLK_CHAIN', 1, 'C607', 'C608', 'R607',
     'Long section. The name changes at C607 and C608, which sit at the U301 balls. R607 is not fitted, an empty position at Y602', L6 + 'UG586 v4.2 Figure 65 (p.189)')
pair('SYSCLK', 'SYSCLK_P', 'SYSCLK_N', 100, 'SYSCLK_CHAIN', 2, across='R602',
     note='Short section. R602 nearest the balls, bias parts R603 to R606 hang on the two nets', src=L6 + 'UG586 v4.2 Figure 65 (p.189)')
for b in '01':
    pair('DDR_DQS' + b, f'DDR_DQS{b}_P', f'DDR_DQS{b}_N', 100, note='Reference pair of group DDR_BYTE' + b,
         src=UG + '175 (100 ohm acceptable below 1,333 Mb/s, 80 ohm at and above). 04_DDR3L.md, layout notes')
pair('DDR_CK', 'DDR_CK_P', 'DDR_CK_N', 100, note='Fly by. Runs on past U401 to R425 and R426, which meet at DDR_CK_TT and C418',
     src=UG + '175 and 176 (Figure 64). 04_DDR3L.md, layout notes')
for i in range(4):
    pair(f'ETH_MDI{i}', f'ETH_MDI{i}_P', f'ETH_MDI{i}_N', 100, src=ARCH + '. 07_Ethernet.md, layout notes',
         note='J701 pads 4 and 7, with pads 5 and 6 of pair ETH_MDI2 between them' if i == 1 else '')
pair('USB_D', 'USB_DP', 'USB_DN', 90, note='Suffix is P and N without an underscore. J101 has two contacts per line (A6 and B6, A7 and B7) that must be joined on the board. U204 hangs on the pair next to J101',
     src=SP + '02_Config_JTAG_USB.md, layout notes. The stackup section of the architecture doc does not list 90 ohm')
AFE = SP + '05_ADC_AFE.md, layout notes'
CHAN = (('CH1', 'A', ('R506', 'L501', 'R509'), ('R507', 'L502', 'R510'), 'C501', 'R508'),
        ('CH2', 'B', ('R526', 'L503', 'R529'), ('R527', 'L504', 'R530'), 'C521', 'R528'))
for c, ch, sp, sn, cx, rx in CHAN:
    K = c + '_FILTER'; LF = 'Lumped filter, no impedance target. Suffix without underscore'
    pair(c + '_OUT', c + '_OUTP', c + '_OUTN', '', K, 1, sp[0], sn[0], note=LF, src=AFE)
    pair(c + '_F1', c + '_F1P', c + '_F1N', '', K, 2, sp[1], sn[1], cx, LF, AFE)
    pair(c + '_F2', c + '_F2P', c + '_F2N', '', K, 3, sp[2], sn[2], rx, LF + '. Shunt capacitors go to GND on each leg', AFE)
    pair('ADC_IN_' + ch, 'ADC_INP_' + ch, 'ADC_INM_' + ch, '', K, 4, note='The negative net is named INM and the polarity letter sits before the channel, so no suffix rule finds this pair',
         src=AFE + '. SBAS533E 9.4.1.4 (PDF p.85)')

# ---------------------------------------------------------------- no connects
nc = [n for n in nets if n.startswith('Net')]
for n in nc:
    if len(nets[n]) != 1: raise SystemExit('Net* net with more than one pin: ' + n)
put(nc, 'NC', 'none', topo='local', src='compiled netlist, one pin only. docs/design_log.md, Phase 4 result', note='Single pin no connect. No copper besides the pad')

# ---------------------------------------------------------------- power
put('GND', 'GND', 'ground', topo='plane', cur='ground, 3.0 A return', ends='U301 balls and U101 to U104 pads > J101.A1 J101.A12 J101.B1 J101.B12',
    src=PT + ' section 1 (the VBUS budget returns here). SBAS533E 9.4.1.1 (PDF p.85), one plane is enough')
H, L = 'high, ', 'low, '
S1 = PT + ' section 1'
put('VBUS', 'PWR_HIGH', 'input supply', topo='plane', cur=H + '3.0 A', ends='J101.A4 J101.A9 J101.B4 J101.B9 > U100.5', src=S1 + ' and 1A', note='Total capacitance on this net must stay under 10 uF (Type-C R2.5 Table 4-3)')
put('+5V0', 'PWR_HIGH', 'supply', topo='plane', cur=H + '3.0 A', sens='noisy', ends='U100.6 > U104.11', src=PT + ' sections 1, 1A and 8',
    note='UNSURE. The table gives no number and points to section 8. The eFuse is in series, so the VBUS budget of 3.0 A applies. Section 8 works out to about 2.3 A at 5 V and 88 percent efficiency. Pulsed input current of four bucks')
put('+1V0', 'PWR_HIGH', 'supply', topo='plane', cur=H + '1.5 A', ends='L101.2 > U301.L8', src=S1 + ' and 8')
put('+3V3', 'PWR_HIGH', 'supply', topo='plane', cur=H + '1.85 A', ends='L104.2 > J301.19', src=S1 + ' and 8', note='Includes 0.5 A for J301 pins 1 and 19')
put('+1V35', 'PWR_HIGH', 'supply', topo='plane', cur=H + '1.15 A', ends='L103.2 > U401.R9', src=S1 + ' and 8', note='Includes 0.5 A into U402.2')
put('VTT_DDR', 'PWR_HIGH', 'supply', topo='plane', cur=H + '0.5 A sink or source', sens='noisy', ends='U402.3 > R424.2', src=S1 + ' and 4. ' + UG + '175', note='Surface island at R401 to R424, not a board wide plane')
put('+1V8', 'PWR_LOW', 'supply', topo='plane', cur=L + '0.33 A', ends='L102.2 > U301.L10', src=S1 + ' and 8')
put('+2V5', 'PWR_LOW', 'supply', topo='plane', cur=L + '0.1 A', ends='U107.5 > U301.H15', src=S1)
put('+1V8_AVDD', 'PWR_LOW', 'analog supply', topo='plane', cur=L + '0.13 A', sens='sensitive', ends='U105.5 > U501.16', src=S1 + '. SBAS533E 9.3.1 (PDF p.84)')
put('+1V8_DRVDD', 'PWR_LOW', 'supply', topo='plane', cur=L + '0.12 A', sens='noisy', ends='U108.5 > U501.1', src=S1, note='ADC output driver supply, keep it out of the analog area')
put('+3V3_ANA', 'PWR_LOW', 'analog supply', topo='plane', cur=L + '0.1 A', sens='sensitive', ends='U106.5 > U503.5', src=S1 + ' and 5')
for c, u, a in (('CH1', 'U504', 'U502'), ('CH2', 'U505', 'U503')):
    put('-0V23_' + c, 'PWR_LOW', 'analog supply', topo='local', cur=L + '0.014 A', sens='sensitive', ends=f'{u}.6 > {a}.13', src=S1 + ' and 5. SNVS420D 10.1 (PDF p.19)')
put('+1V8_VCCADC', 'PWR_LOW', 'analog supply', topo='local', cur=L + '0.025 A', sens='sensitive', ends='FB102.2 > U301.G8', src=PT + ' sections 6 and 8 (25 mA maximum, DS181)', note='Section 1 of the same file says a few mA, section 8 says 25 mA maximum. The larger number is used')
put('GNDADC', 'PWR_LOW', 'analog ground', topo='local', cur=L + '0.025 A', sens='sensitive', ends='U301.G7 > FB103.2', src=PT + ' section 6. 02_Config_JTAG_USB.md, layout notes (UG480 pp.64 and 68)', note='Return of +1V8_VCCADC. Never merge it with GND, FB103 is the only link')
put('+1V0_PHY', 'PWR_LOW', 'supply', topo='plane', cur=L + '0.33 A computed bound', ends='L701.2 > U701.38', src=PT + ' section 5A',
    note='UNSURE. No budget in section 1. Section 5A quotes 101 mA into the regulator from 3.3 V, which is at most 0.33 A at 1.0 V. The inductor rating asked for is 600 mA')
put('FT_VCORE', 'PWR_LOW', 'supply', topo='local', cur=L + '0.07 A', ends='U201.49 > U201.12', src=PT + ' section 8 (FT2232H Table 5.2)', note='1.8 V made inside U201, pins 12, 37 and 64 lie on three sides of the package')
put(['FT_VPHY', 'FT_VPLL'], 'PWR_LOW', 'supply', topo='local', cur=L + '0.06 A for both', sens='sensitive', src=PT + ' section 8 (FT2232H Table 5.4). 02_Config_JTAG_USB.md, FT2232H supplies')
LAY130 = 'SLVSAG7F 11.1 (PDF p.28)'
for r, u, l, pk in (('1V0', 'U101', 'L101', '1.92'), ('1V8', 'U102', 'L102', '0.56'), ('1V35', 'U103', 'L103', '1.52'), ('3V3', 'U104', 'L104', '2.40')):
    put('SW_' + r, 'SW_NODE', 'buck switch node', topo='local', cur=f'switch, {pk} A peak', sens='noisy', ends=f'{u}.1 > {l}.1', src=PT + ' section 2, last column. ' + LAY130)
    put('FB_' + r, 'QUIET', 'buck feedback', topo='local', sens='sensitive', src=LAY130 + ', FB and VOS short and away from SW')
    put('SS_' + r, 'QUIET', 'buck soft start', topo='local', sens='sensitive', src=LAY130)
put('PHY_REG_OUT', 'SW_NODE', 'PHY regulator switch node', topo='local', cur='switch, no load figure, inductor rated at least 0.6 A', sens='noisy', ends='U701.30 > L701.1',
    src=PT + ' section 5A. 07_Ethernet.md, layout notes (wider than 60 mil, no vias, L701 within 200 mil)')
for c, u in (('CH1', 'U504'), ('CH2', 'U505')):
    put([c + '_CFP', c + '_CFN'], 'SW_NODE', 'charge pump', topo='local', cur='switch, output 0.014 A', sens='noisy', src='SNVS420D 10.1 (PDF p.19). 05_ADC_AFE.md, layout notes', note='Two ends of the flying capacitor, not a differential pair in spite of the names')
    put(c + '_CRES', 'SW_NODE', 'charge pump', topo='local', cur='switch, output 0.014 A', sens='noisy', src='SNVS420D 10.1 (PDF p.19). 05_ADC_AFE.md, layout notes', note='UNSURE. DC reservoir with pump ripple, put with the pump because the same short trace rule covers it')

# ---------------------------------------------------------------- quiet local nets
EF = 'SLVSFC9C 8.4.1 (PDF p.62 and p.63). 01_Power.md'
put('ILM', 'QUIET', 'eFuse setting', topo='local', sens='sensitive', src=EF, note='Under 50 pF of parasitic capacitance')
put(['ITIMER', 'DVDT', 'OVLO', 'PGTH', 'EN_EFUSE'], 'QUIET', 'eFuse setting', topo='local', sens='sensitive', src=EF)
put('CT_3V3', 'QUIET', 'supervisor delay', topo='local', sens='sensitive', src=SP + '01_Power.md, +3V3 restart delay (220 nA into the pin)')
put('VTT_REFIN', 'QUIET', 'DDR reference', topo='local', sens='sensitive', src=PT + ' section 4')
put('VTT_SNS', 'QUIET', 'VTT sense', topo='point to point', sens='sensitive', ends='R432.1 > U402.5', src='SLUS812E 7.5.1 (PDF p.26). 04_DDR3L.md, layout notes', note='Own track from the island. R432 is 0 ohm and splits it from VTT_DDR')
put('VREF_DDR', 'QUIET', 'DDR reference', topo='star', cur=L + '0.01 A limit', sens='sensitive', ends='U402.6 > U301.N4', src=UG + '173 (more than minimum spacing). ' + PT + ' sections 1 and 4. UG483 p.36', note='A rail by name, a reference by use. Total capacitance under 0.47 uF')
put('DDR_ZQ', 'QUIET', 'DDR calibration', topo='local', sens='sensitive', src=SP + '04_DDR3L.md, ZQ (Micron Rev. P p.21)')
put('FT_REF', 'QUIET', 'USB PHY reference', topo='local', sens='sensitive', src=SP + '02_Config_JTAG_USB.md, control pins (FT_000061 4.2, p.27)')
put('PHY_RSET', 'QUIET', 'PHY reference', topo='local', sens='sensitive', src=SP + '07_Ethernet.md, reference resistor')
put(['FT_OSCI', 'FT_OSCO'], 'QUIET', 'crystal 12 MHz', topo='local', sens='sensitive', src=SP + '02_Config_JTAG_USB.md, layout notes', note='Also radiates. No other signal under the crystal')
put(['PHY_XTAL_IN', 'PHY_XTAL_OUT', 'XTAL_OUT_Y701'], 'QUIET', 'crystal 25 MHz', topo='local', sens='sensitive', src=SP + '07_Ethernet.md, layout notes', note='Also radiates. R722 (0 ohm) splits PHY_XTAL_OUT at U701.37 from XTAL_OUT_Y701 at the crystal')
put('VCCADC_DAMP', 'QUIET', 'VCCADC filter damping', topo='local', src=PT + ' section 6', note='Node between R161 and C161. No DC current')

# ---------------------------------------------------------------- DDR3L
D3 = '04_DDR3L.md, layout notes'
for b, lo in ((0, 0), (1, 8)):
    for n in [f'DDR_DQ{i}' for i in range(lo, lo + 8)] + [f'DDR_DM{b}']:
        put(n, 'DDR_DQ', 'DDR3L', 50, '', f'DDR_BYTE{b}', 'point to point', sens='noisy', ends=path(n, 'U301', 'U401'), src=UG + '172, 175, 178 and 642. ' + D3)
    for n in (f'DDR_DQS{b}_P', f'DDR_DQS{b}_N'):
        put(n, 'DDR_DIFF', 'DDR3L', 100, pol(n), f'DDR_BYTE{b}; DDR_CK_TO_DQS', 'point to point', sens='noisy', ends=path(n, 'U301', 'U401'), src=UG + '175, 178 and 642. ' + D3)
CA = [f'DDR_A{i}' for i in range(15)] + ['DDR_BA0', 'DDR_BA1', 'DDR_BA2', 'DDR_RAS_N', 'DDR_CAS_N', 'DDR_WE_N', 'DDR_CS_N', 'DDR_CKE', 'DDR_ODT']
TAIL = 'Match U301 to U401 only, the tail to the resistor is extra'
RTT = {}
for n in CA:
    RTT[n] = [p for p in nets[n] if p.startswith('R4')][0].split('.')[0]
    put(n, 'DDR_CA', 'DDR3L', 50, '', 'DDR_CA', 'fly by', sens='noisy', ends=path(n, 'U301', 'U401', RTT[n]), src=UG + '172, 175, 177 and 178. ' + D3, note=TAIL)
for n, r in (('DDR_CK_P', 'R425'), ('DDR_CK_N', 'R426')):
    put(n, 'DDR_DIFF', 'DDR3L', 100, pol(n), 'DDR_CA; DDR_CK_TO_DQS', 'fly by', sens='noisy', ends=path(n, 'U301', 'U401', r), src=UG + '172, 175, 176 and 178. ' + D3, note=TAIL)
put('DDR_CK_TT', 'DDR_CA', 'DDR3L', topo='local', ends='R425.2 > R426.2', src=UG + '176 (Figure 64). ' + D3, note='Middle of the CK termination. C418 ties it to +1V35, not to GND')
put('DDR_RESET_N', 'DDR_CA', 'DDR3L', topo='point to point', ends=path('DDR_RESET_N', 'U301', 'U401'), src=UG + '177 (not terminated, 4.7 k to GND)', note='No length rule and no impedance in UG586. The _N is active low, not a pair half')

# ---------------------------------------------------------------- ADC digital, clocks
for q in pairs:
    if q['pair'].startswith(('ADC_DA', 'ADC_DB')) or q['pair'] == 'ADC_CLKOUT':
        for n in (q['positive_net'], q['negative_net']):
            put(n, 'ADC_LVDS', 'ADC data LVDS', 100, pol(n), 'ADC_LVDS', 'point to point', sens='noisy', ends=path(n, 'U501', 'U301'),
                src=ARCH + '. SBAS533E PDF p.65 (match data and clock) and Table 7-1 (p.20)', note=q['note'])
LONG = 'The long half of the clock line'
for n, g, f, e in (('ADC_CLK_OSC_P', 'ADC_CLK_CHAIN', 'ADC sample clock', 'Y601.5 > C603.1'), ('ADC_CLK_OSC_N', 'ADC_CLK_CHAIN', 'ADC sample clock', 'Y601.4 > C604.1'),
                   ('SYSCLK_OSC_P', 'SYSCLK_CHAIN', 'system clock', 'Y602.4 > C607.1'), ('SYSCLK_OSC_N', 'SYSCLK_CHAIN', 'system clock', 'Y602.5 > C608.1')):
    put(n, 'CLK_DIFF', f, 100, pol(n), g, 'point to point', sens='sensitive', ends=e, src=L6 + ARCH, note=LONG)
for n in ('ADC_CLK_P', 'ADC_CLK_N'):
    put(n, 'CLK_DIFF', 'ADC sample clock', 100, pol(n), 'ADC_CLK_CHAIN', 'local', sens='sensitive', src=L6 + ARCH, note='Stub from the coupling capacitor to the ADC pin')
for n in ('SYSCLK_P', 'SYSCLK_N'):
    put(n, 'CLK_DIFF', 'system clock', 100, pol(n), 'SYSCLK_CHAIN', 'local', sens='sensitive', src=L6 + ARCH + '. UG586 v4.2 p.189', note='Five pins, all parts close to the balls')

# ---------------------------------------------------------------- Ethernet, USB, RGMII, QSPI
for i in range(4):
    for n in (f'ETH_MDI{i}_P', f'ETH_MDI{i}_N'):
        put(n, 'ETH_MDI', 'Ethernet MDI', 100, pol(n), '', 'point to point', sens='sensitive', ends=path(n, 'U701', 'J701'), src=ARCH + '. 07_Ethernet.md, layout notes',
            note='No source on disk gives a length limit between the pairs')
for n, e in (('USB_DP', 'J101.A6 J101.B6 > U204.5 > U201.8'), ('USB_DN', 'J101.A7 J101.B7 > U204.3 > U201.7')):
    put(n, 'USB_90', 'USB 2.0', 90, pol(n), topo='point to point', ends=e, src=SP + '02_Config_JTAG_USB.md, layout notes',
        note='UNSURE of the source. 90 ohm is a project note, the stackup section does not list it. Both J101 contacts of the line must be joined')
R7 = 'RTL8211F Rev. 1.7 Table 60 (PDF p.67). ' + ARCH + '. 07_Ethernet.md, layout notes'
TXR = dict(TXC='R723', TX_CTL='R724', TXD0='R725', TXD1='R726', TXD2='R727', TXD3='R728')
for s, r in TXR.items():
    put('RGMII_' + s, 'FAST_SE', 'RGMII transmit', 50, '', 'RGMII_TX', 'local', sens='noisy', ends=pin('RGMII_' + s, 'U301') + f' > {r}.1', src=R7, note=f'Short half between the U301 ball and {r}')
    put('PHY_' + s, 'FAST_SE', 'RGMII transmit', 50, '', 'RGMII_TX', 'point to point', sens='noisy', ends=f'{r}.2 > ' + pin('PHY_' + s, 'U701'), src=R7, note=f'Long half. {r} joins it to RGMII_{s}')
RXR = dict(RXC='R716', RX_CTL='R717', RXD0='R718', RXD1='R719', RXD2='R720', RXD3='R721')
for s, r in RXR.items():
    put('RGMII_' + s, 'FAST_SE', 'RGMII receive', 50, '', 'RGMII_RX', 'point to point', sens='noisy', ends=f'{r}.1 > ' + pin('RGMII_' + s, 'U301'), src=R7, note=f'Long half. {r} joins it to PHY_{s}')
    put('PHY_' + s, 'FAST_SE', 'RGMII receive', 50, '', 'RGMII_RX', 'local', sens='noisy', ends=pin('PHY_' + s, 'U701') + f' > {r}.2', src=R7, note=f'Short half between the PHY pin and {r}, with the strap resistor as a stub')
Q = 'UG470 Table 2-4 (p.22) and Figure 2-14 notes 4 and 6 (p.51). 02_Config_JTAG_USB.md, layout notes'
put('CCLK', 'FAST_SE', 'QSPI flash', topo='point to point', sens='noisy', ends='U301.E8 > U203.6', src=Q, note='UNSURE of impedance and length limit, UG470 only says critical clock and simulate. No termination fitted')
put(['QSPI_DQ0', 'QSPI_DQ1', 'QSPI_DQ2', 'QSPI_DQ3', 'QSPI_CS_N'], 'FAST_SE', 'QSPI flash', topo='point to point', sens='noisy', src=Q, note='UNSURE of impedance and length limit, no source gives one')

# ---------------------------------------------------------------- analog front end
TH = 'SLOS930C 9.4.1 (PDF p.48). 05_ADC_AFE.md, layout notes'
for (c, ch, *_), j, rg in zip(CHAN, ('J501', 'J502'), ('R502', 'R522')):
    I = 'analog input ' + c
    put(c + '_IN', 'ANALOG', I, 50, topo='point to point', sens='sensitive', ends=path(c + '_IN', j, rg) if len(nets[c + '_IN']) == 3 else '', src=ARCH + '. ' + TH, note='The only 50 ohm net of this channel, so it needs its own width rule. Termination at the connector')
    put([c + '_SJP', c + '_SJN'], 'ANALOG', I, topo='local', sens='sensitive', src=TH, note='Summing junction, least capacitance wins. The two nets are not a routed pair')
    put([c + '_FBP', c + '_FBN'], 'ANALOG', I, topo='local', sens='sensitive', src=TH, note='Feedback pin to its resistor. FBN goes with SJP and FBP with SJN. Not a routed pair')
    for s in ('OUT', 'F1', 'F2'):
        for x in 'PN':
            put(f'{c}_{s}{x}', 'ANALOG', I, '', pol(f'{c}_{s}{x}'), f'{c}_FILTER', 'local', sens='sensitive', src=AFE)
    for x in 'PM':
        put(f'ADC_IN{x}_{ch}', 'ANALOG', I, '', pol(f'ADC_IN{x}_{ch}'), f'{c}_FILTER', 'local', sens='sensitive', src=AFE + '. SBAS533E 9.4.1.4 (PDF p.85)', note='Perpendicular to the ADC clock pair')
    put([c + '_RC1', c + '_RC2'], 'ANALOG', I, topo='local', sens='sensitive', src='SBAS533E Figure 8-6 (PDF p.54). 05_ADC_AFE.md, layout notes')
    put(c + '_VOCM', 'ANALOG', I, topo='local', sens='sensitive', src=SP + '05_ADC_AFE.md, output common mode')
    put(c + '_PD', 'ANALOG', I, topo='local', src=SP + '05_ADC_AFE.md, gain network and amplifier pins', note='Slow enable from +1V8_AVDD, in this class only because of where it sits')
put('ADC_VCM', 'ANALOG', 'ADC common mode', topo='star', sens='sensitive', ends='U501.23 > R533.2', src=SP + '05_ADC_AFE.md, output common mode', note='Runs from the ADC to both amplifiers')

# ---------------------------------------------------------------- low speed
LS = 'LOWSPEED'
P7 = PT + ' section 7'
for n, e in (('PG_5V0', 'U100.3 > U101.13'), ('PG_1V0', 'U101.4 > U102.13'), ('PG_1V8', 'U102.4 > U109.5'), ('EN_3V3', 'U109.1 > U104.13'), ('PG_1V35', 'U103.4 > U402.7'), ('VTT_PG', 'U402.9 > U301.P6')):
    put(n, LS, 'power sequencing', topo='point to point', src=P7, ends=e)
put('PG_3V3', LS, 'power sequencing', topo='star', src=P7, ends='U104.4 > U105.3', note='One open drain output enables five regulators')
put(['CC1', 'CC2'], LS, 'USB C configuration', topo='local', src=PT + ' section 1A')
S2 = SP + '02_Config_JTAG_USB.md'
put(['EE_CLK', 'EE_CS', 'EE_DATA', 'EE_DO'], LS, 'FTDI EEPROM', topo='local', src=S2 + ', EEPROM')
for x, r in (('TCK', 'R207'), ('TDI', 'R208'), ('TDO', 'R209'), ('TMS', 'R210')):
    put('FT_' + x, LS, 'JTAG', topo='local', src=S2 + ', JTAG and layout notes', note=f'Short half at U201. {r} joins it to JTAG_{x}')
    t = x == 'TCK'
    put('JTAG_' + x, LS, 'JTAG', topo='star', sens='sensitive' if t else 'neutral', ends=f'{r}.2 > ' + pin('JTAG_' + x, 'U301'), src=('UG470 Table 2-4 (p.20), treat as a critical clock. ' if t else '') + S2 + ', layout notes',
        note=('UNSURE whether it should get clock spacing. TCK runs at 15 MHz or less here. ' if t else '') + 'J202 on a short stub')
put(['FT_RESET_N', 'FT_TAG_ON'], LS, 'FTDI control', topo='local', src=S2 + ', control pins and JTAG')
put(['FTDI_TXD', 'FTDI_RXD'], LS, 'UART', topo='point to point', src=S2 + ', UART', ends='')
rows['FTDI_RXD']['longest_expected_endpoints'] = 'U301.T5 > U201.39'
CF = S2 + ', PROGRAM_B, INIT_B, DONE'
put(['FPGA_DONE', 'FPGA_INIT_B'], LS, 'FPGA configuration', topo='local', src=CF)
put('FPGA_PROG_B', LS, 'FPGA configuration', topo='point to point', sens='sensitive', ends='U301.L9 > SW201.A', src=CF, note='A glitch restarts configuration, so keep it away from the switch nodes')
put('DONE_LED', LS, 'LED', topo='local', src=CF)
S3 = SP + '03_FPGA_Banks.md'
put('PUDC_B', LS, 'FPGA configuration', topo='local', src=S3 + ', Bank 14')
for i in range(16):
    r = 'R' + str(306 + i)
    put(f'EXP_IO{i}', LS, 'expansion header', topo='point to point', src=S3 + ', Expansion header J301 and layout notes', note=f'Long half, {r} joins it to HDR_IO{i} at J301' + ('. Clock capable ball, an accessory may send a clock here' if i == 14 else ''))
    put(f'HDR_IO{i}', LS, 'expansion header', topo='local', src=S3 + ', Expansion header J301 and layout notes', note=f'Leaves the board, unprotected side of {r}')
for i in range(4):
    put(f'LED{i}', LS, 'LED', topo='point to point', src=S3 + ', Status LEDs')
    put(f'LED{i}_A', LS, 'LED', topo='local', src=S3 + ', Status LEDs')
put(['BTN_RST_N', 'BTN_USER_N'], LS, 'button', topo='point to point', src=S3 + ', Buttons', note='The _N is active low, not a pair half')
put(['SW_RST_N', 'SW_USER_N'], LS, 'button', topo='local', src=S3 + ', Buttons', note='A push button, not a switch node, in spite of the SW_ prefix')
S5 = SP + '05_ADC_AFE.md, control pins and layout notes'
for s, r in (('RESET', 'R541'), ('SCLK', 'R542'), ('SDATA', 'R543'), ('SEN', 'R544')):
    put('ADC_' + s, LS, 'ADC serial', topo='local', src=S5, note=f'Short half at U301. {r} joins it to {s}_ADC')
    put(s + '_ADC', LS, 'ADC serial', topo='point to point', ends=f'{r}.1 > ' + pin(s + '_ADC', 'U501'), src=S5, note='Long half, goes to the ADC')
put('SDOUT_ADC', LS, 'ADC serial', topo='local', src=S5, note='Short half at U501. R545 joins it to ADC_SDOUT')
put('ADC_SDOUT', LS, 'ADC serial', topo='point to point', ends='R545.2 > U301.F12', src=S5, note='Long half. Only this line is long on the ADC_ side of its resistor')
S7 = SP + '07_Ethernet.md'
MI = S7 + ', management, interrupt and reset'
put('PHY_MDC', LS, 'PHY management', topo='point to point', src='RTL8211F Rev. 1.7 Table 59 (PDF p.64). ' + S7 + ', calculation 8', note='At most 12.5 MHz')
put(['PHY_MDIO', 'PHY_INT_N'], LS, 'PHY management', topo='point to point', src=MI)
put('PHY_RST_N', LS, 'PHY management', topo='point to point', sens='sensitive', src=MI, note='A glitch resets the PHY')
put('PHY_LED0', LS, 'PHY strap', topo='local', src=S7 + ', LEDs')
put(['PHY_LED1', 'PHY_LED2'], LS, 'LED', topo='point to point', src=S7 + ', LEDs', note='Also a strap, latched at reset')
put(['LED_GRN_K', 'LED_YEL_K'], LS, 'LED', topo='local', src=S7 + ', LEDs')
put('ETH_CT', LS, 'Ethernet MDI', topo='local', src=S7 + ', MDI and J701', note='Centre taps of the jack to C714. Keep it short and beside the MDI pairs')

miss = [n for n in nets if n not in rows]
if miss: raise SystemExit('nets without a rule: ' + ' '.join(miss))

def w(name, rs, cols):
    with open(os.path.join(S, name), 'w', newline='', encoding='utf8') as f:
        d = csv.DictWriter(f, cols); d.writeheader(); d.writerows(rs)
w('net_constraints.csv', [rows[n] for n in nets], list(rows['GND']))
w('diff_pairs.csv', pairs, list(pairs[0]))

# ---------------------------------------------------------------- length groups
G = []
def grp(g, kind, ref, mem, series, sect, end, tol, src, note=''):
    G.append(dict(group=g, kind=kind, reference_net=ref, members='; '.join(mem), series_parts='; '.join(series), measured_section=sect,
                  end_parts_outside_section='; '.join(end), tolerance='', tolerance_from=tol, source=src, note=note))
PK = 'U301 ball to U401 ball, package delay included'
for b, lo in ((0, 0), (1, 8)):
    grp(f'DDR_BYTE{b}', 'byte lane', f'DDR_DQS{b}_P + DDR_DQS{b}_N', [f'DDR_DQ{i}' for i in range(lo, lo + 8)] + [f'DDR_DM{b}'], [], PK, [],
        'B', UG + '178, 5 ps between DQ or DM and DQS at full speed, relaxed by Table 68', 'Bank ' + ('35 group T3' if b == 0 else '34 group T0'))
grp('DDR_CA', 'fly by', 'DDR_CK_P + DDR_CK_N', CA, [], PK, [f'{n} > {RTT[n]} > VTT_DDR' for n in CA] + ['DDR_CK_P > R425 > DDR_CK_TT', 'DDR_CK_N > R426 > DDR_CK_TT'],
    'B', UG + '178, 25 ps to CK at full speed with 8 ps as the target, relaxed by Table 69', 'DDR_RESET_N is not a member')
grp('DDR_CK_TO_DQS', 'delay window', 'DDR_CK_P + DDR_CK_N', ['DDR_DQS0_P', 'DDR_DQS0_N', 'DDR_DQS1_P', 'DDR_DQS1_N'], [], PK, [],
    'B', UG + '178, CK arrives 0 to 1,600 ps after DQS, 150 to 1,600 ps recommended', 'Not a matched length. CK must be the longer one. The 1 ns rule between bytes (p.180) speaks of bytes in one bank, and these two sit in banks 35 and 34')
grp('ADC_LVDS', 'source synchronous', 'ADC_CLKOUT_P + ADC_CLKOUT_N', [n for q in pairs if q['pair'].startswith(('ADC_DA', 'ADC_DB')) for n in (q['positive_net'], q['negative_net'])], [], 'U501 pin to U301 ball, package delay included', [],
    'H', 'SBAS533E PDF p.65 (match, no number) and Table 7-1 p.20 (2.3 ns setup, 0.35 ns hold)', 'DIFF_TERM in U301 ends the pairs, no parts on the board')
R60 = 'RTL8211F Rev. 1.7 Table 60 (PDF p.67)'
grp('RGMII_TX', 'source synchronous', 'RGMII_TXC + PHY_TXC', [f'RGMII_{s}' for s in TXR if s != 'TXC'] + [f'PHY_{s}' for s in TXR if s != 'TXC'], [f'RGMII_{s} > {r} > PHY_{s}' for s, r in TXR.items()],
    'U301 ball to U701 pin through the resistor, package delay included', [], 'H', R60 + ', skew within 0.5 ns at the transmitter', 'Two nets per path, so Altium needs xSignals here')
grp('RGMII_RX', 'source synchronous', 'PHY_RXC + RGMII_RXC', [f'PHY_{s}' for s in RXR if s != 'RXC'] + [f'RGMII_{s}' for s in RXR if s != 'RXC'], [f'PHY_{s} > {r} > RGMII_{s}' for s, r in RXR.items()],
    'U701 pin to U301 ball through the resistor, package delay included', [], 'H', R60 + '. 07_Ethernet.md calculation 7', 'Two nets per path, so Altium needs xSignals here')
for g, a, b, cp, cn, who in (('ADC_CLK_CHAIN', 'ADC_CLK_OSC', 'ADC_CLK', 'C603', 'C604', 'C'), ('SYSCLK_CHAIN', 'SYSCLK_OSC', 'SYSCLK', 'C607', 'C608', 'H')):
    grp(g, 'pair legs through a capacitor', f'{a}_P + {b}_P', [f'{a}_N', f'{b}_N'], [f'{a}_P > {cp} > {b}_P', f'{a}_N > {cn} > {b}_N'], 'oscillator pin to receiver pin', [], who, L6 + 'Match P and N to a tolerance the plan sets')
for c, ch, sp, sn, *_ in CHAN:
    a = [f'{c}_OUTP', f'{c}_F1P', f'{c}_F2P', f'ADC_INP_{ch}']; b = [f'{c}_OUTN', f'{c}_F1N', f'{c}_F2N', f'ADC_INM_{ch}']
    grp(c + '_FILTER', 'symmetry of the two halves', ' + '.join(a), b, [f'{a[i]} > {sp[i]} > {a[i + 1]}' for i in range(3)] + [f'{b[i]} > {sn[i]} > {b[i + 1]}' for i in range(3)],
        'amplifier output pin to ADC pin', [], 'C', AFE + ', keep the P and N halves symmetric', 'Three series parts per leg. A symmetric placement matters more than a length number')
w('length_groups.csv', G, list(G[0]))

# ---------------------------------------------------------------- power nets
def uf(v):
    m = re.fullmatch(r'([\d.]+)(pF|nF|uF)', v); return float(m[1]) * {'pF': 1e-6, 'nF': 1e-3, 'uF': 1}[m[2]] if m else None
OUT = {'GND': 'return at J101.A1 J101.A12 J101.B1 J101.B12', 'VBUS': 'J101.A4 J101.A9 J101.B4 J101.B9 (connector)', '+5V0': 'U100.6', '+1V0': 'U101.1 U101.2 U101.3 through L101.2', '+1V8': 'U102.1 U102.2 U102.3 through L102.2',
       '+1V35': 'U103.1 U103.2 U103.3 through L103.2', '+3V3': 'U104.1 U104.2 U104.3 through L104.2', '+1V0_PHY': 'U701.30 through L701.2', 'VTT_DDR': 'U402.3', '+1V8_AVDD': 'U105.5', '+1V8_DRVDD': 'U108.5',
       '+2V5': 'U107.5', '+3V3_ANA': 'U106.5', '-0V23_CH1': 'U504.6', '-0V23_CH2': 'U505.6', '+1V8_VCCADC': 'FB102.2 (filter from +1V8)', 'GNDADC': 'FB103.2 (link to GND)', 'FT_VCORE': 'U201.49', 'FT_VPHY': 'FB201.1 (filter from +3V3)',
       'FT_VPLL': 'FB202.1 (filter from +3V3)', 'VREF_DDR': 'U402.6'}
VOLT = {'GND': '0', 'VBUS': '4.75 to 5.5', '+5V0': '5', '+1V0': '1.004', '+1V8': '1.800', '+1V35': '1.345', '+3V3': '3.307', '+1V0_PHY': '1.0', 'VTT_DDR': '0.673', 'VREF_DDR': '0.673', '+1V8_AVDD': '1.8', '+1V8_DRVDD': '1.8', '+2V5': '2.5',
        '+3V3_ANA': '3.3', '-0V23_CH1': '-0.232', '-0V23_CH2': '-0.232', '+1V8_VCCADC': '1.8', 'GNDADC': '0', 'FT_VCORE': '1.8', 'FT_VPHY': '3.3', 'FT_VPLL': '3.3'}
SENSE = {'U101.14', 'U102.14', 'U103.14', 'U104.14', 'U301.E7', 'U301.M9', 'U109.3', 'Y601.1', 'Y602.1', 'J202.2'}
where = {p: n for n, ps in nets.items() for p in ps}
iscap = lambda p: re.fullmatch(r'C\d+\.\w+', p)
PW = []
for n in OUT:
    out = set(re.findall(r'\b[A-Z]+\d+\.\w+', OUT[n]))
    caps = [p.split('.')[0] for p in nets[n] if iscap(p)]
    loads = [p for p in nets[n] if p not in out and p not in SENSE and re.match(r'(U|Y|J)\d', p)]
    if n == 'VTT_DDR': loads = [p for p in nets[n] if re.match(r'R4(0\d|1\d|2[0-4])\.', p)]
    if n == '+1V8': loads.append('FB102.1')
    if n == '+3V3': loads += ['FB201.2', 'FB202.2']
    rest = [p for p in nets[n] if p not in out and p not in loads and not iscap(p)]
    def lab(c):
        o = [q for q in (c + '.1', c + '.2') if where[q] != n]; other = where[o[0]]
        return f"{c}={comp[c]['value']}" + ('' if other == 'GND' or n == 'GND' else f'>{other}') + ('(DNP)' if 'Not fitted' in comp[c]['fitting'] else '')
    tot = sum(uf(comp[c]['value']) or 0 for c in caps)
    r = rows[n]
    PW.append({'rail': n, 'voltage_V': VOLT[n], 'class': r['class'], 'budget_A': re.sub(r'^(high|low|ground), ', '', r['current_class']).replace(' A', '', 1), 'regulator_output_pin': OUT[n], 'load_pins': ' '.join(loads),
               'sense_strap_and_passive_pins': ' '.join(rest), 'capacitors': ' '.join(lab(c) for c in caps), 'capacitor_count': len(caps),
               'nominal_total_uF': '' if n == 'GND' else f'{tot:.4g}', 'source': r['source'], 'note': r['note']})
w('power_nets.csv', PW, list(PW[0]))

# ---------------------------------------------------------------- classes and what they wait for
W = {'GND': ('via and thermal relief style, plane clearance', 'D and A'),
     'PWR_HIGH': ('least copper width, via count, pour or plane per rail', 'D'), 'PWR_LOW': ('least copper width and pour shape, analog rails too', 'D and C'),
     'SW_NODE': ('copper area and width, spacing to QUIET and ANALOG, LM7705 nets', 'D and C'), 'QUIET': ('spacing to SW_NODE and FAST_SE, spacing of VREF_DDR and VTT_SNS', 'D and B'),
     'DDR_DQ': ('50 ohm width per layer (A). Spacing, tolerance to DQS, longest length (B)', 'A and B'), 'DDR_CA': ('50 ohm width per layer (A). Spacing, tolerance to CK, tail length to the resistor (B)', 'A and B'),
     'DDR_DIFF': ('100 ohm width and gap per layer (A). Tolerance in the pair, CK to DQS window (B)', 'A and B'), 'ADC_LVDS': ('100 ohm width and gap per layer (A). Tolerance to ADC_CLKOUT and in the pair (H). Spacing to ANALOG (C)', 'A, H and C'),
     'CLK_DIFF': ('100 ohm width and gap per layer (A). Spacing and tolerance in the pair for the ADC clock (C) and for SYSCLK (H)', 'A, C and H'), 'ETH_MDI': ('100 ohm width and gap per layer (A). Tolerance in and between pairs, spacing, keep out at J701 (E)', 'A and E'),
     'USB_90': ('90 ohm width and gap per layer (A). Tolerance in the pair, longest length (E)', 'A and E'), 'FAST_SE': ('50 ohm width per layer (A). Tolerance of RGMII_TX and RGMII_RX, longest QSPI length (H)', 'A and H'),
     'ANALOG': ('50 ohm width for CH1_IN and CH2_IN (A). Width of the other nets, spacing, plane openings under the amplifiers (C)', 'A and C'), 'LOWSPEED': ('default width and clearance (A)', 'A'), 'NC': ('nothing', 'nobody')}
cnt = {}
for r in rows.values(): cnt[r['class']] = cnt.get(r['class'], 0) + 1
assert set(W) == set(cnt)
w('classes.csv', [{'class': c, 'nets': cnt[c], 'waits_for': W[c][0], 'studies': W[c][1]} for c in W], ['class', 'nets', 'waits_for', 'studies'])
for c in W: print(f'{c:10s} {cnt[c]:4d}')
print('total', sum(cnt.values()), 'pairs', len(pairs), 'groups', len(G), 'rails', len(PW))
print('unsure', [r['net'] for r in rows.values() if 'UNSURE' in r['note']])
