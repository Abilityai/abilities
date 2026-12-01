#!/usr/bin/env python3
"""
Agent Fleet Analysis — report generator (PDF + markdown twin).

The report is written for the person who owns the automations, not for the
engineer: page one is the decision (how many to keep, wrap, rebuild, what to do
first, what could go wrong), the decision table follows, and everything that
needs an engineer sits in an appendix.

Usage:
    python3 generate_report.py --data fleet_data.json --output report.pdf [--markdown report.md]
"""

import argparse
import json
import sys
from pathlib import Path

try:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm, mm
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak,
        CondPageBreak,
    )
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
except ImportError:
    print("ERROR: ReportLab not installed. Run: pip install reportlab", file=sys.stderr)
    sys.exit(1)

# ── Fonts: a real TrueType face when the machine has one, Helvetica otherwise ──
FONT_NORMAL, FONT_BOLD, FONT_MONO = 'Helvetica', 'Helvetica-Bold', 'Courier'
_GLYPHS = None          # set of code points the registered TrueType face can draw

_FONT_PAIRS = [
    ('/System/Library/Fonts/Supplemental/Arial.ttf',
     '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
    ('/Library/Fonts/Arial.ttf', '/Library/Fonts/Arial Bold.ttf'),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
     '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
    ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
     '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
    ('/usr/share/fonts/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'),
    ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'),
]


def _register_fonts():
    global FONT_NORMAL, FONT_BOLD, _GLYPHS
    for regular, bold in _FONT_PAIRS:
        if Path(regular).exists() and Path(bold).exists():
            try:
                pdfmetrics.registerFont(TTFont('Report', regular))
                pdfmetrics.registerFont(TTFont('Report-Bold', bold))
                pdfmetrics.registerFontFamily('Report', normal='Report', bold='Report-Bold',
                                              italic='Report', boldItalic='Report-Bold')
                _GLYPHS = (set(pdfmetrics.getFont('Report').face.charToGlyph)
                           & set(pdfmetrics.getFont('Report-Bold').face.charToGlyph))
                FONT_NORMAL, FONT_BOLD = 'Report', 'Report-Bold'
                return
            except Exception:
                continue


_register_fonts()

_SUBSTITUTES = {
    '→': '->', '←': '<-', '⇒': '=>', '▸': '-', '▶': '-', '►': '-', '✓': '', '✔': '',
    '✗': 'x', '✘': 'x', '◷': '', '•': '-', '–': '-', '—': '-', '…': '...', '“': '"',
    '”': '"', '‘': "'", '’': "'", '≥': '>=', '≤': '<=', '×': 'x', '·': '-', '\u00a0': ' ',
    '\u200b': '', '\ufe0f': '', '\t': ' ',
}


def clean(text):
    """Text that the chosen font can draw: no empty boxes, nothing silently lost."""
    if text is None:
        return ''
    out = []
    for ch in str(text):
        o = ord(ch)
        if ch == '\n' or 32 <= o < 127:
            out.append(ch)
        elif _GLYPHS is not None and o in _GLYPHS:
            out.append(ch)
        elif _GLYPHS is None and o < 256 and o >= 160:
            out.append(ch)
        elif ch in _SUBSTITUTES:
            out.append(_SUBSTITUTES[ch])
        # anything else (emoji, symbols no font here has) is left out
    lines = [' '.join(line.split()) for line in ''.join(out).split('\n')]
    return '\n'.join(lines).strip()


def soft_name(name):
    """Names like a_very_long_file_name wrap at word ends instead of mid-word."""
    return ' '.join(tok.replace('_', ' ') if len(tok) > 18 else tok
                    for tok in str(name or '?').split(' '))


def esc(text):
    """Clean + escape for a ReportLab Paragraph. Every data value goes through here."""
    return (clean(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('\n', '<br/>'))


# ── ability.ai palette ────────────────────────────────────────────────────────
PAGE_BG  = HexColor('#F4F4F5')
CARD_BG  = HexColor('#FFFFFF')
CARD_ALT = HexColor('#F5F4F4')
INK      = HexColor('#1D1D1F')
FOIL     = HexColor('#565659')
CHROME   = HexColor('#676A75')
HAIRLINE = HexColor('#D4D4D8')
RED      = HexColor('#DC2828')
GREEN_AB = HexColor('#2F9E6B')
AMBER_AB = HexColor('#C96A3E')
BLUE_AB  = HexColor('#5C6B8C')

VERDICTS = ('keep', 'wrap', 'rebuild')
VERDICT_COLOR = {'keep': GREEN_AB, 'wrap': BLUE_AB, 'rebuild': RED}
VERDICT_HEX = {'keep': '#2F9E6B', 'wrap': '#5C6B8C', 'rebuild': '#DC2828'}
VERDICT_MEANING = {
    'keep': 'Leave it where it is. It is a fixed job done well by a workflow tool.',
    'wrap': 'Leave the workflow as it is. Put an agent and an approval in front of it.',
    'rebuild': 'It is doing judgment work in a tool built for fixed steps. Make it an agent.',
}
PARADIGM_LABEL = {
    'claude-code': 'Claude Code agent', 'n8n': 'n8n workflow', 'framework': 'Agent framework app',
    'freeform-coded': 'Custom AI code', 'script': 'Script', 'zapier': 'Zapier', 'make': 'Make',
}

PAGE_W, PAGE_H = A4
ML = MR = 1.8 * cm
MT = 2.0 * cm
MB = 2.2 * cm
CW = PAGE_W - ML - MR


def ps(name, **kw):
    d = dict(fontName=FONT_NORMAL, fontSize=9, textColor=FOIL, leading=13, spaceAfter=0)
    d.update(kw)
    return ParagraphStyle(name, **d)


TD      = ps('td', fontSize=8, leading=11)
TD_BOLD = ps('td_bold', fontName=FONT_BOLD, fontSize=8.5, textColor=INK, leading=11.5)
TD_SUB  = ps('td_sub', fontSize=7, textColor=CHROME, leading=9.5)
TH      = ps('th', fontName=FONT_BOLD, fontSize=8, textColor=FOIL, leading=11)
BODY    = ps('body', fontSize=9.5, leading=14)
BULLET  = ps('bullet', fontSize=9.5, leading=14, leftIndent=12, spaceAfter=4)
CAPTION = ps('caption', fontSize=7.5, textColor=CHROME, leading=10.5)
MONO    = ps('mono', fontName=FONT_MONO, fontSize=7.5, leading=10)

GRID = [
    ('BOX', (0, 0), (-1, -1), 0.5, HAIRLINE),
    ('INNERGRID', (0, 0), (-1, -1), 0.3, HAIRLINE),
    ('TOPPADDING', (0, 0), (-1, -1), 6),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ('LEFTPADDING', (0, 0), (-1, -1), 6),
    ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
]


# ── data helpers ──────────────────────────────────────────────────────────────
def split_entries(data):
    """-> (automations with a verdict, agents scored on health)."""
    automations, agents = [], []
    for a in data.get('agents', []):
        if str(a.get('verdict', '')).lower() in VERDICTS:
            automations.append(a)
        else:
            agents.append(a)
    order = {'rebuild': 0, 'wrap': 1, 'keep': 2}
    conf = {'high': 0, 'medium': 1, 'low': 2}
    automations.sort(key=lambda a: (order[a['verdict'].lower()],
                                    conf.get(str(a.get('confidence', '')).lower(), 3),
                                    str(a.get('name', '')).lower()))
    return automations, agents


def verdict_counts(automations):
    return {v: sum(1 for a in automations if a['verdict'].lower() == v) for v in VERDICTS}


def agent_score(ag):
    """(score, kind) for an entry scored on health: maturity, or legacy readiness."""
    if ag.get('maturity_score') is not None:
        return ag['maturity_score'], 'health'
    if ag.get('migration_readiness') is not None:
        return ag['migration_readiness'], 'readiness'
    return ag.get('trinity_score'), 'health'


def score_label(score):
    if score is None:
        return 'Not scored'
    if score >= 80:
        return 'Well-designed'
    if score >= 60:
        return 'Functional'
    if score >= 40:
        return 'Needs improvement'
    return 'Early stage'


def score_hex(score):
    if score is None:
        return '#676A75'
    return '#2F9E6B' if score >= 80 else ('#C96A3E' if score >= 40 else '#DC2828')


def kind_label(a):
    label = PARADIGM_LABEL.get(str(a.get('paradigm', '')).lower(),
                               str(a.get('paradigm', 'automation')))
    if a.get('basis') == 'description':
        label += ' - from description, not from code'
    return label


def some(items, limit=6):
    """'a, b, c and 9 more' — a long list never becomes a cell taller than a page."""
    items = [str(i) for i in as_list(items)]
    if len(items) <= limit:
        return ', '.join(items)
    return ', '.join(items[:limit]) + f' and {len(items) - limit} more'


def short_paths(text, limit=70):
    """Long absolute paths in the header become '.../parent/folder'."""
    text = clean(text)
    if len(text) <= limit:
        return text
    out = []
    for tok in text.split(' '):
        core = tok.rstrip(',;')
        parts = [x for x in core.split('/') if x]
        if core.startswith(('/', '~')) and len(parts) > 2:
            tok = '.../' + '/'.join(parts[-2:]) + tok[len(core):]
        out.append(tok)
    return ' '.join(out)


def as_list(v):
    if not v:
        return []
    return [v] if isinstance(v, str) else list(v)


def platform_note(data, counts):
    note = (data.get('summary') or {}).get('platform_note')
    if note:
        return as_list(note)
    lines = []
    if counts['keep']:
        n = counts['keep']
        lines.append(f"{n} automation{'s' if n != 1 else ''} to keep: an agent platform adds "
                     'nothing here. Leave them in the tool they run in.')
    n = counts['wrap'] + counts['rebuild']
    if n:
        lines.append(f"{n} to wrap or rebuild: this is where a platform such as Trinity earns "
                     'its place. It gives each agent a schedule, an approval step for risky '
                     'actions, a record of every run with its cost, and one place to see and '
                     'stop all of them.')
    return lines


# ── building blocks ───────────────────────────────────────────────────────────
def section_head(title):
    h = ps('sh', fontName=FONT_BOLD, fontSize=11.5, textColor=INK, leading=15)
    t = Table([['', Paragraph(esc(title), h)]], colWidths=[4, CW - 4])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), RED),
        ('BACKGROUND', (1, 0), (1, -1), CARD_BG),
        ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (1, 0), (1, -1), 10), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOX', (0, 0), (-1, -1), 0.5, HAIRLINE),
    ]))
    return [t, Spacer(1, 8)]


def bullets(items, style=BULLET, numbered=False):
    out = []
    for i, it in enumerate(items, 1):
        mark = f'<b>{i}.</b>' if numbered else '<font color="#DC2828">-</font>'
        out.append(Paragraph(f'{mark}&nbsp;&nbsp;{esc(it)}', style))
    return out


def verdict_chip(verdict, size=8):
    v = verdict.lower()
    st = ps('chip', fontName=FONT_BOLD, fontSize=size, textColor=CARD_BG, leading=size + 2,
            alignment=TA_CENTER)
    t = Table([[Paragraph(v.upper(), st)]], colWidths=[size * 6.2])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), VERDICT_COLOR[v]),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 2), ('RIGHTPADDING', (0, 0), (-1, -1), 2),
    ]))
    return t


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(PAGE_BG)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    y_line, y_text = MB - 2 * mm, MB - 5.5 * mm
    canvas.setStrokeColor(HAIRLINE)
    canvas.setLineWidth(0.5)
    canvas.line(ML, y_line, PAGE_W - MR, y_line)
    canvas.setFont(FONT_NORMAL, 7)
    canvas.setFillColor(CHROME)
    canvas.drawString(ML, y_text, 'Keep, Wrap or Rebuild  -  Agent Fleet Analysis  -  ability.ai')
    canvas.drawRightString(PAGE_W - MR, y_text, f'Page {canvas.getPageNumber()}')
    canvas.restoreState()


# ── page one ──────────────────────────────────────────────────────────────────
def header_block(data, automations, agents):
    title_ps = ps('title', fontName=FONT_BOLD, fontSize=22, textColor=INK, leading=26)
    sub_ps = ps('sub', fontSize=9.5, textColor=FOIL, leading=13)
    meta_ps = ps('meta', fontSize=8, textColor=CHROME, leading=11, alignment=TA_RIGHT)

    parts = []
    if automations:
        n = len(automations)
        parts.append(f"{n} automation{'s' if n != 1 else ''}")
    if agents:
        n = len(agents)
        parts.append(f"{n} agent{'s' if n != 1 else ''}")
    reviewed = ' and '.join(parts) or 'nothing'
    title = 'Keep, Wrap or Rebuild' if automations else 'Agent Fleet Analysis'
    sub = (f'What to do with each automation  -  {reviewed} reviewed' if automations
           else f'How well the agents are built  -  {reviewed} reviewed')

    row = [['',
            [Paragraph(title, title_ps), Spacer(1, 3), Paragraph(esc(sub), sub_ps)],
            [Paragraph(esc(data.get('generated_at', '')), meta_ps),
             Paragraph(esc(short_paths(data.get('scan_path', ''))), meta_ps)]]]
    t = Table(row, colWidths=[5, CW * 0.62, CW * 0.38 - 5])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), RED),
        ('BACKGROUND', (1, 0), (-1, -1), CARD_BG),
        ('BOX', (0, 0), (-1, -1), 0.5, HAIRLINE),
        ('TOPPADDING', (0, 0), (-1, -1), 16), ('BOTTOMPADDING', (0, 0), (-1, -1), 16),
        ('LEFTPADDING', (1, 0), (1, -1), 16), ('RIGHTPADDING', (-1, 0), (-1, -1), 16),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    return [t, Spacer(1, 10)]


def tiles(automations, agents):
    cells = []
    num = lambda c: ps('tn', fontName=FONT_BOLD, fontSize=30, textColor=c, leading=34)
    lab = ps('tl', fontName=FONT_BOLD, fontSize=10, textColor=INK, leading=13)
    mean = ps('tm', fontSize=7.8, textColor=FOIL, leading=10.5)
    if automations:
        counts = verdict_counts(automations)
        for v in VERDICTS:
            cells.append([Paragraph(str(counts[v]), num(VERDICT_COLOR[v])),
                          Paragraph(v.capitalize(), lab), Spacer(1, 2),
                          Paragraph(VERDICT_MEANING[v], mean)])
    if agents:
        scores = [s for s, _ in (agent_score(a) for a in agents) if s is not None]
        avg = round(sum(scores) / len(scores)) if scores else None
        text = (f'Already agents. Average build quality {avg}% ({score_label(avg).lower()}); '
                'see "Existing agents".') if avg is not None else 'Already agents.'
        cells.append([Paragraph(str(len(agents)), num(INK)),
                      Paragraph('Existing agent' + ('s' if len(agents) != 1 else ''), lab),
                      Spacer(1, 2), Paragraph(text, mean)])
    if not cells:
        return []
    t = Table([cells], colWidths=[CW / len(cells)] * len(cells))
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), CARD_BG),
        ('BOX', (0, 0), (-1, -1), 0.5, HAIRLINE),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, HAIRLINE),
        ('TOPPADDING', (0, 0), (-1, -1), 12), ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 12), ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    return [t, Spacer(1, 12)]


def summary_page(data, automations, agents):
    s = data.get('summary') or {}
    elems = []
    lines = as_list(s.get('headline')) + as_list(data.get('executive_summary'))
    if lines:
        elems += section_head('The short version')
        elems += bullets(lines)
        elems.append(Spacer(1, 8))
    if s.get('top_actions'):
        elems += section_head('Do these first')
        elems += bullets(as_list(s['top_actions'])[:3], numbered=True)
        elems.append(Spacer(1, 8))
    if s.get('risks'):
        elems += section_head('Risks to know about')
        elems += bullets(as_list(s['risks']))
        elems.append(Spacer(1, 8))
    if automations:
        note = platform_note(data, verdict_counts(automations))
        if note:
            elems += section_head('Where an agent platform helps, and where it does not')
            elems += bullets(note)
            elems.append(Spacer(1, 8))
    return elems


# ── decision table ────────────────────────────────────────────────────────────
def decision_table(automations):
    if not automations:
        return []
    elems = section_head('The decision, one row per automation')
    rows = [[Paragraph(h, TH) for h in ('Automation', 'Verdict', 'Why', 'What we saw', 'Effort')]]
    for a in automations:
        v = a['verdict'].lower()
        conf = str(a.get('confidence', '')).lower()
        verdict_cell = [verdict_chip(v)]
        if conf:
            verdict_cell += [Spacer(1, 3), Paragraph(f'{esc(conf)} confidence', TD_SUB)]
        evidence = as_list(a.get('evidence'))[:4]
        rows.append([
            [Paragraph(esc(soft_name(a.get('name'))), TD_BOLD), Spacer(1, 2),
             Paragraph(esc(kind_label(a)), TD_SUB)],
            verdict_cell,
            Paragraph(esc(a.get('verdict_reason', '')), TD),
            [Paragraph(esc(e), TD_SUB) for e in evidence] or Paragraph('-', TD_SUB),
            Paragraph(esc(a.get('effort', '-')), TD),
        ])
    t = Table(rows, colWidths=[CW * r for r in (0.21, 0.13, 0.31, 0.26, 0.09)], repeatRows=1)
    t.setStyle(TableStyle(GRID + [
        ('BACKGROUND', (0, 0), (-1, 0), CARD_ALT),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [CARD_BG, CARD_ALT]),
        ('LINEABOVE', (0, 1), (-1, 1), 1, RED),
    ]))
    elems.append(t)
    elems.append(Spacer(1, 5))
    elems.append(Paragraph(
        'Confidence says how much of the verdict rests on what the files show. Failure cost, '
        'real volume and how often people change an automation are not in the files: '
        'the questions for each owner are listed with the details below. '
        'Effort: None, Small (up to a day), Medium (a few days, run beside the old one before '
        'switching), Large (a week or more).', CAPTION))
    elems.append(Spacer(1, 12))
    return elems


# ── what to do next ───────────────────────────────────────────────────────────
DEFAULT_NEXT = {
    'keep': ['Leave these running where they are.',
             'Make sure each one alerts a person when a run fails.',
             'Look again only if people start adding rules or AI steps to them.'],
    'wrap': ['Keep the workflow unchanged and give it a webhook an agent can call.',
             'Have the agent show a person what is about to be sent or written, and wait for a yes.',
             'Run it that way for two weeks, then decide which approvals can be dropped.'],
    'rebuild': ['Start with the one that changes most often or fails most often.',
                'Build the agent, run it beside the old workflow, compare the results.',
                'Switch the old workflow off only after the agent has matched it.'],
}


def next_steps(data, automations, agents):
    ns = data.get('next_steps') or {}
    elems = []
    if automations:
        counts = verdict_counts(automations)
        cells, colors = [], []
        for v in VERDICTS:
            if not counts[v]:
                continue
            items = as_list(ns.get(v)) or DEFAULT_NEXT[v]
            head = ps('nh', fontName=FONT_BOLD, fontSize=9.5, textColor=VERDICT_COLOR[v],
                      leading=13, spaceAfter=5)
            item = ps('ni', fontSize=8.5, leading=12, leftIndent=8, spaceAfter=4)
            cells.append([Paragraph(f'{v.capitalize()} ({counts[v]})', head)]
                         + [Paragraph(f'-&nbsp;{esc(i)}', item) for i in items])
            colors.append(VERDICT_COLOR[v])
        if cells:
            elems += section_head('What to do next')
            t = Table([cells], colWidths=[CW / len(cells)] * len(cells))
            style = GRID + [('BACKGROUND', (0, 0), (-1, -1), CARD_BG),
                            ('TOPPADDING', (0, 0), (-1, -1), 10),
                            ('LEFTPADDING', (0, 0), (-1, -1), 10)]
            for i, c in enumerate(colors):
                style.append(('LINEABOVE', (i, 0), (i, 0), 3, c))
            t.setStyle(TableStyle(style))
            elems += [t, Spacer(1, 12)]
    agent_items = as_list(ns.get('agents'))
    if agents and agent_items:
        elems += section_head('What to do next: existing agents')
        elems += bullets(agent_items, style=ps('nb', fontSize=9, leading=13, leftIndent=12,
                                               spaceAfter=3))
        elems.append(Spacer(1, 12))
    # reports written before 3.0 carry phases instead
    roadmap = data.get('roadmap') or {}
    if not ns and roadmap:
        elems += section_head('Improvement roadmap')
        for key in ('phase1', 'phase2', 'phase3', 'phase4'):
            ph = roadmap.get(key)
            if not ph:
                continue
            elems.append(Paragraph(esc(ph.get('title', key)), TD_BOLD))
            elems += bullets(as_list(ph.get('items')),
                             style=ps('rb', fontSize=8.5, leading=12, leftIndent=12, spaceAfter=2))
            elems.append(Spacer(1, 6))
        elems.append(Spacer(1, 6))
    return elems


# ── existing agents ───────────────────────────────────────────────────────────
def agents_table(agents):
    if not agents:
        return []
    elems = section_head('Existing agents: how well they are built')
    rows = [[Paragraph(h, TH) for h in ('Agent', 'What it does', 'Build quality', 'Main gaps')]]
    for a in agents:
        score, kind = agent_score(a)
        gaps = [g.split('→')[0].split('->')[0].strip() for g in as_list(a.get('gaps'))]
        if len(gaps) > 4:
            gaps = gaps[:4] + [f'and {len(gaps) - 4} more (appendix)']
        sc = ps('sc', fontName=FONT_BOLD, fontSize=9, textColor=HexColor(score_hex(score)),
                leading=11)
        rows.append([
            [Paragraph(esc(soft_name(a.get('name'))), TD_BOLD), Spacer(1, 2),
             Paragraph(esc(kind_label(a)), TD_SUB)],
            Paragraph(esc(a.get('purpose') or '-'), TD),
            [Paragraph('-' if score is None else f'{score}%', sc),
             Paragraph(esc(score_label(score)) + (' (readiness)' if kind == 'readiness' else ''),
                       TD_SUB)],
            [Paragraph(esc(g), TD_SUB) for g in gaps] or Paragraph('None found', TD_SUB),
        ])
    t = Table(rows, colWidths=[CW * r for r in (0.20, 0.36, 0.14, 0.30)], repeatRows=1)
    t.setStyle(TableStyle(GRID + [
        ('BACKGROUND', (0, 0), (-1, 0), CARD_ALT),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [CARD_BG, CARD_ALT]),
        ('LINEABOVE', (0, 1), (-1, 1), 1, RED),
    ]))
    elems.append(t)
    elems.append(Spacer(1, 5))
    elems.append(Paragraph(
        'Build quality is a 0-100 check of how the agent is put together: clear instructions, '
        'named skills, memory, secrets kept out of the code, ready to deploy. It is a different '
        'measure from the keep / wrap / rebuild verdict and the two are never averaged. '
        'The exact gaps are in the appendix.', CAPTION))
    elems.append(Spacer(1, 12))
    return elems


# ── per-automation detail ─────────────────────────────────────────────────────
DETAIL_LIMIT = 40      # above this, keep items stay in the table only


def automation_details(automations):
    if not automations:
        return []
    shown = automations
    note = None
    if len(automations) > DETAIL_LIMIT:
        shown = [a for a in automations if a['verdict'].lower() != 'keep']
        note = (f'{len(automations) - len(shown)} keep items are listed in the decision table '
                'only; details are shown for the ones that need action.')
    if not shown:
        return []
    elems = section_head('Details per automation')
    if note:
        elems += [Paragraph(esc(note), CAPTION), Spacer(1, 6)]

    lab = ps('dl', fontName=FONT_BOLD, fontSize=8, textColor=INK, leading=11)
    val = ps('dv', fontSize=8.5, leading=12, spaceAfter=2)
    for a in shown:
        v = a['verdict'].lower()
        name_ps = ps('dn', fontName=FONT_BOLD, fontSize=11, textColor=INK, leading=14)
        conf = str(a.get('confidence', '')).lower()
        right = [verdict_chip(v, size=9)]
        tag = ' - '.join(x for x in (f'{conf} confidence' if conf else '',
                                     f"effort: {a['effort']}" if a.get('effort') else '') if x)
        if tag:
            right += [Spacer(1, 3), Paragraph(esc(tag),
                                              ps('dc', fontSize=7.5, textColor=CHROME,
                                                 leading=10, alignment=TA_RIGHT))]
        chip_holder = Table([[right]], colWidths=[CW * 0.22])
        chip_holder.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
                                         ('LEFTPADDING', (0, 0), (-1, -1), 0),
                                         ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                                         ('TOPPADDING', (0, 0), (-1, -1), 0),
                                         ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
        hdr = Table([[[Paragraph(esc(soft_name(a.get('name'))), name_ps),
                       Paragraph(esc(kind_label(a)), TD_SUB)], chip_holder]],
                    colWidths=[CW * 0.74, CW * 0.26])
        hdr.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), CARD_ALT),
            ('BOX', (0, 0), (-1, -1), 0.5, HAIRLINE),
            ('LINEBEFORE', (0, 0), (0, -1), 4, VERDICT_COLOR[v]),
            ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (0, -1), 12), ('RIGHTPADDING', (-1, 0), (-1, -1), 10),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))

        fields = []

        def add(label, value):
            items = as_list(value)
            if not items:
                return
            if isinstance(value, str):
                cell = Paragraph(esc(value), val)
            else:
                cell = [Paragraph(f'-&nbsp;{esc(i)}', val) for i in items[:14]]
            fields.append([Paragraph(label, lab), cell])

        add('What it does', a.get('purpose') or '')
        add('Why this verdict', a.get('verdict_reason') or '')
        add('What we saw', as_list(a.get('evidence')))
        add('Next step', a.get('next_step') or '')
        add('Risks', as_list(a.get('risks')))
        add('Ask the owner', as_list(a.get('questions')))
        if a.get('owner'):
            add('Owner', a['owner'])
        body = Table(fields or [[Paragraph('', lab), Paragraph('-', val)]],
                     colWidths=[CW * 0.19, CW * 0.81])
        body.setStyle(TableStyle(GRID + [('BACKGROUND', (0, 0), (-1, -1), CARD_BG),
                                         ('LEFTPADDING', (0, 0), (0, -1), 12)]))
        elems.append(KeepTogether([hdr, body]) if len(fields) <= 5 else hdr)
        if len(fields) > 5:
            elems.append(body)
        elems.append(Spacer(1, 12))
    return elems


# ── appendix ──────────────────────────────────────────────────────────────────
RUBRIC = [
    ('Only fixed steps (fetch, map, filter, send); no AI step', 'Keep'),
    ('Runs every few minutes or on every event; cost per run matters', 'Keep'),
    ('One AI call used as a fixed step, no free text in, little branching', 'Keep'),
    ('Fixed steps, but it sends email, writes to the CRM, posts publicly or moves money '
     'and no person approves it', 'Wrap, with an approval step'),
    ('Fixed steps, but a person decides when to run it and checks the result', 'Wrap'),
    ('An AI agent step, several chained AI calls, AI reading free text (email, chat, '
     'transcripts, forms)', 'Rebuild'),
    ('Many IF / Switch branches sorting free text by hand-written rules', 'Rebuild'),
    ('AI plus state kept between runs in a sheet or database', 'Rebuild, with memory'),
]


def appendix(data, automations, agents):
    elems = [PageBreak()]
    title = ps('apt', fontName=FONT_BOLD, fontSize=16, textColor=INK, leading=20)
    elems += [Paragraph('Appendix: for the technical team', title), Spacer(1, 4),
              Paragraph('How the verdicts were reached, how the agents should be organised, '
                        'and the exact fixes. Nothing here is needed to make the decisions '
                        'on page one.', BODY), Spacer(1, 12)]

    if automations:
        elems += section_head('How a verdict is reached')
        rows = [[Paragraph('What the automation looks like', TH), Paragraph('Verdict', TH)]]
        rows += [[Paragraph(esc(a), TD), Paragraph(esc(b), TD_BOLD)] for a, b in RUBRIC]
        t = Table(rows, colWidths=[CW * 0.72, CW * 0.28], repeatRows=1)
        t.setStyle(TableStyle(GRID + [('BACKGROUND', (0, 0), (-1, 0), CARD_ALT),
                                      ('ROWBACKGROUNDS', (0, 1), (-1, -1), [CARD_BG, CARD_ALT])]))
        elems += [t, Spacer(1, 5)]
        scan = data.get('scan') or {}
        if scan:
            bits = []
            if scan.get('json_files_read') is not None:
                bits.append(f"{scan['json_files_read']} JSON files read")
            if scan.get('duplicates_skipped'):
                bits.append(f"{scan['duplicates_skipped']} duplicate copies skipped")
            if scan.get('multi_workflow_files'):
                bits.append(f"{scan['multi_workflow_files']} multi-workflow export files split")
            if scan.get('inventory_rows'):
                bits.append(f"{scan['inventory_rows']} automations taken from a described list")
            if bits:
                elems.append(Paragraph(esc('Scan: ' + ', '.join(bits) + '.'), CAPTION))
        elems.append(Paragraph(
            'Workflow files are read by a fixed script, so the same export gives the same '
            'signals every time. Verdicts marked "from description" rest on what a person '
            'wrote down about the automation, not on its code.', CAPTION))
        elems.append(Spacer(1, 12))

    topo = data.get('fleet_topology') or {}
    diagram = topo.get('ascii_diagram', '')
    if diagram or topo.get('hub') or topo.get('notes'):
        elems += section_head('How the agents should be organised')
        if diagram:
            lines = [Paragraph(''.join(c if 32 <= ord(c) < 127 else ' ' for c in l)
                               .replace('&', '&amp;').replace('<', '&lt;')
                               .replace('>', '&gt;').replace(' ', '&nbsp;') or '&nbsp;', MONO)
                     for l in diagram.replace('\\n', '\n').split('\n')]
            box = Table([[lines]], colWidths=[CW])
            box.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), CARD_BG),
                                     ('BOX', (0, 0), (-1, -1), 0.5, HAIRLINE),
                                     ('TOPPADDING', (0, 0), (-1, -1), 10),
                                     ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                                     ('LEFTPADDING', (0, 0), (-1, -1), 14)]))
            elems += [box, Spacer(1, 6)]
        roles = []
        if topo.get('hub'):
            roles.append(('Coordinator', topo['hub'],
                          'One agent receives requests and hands work to the others.'))
        if topo.get('knowledge_brain'):
            roles.append(('Shared knowledge', topo['knowledge_brain'],
                          'Holds what the company knows; the other agents ask it.'))
        if topo.get('domain_managers'):
            roles.append(('Area leads', some(topo['domain_managers'], 12),
                          'Each owns one area (marketing, sales, product) and its specialists.'))
        if topo.get('specialists'):
            roles.append(('Specialists', some(topo['specialists'], 12),
                          'Each does one kind of task.'))
        if roles:
            rows = [[Paragraph(esc(r), TD_BOLD), Paragraph(esc(who), TD), Paragraph(esc(d), TD)]
                    for r, who, d in roles]
            t = Table(rows, colWidths=[CW * 0.20, CW * 0.36, CW * 0.44])
            t.setStyle(TableStyle(GRID + [('ROWBACKGROUNDS', (0, 0), (-1, -1), [CARD_BG, CARD_ALT])]))
            elems += [t, Spacer(1, 6)]
        elems += bullets(as_list(topo.get('notes')),
                         style=ps('tn2', fontSize=8.5, leading=12, leftIndent=12, spaceAfter=3))
        elems.append(Spacer(1, 12))

    paths = data.get('upgrade_paths') or []
    if paths:
        elems += section_head('Installable fixes')
        elems.append(Paragraph(
            'Each row is a skill from the abilities plugin marketplace. Run it on the target '
            'and the change is applied.', CAPTION))
        elems.append(Spacer(1, 5))
        rows = [[Paragraph(h, TH) for h in ('Need', 'Run', 'On', 'Why')]]
        cmd = ps('cmd', fontName=FONT_MONO, fontSize=7.5, textColor=INK, leading=10)
        for p_ in paths:
            rows.append([Paragraph(esc(p_.get('need', '-')), TD_BOLD),
                         Paragraph(esc('/' + str(p_.get('skill', '-'))), cmd),
                         Paragraph(esc(some(p_.get('targets')) or 'the whole fleet'), TD),
                         Paragraph(esc(p_.get('note', '')), TD)])
        t = Table(rows, colWidths=[CW * r for r in (0.15, 0.34, 0.18, 0.33)], repeatRows=1)
        t.setStyle(TableStyle(GRID + [('BACKGROUND', (0, 0), (-1, 0), CARD_ALT),
                                      ('ROWBACKGROUNDS', (0, 1), (-1, -1), [CARD_BG, CARD_ALT])]))
        elems += [t, Spacer(1, 12)]

    detailed = [a for a in agents if a.get('gaps') or a.get('quick_wins')
                or a.get('structural_changes')]
    if detailed:
        elems += section_head('Existing agents: gaps and fixes')
        item = ps('gi', fontSize=8, leading=11, spaceAfter=2)
        for a in detailed:
            score, _ = agent_score(a)
            head = esc(a.get('name', '?')) + ('' if score is None else f'  -  {score}%')
            rows = [[Paragraph(head, TD_BOLD), '']]
            for label, key in (('Gaps', 'gaps'), ('Quick fixes', 'quick_wins'),
                               ('Needs a decision first', 'structural_changes')):
                items = as_list(a.get(key))
                for n, i in enumerate(items):
                    rows.append([Paragraph(label if n == 0 else '', TH),
                                 Paragraph(f'-&nbsp;{esc(i)}', item)])
            t = Table(rows, colWidths=[CW * 0.19, CW * 0.81])
            t.setStyle(TableStyle(GRID + [('SPAN', (0, 0), (-1, 0)),
                                          ('BACKGROUND', (0, 0), (-1, 0), CARD_ALT),
                                          ('BACKGROUND', (0, 1), (-1, -1), CARD_BG)]))
            elems += [t, Spacer(1, 8)]
        elems.append(Spacer(1, 4))

    wins = as_list(data.get('quick_wins'))
    if wins:
        elems += section_head('Quick fixes across the fleet')
        elems += bullets(wins, style=ps('qw', fontSize=8.5, leading=12, leftIndent=12,
                                        spaceAfter=3), numbered=True)
        elems.append(Spacer(1, 10))

    skipped = as_list(data.get('not_agents'))
    if skipped:
        elems.append(Paragraph(esc('Scanned, neither automations nor agents: '
                                   + ', '.join(skipped)), CAPTION))
    return elems if len(elems) > 4 else []


# ── load: the data file, plus the deterministic scan when given ───────────────
SCAN_FIELDS = ('name', 'dir', 'paradigm', 'basis', 'autonomy_level', 'purpose', 'verdict',
               'verdict_reason', 'confidence', 'effort', 'trinity_value', 'risks',
               'questions', 'evidence', 'owner', 'source_note', 'also_found_in')


def load_data(data_path, scan_path=None):
    """Read the data JSON. With a scan file, every scanned automation is added to
    `agents` unless the data file already describes it (same `dir` + `name`), and
    `overrides` (keyed by name or dir) are applied on top of the scan's own fields."""
    with open(data_path) as f:
        data = json.load(f)
    if not scan_path:
        return data
    with open(scan_path) as f:
        scan = json.load(f)
    data.setdefault('scan', scan.get('stats') or {})
    agents = data.setdefault('agents', [])
    have = {(str(a.get('dir')), str(a.get('name'))) for a in agents}
    overrides = data.get('overrides') or {}
    for e in scan.get('automations', []):
        if (str(e.get('dir')), str(e.get('name'))) in have:
            continue
        row = {k: e[k] for k in SCAN_FIELDS if e.get(k) not in (None, '', [])}
        for key in (e.get('dir'), e.get('name')):
            if key in overrides and isinstance(overrides[key], dict):
                row.update(overrides[key])
        agents.append(row)
    return data


# ── assemble ──────────────────────────────────────────────────────────────────
def build_story(data):
    automations, agents = split_entries(data)
    story = []
    story += header_block(data, automations, agents)
    story += tiles(automations, agents)
    story += summary_page(data, automations, agents)
    if automations:
        story.append(CondPageBreak(9 * cm))      # start the table on a fresh page unless
        story += decision_table(automations)     # the summary ran over and left room
    story += next_steps(data, automations, agents)
    story += agents_table(agents)
    story += automation_details(automations)
    story += appendix(data, automations, agents)
    return story


def generate(data, output_path):
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=ML, rightMargin=MR,
                            topMargin=MT, bottomMargin=MB + 6 * mm,
                            title='Keep, Wrap or Rebuild - Agent Fleet Analysis',
                            author='ability.ai')
    doc.build(build_story(data), onFirstPage=draw_page, onLaterPages=draw_page)
    print(f'PDF written: {output_path}')


# ── markdown twin ─────────────────────────────────────────────────────────────
def md_cell(text):
    return str(text or '').replace('|', '\\|').replace('\n', ' ')


def write_markdown(data, md_path):
    """The same data as markdown: the work order an agent session executes."""
    automations, agents = split_entries(data)
    counts = verdict_counts(automations)
    s = data.get('summary') or {}
    L = []
    L.append('# Keep, Wrap or Rebuild — Agent Fleet Analysis')
    L.append('')
    L.append(f"Generated: {data.get('generated_at', '')}  ")
    L.append(f"Scanned: `{data.get('scan_path', '')}`")
    L.append('')
    if automations:
        L.append(f"**Keep {counts['keep']} · Wrap {counts['wrap']} · Rebuild {counts['rebuild']}**"
                 + (f" · {len(agents)} existing agent(s)" if agents else ''))
        L.append('')
        for v in VERDICTS:
            L.append(f'- **{v.capitalize()}** — {VERDICT_MEANING[v]}')
        L.append('')

    lines = as_list(s.get('headline')) + as_list(data.get('executive_summary'))
    if lines:
        L.append('## The short version')
        L.append('')
        L += [f'- {x}' for x in lines]
        L.append('')
    if s.get('top_actions'):
        L.append('## Do these first')
        L.append('')
        L += [f'{i}. {x}' for i, x in enumerate(as_list(s['top_actions'])[:3], 1)]
        L.append('')
    if s.get('risks'):
        L.append('## Risks to know about')
        L.append('')
        L += [f'- {x}' for x in as_list(s['risks'])]
        L.append('')
    if automations:
        note = platform_note(data, counts)
        if note:
            L.append('## Where an agent platform helps, and where it does not')
            L.append('')
            L += [f'- {x}' for x in note]
            L.append('')

        L.append('## The decision, one row per automation')
        L.append('')
        L.append('| Automation | Type | Verdict | Confidence | Why | Effort |')
        L.append('|---|---|---|---|---|---|')
        for a in automations:
            L.append(f"| {md_cell(a.get('name'))} | {md_cell(kind_label(a))} "
                     f"| **{a['verdict'].lower()}** | {md_cell(a.get('confidence'))} "
                     f"| {md_cell(a.get('verdict_reason'))} | {md_cell(a.get('effort'))} |")
        L.append('')

        ns = data.get('next_steps') or {}
        L.append('## Work order')
        L.append('')
        L.append('`/agent-dev:agent-fleet-migrate` executes this: it leaves **keep** items '
                 'untouched, builds a wrapper agent for **wrap** items and a new agent for '
                 '**rebuild** items. Sources are never changed.')
        L.append('')
        for v in VERDICTS:
            members = [a for a in automations if a['verdict'].lower() == v]
            if not members:
                continue
            L.append(f'### {v.capitalize()} ({len(members)})')
            L.append('')
            L += [f'- {x}' for x in (as_list(ns.get(v)) or DEFAULT_NEXT[v])]
            L.append('')
            for a in members:
                box = '- [x]' if v == 'keep' else '- [ ]'
                step = a.get('next_step') or ('no action' if v == 'keep' else v)
                L.append(f"{box} **{a.get('name')}** — {step}")
            L.append('')

        L.append('## Details per automation')
        L.append('')
        for a in automations:
            L.append(f"### {a.get('name')} — {a['verdict'].lower()} "
                     f"({a.get('confidence', 'unstated')} confidence)")
            L.append('')
            L.append(f"- **Type:** {kind_label(a)}")
            L.append(f"- **Source:** `{a.get('dir', '')}`")
            if a.get('purpose'):
                L.append(f"- **What it does:** {a['purpose']}")
            L.append(f"- **Why this verdict:** {a.get('verdict_reason', '')}")
            if a.get('next_step'):
                L.append(f"- **Next step:** {a['next_step']}")
            if a.get('effort'):
                L.append(f"- **Effort:** {a['effort']}")
            if a.get('trinity_value'):
                L.append(f"- **What a platform adds:** {a['trinity_value']}")
            for label, key in (('What we saw', 'evidence'), ('Risks', 'risks'),
                               ('Ask the owner', 'questions')):
                items = as_list(a.get(key))
                if items:
                    L.append(f'- **{label}:**')
                    L += [f'  - {x}' for x in items]
            L.append('')

    if agents:
        L.append('## Existing agents')
        L.append('')
        L.append('Build quality (0–100) measures how the agent is put together. It is a '
                 'different measure from the verdicts above and is never averaged with them.')
        L.append('')
        L.append('| Agent | Type | Role | Build quality | Status |')
        L.append('|---|---|---|---|---|')
        for a in agents:
            score, kind = agent_score(a)
            shown = '—' if score is None else f'{score}%' + (' readiness' if kind == 'readiness' else '')
            L.append(f"| {md_cell(a.get('name'))} | {md_cell(kind_label(a))} | {md_cell(a.get('role'))} "
                     f"| {shown} | {score_label(score)} |")
        L.append('')
        ns_agents = as_list((data.get('next_steps') or {}).get('agents'))
        if ns_agents:
            L += [f'- [ ] {x}' for x in ns_agents]
            L.append('')
        for a in agents:
            score, _ = agent_score(a)
            L.append(f"### {a.get('name')}" + ('' if score is None else f' — {score}%'))
            L.append('')
            L.append(f"- **Directory:** `{a.get('dir', '')}`")
            if a.get('purpose'):
                L.append(f"- **Purpose:** {a['purpose']}")
            if a.get('autonomy_level'):
                L.append(f"- **Autonomy:** {a['autonomy_level']}")
            L.append('')
            for label, key in (('Gaps', 'gaps'),
                               ('Quick fixes (mechanical, no decision needed)', 'quick_wins'),
                               ('Needs a decision first', 'structural_changes')):
                items = as_list(a.get(key))
                if items:
                    L.append(f'**{label}**')
                    L.append('')
                    L += [f'- [ ] {x}' for x in items]
                    L.append('')

    L.append('## Appendix — for the technical team')
    L.append('')
    topo = data.get('fleet_topology') or {}
    if topo:
        L.append('### How the agents should be organised')
        L.append('')
        if topo.get('ascii_diagram'):
            L += ['```', topo['ascii_diagram'].replace('\\n', '\n'), '```', '']
        L.append(f"- **Coordinator:** {topo.get('hub') or 'none designated'}")
        L.append(f"- **Shared knowledge agent:** {topo.get('knowledge_brain') or 'none'}")
        if topo.get('domain_managers'):
            L.append(f"- **Area leads:** {', '.join(topo['domain_managers'])}")
        if topo.get('specialists'):
            L.append(f"- **Specialists:** {', '.join(topo['specialists'])}")
        L += [f'- {n}' for n in as_list(topo.get('notes'))]
        L.append('')
    if data.get('upgrade_paths'):
        L.append('### Installable fixes')
        L.append('')
        for up in data['upgrade_paths']:
            targets = ', '.join(as_list(up.get('targets'))) or 'the whole fleet'
            note = f" — {up['note']}" if up.get('note') else ''
            L.append(f"- [ ] **{up.get('need', '')}**: run `/{up.get('skill', '')}` on {targets}{note}")
        L.append('')
    roadmap = data.get('roadmap') or {}
    if roadmap and not data.get('next_steps'):
        L.append('### Improvement roadmap')
        L.append('')
        for key in ('phase1', 'phase2', 'phase3', 'phase4'):
            ph = roadmap.get(key)
            if ph:
                L.append(f"**{ph.get('title', key)}**")
                L.append('')
                L += [f'- [ ] {x}' for x in as_list(ph.get('items'))]
                L.append('')
    if data.get('quick_wins'):
        L.append('### Quick fixes across the fleet')
        L.append('')
        L += [f'{i}. {w}' for i, w in enumerate(as_list(data['quick_wins']), 1)]
        L.append('')
    if data.get('not_agents'):
        L.append('Scanned, neither automations nor agents: ' + ', '.join(as_list(data['not_agents'])))
        L.append('')

    Path(md_path).parent.mkdir(parents=True, exist_ok=True)
    Path(md_path).write_text('\n'.join(L) + '\n')
    print(f'Markdown written: {md_path}')


def main():
    p = argparse.ArgumentParser(description='Generate the Agent Fleet Analysis report')
    p.add_argument('--data', required=True, help='JSON data file path')
    p.add_argument('--output', required=True, help='Output PDF path')
    p.add_argument('--markdown', help='Also write a markdown report to this path')
    p.add_argument('--scan', help='scan_automations.py output to merge into the data')
    p.add_argument('--json-out', help='Write the merged data JSON here (the work order '
                                      'agent-fleet-migrate reads)')
    args = p.parse_args()
    for path in (args.data, args.scan):
        if path and not Path(path).exists():
            print(f'ERROR: file not found: {path}', file=sys.stderr)
            sys.exit(1)
    try:
        data = load_data(args.data, args.scan)
    except ValueError as e:
        print(f'ERROR: data file is not valid JSON: {e}', file=sys.stderr)
        sys.exit(1)
    bad = [a.get('name', '?') for a in data.get('agents', [])
           if a.get('verdict') and str(a['verdict']).lower() not in VERDICTS]
    if bad:
        print(f"ERROR: verdict must be keep, wrap or rebuild: {', '.join(bad)}", file=sys.stderr)
        sys.exit(1)
    generate(data, args.output)
    if args.markdown:
        write_markdown(data, args.markdown)
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(data, indent=2))
        print(f'Data written: {args.json_out}')


if __name__ == '__main__':
    main()
