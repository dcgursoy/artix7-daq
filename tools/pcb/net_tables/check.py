"""Checks the tables of build.py against the netlist, the parts list, the verified pin tables and the FPGA pin plan.
Shares no code with build.py. Ends with planted faults that every check has to catch."""
import csv, re, os, copy, collections
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..', '..', 'docs', 'layout')
DOC = os.path.join(HERE, '..', '..', '..', 'docs')
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig', newline='')))
# P and N traded on purpose, so the pairs reach U501 without crossing (docs/layout_plan.md). Any other trade is an error.
EXCHANGED = {'Y601.4', 'Y601.5', 'U502.10', 'U502.11', 'U503.10', 'U503.11'}
NET = {}
for l in open(os.path.join(S, 'netlist.txt'), encoding='utf8'):
    a, _, b = l.strip().partition(': ')
    if a: assert a not in NET; NET[a] = set(b.split())
WH = {p: n for n, ps in NET.items() for p in ps}
PARTS = collections.defaultdict(set)
for p in WH: PARTS[p.split('.')[0]].add(p)
VAL = {l.split(' | ')[0].strip(): l.split(' | ')[1].strip() for l in open(os.path.join(S, 'components.txt'), encoding='utf8')}
T = {k: rd(os.path.join(S, k + '.csv')) for k in ('net_constraints', 'diff_pairs', 'length_groups', 'power_nets', 'classes')}
PINS = {}
for f, refs in (('ADS4245_RGC', 'U501'), ('RTL8211F_QFN40', 'U701'), ('HR911130A', 'J701'), ('DDR3L_x16', 'U401'), ('YSO230LR_3225', 'Y601 Y602'), ('THS4541Q1_RGT', 'U502 U503'),
                ('FT2232HL_LQFP64', 'U201'), ('TYPE-C-31-M-12', 'J101')):
    for r in rd(os.path.join(DOC, 'part_verification', 'phase3', f + '_pins.csv')):
        for ref in refs.split(): PINS[f"{ref}.{r['pin']}"] = r['name']
PLAN = {r['ball']: r for r in rd(os.path.join(DOC, 'pinout', 'fpga_pin_plan.csv'))}
split = lambda s: [x for x in s.split('; ') if x]

def polarity(pin):
    """+1, -1 or None from the pin name in the verified tables"""
    ref, no = pin.split('.')
    if ref == 'U301':
        m = re.match(r'IO_(L\d+)([PN])_', PLAN[no]['package_pin_name']) if no in PLAN else None
        return (1 if m[2] == 'P' else -1) if m else None
    n = PINS.get(pin, '')
    if re.fullmatch(r'(DA|DB)\d+P|CLKOUTP|CLKP|INP_[AB]|MDIP\d|MDI \d\+|[LU]DQS|CK|OUT\+|DP\d?|D\+|DP1|DP2', n): return 1
    if re.fullmatch(r'(DA|DB)\d+M|CLKOUTM|CLKM|INM_[AB]|MDIN\d|MDI \d-|[LU]DQS#|CK#|OUT[-\u2212]|DM|DN\d?|D[-\u2212]|DN1|DN2', n): return -1
    return None

def joins(a, part, b):
    ps = PARTS.get(part, set())
    return len(ps) == 2 and a != b and {WH[p] for p in ps} == {a, b}

def run(T):
    E = []; N = T['net_constraints']; e = E.append
    c = collections.Counter(r['net'] for r in N)
    for n in NET:
        if c[n] != 1: e(f'net {n} appears {c[n]} times')
    for n in c:
        if n not in NET: e(f'net {n} is not in the netlist')
    R = {r['net']: r for r in N}
    cls = {r['class']: int(r['nets']) for r in T['classes']}
    if dict(collections.Counter(r['class'] for r in N)) != cls: e('class counts differ from classes.csv')
    for r in N:
        n = r['net']
        if n not in NET: continue
        if set(r['pins'].split()) != NET[n]: e(f'pins of {n} differ')
        if r['topology'] not in ('point to point', 'fly by', 'star', 'plane', 'local'): e(f'topology of {n}')
        if r['sensitivity'] not in ('noisy', 'sensitive', 'neutral'): e(f'sensitivity of {n}')
        if not r['source'] or not r['interface']: e(f'{n} lacks source or interface')
        for p in re.findall(r'\b[A-Z]+\d+\.\w+', r['longest_expected_endpoints']):
            if p not in NET[n]: e(f'endpoint {p} is not on {n}')
        if (r['class'] == 'NC') != (len(NET[n]) == 1): e(f'{n} no connect class')
        if (r['class'] == 'NC') != n.startswith('Net'): e(f'{n} Net prefix')
        if r['class'].startswith('PWR') and not r['current_class']: e(f'{n} has no current class')
    # pairs
    seen = {}
    for q in T['diff_pairs']:
        P, M = q['positive_net'], q['negative_net']
        for n, s in ((P, 'P'), (M, 'N')):
            if n not in NET: e(f"pair {q['pair']} lacks a half: {n!r}"); continue
            if n in seen: e(f'{n} is in two pairs')
            seen[n] = 1
            if n in R and R[n]['diff_pair'] != f"{q['pair']} {s}": e(f'{n} pair column says {R[n]["diff_pair"]!r}')
            if n in R and R[n]['impedance_ohm'] != q['impedance_ohm']: e(f'{n} impedance differs from the pair table')
            for p in NET[n]:
                k = polarity(p)
                want = (1 if s == 'P' else -1) * (-1 if p in EXCHANGED else 1)
                if k is not None and k != want: e(f'{n} polarity wrong at {p}')
        if P in NET and M in NET:
            b = [[PLAN[p[5:]]['package_pin_name'].split('_')[1][:-1] for p in NET[n] if p.startswith('U301.')] for n in (P, M)]
            bank = [[PLAN[p[5:]]['bank'] for p in NET[n] if p.startswith('U301.')] for n in (P, M)]
            if b[0] != b[1] or bank[0] != bank[1]: e(f"pair {q['pair']} is not on one L pair of U301: {b}")
            for part in q['parts_across'].split():
                if not joins(P, part, M): e(f"{part} does not sit across {q['pair']}")
    for r in N:
        if r['diff_pair'] and r['net'] not in seen: e(f"{r['net']} names a pair that is not in the pair table")
    ch = collections.defaultdict(list)
    for q in T['diff_pairs']:
        if q['chain']: ch[q['chain']].append(q)
    for k, qs in ch.items():
        qs.sort(key=lambda q: int(q['chain_order']))
        if [int(q['chain_order']) for q in qs] != list(range(1, len(qs) + 1)): e(f'chain {k} order')
        for a, b in zip(qs, qs[1:]):
            if not joins(a['positive_net'], a['joins_next_P'], b['positive_net']): e(f"chain {k}: {a['joins_next_P']} does not join {a['positive_net']} to {b['positive_net']}")
            if not joins(a['negative_net'], a['joins_next_N'], b['negative_net']): e(f"chain {k}: {a['joins_next_N']} does not join {a['negative_net']} to {b['negative_net']}")
        if qs[-1]['joins_next_P'] or qs[-1]['joins_next_N']: e(f'chain {k} has an open end')
    # length groups
    inG = collections.defaultdict(set)
    for g in T['length_groups']:
        ref = g['reference_net'].split(' + '); mem = split(g['members'])
        if len(set(mem)) != len(mem) or set(mem) & set(ref): e(f"group {g['group']} repeats a member")
        for n in ref + mem:
            if n not in NET: e(f"group {g['group']}: no net {n}")
            inG[n].add(g['group'])
        for s in split(g['series_parts']) + split(g['end_parts_outside_section']):
            a, p, b = s.split(' > ')
            if not joins(a, p, b): e(f"group {g['group']}: {s} is not true in the netlist")
        for s in split(g['series_parts']):
            a, p, b = s.split(' > ')
            if a not in ref + mem or b not in ref + mem: e(f"group {g['group']}: {s} leaves the group")
        if g['tolerance']: e(f"group {g['group']} has a tolerance that another study decides")
    for n, r in R.items():
        if set(split(r['length_group'])) != inG[n]: e(f"{n} group column {r['length_group']!r} against {sorted(inG[n])}")
    # power
    pt = open(os.path.join(DOC, 'power_tree.md'), encoding='utf8').read().split('## 1A')[0]
    for r in T['power_nets']:
        n = r['rail']; got = []
        caps = {x.split('=')[0]: re.split(r'[>(]', x.split('=')[1])[0] for x in r['capacitors'].split()}
        want = {p.split('.')[0] for p in NET[n] if re.match(r'C\d', p)}
        if set(caps) != want: e(f'{n} capacitors differ: {set(caps) ^ want}')
        for c_, v in caps.items():
            if VAL[c_] != v: e(f'{n} {c_} value {v}')
        outp = re.findall(r'\b[A-Z]+\d+\.\w+', r['regulator_output_pin'])
        got = [p for p in outp if p in NET[n]] + r['load_pins'].split() + r['sense_strap_and_passive_pins'].split()
        rest = {p for p in NET[n] if not re.match(r'C\d', p)}
        if sorted(got) != sorted(rest): e(f'{n} pins are not split cleanly: {set(got) ^ rest}')
        if 'through' in r['regulator_output_pin']:
            L = outp[-1].split('.')[0]; sw = {WH[p] for p in outp[:-1]}
            if len(sw) != 1 or not joins(n, L, sw.pop()): e(f'{n} inductor path')
        for line in pt.splitlines():
            f = [x.strip() for x in line.split('|')]
            if len(f) > 6 and n in f[1].split(' and '):
                m = re.match(r'([\d.]+) (m?)A', f[6])
                if m and abs(float(m[1]) * (1e-3 if m[2] else 1) - float(re.match(r'[\d.]+', r['budget_A'])[0])) > 1e-9: e(f"{n} budget {r['budget_A']} against {f[6]}")
    pw = {r['rail'] for r in T['power_nets']}
    for r in N:
        if (r['class'].startswith('PWR') or r['class'] == 'GND') and r['net'] not in pw: e(f"{r['net']} missing in power_nets.csv")
    return E

err = run(T)
print('errors on the real tables:', len(err)); [print('  ', x) for x in err]
print('nets', len(T['net_constraints']), 'pairs', len(T['diff_pairs']), 'groups', len(T['length_groups']), 'series parts checked',
      sum(len(split(g['series_parts'])) for g in T['length_groups']), 'end parts checked', sum(len(split(g['end_parts_outside_section'])) for g in T['length_groups']), 'rails', len(T['power_nets']))
npol = sum(polarity(p) is not None for q in T['diff_pairs'] for n in (q['positive_net'], q['negative_net']) for p in NET[n])
noP = [q['pair'] for q in T['diff_pairs'] if not any(polarity(p) is not None for p in NET[q['positive_net']] | NET[q['negative_net']])]
print('pair pins with a polarity in their pin name:', npol, '| pairs without any:', noP)
print('drawn pin tables used for J101, Y601, U502:', {p: PINS.get(p) for p in ('J101.A6', 'J101.A7', 'J101.B6', 'J101.B7', 'U201.7', 'U201.8', 'Y601.4', 'Y601.5', 'U502.10', 'U502.11')})

# planted faults
def fault(name, f):
    X = copy.deepcopy(T); f(X); x = run(X); print(f'  {"caught" if x else "MISSED"}  {name}: {x[0] if x else ""}')
row = lambda X, t, k, v: next(r for r in X[t] if r[k] == v)
print('planted faults')
fault('a net is missing', lambda X: X['net_constraints'].pop(40))
fault('a net twice', lambda X: X['net_constraints'].append(dict(X['net_constraints'][40])))
fault('P and N traded', lambda X: row(X, 'diff_pairs', 'pair', 'ADC_DB6').update(positive_net='ADC_DB6_N', negative_net='ADC_DB6_P'))
def both(X):
    r = row(X, 'diff_pairs', 'pair', 'ADC_DB6'); r.update(positive_net='ADC_DB6_N', negative_net='ADC_DB6_P')
    row(X, 'net_constraints', 'net', 'ADC_DB6_N')['diff_pair'] = 'ADC_DB6 P'; row(X, 'net_constraints', 'net', 'ADC_DB6_P')['diff_pair'] = 'ADC_DB6 N'
fault('P and N traded in both tables', both)
fault('pair with one half', lambda X: row(X, 'diff_pairs', 'pair', 'ETH_MDI1').update(negative_net=''))
fault('wrong coupling capacitor', lambda X: row(X, 'diff_pairs', 'pair', 'ADC_CLK_OSC').update(joins_next_N='C603'))
fault('wrong series resistor', lambda X: (lambda g: g.update(series_parts=g['series_parts'].replace('R716', 'R717')))(row(X, 'length_groups', 'group', 'RGMII_RX')))
fault('wrong VTT resistor', lambda X: (lambda g: g.update(end_parts_outside_section=g['end_parts_outside_section'].replace('R401 ', 'R402 ')))(row(X, 'length_groups', 'group', 'DDR_CA')))
fault('member in the wrong lane', lambda X: (lambda g: g.update(members=g['members'].replace('DDR_DQ3', 'DDR_DQ9')))(row(X, 'length_groups', 'group', 'DDR_BYTE0')))
fault('capacitor left out', lambda X: (lambda g: g.update(capacitors=' '.join(g['capacitors'].split()[1:])))(row(X, 'power_nets', 'rail', '+1V35')))
fault('budget typed wrong', lambda X: row(X, 'power_nets', 'rail', '+3V3').update(budget_A='1.58'))
fault('endpoint on another net', lambda X: row(X, 'net_constraints', 'net', 'CCLK').update(longest_expected_endpoints='U301.E8 > U203.5'))

# series parts nobody asked about: two pin parts between two signal nets
pw = {r['rail'] for r in T['power_nets']}
used = {s.split(' > ')[1] for g in T['length_groups'] for s in split(g['series_parts']) + split(g['end_parts_outside_section'])} | {x for q in T['diff_pairs'] for x in q['parts_across'].split()}
left = collections.defaultdict(list)
for p, ps in sorted(PARTS.items()):
    if len(ps) == 2:
        a, b = [WH[x] for x in sorted(ps)]
        if a not in pw and b not in pw and p not in used: left[p[0]].append(f'{p}:{a}/{b}')
print('two pin parts between two signal nets that are in no pair chain or length group'); [print('  ', len(v), ' '.join(v)) for v in left.values()]
