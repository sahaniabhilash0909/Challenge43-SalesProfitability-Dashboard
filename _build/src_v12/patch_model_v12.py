"""Patch _Measures.tmdl for the V12 ZoomCharts-review fixes. Idempotent; run with Power BI Desktop closed.

usage: python _build/src_v12/patch_model_v12.py <path to _Measures.tmdl>

Covers ZoomCharts review points:
  3  Earliest season: "Prior season unavailable" wording + blank PY baseline labels.
  2  Active filters: drawer filter count, dynamic "More filters (n)" button label,
     filter summary that leads with the count.
  4  Margin by discount band: bar colour + axis measures for the companion chart.
  8  Combined upside: the four moves overlap on the same sales lines, so they are
     presented as four independent scenarios with a range instead of one sum.
"""
import re
import sys
import uuid

F = sys.argv[1]
s = open(F, encoding='utf-8', newline='').read()
NL = '\r\n'

# ---------------------------------------------------------------- 3 · earliest season has no prior season
# "no PY to compare" reads as a data error; name the condition instead.
s, n = re.subn(r'"no PY to compare"', '"Prior season unavailable"', s)
print(f'3a  "no PY to compare" -> "Prior season unavailable": {n} replacements')

# A dangling "PY –" baseline row under every KPI is noise when there is no prior season:
# return BLANK so the reference label collapses instead.
s, n = re.subn(r', "PY –", ', ', BLANK (), ', s)
print(f'3b  "PY –" baseline -> BLANK (): {n} replacements')

assert '"no PY to compare"' not in s
assert '"PY –"' not in s


def sub_block(name, body, label):
    """Replace a whole measure block: any leading /// description, the expression, its indented
    continuation lines, and the trailing formatString / displayFolder / lineageTag properties.
    Measure bodies are indented 3+ tabs and properties 2 tabs, so \\t{2,} covers both and stops
    at the next \\tmeasure, \\t///, \\tcolumn or \\tpartition line."""
    global s
    pat = re.compile(
        r"(?:\t/// [^\r\n]*\r\n)*\tmeasure '" + re.escape(name) + r"' =(?:[^\r\n]*)(?:\r\n\t{2,}[^\r\n]*)*",
    )
    m = pat.search(s)
    assert m, f'measure not found: {name}'
    s = s[:m.start()] + body.rstrip() + s[m.end():]
    print(f'{label}  rewrote measure: {name}')


def meas(name, expr, folder, fmt=None, desc=None, multiline=False):
    """Build a TMDL measure block."""
    out = []
    if desc:
        out.append(f'\t/// {desc}')
    if multiline:
        out.append(f"\tmeasure '{name}' =")
        for ln in expr.strip().split('\n'):
            out.append('\t\t\t' + ln.rstrip())
    else:
        out.append(f"\tmeasure '{name}' = {expr}")
    if fmt:
        out.append(f'\t\tformatString: {fmt}')
    out.append(f'\t\tdisplayFolder: {folder}')
    out.append(f'\t\tlineageTag: {uuid.uuid4()}')
    out.append('')
    return NL.join(out) + NL


# ---------------------------------------------------------------- 2 · make active filters easy to spot
FILTER_SET = """VAR f =
    {
        ( "Channel", IF ( ISFILTERED ( FactSales[Sales Channel] ), CONCATENATEX ( VALUES ( FactSales[Sales Channel] ), FactSales[Sales Channel], ", " ) ) ),
        ( "Segment", IF ( ISFILTERED ( FactSales[Customer Segment] ), CONCATENATEX ( VALUES ( FactSales[Customer Segment] ), FactSales[Customer Segment], ", " ) ) ),
        ( "Market", IF ( ISFILTERED ( DimLocation[City] ), CONCATENATEX ( VALUES ( DimLocation[City] ), DimLocation[City], ", " ) ) ),
        ( "Category", IF ( ISFILTERED ( DimProduct[Category] ), CONCATENATEX ( VALUES ( DimProduct[Category] ), DimProduct[Category], ", " ) ) ),
        ( "Campaign", IF ( ISFILTERED ( DimCampaign[Campaign Type] ), CONCATENATEX ( VALUES ( DimCampaign[Campaign Type] ), DimCampaign[Campaign Type], ", " ) ) ),
        ( "Discount", IF ( ISFILTERED ( FactSales[Discount Band] ), CONCATENATEX ( VALUES ( FactSales[Discount Band] ), FactSales[Discount Band], ", " ) ) )
    }"""

sub_block(
    'Filters Line',
    meas(
        'Filters Line',
        FILTER_SET + """
VAR hits = FILTER ( f, NOT ISBLANK ( [Value2] ) )
VAR n = COALESCE ( COUNTROWS ( hits ), 0 )
VAR txt = CONCATENATEX ( hits, [Value1] & ": " & [Value2], "   ·   " )
RETURN
    IF (
        n = 0,
        "NO FILTERS APPLIED  ·  all channels, segments, markets, categories & campaign types",
        n & IF ( n = 1, " FILTER ACTIVE  ·  ", " FILTERS ACTIVE  ·  " ) & txt
    )""",
        '15 Redesign',
        desc='Active-filter summary shown beside the page title. Leads with the count so a '
             'selection made in the More filters drawer stays visible after the drawer closes.',
        multiline=True,
    ),
    '2a',
)

NEW = []

# Only the five dimensions that live inside the More filters drawer: Season and Channel
# have their own always-visible pills on the dark rail.
DRAWER_COUNT = """VAR f =
    {
        IF ( ISFILTERED ( FactSales[Customer Segment] ), 1, 0 ),
        IF ( ISFILTERED ( DimLocation[City] ), 1, 0 ),
        IF ( ISFILTERED ( DimProduct[Category] ), 1, 0 ),
        IF ( ISFILTERED ( DimCampaign[Campaign Type] ), 1, 0 ),
        IF ( ISFILTERED ( FactSales[Discount Band] ), 1, 0 )
    }
RETURN COALESCE ( SUMX ( f, [Value] ), 0 )"""

NEW.append(meas('Drawer Filter Count', DRAWER_COUNT, '15 Redesign',
                fmt='#,0',
                desc='How many of the five More filters dimensions are filtered.',
                multiline=True))

NEW.append(meas('Filters Button Label',
                'VAR n = [Drawer Filter Count] RETURN IF ( n = 0, "More filters", "More filters  (" & n & ")" )',
                '15 Redesign',
                desc='Dynamic caption for the More filters button so a live selection is visible '
                     'on the rail while the drawer is closed.'))

NEW.append(meas('Reset Button Label',
                'VAR n = [Drawer Filter Count] RETURN IF ( n = 0, "Reset all", "Reset all  (" & n & ")" )',
                '15 Redesign',
                desc='Dynamic caption for the Reset all button.'))

# ---------------------------------------------------------------- 4 · margin by discount band
NEW.append(meas('Colour Margin Band',
                'VAR m = [Margin AC] RETURN SWITCH ( TRUE (), ISBLANK ( m ), "#B5BECC", m < 0, "#EF8354", "#4F5D75" )',
                '16 V8\\Discount band',
                desc='Companion margin bars: Coral once contribution margin turns negative.'))

NEW.append(meas('Margin Band Start',
                """VAR mn = MINX ( ALLSELECTED ( FactSales[Discount Band] ), [Margin AC] )
VAR mx = MAXX ( ALLSELECTED ( FactSales[Discount Band] ), [Margin AC] )
VAR span = MAX ( MAX ( mx, 0 ) - MIN ( mn, 0 ), 0.02 )
RETURN MIN ( mn, 0 ) - span * 0.22""",
                '16 V8\\Discount band',
                desc='Value-axis start for the margin-by-band companion chart; always includes zero.',
                multiline=True))

NEW.append(meas('Margin Band End',
                """VAR mn = MINX ( ALLSELECTED ( FactSales[Discount Band] ), [Margin AC] )
VAR mx = MAXX ( ALLSELECTED ( FactSales[Discount Band] ), [Margin AC] )
VAR span = MAX ( MAX ( mx, 0 ) - MIN ( mn, 0 ), 0.02 )
RETURN MAX ( mx, 0 ) + span * 0.30""",
                '16 V8\\Discount band',
                desc='Value-axis end for the margin-by-band companion chart; always includes zero.',
                multiline=True))

NEW.append(meas('Anchor Margin Band',
                'IF ( NOT ISBLANK ( [Margin AC] ) || NOT ISBLANK ( [Contribution AC] ), 0 )',
                '16 V8\\Discount band',
                desc='Row anchor keeping every discount band on the companion chart.'))

NEW.append(meas('Title Margin Band',
                """VAR b = ADDCOLUMNS ( SUMMARIZE ( FactSales, FactSales[Discount Band], FactSales[DiscountBandSort] ), "@m", [Margin AC] )
VAR neg = TOPN ( 1, FILTER ( b, [@m] < 0 ), FactSales[DiscountBandSort], ASC )
VAR nb = MAXX ( neg, FactSales[Discount Band] )
RETURN
    IF (
        NOT ISBLANK ( nb ),
        "Margin crosses zero at " & nb & " (" & FORMAT ( MAXX ( neg, [@m] ), "0.0%;−0.0%" ) & ")",
        IF ( COUNTROWS ( b ) = 0, "No sales in this selection", "Margin stays above zero in every band" )
    )""",
                '16 V8\\Discount band',
                desc='Caption for the margin-by-band companion chart: names the band where margin crosses zero.',
                multiline=True))

# ---------------------------------------------------------------- 8 · the four upside moves overlap
# Pot Discount k is computed over every line discounted 20%+, which also contains New Year
# lines, online-electronics lines and apparel lines. Pot OE k, Pot Returns k and Pot NY k
# therefore share sales with it, so the four figures cannot be added. They are presented as
# four independent single-move scenarios with the arithmetic sum shown only as an upper bound.
NEW.append(meas('Pot Max k',
                """VAR v = { [Pot Discount k], [Pot OE k], [Pot Returns k], [Pot NY k] }
RETURN MAXX ( FILTER ( v, NOT ISBLANK ( [Value] ) ), [Value] )""",
                '15 Redesign\\Story\\Actions',
                fmt='#,0.0',
                desc='Largest single move. Safe lower bound for the four scenarios, because one '
                     'move alone never double-counts a sales line.',
                multiline=True))

NEW.append(meas('Pot Move Count',
                """VAR v = { [Pot Discount k], [Pot OE k], [Pot Returns k], [Pot NY k] }
RETURN COALESCE ( COUNTROWS ( FILTER ( v, NOT ISBLANK ( [Value] ) && [Value] > 0 ) ), 0 )""",
                '15 Redesign\\Story\\Actions',
                fmt='#,0',
                desc='How many of the four moves are quantifiable in the current selection.',
                multiline=True))

sub_block(
    'Pot Total Text',
    meas(
        'Pot Total Text',
        """VAR lo = [Pot Max k]
VAR hi = [Pot Total k]
VAR n = [Pot Move Count]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( lo ) || n = 0, "n/a",
        n = 1, FORMAT ( lo, "+\\€#,0.0\\k" ),
        FORMAT ( lo, "+\\€#,0.0\\k" ) & " – " & FORMAT ( hi, "+\\€#,0.0\\k" )
    )""",
        '15 Redesign\\Story\\KPI V6',
        desc='Range for the four single-move scenarios: largest single move to the arithmetic sum. '
             'Not one combined figure, because the four moves overlap on the same sales lines.',
        multiline=True,
    ),
    '8a',
)

NEW.append(meas('Pot Overlap Note',
                """VAR lo = [Pot Max k]
VAR hi = [Pot Total k]
VAR n = [Pot Move Count]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( lo ) || n = 0, "No move is quantifiable in this selection.",
        n = 1, "One move is quantifiable here: " & FORMAT ( lo, "\\€#,0.0\\k" ) & " on its own, from CY volumes and margins.",
        "Largest single move " & FORMAT ( lo, "\\€#,0.0\\k" ) & "; all " & n & " added up " & FORMAT ( hi, "\\€#,0.0\\k" )
            & ". Not additive — the 20%+ discount lines behind ACT-01 also hold the New Year, online-electronics and apparel lines behind ACT-02 to ACT-04. Read each as its own scenario."
    )""",
                '15 Redesign\\Story\\Actions',
                desc='States the overlap between the four moves so the range is not read as a forecast.',
                multiline=True))

sub_block(
    'Msg Ch4',
    meas(
        'Msg Ch4',
        """VAR lo = [Pot Max k]
VAR hi = [Pot Total k]
VAR n = [Pot Move Count]
VAR c = [Contribution AC]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( lo ) || n = 0, "No quantified upside in this selection",
        n = 1, "One quantifiable move, worth up to " & FORMAT ( lo, "\\€#,0.0\\k" ) & " of contribution a season ("
            & FORMAT ( DIVIDE ( lo * 1000, c ), "+0%" ) & " on CY) if volumes hold",
        "Four single-move scenarios: the largest is worth up to " & FORMAT ( lo, "\\€#,0.0\\k" ) & " of contribution a season ("
            & FORMAT ( DIVIDE ( lo * 1000, c ), "+0%" ) & " on CY); " & FORMAT ( hi, "\\€#,0.0\\k" )
            & " is their arithmetic sum, an upper bound only — they share sales lines"
    )""",
        '15 Redesign\\Story\\Messages',
        desc='Chapter 3 takeaway. Avoids presenting the sum of the four moves as a combined upside.',
        multiline=True,
    ),
    '8b',
)

# ---------------------------------------------------------------- append the new measures
added = []
for block in NEW:
    name = re.search(r"measure '([^']+)'", block).group(1)
    if f"measure '{name}'" in s:
        print(f'    already present, skipped: {name}')
        continue
    added.append(block)
    print(f'    + new measure: {name}')

if added:
    anchor = '\tcolumn x' + NL
    idx = s.index(anchor)
    s = s[:idx] + ''.join(added) + s[idx:]

open(F, 'w', encoding='utf-8', newline='').write(s)
print(f'\npatched {F}: {len(added)} measures added')
