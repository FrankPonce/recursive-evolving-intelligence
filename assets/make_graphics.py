"""Build the README graphics: assets/<name>-light.svg and assets/<name>-dark.svg.

    py -3.12 assets/make_graphics.py

Hand-built SVG, no external fonts or scripts. Every number drawn from the project's results is listed in DATA with the
committed record it comes from and a string that must occur in that record; the script stops if any is missing, so a
chart cannot drift from its source. The component map lists its nodes with their source files in assets/SOURCES.md.

To update the scoreboard after a merge (for example RELATIVE-1), add one entry to SCOREBOARD and its check to DATA.
"""
from pathlib import Path
from xml.sax.saxutils import escape

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'assets'

# ---------------------------------------------------------------------------------------------------------------- data
# (key, value, record, string that must occur in the record)
DATA = [
    ('score_190', (190, 11), 'experiments/EXT-3/P0_ERRATUM.md', '**190 / 11**'),
    ('score_207', (207, 12), 'experiments/EXT-3/P0_ERRATUM.md', '**207 / 12**'),
    ('score_243', (243, 9), 'experiments/AUDIT-FIXES/RESULT.md', '**243 / 9**'),
    ('score_246', (246, 9), 'experiments/PEER-METER/RESULT.md', '246/9 against 243/9'),
    ('score_259', (259, 10), 'experiments/RELATIVE-1/RESULT.md', '| **the 724** | **246 / 9** | **259 / 10** |'),
    ('score_300', (300, 10), 'docs/build-log.md', '| 2026-12-23 | cfc92cb1 | **build 2, adopted:** the same group, and the probe adds up to 2 functions instead of replacing the usual 6 | 300 / 10 | 280 | 44 / 63 |'),
    ('ab2_recursive', 34, 'experiments/AB-2-search-reach/RESULT.md', 'the recursive arm solves **34 of 160** tasks'),
    ('ab2_onestep', 3, 'experiments/AB-2-search-reach/RESULT.md', 'the one-step library solves 3'),
    ('ab2_none', 3, 'experiments/AB-2-search-reach/RESULT.md', 'search solves 3.'),
    ('arena', (61, 93), 'experiments/ARENA-1/RESULT.md', "REI solves 61 of CrossBeam's 127 string tasks, CrossBeam 93"),
    ('life1', -5, 'experiments/LIFE-1-lifelong-transfer/RESULT.md', 'negative transfer'),
    ('onerei', 7, 'experiments/ONE-REI/RESULT.md', '+7, where\n+20 was required'),
    ('cur2', (18, 15), 'experiments/CURRICULUM-2/RESULT.md', '+3 (18 against 15)'),
    ('smaller', (1, 23), 'experiments/SMALLER-LESSONS/RESULT.md', 'K = 1 of 23'),
]


def check_data():
    vals = {}
    for key, value, rec, needle in DATA:
        text = ' '.join((REPO / rec).read_text(encoding='utf-8').split())
        if ' '.join(needle.split()) not in text:
            raise SystemExit(f'{key}: "{needle}" not found in {rec}')
        vals[key] = value
    return vals


SCOREBOARD = [  # milestones on the 724 development tasks, work budget 10 reference seconds
    ('earlier default', 'score_190'),
    ('integrated', 'score_207'),
    ('audit fixes', 'score_243'),
    ('metered', 'score_246'),
    ('relative', 'score_259'),
    ('today', 'score_300'),
]

# -------------------------------------------------------------------------------------------------------------- themes
THEMES = {
    'light': dict(bg='#fbfaf7', card='#ffffff', ink='#1c2430', muted='#5c6673', faint='#8a939e', line='#cdd3da',
                  search='#b45309', search_bg='#fdf3e6', learn='#0f766e', learn_bg='#e7f5f2', helper='#6d28d9',
                  helper_bg='#f1ebfd', base='#334155', base_bg='#eef1f5', check='#15803d', check_bg='#e9f6ec',
                  off='#7b8490', goal='#8a939e', wrong='#c2410c', right='#1d4ed8', other='#64748b', grid='#e5e7eb'),
    'dark': dict(bg='#0f141b', card='#141b24', ink='#e6edf3', muted='#a3adb8', faint='#7d8792', line='#2f3a46',
                 search='#f0a64b', search_bg='#2a1f12', learn='#2dd4bf', learn_bg='#0f2a27', helper='#b69cff',
                 helper_bg='#211a36', base='#9fb0c4', base_bg='#1a2230', check='#4ade80', check_bg='#10261a',
                 off='#8b95a1', goal='#7d8792', wrong='#fb923c', right='#60a5fa', other='#94a3b8', grid='#232d38'),
}
SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Consolas, 'Liberation Mono', monospace"


def text_width(s, size, mono=False, bold=False):
    """Approximate rendered width (system sans or monospace); generous so the overlap check errs on the safe side."""
    if mono:
        return len(s) * size * 0.62
    w = 0.0
    for ch in s:
        if ch in 'ilI.,:;!|\'()[] ':
            w += 0.30
        elif ch in 'mwMW':
            w += 0.86
        elif ch.isupper() or ch.isdigit():
            w += 0.64
        else:
            w += 0.54
    return w * size * (1.07 if bold else 1.0)


PROBLEMS = []          # text collisions found while drawing; main() stops if any remain


class Svg:
    MARKERS = {'ah': 'muted', 'aht': 'learn', 'ahv': 'helper', 'ahs': 'search'}

    def __init__(self, w, h, title, desc, t):
        self.w, self.h, self.t = w, h, t
        self.texts, self.segs, self.circles, self.top = [], [], [], []
        marks = ''.join(f'<marker id="{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
                        f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{t[c]}"/></marker>'
                        for k, c in self.MARKERS.items())
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
                      f'role="img" aria-labelledby="t d" font-family="{SANS}">',
                      f'<title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>',
                      '<defs>' + marks + '</defs>',
                      f'<rect x="0" y="0" width="{w}" height="{h}" rx="18" fill="{t["bg"]}" stroke="{t["line"]}"/>']

    def add(self, s):
        self.parts.append(s)

    # geometry recorded for the overlap check
    def seg(self, x1, y1, x2, y2):
        self.segs.append((x1, y1, x2, y2))

    def poly(self, pts):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self.seg(x1, y1, x2, y2)

    def circle(self, cx, cy, r, attrs):
        self.circles.append((cx, cy, r))
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" {attrs}/>')

    def text(self, x, y, s, size=14, color=None, weight=400, anchor='start', mono=False, italic=False, plate=False):
        fam = f' font-family="{MONO}"' if mono else ''
        it = ' font-style="italic"' if italic else ''
        w = text_width(s, size, mono, weight >= 600)
        x0 = x - (w / 2 if anchor == 'middle' else w if anchor == 'end' else 0)
        box = (x0, y - 0.76 * size, x0 + w, y + 0.22 * size)
        el = (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color or self.t["ink"]}" font-weight="{weight}" '
              f'text-anchor="{anchor}"{fam}{it}>{escape(s)}</text>')
        self.texts.append((box, s, plate))
        if plate is True:    # a background plate drawn on top of everything, so lines pass under the label
            self.top.append(f'<rect x="{box[0] - 4:.1f}" y="{box[1] - 2:.1f}" width="{box[2] - box[0] + 8:.1f}" '
                            f'height="{box[3] - box[1] + 4:.1f}" rx="5" fill="{self.t["bg"]}" fill-opacity="0.94"/>' + el)
        else:
            self.add(el)

    def lines(self, x, y, rows, size=13, gap=17, **kw):
        for i, r in enumerate(rows):
            self.text(x, y + i * gap, r, size=size, **kw)

    def rect(self, x, y, w, h, fill='none', stroke=None, rx=10, dash=None, sw=1.5, record=True, fo=None, so=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        d += (f' fill-opacity="{fo}"' if fo is not None else '') + (f' stroke-opacity="{so}"' if so is not None else '')
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke or self.t["line"]}" '
                 f'stroke-width="{sw}"{d}/>')
        if record:
            self.poly([(x + rx * 0.3, y), (x + w - rx * 0.3, y)]); self.poly([(x + rx * 0.3, y + h), (x + w - rx * 0.3, y + h)])
            self.poly([(x, y + rx * 0.3), (x, y + h - rx * 0.3)]); self.poly([(x + w, y + rx * 0.3), (x + w, y + h - rx * 0.3)])

    def arrow(self, pts, color=None, dash=None, marker='ah', sw=1.6):
        d = ' '.join(('M' if i == 0 else 'L') + f'{x},{y}' for i, (x, y) in enumerate(pts))
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<path d="{d}" fill="none" stroke="{color or self.t["muted"]}" stroke-width="{sw}"{da} marker-end="url(#{marker})"/>')
        self.poly(pts)

    def check(self, name):
        """Text must not cross a line or border, overlap another text, or straddle a node's circle."""
        def hits_seg(b, sg, pad=1.0):
            x0, y0, x1, y1 = b[0] + pad, b[1] + pad, b[2] - pad, b[3] - pad
            ax, ay, bx, by = sg
            for i in range(41):
                px, py = ax + (bx - ax) * i / 40, ay + (by - ay) * i / 40
                if x0 < px < x1 and y0 < py < y1:
                    return True
            return False
        for i, (b, s, plate) in enumerate(self.texts):
            if not plate:
                for sg in self.segs:
                    if hits_seg(b, sg):
                        PROBLEMS.append(f'{name}: "{s}" crosses a line or border'); break
            for cx, cy, r in self.circles:
                nx, ny = min(max(cx, b[0]), b[2]), min(max(cy, b[1]), b[3])
                inside = all((px - cx) ** 2 + (py - cy) ** 2 <= r * r for px in (b[0], b[2]) for py in (b[1], b[3]))
                if (nx - cx) ** 2 + (ny - cy) ** 2 < r * r and not inside:
                    PROBLEMS.append(f'{name}: "{s}" overlaps a node'); break
            for b2, s2, _ in self.texts[i + 1:]:
                if b[0] < b2[2] - 1 and b2[0] < b[2] - 1 and b[1] < b2[3] - 1 and b2[1] < b[3] - 1:
                    PROBLEMS.append(f'{name}: "{s}" overlaps "{s2}"')

    def save(self, name, theme):
        if theme == 'light':
            self.check(name)
        self.parts += self.top
        self.add('</svg>')
        (OUT / f'{name}-{theme}.svg').write_text('\n'.join(self.parts) + '\n', encoding='utf-8', newline='\n')


STATUS = {  # how a node is drawn: stroke dash, tag text
    'on': (None, 'default'),
    'single': (None, 'single shot'),
    'life': ('8 4', 'lifelong'),
    'off': ('3 4', 'off'),
    'merge': ('3 4', 'in merge check'),
    'goal': ('1 5', 'goal'),
    'optin': ('3 4', 'opt-in'),
}


def node(s, x, y, w, h, title, sub, kind, status, file=None):
    t = s.t
    col, bg = {'search': (t['search'], t['search_bg']), 'learn': (t['learn'], t['learn_bg']),
               'helper': (t['helper'], t['helper_bg']), 'base': (t['base'], t['base_bg']),
               'check': (t['check'], t['check_bg']), 'io': (t['ink'], t['card'])}[kind]
    dash, tag = STATUS[status]
    if status in ('off', 'goal', 'merge', 'optin'):
        col, bg = (t['goal'] if status == 'goal' else t['off']), 'none'
    s.rect(x, y, w, h, fill=bg, stroke=col, dash=dash, sw=2 if status not in ('goal',) else 1.6)
    s.text(x + 12, y + 24, title, size=15.5, weight=700, color=col if kind != 'io' else t['ink'],
           italic=status == 'goal')
    s.lines(x + 12, y + 44, sub, size=12.5, gap=16, color=t['muted'])
    if status != 'on':                            # a mark only on what is not always on
        pw = len(tag) * 5.9 + 14                  # status label on the top border, never over the text
        s.rect(x + w - pw - 10, y - 8, pw, 16, fill=t['bg'], stroke=col, rx=8, sw=1)
        s.text(x + w - 10 - pw / 2, y + 4, tag, size=10, color=t['muted'], anchor='middle', plate='masked')


# ------------------------------------------------------------------------------------------------------------- banner
def banner(theme, wide=False):
    """wide: 16:5 with the top right corner free, for pages that crop to that shape and lay a label there"""
    t = THEMES[theme]
    s = Svg(1200, 375 if wide else 300, "REI, Recursive Evolving Intelligence",
            'Banner: REI, Recursive Evolving Intelligence. A program-synthesis learner that keeps what it learns, '
            'measured with pre-registered experiments and published negatives. On the right, a real program REI found: '
            'filter(x greater than 6) applied to d_l9238e22e of the input, where d_l9238e22e is a library entry REI had '
            'learned earlier, map(x times 3) over the input.', t)
    if wide:
        s.add('<g transform="translate(0,58)">')
    s.text(60, 128, 'REI', size=84, weight=800)
    s.text(64, 170, 'Recursive Evolving Intelligence', size=26, weight=600, color=t['search'])
    s.text(64, 212, 'A program-synthesis learner that keeps what it learns,', size=17, color=t['muted'])
    s.text(64, 236, 'measured with pre-registered experiments and published negatives.', size=17, color=t['muted'])

    def pill(x, y, label, col, fill, w=None, bold=False):
        w = w or (len(label) * 8.6 + 26)
        s.rect(x - w / 2, y - 16, w, 32, fill=fill, stroke=col, rx=16, sw=2)
        s.text(x, y + 5, label, size=14, mono=True, anchor='middle', weight=700 if bold else 400, color=t['ink'])

    def line(a, b, col, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ''
        s.add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{col}" stroke-width="2"{da}/>')
        s.seg(a[0], a[1], b[0], b[1])
    # the program REI found (later task in assets/scripts/learning_loop.py)
    root, gt, x6, ent, inp = (790, 62), (690, 142), (690, 214), (890, 142), (890, 214)
    for a, b in ((root, gt), (root, ent), (gt, (650, 214)), (gt, (730, 214)), (ent, inp)):
        line((a[0], a[1] + 16), (b[0], b[1] - 16), t['line'])
    pill(*root, 'filter', t['search'], t['card'])
    pill(*gt, 'x > 6', t['faint'], t['card'])
    pill(650, 214, 'x', t['faint'], t['card'], w=40); pill(730, 214, '6', t['faint'], t['card'], w=40)
    pill(*ent, 'd_l9238e22e', t['learn'], t['learn_bg'], bold=True)
    pill(*inp, 'input', t['faint'], t['card'])
    # its definition, learned earlier
    s.add(f'<path d="M958,142 C1000,142 1010,96 1050,96" fill="none" stroke="{t["learn"]}" stroke-width="2" stroke-dasharray="5 4"/>')
    s.add(f'<rect x="996" y="40" width="186" height="210" rx="16" fill="none" stroke="{t["learn"]}" stroke-dasharray="5 4" stroke-width="1.6"/>')
    s.text(1089, 32, 'learned earlier', size=12.5, color=t['learn'], anchor='middle', weight=700)
    m, mul, mi = (1089, 96), (1050, 170), (1140, 170)
    for a, b in ((m, mul), (m, mi)):
        line((a[0], a[1] + 16), (b[0], b[1] - 16), t['line'])
    pill(*m, 'map', t['learn'], t['card']); pill(*mul, 'x * 3', t['faint'], t['card'], w=70)
    pill(*mi, 'input', t['faint'], t['card'], w=70)
    s.text(790, 268, 'a program REI found by calling a piece it had learned', size=12.5, color=t['muted'], anchor='middle')
    if wide:
        s.top.append('</g>')
    s.save('banner-wide' if wide else 'banner', theme)


# ------------------------------------------------------------------------------- detailed component map (block)
def components(theme):
    t = THEMES[theme]
    s = Svg(1200, 900, "How REI's components combine",
            "Component map of REI, drawn from the code. Examples enter, are typed and routed, then a search plan runs "
            "stages in order (deduction, composition, bidirectional search with acquired witness functions, recall of "
            "past solutions, a concept graph, decomposition, a routed state-machine specialist), each within its share "
            "of an exact work budget. Three small learned helpers only propose or schedule. Every candidate is checked "
            "against the examples by the kernel before it is returned. In lifelong learning, solutions are consolidated "
            "into named library entries and procedural memories that later searches use; the lineage stores the state "
            "write-once. A work meter and a Rust core underlie everything. Goals that are not built are drawn dotted.", t)
    s.text(30, 44, "How REI's components combine", size=24, weight=800)
    s.text(30, 68, 'Drawn from rei/solver.py and rei/defaults.py; every box is listed with its file in assets/SOURCES.md. '
           '"Brain" is an analogy.', size=13, color=t['muted'])
    # inputs
    node(s, 30, 100, 175, 74, 'Examples in', ['a few input-output', 'pairs, nothing else'], 'io', 'on')
    node(s, 30, 200, 175, 90, 'Types and routing', ['value types, strings,', 'routes state-machine', 'tasks to a specialist'], 'base', 'on')
    s.arrow([(117, 174), (117, 198)])
    s.arrow([(205, 245), (228, 245)])
    # search plan container
    s.rect(230, 92, 450, 480, fill='none', stroke=t['search'], rx=14, sw=1.2, dash='2 3')
    s.text(246, 116, 'Search plan: stages in order, each with a budget share', size=13, weight=700, color=t['search'])
    col1, col2, w = 246, 466, 200
    node(s, col1, 130, w, 104, 'Deduction', ['works back from the outputs:', 'chains, maps and filters,', 'body induction, constants'], 'search', 'on')
    node(s, col1 + 10, 240, w - 10, 56, 'Relative comparisons', ['vs. sum, max, length'], 'search', 'on')
    node(s, col1, 304, w, 74, 'Composition', ['pairs two partial', 'programs by lookup'], 'search', 'single')
    node(s, col1, 390, w, 92, 'Bidirectional search', ['forward enumeration meets', 'acquired witness functions', 'working backward'], 'search', 'on')
    node(s, col2, 130, w, 74, 'Recall (MAC/FAC)', ['finds similar past', 'solutions by analogy'], 'search', 'on')
    node(s, col2, 216, w, 74, 'Concept graph', ['combines remembered', 'concepts'], 'search', 'on')
    node(s, col2, 302, w, 74, 'Decomposition', ['splits the task into', 'sub-goals'], 'search', 'on')
    node(s, col2, 390, w, 92, 'State-machine', ['conditional trees,', 'only for routed tasks'], 'search', 'single')
    s.text(246, 512, 'The first program that fits the examples wins; unused budget', size=12, color=t['muted'])
    s.text(246, 528, 'passes on. Library entries and memories are offered to the', size=12, color=t['muted'])
    s.text(246, 544, 'stages as operators.', size=12, color=t['muted'])
    # helpers
    s.rect(700, 92, 220, 330, fill='none', stroke=t['helper'], rx=14, sw=1.2, dash='2 3')
    s.text(714, 116, 'Small learned helpers', size=13, weight=700, color=t['helper'])
    s.text(714, 132, 'trained offline; they only', size=11.5, color=t['muted'])
    s.text(714, 146, 'propose or schedule', size=11.5, color=t['muted'])
    node(s, 712, 158, 196, 80, 'Operand scorer', ['ranks values to combine', '(CrossBeam-style)'], 'helper', 'single')
    node(s, 712, 246, 196, 80, 'Verifier', ['reranks candidate', 'programs'], 'helper', 'single')
    node(s, 712, 334, 196, 80, 'Scheduling policy', ['decides when extra', 'hypotheses are worth it'], 'helper', 'single')
    s.arrow([(700, 255), (682, 255)], color=t['helper'], marker='ahv', dash='5 3')
    # check and output
    node(s, 950, 100, 220, 74, 'Program out', ['a small program in', "REI's typed language"], 'io', 'on')
    node(s, 950, 432, 220, 104, 'Check', ['the kernel runs each', 'candidate on every example;', 'only exact fits pass'], 'check', 'on')
    s.arrow([(680, 484), (948, 484)])
    s.arrow([(1060, 432), (1060, 176)])
    s.text(1072, 300, 'only a checked', size=11.5, color=t['muted'])
    s.text(1072, 315, 'program leaves', size=11.5, color=t['muted'])
    s.text(700, 440, 'A learned helper can reorder', size=11.5, color=t['muted'])
    s.text(700, 455, 'or skip work, never accept', size=11.5, color=t['muted'])
    s.text(700, 470, 'an answer.', size=11.5, color=t['muted'])
    # learning band
    s.rect(230, 600, 940, 122, fill='none', stroke=t['learn'], rx=14, sw=1.2, dash='2 3')
    s.text(1158, 619, 'Learning: what is kept between tasks', size=13, weight=700, color=t['learn'], anchor='end')
    node(s, 246, 636, 170, 78, 'Consolidation', ['recurring parts', 'become named entries'], 'learn', 'life')
    node(s, 426, 636, 140, 78, 'Library', ['entries call', 'earlier ones'], 'learn', 'on')
    node(s, 576, 636, 160, 78, 'Solution memory', ['solved programs,', 'recalled by analogy'], 'learn', 'life')
    node(s, 746, 636, 150, 78, 'Context memory', ['programs with all', 'their dependencies'], 'learn', 'optin')
    node(s, 906, 636, 130, 78, 'Taught store', ['self-solved', 'families, gated'], 'learn', 'on')
    node(s, 1046, 636, 114, 78, 'Lineage', ['write-once,', 'hash-verified'], 'learn', 'optin')
    s.arrow([(1170, 137), (1186, 137), (1186, 584), (346, 584), (346, 634)], color=t['learn'], marker='aht')
    s.text(1178, 576, 'solved programs are learned (lifelong)', size=11.5, color=t['learn'], anchor='end')
    s.arrow([(496, 636), (496, 575)], color=t['learn'], marker='aht')
    s.arrow([(656, 636), (656, 575)], color=t['learn'], marker='aht')
    # foundation
    node(s, 30, 738, 380, 64, 'Work meter', ['exact, deterministic: Python and Rust charge the same'], 'base', 'on')
    node(s, 422, 738, 300, 64, 'Rust core', ['enumerators and kernel, tested equal to Python'], 'base', 'on')
    node(s, 734, 738, 436, 64, 'Kernel', ['typed functional language with size, depth and fuel limits'], 'base', 'on')
    # goals and experiments
    s.text(30, 834, 'Experimental or goals:', size=12.5, weight=700, color=t['muted'])
    items = [('search inside the learning loop (off)', 'off'), ('asking for lessons (goal)', 'goal'),
             ('a model of its own competence (goal)', 'goal'), ('EDEN world learner (separate)', 'off')]
    x = 190
    for label, st in items:
        wbox = 10 + len(label) * 6.9
        s.rect(x, 818, wbox, 24, fill='none', stroke=t['goal'] if st == 'goal' else t['off'], rx=12, dash=STATUS[st][0], sw=1.4)
        s.text(x + wbox / 2, 834, label, size=11.5, color=t['muted'], anchor='middle', italic=st == 'goal')
        x += wbox + 12
    # legend
    lx = 30
    s.text(lx, 876, 'Outline:', size=11.5, weight=700, color=t['muted'])
    lx += 58
    for st, lab in (('on', 'solid, no mark: always on'), ('life', 'long dash: lifelong learning'),
                    ('off', 'short dash: opt-in or off'), ('goal', 'dotted: goal, not built')):
        s.add(f'<line x1="{lx}" y1="872" x2="{lx + 34}" y2="872" stroke="{t["muted"]}" stroke-width="2"'
              + (f' stroke-dasharray="{STATUS[st][0]}"' if STATUS[st][0] else '') + '/>')
        s.text(lx + 42, 876, lab, size=11.5, color=t['muted'])
        lx += 42 + len(lab) * 6.6 + 26
    s.save('components', theme)


# ------------------------------------------------------------------------------------------------- network ("brain")
# Every node and edge here exists in the code; assets/SOURCES.md lists each with its file. (x, y, r, label, sub, region,
# mark): mark is '' for always on, else a short note.
NET_NODES = {   # (x, y, r, label, sub, region, ring) ring: '' solid, 'life' long dash, 'opt' short dash
    'examples': (88, 190, 30, 'Examples', 'pairs only', 'perception', ''),
    'types': (88, 345, 28, 'Types, routing', 'value types', 'perception', ''),
    'compose': (245, 160, 26, 'Composition', '1  single shot', 'search', ''),
    'deduce': (370, 160, 40, 'Deduction', '2  incl. relative comparisons', 'search', ''),
    'bidir': (500, 160, 40, 'Bidirectional', '3  acquired witnesses', 'search', ''),
    'recall': (500, 320, 30, 'Recall', '4  MAC/FAC', 'search', ''),
    'graph': (370, 320, 28, 'Concept graph', '5', 'search', ''),
    'decomp': (245, 320, 32, 'Decomposition', '6', 'search', ''),
    'sm': (245, 440, 22, 'State machines', 'routed, single shot', 'search', ''),
    'textbook': (352, 484, 14, 'Textbook', 'single shot', 'search', ''),
    'nc2': (660, 165, 22, 'Operand scorer', 'proposes', 'helper', ''),
    'policy': (660, 255, 22, 'Policy', 'when to try more', 'helper', ''),
    'verifier': (660, 345, 22, 'Verifier', 'reranks', 'helper', ''),
    'alts': (660, 470, 22, 'Alternatives', 'single shot', 'gate', ''),
    'check': (800, 462, 42, 'Check', 'every example', 'gate', ''),
    'program': (925, 462, 28, 'Program', 'the answer', 'gate', ''),
    'taught': (100, 670, 24, 'Taught store', 'gated', 'learn', ''),
    'library': (320, 670, 42, 'Library', 'named entries', 'learn', ''),
    'consol': (585, 670, 32, 'Consolidation', 'lifelong', 'learn', 'life'),
    'memory': (820, 670, 30, 'Solution memory', 'lifelong', 'learn', 'life'),
    'context': (215, 598, 16, 'Context memory', 'opt-in', 'learn', 'opt'),
    'lineage': (450, 716, 16, 'Lineage', 'opt-in', 'learn', 'opt'),
}
REGIONS = [  # (key, x, y, w, h, title)
    ('perception', 18, 100, 140, 318, 'Perception'),
    ('search', 182, 100, 380, 418, 'Search'),
    ('helper', 578, 96, 176, 318, 'Helpers, single shot'),
    ('gate', 578, 424, 402, 124, ''),
    ('learn', 18, 552, 962, 206, 'Memory and learning'),
]


def _edge(s, a, b, color, width=1.6, dash=None, marker='ah', bend=0.0, label=None, lpos=0.5, ldy=-6, cls=None, ctrl=None):
    import math
    (x1, y1, r1), (x2, y2, r2) = a, b
    if ctrl:                                   # leave and arrive along the tangents of an explicit control point
        cx, cy = ctrl
        a1 = math.atan2(cy - y1, cx - x1); a2 = math.atan2(y2 - cy, x2 - cx)
        sx, sy = x1 + math.cos(a1) * (r1 + 3), y1 + math.sin(a1) * (r1 + 3)
        ex, ey = x2 - math.cos(a2) * (r2 + 5), y2 - math.sin(a2) * (r2 + 5)
        mx, my = cx, cy
    else:
        dx, dy = x2 - x1, y2 - y1; d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        sx, sy = x1 + ux * (r1 + 3), y1 + uy * (r1 + 3)
        ex, ey = x2 - ux * (r2 + 5), y2 - uy * (r2 + 5)
        mx, my = (sx + ex) / 2 - uy * bend, (sy + ey) / 2 + ux * bend
    da = f' stroke-dasharray="{dash}"' if dash else ''
    c = f' class="{cls}"' if cls else ''
    if not cls:
        s.poly([((1 - u) ** 2 * sx + 2 * (1 - u) * u * mx + u * u * ex, (1 - u) ** 2 * sy + 2 * (1 - u) * u * my + u * u * ey)
                for u in (i / 24 for i in range(25))])
    s.add(f'<path{c} d="M{sx:.1f},{sy:.1f} Q{mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}" fill="none" stroke="{color}" '
          f'stroke-width="{width}"{da}' + (f' marker-end="url(#{marker})"' if marker else '') + '/>')
    if label:
        lx = (1 - lpos) ** 2 * sx + 2 * (1 - lpos) * lpos * mx + lpos ** 2 * ex
        ly = (1 - lpos) ** 2 * sy + 2 * (1 - lpos) * lpos * my + lpos ** 2 * ey
        s.text(lx, ly + ldy, label, size=11.5, color=color, anchor='middle', weight=600, plate=True)


def brain(theme):
    t = THEMES[theme]
    s = Svg(1000, 900, 'How REI thinks',
            "Network of REI's components, drawn from the code. Perception: examples come in and are typed and routed. "
            "Search: six stages run in plan order (composition, deduction including relative comparisons, bidirectional "
            "search with acquired witnesses, recall, concept graph, decomposition), and routed tasks go to a state-machine "
            "specialist. If nothing fits, a textbook of ready-made functions is tried last. Learned helpers (operand scorer, scheduling policy, verifier) only propose or rerank. Every "
            "candidate passes the check, which runs it on every example, before it becomes the answer. The solving route "
            "runs from the examples through the six stages and the check to the program. The learning route runs from the "
            "checked program to consolidation, the library of named entries and back into the search; solved programs are "
            "also remembered for recall. Context memory and the lineage, which saves the library and memories, are opt-in. "
            "A work meter, a Rust core and the kernel underlie everything.", t)
    s.add('<style>.flow{stroke-dasharray:2 16;stroke-linecap:round;opacity:.9;animation:rei-flow 1.6s linear infinite}'
          '@keyframes rei-flow{to{stroke-dashoffset:-36}}'
          '@media (prefers-reduced-motion: reduce){.flow{animation:none;opacity:0}}</style>')
    s.text(24, 42, 'How REI thinks', size=24, weight=800)
    s.text(24, 66, '"Thinks" and "brain" are analogies. Every node and connection exists in the code (assets/SOURCES.md).',
           size=13.5, color=t['muted'])
    rc = {'perception': t['base'], 'search': t['search'], 'helper': t['helper'], 'gate': t['check'], 'learn': t['learn']}
    rbg = {'perception': t['base_bg'], 'search': t['search_bg'], 'helper': t['helper_bg'], 'gate': t['check_bg'], 'learn': t['learn_bg']}
    for key, x, y, w, h, title in REGIONS:
        s.rect(x, y, w, h, fill=rbg[key], stroke=rc[key], rx=22, sw=1, fo=0.55, so=0.45)
        if title:
            s.text(x + 14, y + 22, title, size=13, weight=700, color=rc[key])
    N = {k: (v[0], v[1], v[2]) for k, v in NET_NODES.items()}
    solve, learn, helper = t['search'], t['learn'], t['helper']

    def route(a, b, color, marker, width, ctrl=None):
        _edge(s, a, b, color, width, ctrl=ctrl, marker=marker)
        _edge(s, a, b, t['bg'], width * 0.45, ctrl=ctrl, marker=None, cls='flow')
    # solving route: examples, types, the six stages in plan order, alternatives, check, program
    route((88, 262, 0), N['types'], solve, 'ahs', 2.8)
    route(N['types'], N['compose'], solve, 'ahs', 2.8, ctrl=(205, 170))
    for a, b in (('compose', 'deduce'), ('deduce', 'bidir'), ('recall', 'graph'), ('graph', 'decomp')):
        route(N[a], N[b], solve, 'ahs', 2.4)
    route((500, 244, 0), N['recall'], solve, 'ahs', 2.4)
    route((245, 382, 0), (566, 470, 0), solve, None, 2.4, ctrl=(300, 445))
    route((566, 470, 0), N['alts'], solve, 'ahs', 2.8)
    route(N['alts'], N['check'], solve, 'ahs', 2.8)
    route(N['check'], N['program'], solve, 'ahs', 2.8)
    s.text(552, 504, 'first fit leaves', size=11.5, color=solve, weight=600, anchor='end')
    # other connections
    _edge(s, (352, 432, 0), N['textbook'], solve, 1.4, dash='5 3', marker='ahs')
    _edge(s, N['types'], N['sm'], t['faint'], 1.3, bend=-20, label='routes', lpos=0.62, ldy=16)
    _edge(s, N['nc2'], N['check'], helper, 1.4, dash='5 3', marker='ahv', ctrl=(800, 165), label='candidates', lpos=0.42, ldy=-2)
    _edge(s, N['policy'], N['alts'], helper, 1.4, dash='5 3', marker='ahv', ctrl=(780, 310))
    _edge(s, (660, 404, 0), N['alts'], helper, 1.4, dash='5 3', marker='ahv')
    _edge(s, N['taught'], N['library'], learn, 1.6, marker='aht', label='gated', lpos=0.5, ldy=-6)
    _edge(s, N['context'], (235, 520, 0), learn, 1.3, dash='3 4', marker='aht', label='activated', lpos=0.5, ldy=4)
    _edge(s, (792, 662, 0), (552, 520, 0), learn, 1.8, ctrl=(690, 575), marker='aht', label='recalled by 4, 5', lpos=0.5, ldy=-2)
    _edge(s, N['library'], N['lineage'], learn, 1.3, dash='3 4', marker='aht', label='saved', lpos=0.5, ldy=-4)
    # learning route: program -> consolidation -> library -> search; program -> solution memory
    route((956, 470, 0), N['consol'], learn, 'aht', 4, ctrl=(1000, 610))
    route((956, 478, 0), N['memory'], learn, 'aht', 4, ctrl=(1010, 650))
    route(N['consol'], N['library'], learn, 'aht', 4)
    route((320, 628, 0), (320, 520, 0), learn, 'aht', 4)
    s.text(336, 574, 'named entries,', size=12, color=learn, weight=700)
    s.text(336, 589, 'offered to every stage', size=12, color=learn, weight=700)
    # nodes
    for k, (x, y, r, label, sub, region, ring) in NET_NODES.items():
        col = rc[region]
        dash = ' stroke-dasharray="4 3"' if ring == 'opt' else (' stroke-dasharray="9 4"' if ring == 'life' else '')
        s.circle(x, y, r, f'fill="{t["card"]}" stroke="{col}" stroke-width="{3 if r >= 40 else 2.4}"{dash}')
        if k == 'check':
            s.add(f'<circle cx="{x}" cy="{y}" r="{r - 7}" fill="{t["check_bg"]}" stroke="{col}" stroke-width="1.4"/>')
        s.add(f'<circle cx="{x}" cy="{y}" r="{max(5, r * 0.28):.1f}" fill="{col}" fill-opacity="0.85"/>')
        num = sub[:1] if sub[:1].isdigit() else ''
        if num:
            s.text(x, y + 5, num, size=14, weight=800, color=t['card'], anchor='middle')
        rest = sub[1:].strip() if num else sub
        if k in ('lineage', 'textbook'):
            s.text(x + r + 8, y - 2, label, size=14, weight=700, color=t['ink'])
            s.text(x + r + 8, y + 13, rest, size=11.5, color=t['muted'])
            continue
        s.text(x, y + r + 17, label, size=14.5, weight=700, color=t['ink'], anchor='middle')
        if rest:
            s.text(x, y + r + 32, rest, size=11.5, color=t['muted'], anchor='middle')
    # base layer
    for x, w, title, sub in ((18, 310, 'Work meter', 'charges every stage, Python = Rust'),
                             (342, 310, 'Rust core', 'runs the enumerators'),
                             (666, 314, 'Kernel', 'executes every candidate')):
        s.rect(x, 774, w, 50, fill=t['base_bg'], stroke=t['base'], rx=12, sw=1, so=0.6)
        s.text(x + 14, 796, title, size=14, weight=700, color=t['base'])
        s.text(x + 14, 814, sub, size=11.5, color=t['muted'])
    # legend
    y = 856
    s.add(f'<line x1="24" y1="{y - 4}" x2="60" y2="{y - 4}" stroke="{solve}" stroke-width="3"/>')
    s.text(68, y, 'solving route', size=12.5, color=t['muted'])
    s.add(f'<line x1="170" y1="{y - 4}" x2="206" y2="{y - 4}" stroke="{learn}" stroke-width="4"/>')
    s.text(214, y, 'learning route', size=12.5, color=t['muted'])
    s.add(f'<line x1="322" y1="{y - 4}" x2="358" y2="{y - 4}" stroke="{helper}" stroke-width="1.6" stroke-dasharray="5 3"/>')
    s.text(366, y, 'helper: proposes, never decides', size=12.5, color=t['muted'])
    s.text(24, y + 24, 'Numbers give the plan order. A long-dashed ring: lifelong learning only; a short-dashed ring: opt-in. '
           'The answer leaves only through the check.', size=12, color=t['faint'])
    s.save('brain', theme)


# ------------------------------------------------------------------------------------------------------ worked example
def worked(theme):
    t = THEMES[theme]
    s = Svg(1200, 430, 'One task, start to finish',
            'Worked example, run for real: a made-up task, keep the even numbers and triple them, given as four '
            'input-output pairs. In the single-shot profile, deduction, the first stage, found the program map(x times 3) '
            'over filter(even); the other stages were not needed. The kernel checked '
            'it on all four examples and on an unseen input, 10, 3, 12, giving 30, 36.', t)
    s.text(30, 44, 'One task, start to finish', size=24, weight=800)
    s.text(30, 68, 'A made-up task, run for real (assets/scripts/worked_example.py; single-shot profile, work budget 10 reference s).', size=13, color=t['muted'])
    # examples
    s.rect(30, 92, 270, 220, fill=t['card'], stroke=t['line'])
    s.text(46, 118, 'Examples given', size=14.5, weight=700)
    rows = [('[1, 2, 3, 4]', '[6, 12]'), ('[6, 5, 0]', '[18, 0]'), ('[7, 9]', '[]'), ('[8]', '[24]')]
    for i, (a, b) in enumerate(rows):
        y = 152 + i * 36
        s.text(46, y, a, size=14, mono=True)
        s.text(170, y, '->', size=14, mono=True, color=t['faint'])
        s.text(200, y, b, size=14, mono=True)
    s.text(46, 298, 'No description, only pairs.', size=12, color=t['muted'])
    s.arrow([(300, 200), (330, 200)])
    # stages
    s.rect(332, 92, 330, 220, fill='none', stroke=t['search'], dash='2 3', sw=1.2)
    s.text(348, 118, 'Search plan', size=14.5, weight=700, color=t['search'])
    stages = ['Deduction', 'Composition', 'Bidirectional', 'Recall', 'Concept graph', 'Decomposition']
    for i, st in enumerate(stages):
        y = 134 + i * 28
        hit = i == 0
        s.rect(348, y, 298, 22, fill=t['search_bg'] if hit else 'none', stroke=t['search'] if hit else t['line'], rx=6,
               dash=None if hit else '3 3', sw=1.4)
        s.text(358, y + 16, st, size=12.5, weight=700 if hit else 400, color=t['ink'] if hit else t['faint'])
        s.text(636, y + 16, 'found it' if hit else 'not needed', size=11.5, anchor='end',
               color=t['search'] if hit else t['faint'])
    s.arrow([(662, 200), (692, 200)])
    # program tree
    s.rect(694, 92, 250, 220, fill=t['card'], stroke=t['line'])
    s.text(710, 118, 'Program found', size=14.5, weight=700)
    def tn(x, y, label, col, w=80):
        s.rect(x - w / 2, y - 15, w, 26, fill=t['bg'], stroke=col, rx=13, sw=1.4)
        s.text(x, y + 3, label, size=12.5, mono=True, anchor='middle')
    tn(800, 150, 'map', t['search']); tn(745, 210, 'x * 3', t['faint']); tn(862, 210, 'filter', t['search'])
    tn(818, 270, 'even', t['faint'], 70); tn(900, 270, 'input', t['faint'], 70)
    for a, b in (((800, 163), (745, 196)), ((800, 163), (862, 196)), ((862, 223), (818, 256)), ((862, 223), (900, 256))):
        s.add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{t["line"]}" stroke-width="1.5"/>')
        s.seg(a[0], a[1], b[0], b[1])
    s.arrow([(944, 200), (974, 200)])
    # check
    s.rect(976, 92, 194, 220, fill=t['check_bg'], stroke=t['check'])
    s.text(992, 118, 'Checked', size=14.5, weight=700, color=t['check'])
    s.lines(992, 146, ['all 4 examples: pass', '', 'unseen input', '[10, 3, 12]', '-> [30, 36]: pass'], size=13, gap=21)
    s.text(30, 350, 'The program in REI\'s language:', size=13, color=t['muted'])
    s.text(30, 374, 'h_map(d_mul(x, 3), h_filter(d_even(x), input))', size=14.5, mono=True)
    s.text(30, 404, 'One example for illustration, not evidence. The search stages after deduction were not needed for this task.',
           size=12, color=t['faint'])
    s.save('worked-example', theme)


# ------------------------------------------------------------------------------------------------------- learning loop
def loop(theme):
    t = THEMES[theme]
    s = Svg(1200, 420, 'The learning loop',
            'Learning loop, run for real in the lifelong profile without taught knowledge: REI solved two made-up tasks, '
            'triple each number and triple each number after the first. Consolidation stored their recurring parts as '
            'named library entries, one of them d_l9238e22e, triple each. A later task, keep the tripled values above 6, '
            'was solved by decomposition as filter(x greater than 6) applied to d_l9238e22e of the input. A fresh REI '
            'without the library found no answer within the same work budget.', t)
    s.text(30, 44, 'The learning loop: a solution becomes a named piece that later solutions use', size=24, weight=800)
    s.text(30, 68, 'A real run (assets/scripts/learning_loop.py; lifelong profile, no taught knowledge, work budget 10 reference s per task).', size=13, color=t['muted'])
    boxes = [
        (30, 'Solve', t['search'], t['search_bg'], ['"triple each"', 'and "triple each', 'after the first"'], 'map(x * 3, input)', 'found by deduction'),
        (320, 'Consolidate', t['learn'], t['learn_bg'], ['recurring parts of', 'solutions become', 'named entries'], 'd_l9238e22e', '= map(x * 3, input)'),
        (610, 'Reuse', t['search'], t['search_bg'], ['new task: "keep the', 'tripled values', 'above 6"'], 'filter(x > 6,', '  d_l9238e22e(input))'),
        (900, 'Without it', t['off'], 'none', ['a fresh REI with', 'no library, same', 'task and budget'], 'no answer', 'within the budget'),
    ]
    for x, title, col, bg, sub, code1, code2 in boxes:
        s.rect(x, 96, 270, 230, fill=bg, stroke=col, dash='3 4' if title == 'Without it' else None, sw=2)
        s.text(x + 16, 126, title, size=17, weight=800, color=col)
        s.lines(x + 16, 156, sub, size=13, gap=18, color=t['muted'])
        s.rect(x + 14, 230, 242, 70, fill=t['card'], stroke=t['line'], rx=8)
        s.text(x + 26, 258, code1, size=13.5, mono=True)
        s.text(x + 26, 282, code2, size=13, mono=True, color=t['muted'] if title in ('Consolidate', 'Solve', 'Without it') else t['ink'])
    s.arrow([(300, 210), (318, 210)], color=t['learn'], marker='aht')
    s.arrow([(590, 210), (608, 210)], color=t['learn'], marker='aht')
    s.text(30, 360, 'Entries are content-addressed (the name is a hash of the program), can call earlier entries by name, and are '
           'offered to every search stage.', size=13, color=t['muted'])
    s.text(30, 388, 'One example for illustration, not evidence. Learning from its own solutions supplies few of the concepts REI '
           'lacks on the development tasks (see Results).', size=12, color=t['faint'])
    s.save('learning-loop', theme)


# ------------------------------------------------------------------------------------------------------------ results
def results(theme, v):
    t = THEMES[theme]
    s = Svg(1200, 620, 'Results, with right and wrong answers',
            'Results chart. Left: right and wrong answers on 724 development tasks at a work budget of 10 reference '
            f'seconds, from {v["score_190"][0]} right and {v["score_190"][1]} wrong for an earlier default to '
            f'{v["score_300"][0]} right and {v["score_300"][1]} wrong today. Middle: on sealed task families, a library '
            f'grown recursively solved {v["ab2_recursive"]} of 160 harder tasks, against {v["ab2_onestep"]} for a library '
            f'learned once and {v["ab2_none"]} with no library, in one run. Right: on 127 published string tasks, REI '
            f'solved {v["arena"][0]} and CrossBeam {v["arena"][1]}. Below: what did not work.', t)
    s.text(30, 44, 'Results', size=24, weight=800)
    s.text(30, 68, 'Generated by assets/make_graphics.py from committed records (each number is checked against its record). '
           'Development evidence unless stated.', size=13, color=t['muted'])
    # panel A: scoreboard
    x0, y0, ph = 30, 96, 300
    s.rect(x0, y0, 520, 360, fill=t['card'], stroke=t['line'])
    s.text(x0 + 16, y0 + 26, 'Scoreboard: 724 development tasks', size=15, weight=700)
    s.text(x0 + 16, y0 + 44, 'right and wrong answers, work budget 10 reference s', size=12, color=t['muted'])
    base, top = y0 + 300, 315.0
    for gv in (0, 100, 200, 300):
        yy = base - gv / top * 230
        s.add(f'<line x1="{x0 + 40}" y1="{yy:.1f}" x2="{x0 + 504}" y2="{yy:.1f}" stroke="{t["grid"]}" stroke-width="1"/>')
        s.text(x0 + 34, yy + 4, str(gv), size=10.5, color=t['faint'], anchor='end')
    for i, (label, key) in enumerate(SCOREBOARD):
        r, wr = v[key]
        cx = x0 + 50 + i * 77
        hr, hw = r / top * 230, wr / top * 230
        s.add(f'<rect x="{cx}" y="{base - hr:.1f}" width="46" height="{hr:.1f}" fill="{t["right"]}" rx="3"/>')
        s.add(f'<rect x="{cx + 50}" y="{base - hw:.1f}" width="22" height="{hw:.1f}" fill="{t["wrong"]}" rx="2"/>')
        s.text(cx + 23, base - hr - 6, str(r), size=12.5, weight=700, anchor='middle')
        s.text(cx + 61, base - hw - 6, str(wr), size=11.5, color=t['wrong'], anchor='middle')
        s.text(cx + 36, base + 18, label, size=11, anchor='middle', color=t['muted'])
    s.add(f'<rect x="{x0 + 16}" y="{y0 + 54}" width="12" height="12" fill="{t["right"]}" rx="2"/>')
    s.text(x0 + 34, y0 + 65, 'right', size=11.5, color=t['muted'])
    s.add(f'<rect x="{x0 + 80}" y="{y0 + 54}" width="12" height="12" fill="{t["wrong"]}" rx="2"/>')
    s.text(x0 + 98, y0 + 65, 'wrong: fits the examples, fails hidden cases', size=11.5, color=t['muted'])
    s.text(x0 + 16, y0 + 344, 'The last bar adds a textbook of ready-made functions. Accounting: v8+graph0 in the last three.', size=10.5, color=t['faint'])
    # panel B: AB-2
    x1 = 566
    s.rect(x1, y0, 290, 360, fill=t['card'], stroke=t['line'])
    s.text(x1 + 16, y0 + 26, 'Learning that compounds', size=15, weight=700)
    s.lines(x1 + 16, y0 + 44, ['sealed families, harder tasks (of 160),', 'one run, written by same-vendor models'], size=12, color=t['muted'])
    bars = [('no library', v['ab2_none'], t['other']), ('learned once', v['ab2_onestep'], t['other']),
            ('grown recursively', v['ab2_recursive'], t['learn'])]
    for i, (lab, val, col) in enumerate(bars):
        yy = y0 + 110 + i * 70
        s.text(x1 + 16, yy, lab, size=12.5, color=t['muted'])
        wbar = max(3, val / 40 * 230)
        s.add(f'<rect x="{x1 + 16}" y="{yy + 8}" width="{wbar:.1f}" height="22" fill="{col}" rx="3"/>')
        s.text(x1 + 22 + wbar, yy + 25, str(val), size=13, weight=700)
    s.lines(x1 + 16, y0 + 318, ['an older configuration; one family gives', '17 of the 31; not yet repeated'], size=11.5, color=t['faint'])
    # panel C: ARENA
    x2 = 872
    s.rect(x2, y0, 298, 360, fill=t['card'], stroke=t['line'])
    s.text(x2 + 16, y0 + 26, 'Against an outside system', size=15, weight=700)
    s.lines(x2 + 16, y0 + 44, ["CrossBeam's 127 published string", 'tasks, 30 s per task'], size=12, color=t['muted'])
    for i, (lab, val, col) in enumerate((('REI (one CPU core)', v['arena'][0], t['right']), ('CrossBeam (CPU + GPU)', v['arena'][1], t['other']))):
        yy = y0 + 120 + i * 80
        s.text(x2 + 16, yy, lab, size=12.5, color=t['muted'])
        wbar = val / 127 * 230
        s.add(f'<rect x="{x2 + 16}" y="{yy + 8}" width="{wbar:.1f}" height="24" fill="{col}" rx="3"/>')
        s.text(x2 + 22 + wbar, yy + 26, str(val), size=13, weight=700)
    s.lines(x2 + 16, y0 + 300, ['REI is behind; more time did not help', 'after 10 s. Public tasks; an earlier REI.'], size=11.5, color=t['faint'])
    # negatives
    s.rect(30, 472, 1140, 128, fill='none', stroke=t['wrong'], dash='3 4', sw=1.4)
    s.text(46, 498, 'What did not work (kept as results)', size=15, weight=700, color=t['wrong'])
    neg = ['Knowledge accumulated across curricula made later curricula worse; three remedies failed.',
           f"REI's own learning loop on today's search added +{v['onerei']} on harder development tasks where +20 was required.",
           f"Lessons with worked steps: {v['cur2'][0]} solved against {v['cur2'][1]} without, short of the required +10.",
           f"Smaller lessons opened {v['smaller'][0]} of {v['smaller'][1]} hard concepts where 5 were required.",
           'Most solves on the scoreboard come from developer-written search stages, not from knowledge REI acquired.']
    s.lines(46, 522, ['- ' + n for n in neg], size=12.5, gap=17, color=t['ink'])
    s.save('results', theme)


# ------------------------------------------------------------------------------------------------------------ roadmap
def roadmap(theme):
    t = THEMES[theme]
    s = Svg(1200, 520, 'Roadmap to the long-term goals',
            'Roadmap. Built and measured: example-driven synthesis on one core, exact work accounting, a recursive named '
            'library, memory of solved programs, a write-once lineage, pre-registered experiments. In progress: procedural '
            'memory inside the learning loop, choosing which learned pieces to offer, text tasks. '
            'Planned: repeating the compounding result on fresh sealed tasks with today\'s '
            'system. Long-term goals, not built: a generalist learner across kinds of tasks, learning that makes later '
            'learning cheaper, and a body in the EDEN world whose learning reaches the solver.', t)
    s.text(30, 44, 'Where it is going', size=24, weight=800)
    s.text(30, 68, 'Built, in progress and planned work on the top row; the long-term goals below are not built or demonstrated.',
           size=13, color=t['muted'])
    cols = [
        (30, 'Built and measured', t['search'], None, ['synthesis from examples on one core', 'exact work accounting, Python = Rust',
                                                      'a recursive library of named entries', 'memory of solved programs',
                                                      'pre-registered experiments,', 'negatives kept']),
        (420, 'In progress', t['learn'], '8 4', ['procedural memory inside the', 'learning loop',
                                                 'choosing which pieces to offer', 'text tasks']),
        (810, 'Planned', t['base'], '3 4', ['repeat the compounding result', 'on fresh sealed tasks, with',
                                           "today's system", 'a confirmatory run on material', 'REI has never seen']),
    ]
    for x, title, col, dash, items in cols:
        s.rect(x, 90, 360, 210, fill='none', stroke=col, dash=dash, sw=2)
        s.text(x + 18, 120, title, size=16.5, weight=800, color=col)
        s.lines(x + 18, 150, items, size=13.5, gap=22, color=t['ink'])
    s.arrow([(392, 195), (418, 195)])
    s.arrow([(782, 195), (808, 195)], dash='3 4')
    # the long-term goals, prominent and labeled as goals
    s.rect(30, 324, 1140, 170, fill=t['helper_bg'], stroke=t['helper'], dash='1 5', sw=2.2, rx=16)
    s.text(50, 356, 'Long-term goals (not built)', size=20, weight=800, color=t['helper'])
    goals = [('A generalist learner', ['one REI that learns many kinds', 'of tasks, not one benchmark']),
             ('Learning that improves learning', ['what REI learns makes later', 'learning cheaper (not yet tested)']),
             ('A body in EDEN', ['learning in a world, with what is', 'learned there reaching the solver'])]
    for i, (g, sub) in enumerate(goals):
        x = 50 + i * 375
        s.text(x, 398, g, size=18.5, weight=800, color=t['ink'], italic=True)
        s.lines(x, 426, sub, size=14, gap=21, color=t['muted'])
    s.arrow([(600, 300), (600, 322)], dash='1 4')
    s.save('roadmap', theme)


def main():
    v = check_data()
    for theme in THEMES:
        banner(theme); banner(theme, wide=True); brain(theme); components(theme); worked(theme); loop(theme); results(theme, v); roadmap(theme)
    print('wrote', sorted(p.name for p in OUT.glob('*.svg')))
    if PROBLEMS:
        raise SystemExit('text collisions:\n  ' + '\n  '.join(PROBLEMS))


if __name__ == '__main__':
    main()
