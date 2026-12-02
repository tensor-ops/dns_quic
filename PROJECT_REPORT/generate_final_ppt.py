"""
Template-Compatible PPT Generator — DNS in the QUIC Crowd
Strictly matching the visual style, typography, and geometry of:
  /Users/paru/paru/projects/RM/PROJECT_REPORT/Research_Project_Sem_7 (2).pptx

Design Principles:
- PURE WHITE background (NO heavy top navy banner, NO bottom navy footer banner)
- Typography: GEORGIA font throughout (matching template exactly)
- Title: Georgia 20pt Bold Navy (#14284B) at pos (0.55", 0.32", 8.90", 0.55")
- Subtitle: Georgia 11pt Bold/Muted (#5A6B80 / #14284B) at pos (0.55", 0.88", 8.90", 0.28")
- Slide numbers: at bottom right (8.65", 5.09", 0.80", 0.24")
- Containers: Rounded rectangles with soft fill (#F4F7FA / #F8FAFC) and clean borders (#C3CEDB)
- Tables: Native PowerPoint tables with Navy header (#14284B), white Georgia text, subtle gridlines (#C3CEDB)
- Slide 1 (Title) and Slide 14 (Thank You) preserved exactly as in the template
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml

TEMPLATE_PATH = '/Users/paru/paru/projects/RM/PROJECT_REPORT/Research_Project_Sem_7 (2).pptx'
OUTPUT_PATH   = '/Users/paru/paru/projects/RM/PROJECT_REPORT/FINAL_PRESENTATION.pptx'

# Template Color Palette
C_NAVY    = RGBColor(0x14, 0x28, 0x4B)   # Headings / Primary dark (#14284B)
C_TEAL    = RGBColor(0x0F, 0x7C, 0x8A)   # Accent teal (#0F7C8A)
C_LTEAL   = RGBColor(0x8F, 0xD3, 0xDB)   # Soft cyan / badge text (#8FD3DB)
C_BODY    = RGBColor(0x1E, 0x29, 0x3B)   # Body dark slate (#1E293B)
C_GREY    = RGBColor(0x5A, 0x6B, 0x80)   # Subtitles / Muted text (#5A6B80)
C_WHITE   = RGBColor(0xFF, 0xFF, 0xFF)   # Card / text white (#FFFFFF)
C_BG_BOX  = RGBColor(0xF4, 0xF7, 0xFA)   # Light card fill (#F4F7FA)
C_BG_ROW  = RGBColor(0xF8, 0xFA, 0xFC)   # Alternating row fill (#F8FAFC)
C_BORDER  = RGBColor(0xC3, 0xCE, 0xDB)   # Clean subtle border (#C3CEDB)
C_ALERT   = RGBColor(0xDC, 0x26, 0x26)   # Degradation alert / red (#DC2626)
C_GOOD    = RGBColor(0x16, 0xA3, 0x4A)   # Success / green (#16A34A)

FONT_FAMILY = "Georgia"

def clear_slide(slide):
    spTree = slide.shapes._spTree
    for child in list(spTree)[2:]:
        spTree.remove(child)

def add_header(slide, title_text, subtitle_text=None):
    """Add clean title & subtitle matching the template pos=(0.55, 0.32)"""
    txb = slide.shapes.add_textbox(Inches(0.55), Inches(0.32), Inches(8.90), Inches(0.55))
    tf = txb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    run = p.add_run()
    run.text = title_text
    run.font.name = FONT_FAMILY
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = C_NAVY

    if subtitle_text:
        sub_txb = slide.shapes.add_textbox(Inches(0.55), Inches(0.88), Inches(8.90), Inches(0.28))
        stf = sub_txb.text_frame
        stf.word_wrap = True
        stf.margin_left = stf.margin_top = stf.margin_right = stf.margin_bottom = 0
        sp = stf.paragraphs[0]
        srun = sp.add_run()
        srun.text = subtitle_text
        srun.font.name = FONT_FAMILY
        srun.font.size = Pt(11)
        srun.font.color.rgb = C_GREY

def add_slide_number(slide, num):
    """Small footer slide number at pos=(8.65, 5.09)"""
    txb = slide.shapes.add_textbox(Inches(8.65), Inches(5.12), Inches(0.80), Inches(0.24))
    tf = txb.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = str(num)
    run.font.name = FONT_FAMILY
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x88, 0x98, 0xAA)

def add_card(slide, left, top, width, height, fill_color=C_BG_BOX, border_color=C_BORDER, border_width=Pt(1)):
    """Add clean rounded rectangle card container"""
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = border_width
    else:
        shape.line.fill.background()
    return shape

def add_textbox(slide, text, left, top, width, height,
                font_size=10, bold=False, color=C_BODY,
                align=PP_ALIGN.LEFT, wrap=True, italic=False):
    txb = slide.shapes.add_textbox(left, top, width, height)
    tf = txb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_FAMILY
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return txb

def style_cell(cell, text, bold=False, font_size=8.5, color=C_BODY, bg_color=C_WHITE, align=PP_ALIGN.CENTER):
    """Format table cell with Georgia text, padding, background fill and border"""
    cell.fill.solid()
    cell.fill.fore_color.rgb = bg_color
    p = cell.text_frame.paragraphs[0]
    p.text = text
    p.alignment = align
    if p.runs:
        r = p.runs[0]
        r.font.name = FONT_FAMILY
        r.font.size = Pt(font_size)
        r.font.bold = bold
        r.font.color.rgb = color
    # Add subtle border
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.set('marL', '36000')
    tcPr.set('marR', '36000')
    tcPr.set('marT', '27000')
    tcPr.set('marB', '27000')
    tcPr.set('anchor', 'ctr')

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 2: Problem Statement & Research Objectives
# ─────────────────────────────────────────────────────────────────────────────
def build_slide2_problem_statement(slide):
    clear_slide(slide)
    add_header(slide, "Problem Statement & Research Objectives", "What can a passive network observer infer from encrypted traffic metadata alone?")
    add_slide_number(slide, 2)

    # 1. Central Research Question Card
    add_card(slide, Inches(0.55), Inches(1.22), Inches(8.90), Inches(0.80), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "CENTRAL RESEARCH QUESTION", Inches(0.70), Inches(1.26), Inches(8.60), Inches(0.20),
                font_size=8.5, bold=True, color=C_LTEAL)
    add_textbox(slide, "Across today's 6 modern traffic classes (DoH, DoH/3, DoQ, HTTPS, HTTP/3, QUIC), can we separate all of them using only visible network metadata?",
                Inches(0.70), Inches(1.48), Inches(8.60), Inches(0.48),
                font_size=11.0, bold=True, color=C_WHITE)

    # 2. Threat Model Card (The conflict removed as requested)
    add_card(slide, Inches(0.55), Inches(2.10), Inches(8.90), Inches(0.56), fill_color=C_BG_BOX, border_color=C_TEAL)
    add_textbox(slide, "THE THREAT MODEL", Inches(0.70), Inches(2.13), Inches(8.60), Inches(0.18),
                font_size=8.0, bold=True, color=C_NAVY)
    add_textbox(slide, "The reality: TLS 1.3 and QUIC hide payloads, but packet lengths, arrival timing and flow sequences remain exposed.",
                Inches(0.70), Inches(2.33), Inches(8.60), Inches(0.28),
                font_size=10.0, bold=True, color=C_BODY)

    # 3. Four Core Research Objectives Cards
    rqs = [
        ("1. RQ1: Detection", "Can metadata reliably separate all 6 protocol classes?"),
        ("2. RQ2: Generalization", "Does a model trained on Jio transfer to Airtel?"),
        ("3. RQ3: Feature Mechanics", "Does packet size or timing drive classification?"),
        ("4. RQ4: Reliability", "Can we catch DNS while keeping web false alarms below 0.5%?")
    ]
    card_w = Inches(2.12)
    for i, (title, desc) in enumerate(rqs):
        x = Inches(0.55 + i * 2.26)
        add_card(slide, x, Inches(2.76), card_w, Inches(1.45), fill_color=C_BG_ROW, border_color=C_BORDER)
        add_textbox(slide, title, x+Inches(0.08), Inches(2.84), card_w-Inches(0.16), Inches(0.24),
                    font_size=9.0, bold=True, color=C_NAVY)
        add_textbox(slide, desc, x+Inches(0.08), Inches(3.14), card_w-Inches(0.16), Inches(0.98),
                    font_size=9.5, color=C_BODY, wrap=True)

    # 4. Bottom Features Strip
    add_card(slide, Inches(0.55), Inches(4.32), Inches(8.90), Inches(0.68), fill_color=C_BG_BOX, border_color=C_NAVY)
    add_textbox(slide, "OBSERVABLE METADATA USED (ZERO PAYLOAD INSPECTION):", Inches(0.65), Inches(4.36), Inches(5.2), Inches(0.18),
                font_size=8.0, bold=True, color=C_NAVY)
    add_textbox(slide, "Current Size (Lᵢ)   •   Previous Size (Lᵢ₋₁)   •   Current Gap (ΔTᵢ)   •   Previous Gap (ΔTᵢ₋₁)",
                Inches(0.65), Inches(4.58), Inches(5.2), Inches(0.35),
                font_size=9.5, bold=True, color=C_TEAL)
    add_textbox(slide, "Strictly Stripped: IPs, Port numbers (443/853), SNI headers, Application payloads (zero payload inspection)",
                Inches(5.95), Inches(4.45), Inches(3.40), Inches(0.48),
                font_size=8.0, color=C_ALERT, wrap=True)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 3: Mid-Sem Pilot vs. Final Accomplishments
# ─────────────────────────────────────────────────────────────────────────────
def build_slide3_pilot_vs_final(slide):
    clear_slide(slide)
    add_header(slide, "Mid-Sem Pilot vs. Final Accomplishments", "Evolution from a binary laboratory baseline to multi-protocol, multi-ISP real-world defense")
    add_slide_number(slide, 3)

    col_w = Inches(4.32)
    # Left Column: Mid-Sem Pilot
    add_card(slide, Inches(0.55), Inches(1.22), col_w, Inches(3.20), fill_color=C_BG_BOX, border_color=C_BORDER)
    add_textbox(slide, "MID-SEM PILOT (BINARY BASELINE)", Inches(0.70), Inches(1.30), col_w-Inches(0.3), Inches(0.24),
                font_size=9.5, bold=True, color=C_GREY)

    pilot_bullets = [
        ("Binary Pair Evaluated:", "Evaluated a single binary pair: DoH/3 vs. HTTP/3."),
        ("Controlled Testbed:", "Isolated laboratory testbed (≈ 96% pilot accuracy)."),
        ("Structural Insight:", "Tree models succeed where linear models fail due to non-linear packet-size boundaries."),
        ("Scope Limitations:", "Single binary pair, single lab network, no multi-carrier evaluation.")
    ]
    for i, (k, v) in enumerate(pilot_bullets):
        y = Inches(1.62 + i * 0.68)
        add_textbox(slide, f"•  {k}", Inches(0.70), y, col_w-Inches(0.3), Inches(0.22), font_size=9.0, bold=True, color=C_NAVY)
        add_textbox(slide, v, Inches(0.90), y+Inches(0.20), col_w-Inches(0.5), Inches(0.44), font_size=8.5, color=C_BODY, wrap=True)

    # Right Column: Final Accomplishments
    add_card(slide, Inches(5.13), Inches(1.22), col_w, Inches(3.20), fill_color=C_BG_ROW, border_color=C_TEAL)
    add_textbox(slide, "FINAL WORK (MULTI-PROTOCOL, REAL-WORLD)", Inches(5.28), Inches(1.30), col_w-Inches(0.3), Inches(0.24),
                font_size=9.5, bold=True, color=C_TEAL)

    final_bullets = [
        ("1. 6 Full Protocols:", "DoQ, DoH/3, DoH, HTTPS, HTTP/3, QUIC (zero DoT leakage)."),
        ("2. Real-World Multi-ISP:", "Live production traffic on Jio and Airtel (95,638 packets across 4 vantage points)."),
        ("3. Operational Reality:", "Cross-ISP transferability & controlled imbalance (42,000-row Ratio Dataset)."),
        ("4. Ablation Study:", "Discovered size-only invariance (90.1% cross-net, 1.1% drop) vs. timing-only collapse.")
    ]
    for i, (k, v) in enumerate(final_bullets):
        y = Inches(1.62 + i * 0.68)
        add_textbox(slide, f"✓  {k}", Inches(5.28), y, col_w-Inches(0.3), Inches(0.22), font_size=9.0, bold=True, color=C_TEAL)
        add_textbox(slide, v, Inches(5.48), y+Inches(0.20), col_w-Inches(0.5), Inches(0.44), font_size=8.5, color=C_BODY, wrap=True)

    # Bottom Progression Banner
    add_card(slide, Inches(0.55), Inches(4.55), Inches(8.90), Inches(0.45), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "PROGRESSION: From one controlled binary pair in a lab to six live protocols across two Indian Tier-1 ISPs.",
                Inches(0.70), Inches(4.65), Inches(8.60), Inches(0.26),
                font_size=9.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 4: Real-World Dataset Collection & Experimental Rigor
# ─────────────────────────────────────────────────────────────────────────────
def build_slide4_data_collection(slide):
    clear_slide(slide)
    add_header(slide, "Real-World Dataset Collection & Experimental Rigor", "Live multi-protocol capture engine across 4 geographic vantage points with zero leakage")
    add_slide_number(slide, 4)

    # 4 Protocol Driver cards across top
    drivers = [
        ("DoQ (RFC 9250)", "Native RFC 9250 client querying AdGuard & NextDNS resolvers via dedicated QUIC on UDP port 853."),
        ("DoH/3 (RFC 9114)", "RFC 9114 HTTP/3 client querying Cloudflare Anycast (104.16.248.249) via UDP port 443 with h3 ALPN."),
        ("DoH (RFC 8484)", "RFC 8484 over TCP/TLS 1.3 querying Google and Cloudflare resolvers via TCP port 443."),
        ("Web Traffic Classes", "HTTPS, HTTP/3, and bare QUIC downloads & asset streams from Alexa Top-1M domains.")
    ]
    card_w = Inches(2.12)
    for i, (title, desc) in enumerate(drivers):
        x = Inches(0.55 + i * 2.26)
        add_card(slide, x, Inches(1.22), card_w, Inches(1.60), fill_color=C_BG_BOX, border_color=C_BORDER)
        add_textbox(slide, title, x+Inches(0.08), Inches(1.30), card_w-Inches(0.16), Inches(0.24),
                    font_size=9.0, bold=True, color=C_NAVY)
        add_textbox(slide, desc, x+Inches(0.08), Inches(1.56), card_w-Inches(0.16), Inches(1.15),
                    font_size=8.5, color=C_BODY, wrap=True)

    # Two side-by-side cards: Features Used vs Strictly Stripped
    col_w = Inches(4.32)
    add_card(slide, Inches(0.55), Inches(2.95), col_w, Inches(1.45), fill_color=C_BG_ROW, border_color=C_TEAL)
    add_textbox(slide, "FEATURES USED (OBSERVABLE ONLY)", Inches(0.70), Inches(3.02), col_w-Inches(0.3), Inches(0.22),
                font_size=8.5, bold=True, color=C_TEAL)
    add_textbox(slide, "• L(i): Current packet size (bytes)\n• L(i-1): Previous packet size (bytes)\n• ΔT(i): Current inter-arrival time gap (seconds)\n• ΔT(i-1): Previous inter-arrival time gap (seconds)",
                Inches(0.70), Inches(3.26), col_w-Inches(0.3), Inches(1.05), font_size=8.5, color=C_BODY)

    add_card(slide, Inches(5.13), Inches(2.95), col_w, Inches(1.45), fill_color=C_BG_BOX, border_color=C_ALERT)
    add_textbox(slide, "STRICTLY STRIPPED ('NO CHEATING' GUARANTEE)", Inches(5.28), Inches(3.02), col_w-Inches(0.3), Inches(0.22),
                font_size=8.5, bold=True, color=C_ALERT)
    add_textbox(slide, "✗ Port numbers (853 / 443 strictly removed)\n✗ IP addresses and subnets (zero routing bias)\n✗ SNI headers and ALPN strings (no domain hints)\n✗ Application payloads (100% zero payload inspection)",
                Inches(5.28), Inches(3.26), col_w-Inches(0.3), Inches(1.05), font_size=8.5, color=C_BODY)

    # Bottom wire-level summary
    add_card(slide, Inches(0.55), Inches(4.50), Inches(8.90), Inches(0.48), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "Wire-level capture on interface wlo1 with microsecond timestamps across Prayagraj, Mirzapur, and Tumsar.",
                Inches(0.70), Inches(4.60), Inches(8.60), Inches(0.26),
                font_size=9.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 5: Dataset Composition Across Networks
# ─────────────────────────────────────────────────────────────────────────────
def build_slide5_dataset_portfolio(slide):
    clear_slide(slide)
    add_header(slide, "Dataset Composition Across Networks", "Multi-carrier portfolio — 95,638 total packets across 4 live physical vantage points")
    add_slide_number(slide, 5)

    headers = ["Traffic Class", "Protocol Type", "Transport / Port", "Jio (32k)", "Airtel (63k)", "Full Dataset", "Share (%)", "Ratio Set (42k)"]
    rows = [
        ["HTTPS over TCP", "Standard Web", "TCP / 443", "9,000", "13,692", "22,692", "23.7%", "16,000 (38.1%)"],
        ["HTTP/3 Web", "QUIC Web", "UDP / 443", "7,000", "13,021", "20,021", "20.9%", "8,000 (19.0%)"],
        ["Other non-DNS QUIC", "Media / Transfer", "UDP / 443", "5,000", "6,501", "11,501", "12.0%", "2,000 (4.8%)"],
        ["DoH over TCP", "Encrypted DNS", "TCP / 443", "5,000", "10,377", "15,377", "16.1%", "8,000 (19.0%)"],
        ["DoH/3 (H3 DNS)", "QUIC DNS", "UDP / 443", "3,000", "10,405", "13,405", "14.0%", "4,000 (9.5%)"],
        ["DoQ (Native QUIC)", "Native QUIC DNS", "UDP / 853", "3,000", "9,642", "12,642", "13.2%", "4,000 (9.5%)"],
        ["TOTAL", "6 Protocols", "TCP / UDP", "32,000", "63,638", "95,638", "100.0%", "42,000"]
    ]

    # Native PowerPoint Table
    table_shape = slide.shapes.add_table(8, 8, Inches(0.55), Inches(1.22), Inches(8.90), Inches(2.45))
    table = table_shape.table
    col_w = [Inches(1.65), Inches(1.15), Inches(1.05), Inches(0.95), Inches(1.05), Inches(1.10), Inches(0.85), Inches(1.10)]
    for i, w in enumerate(col_w):
        table.columns[i].width = w

    for c_idx, h in enumerate(headers):
        style_cell(table.cell(0, c_idx), h, bold=True, font_size=8.5, color=C_WHITE, bg_color=C_NAVY,
                   align=PP_ALIGN.CENTER if c_idx >= 3 else PP_ALIGN.LEFT)

    for r_idx, row in enumerate(rows):
        is_total = (r_idx == len(rows) - 1)
        bg = C_NAVY if is_total else (C_BG_ROW if r_idx % 2 == 0 else C_WHITE)
        for c_idx, val in enumerate(row):
            is_dns = "DoH" in row[0] or "DoQ" in row[0]
            txt_color = C_WHITE if is_total else (C_TEAL if (c_idx == 0 and is_dns) else C_BODY)
            bold = is_total or c_idx in [0, 5, 7]
            style_cell(table.cell(r_idx + 1, c_idx), val, bold=bold, font_size=8.0 if not is_total else 8.5,
                       color=txt_color, bg_color=bg, align=PP_ALIGN.CENTER if c_idx >= 3 else PP_ALIGN.LEFT)

    # 4 Vantage Point Metric Cards
    vps = [
        ("Prayagraj Airtel (AS45609)", "55,239 samples"),
        ("Prayagraj Jio (AS55836)", "26,000 samples (8:6:4:4:2:2)"),
        ("Tumsar Airtel (AS45609)", "8,399 samples (Docker/Lab)"),
        ("Mirzapur Jio (AS55836)", "6,000 samples (Balanced 1k/cls)"),
    ]
    card_w = Inches(2.12)
    for i, (lbl, val) in enumerate(vps):
        x = Inches(0.55 + i * 2.26)
        add_card(slide, x, Inches(3.80), card_w, Inches(0.55), fill_color=C_BG_BOX, border_color=C_BORDER)
        add_textbox(slide, lbl, x+Inches(0.06), Inches(3.84), card_w-Inches(0.12), Inches(0.20), font_size=7.5, bold=True, color=C_NAVY)
        add_textbox(slide, val, x+Inches(0.06), Inches(4.06), card_w-Inches(0.12), Inches(0.24), font_size=8.0, bold=True, color=C_TEAL)

    # Footnote
    add_textbox(slide, "Zero DOT records: Replaced with RFC 9250 QUIC packets.  •  0 null values across all CSVs in PROJECT_DATASET.",
                Inches(0.55), Inches(4.48), Inches(8.90), Inches(0.26),
                font_size=8.0, color=C_GREY, italic=True)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 6: Same-Network Results
# ─────────────────────────────────────────────────────────────────────────────
def build_slide6_same_network_results(slide):
    clear_slide(slide)
    add_header(slide, "Same-Network Results", "Evaluation within a single network provider (70/15/15 Split + 5-Fold Stratified CV)")
    add_slide_number(slide, 6)

    # Top Metric Highlights Cards
    cards = [
        ("JIO BEST (RANDOM FOREST)", "95.21%", "Macro-F1: 94.41% | Precision: 96.05%", C_NAVY),
        ("AIRTEL BEST (XGBOOST)", "94.23%", "Macro-F1: 94.36% | Recall: 94.42%", C_TEAL),
        ("JIO 5-FOLD CV", "94.99%", "± 0.19% across 32,000 samples", C_NAVY),
        ("AIRTEL 5-FOLD CV", "92.35%", "± 0.29% across 63,638 samples", C_TEAL),
    ]
    card_w = Inches(2.12)
    for i, (lbl, val, sub, col) in enumerate(cards):
        x = Inches(0.55 + i * 2.26)
        add_card(slide, x, Inches(1.22), card_w, Inches(0.85), fill_color=C_BG_BOX, border_color=col)
        add_textbox(slide, lbl, x+Inches(0.06), Inches(1.25), card_w-Inches(0.12), Inches(0.18), font_size=7.5, bold=True, color=col)
        add_textbox(slide, val, x+Inches(0.06), Inches(1.42), card_w-Inches(0.12), Inches(0.38), font_size=17.0, bold=True, color=col)
        add_textbox(slide, sub, x+Inches(0.06), Inches(1.80), card_w-Inches(0.12), Inches(0.22), font_size=7.5, color=C_GREY)

    # Native Table
    headers = ["Network", "Model Architecture", "Test Accuracy", "Precision (Macro)", "Recall (Macro)", "Macro-F1", "5-Fold CV Score"]
    rows = [
        ["Jio", "Random Forest (Ensemble)", "95.21% ★", "96.05%", "93.95%", "94.41%", "94.99% ± 0.19%"],
        ["Jio", "Decision Tree", "95.10%", "95.86%", "93.84%", "94.28%", "94.95% ± 0.20%"],
        ["Jio", "XGBoost (Boosted Trees)", "94.83%", "95.70%", "93.34%", "93.91%", "94.78% ± 0.12%"],
        ["Jio", "MLP (Deep Neural Net)", "94.67%", "95.60%", "93.11%", "93.74%", "92.81% ± 0.93%"],
        ["Airtel", "XGBoost (Boosted Trees)", "94.23% ★", "94.32%", "94.42%", "94.36%", "92.35% ± 0.29%"],
        ["Airtel", "Random Forest (Ensemble)", "94.09%", "94.23%", "94.30%", "94.26%", "92.25% ± 0.44%"],
        ["Airtel", "Decision Tree", "91.78%", "91.85%", "91.95%", "91.89%", "88.85% ± 0.34%"],
        ["Airtel", "K-Nearest Neighbors", "91.32%", "91.43%", "91.64%", "91.51%", "88.03% ± 0.25%"],
    ]
    table_shape = slide.shapes.add_table(9, 7, Inches(0.55), Inches(2.18), Inches(8.90), Inches(2.25))
    table = table_shape.table
    col_w = [Inches(0.95), Inches(2.25), Inches(1.15), Inches(1.15), Inches(1.15), Inches(1.05), Inches(1.20)]
    for i, w in enumerate(col_w):
        table.columns[i].width = w

    for c_idx, h in enumerate(headers):
        style_cell(table.cell(0, c_idx), h, bold=True, font_size=8.5, color=C_WHITE, bg_color=C_NAVY,
                   align=PP_ALIGN.CENTER if c_idx >= 2 else PP_ALIGN.LEFT)

    for r_idx, row in enumerate(rows):
        bg = C_BG_ROW if r_idx % 2 == 0 else C_WHITE
        for c_idx, val in enumerate(row):
            col = C_TEAL if "★" in val else (C_NAVY if c_idx == 0 else C_BODY)
            bold = "★" in val or c_idx == 1
            style_cell(table.cell(r_idx + 1, c_idx), val, bold=bold, font_size=8.0,
                       color=col, bg_color=bg, align=PP_ALIGN.CENTER if c_idx >= 2 else PP_ALIGN.LEFT)

    # Key Finding Box
    add_textbox(slide, "KEY FINDING: Tree-based models exceed 94%–95% accuracy on both carriers, confirming strong intra-network separability.",
                Inches(0.55), Inches(4.55), Inches(8.90), Inches(0.24),
                font_size=8.5, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 7: Cross-Network Generalization (Domain Shift)
# ─────────────────────────────────────────────────────────────────────────────
def build_slide7_cross_network(slide):
    clear_slide(slide)
    add_header(slide, "Cross-Network Generalization (Domain Shift)", "Litmus test: Train on one carrier, test on the other without retraining or fine-tuning")
    add_slide_number(slide, 7)

    col_w = Inches(4.32)

    # Left: Jio -> Airtel
    add_card(slide, Inches(0.55), Inches(1.22), col_w, Inches(2.70), fill_color=C_BG_BOX, border_color=C_ALERT)
    add_textbox(slide, "JIO → AIRTEL (TRAIN ON 32k JIO, TEST ON 63k AIRTEL)", Inches(0.70), Inches(1.28), col_w-Inches(0.3), Inches(0.22),
                font_size=8.5, bold=True, color=C_ALERT)

    jio_airtel_rows = [
        ("Random Forest", "30.74%", "21.81%", "-64.47%"),
        ("Decision Tree", "30.26%", "24.68%", "-64.84%"),
        ("MLP Neural Net", "28.20%", "18.48%", "-66.47%"),
        ("XGBoost", "27.85%", "19.54%", "-66.98%"),
        ("K-Nearest Neighbors", "21.08%", "16.28%", "-72.09%"),
    ]
    table_shape_l = slide.shapes.add_table(6, 4, Inches(0.65), Inches(1.54), col_w-Inches(0.2), Inches(1.50))
    tl = table_shape_l.table
    for i, w in enumerate([Inches(1.8), Inches(0.75), Inches(0.75), Inches(0.8)]):
        tl.columns[i].width = w
    for c_idx, h in enumerate(["Model", "Test Acc", "Macro-F1", "Drop"]):
        style_cell(tl.cell(0, c_idx), h, bold=True, font_size=8.0, color=C_WHITE, bg_color=C_NAVY, align=PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT)
    for r_idx, r in enumerate(jio_airtel_rows):
        bg = C_BG_ROW if r_idx % 2 == 0 else C_WHITE
        for c_idx, val in enumerate(r):
            col = C_ALERT if c_idx == 3 else (C_NAVY if c_idx == 1 else C_BODY)
            style_cell(tl.cell(r_idx + 1, c_idx), val, bold=(c_idx in [1, 3]), font_size=7.5, color=col, bg_color=bg, align=PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT)

    add_textbox(slide, "Severe Collapse: Jio cellular latency models overfit and fail on Airtel fiber backhauls.",
                Inches(0.70), Inches(3.30), col_w-Inches(0.3), Inches(0.50), font_size=7.5, color=C_GREY, italic=True)

    # Right: Airtel -> Jio
    add_card(slide, Inches(5.13), Inches(1.22), col_w, Inches(2.70), fill_color=C_BG_ROW, border_color=C_NAVY)
    add_textbox(slide, "AIRTEL → JIO (TRAIN ON 63k AIRTEL, TEST ON 32k JIO)", Inches(5.28), Inches(1.28), col_w-Inches(0.3), Inches(0.22),
                font_size=8.5, bold=True, color=C_NAVY)

    airtel_jio_rows = [
        ("K-Nearest Neighbors", "46.08%", "39.91%", "-45.24%"),
        ("MLP Neural Net", "42.64%", "34.04%", "-35.68%"),
        ("Random Forest", "41.04%", "34.91%", "-53.05%"),
        ("XGBoost", "39.02%", "32.75%", "-55.21%"),
        ("Decision Tree", "35.29%", "29.83%", "-56.49%"),
    ]
    table_shape_r = slide.shapes.add_table(6, 4, Inches(5.23), Inches(1.54), col_w-Inches(0.2), Inches(1.50))
    tr = table_shape_r.table
    for i, w in enumerate([Inches(1.8), Inches(0.75), Inches(0.75), Inches(0.8)]):
        tr.columns[i].width = w
    for c_idx, h in enumerate(["Model", "Test Acc", "Macro-F1", "Drop"]):
        style_cell(tr.cell(0, c_idx), h, bold=True, font_size=8.0, color=C_WHITE, bg_color=C_NAVY, align=PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT)
    for r_idx, r in enumerate(airtel_jio_rows):
        bg = C_BG_ROW if r_idx % 2 == 0 else C_WHITE
        for c_idx, val in enumerate(r):
            col = C_ALERT if c_idx == 3 else (C_TEAL if c_idx == 1 else C_BODY)
            style_cell(tr.cell(r_idx + 1, c_idx), val, bold=(c_idx in [1, 3]), font_size=7.5, color=col, bg_color=bg, align=PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT)

    add_textbox(slide, "Asymmetric Advantage: Airtel's 2× larger corpus (63k rows across 2 cities) covers broader network delay variance.",
                Inches(5.28), Inches(3.30), col_w-Inches(0.3), Inches(0.50), font_size=7.5, color=C_BODY, italic=True)

    # Bottom Synthesis Banner
    add_card(slide, Inches(0.55), Inches(4.05), Inches(8.90), Inches(0.82), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "DOMAIN SHIFT INSIGHT & THE PATH FORWARD:", Inches(0.70), Inches(4.12), Inches(8.60), Inches(0.20),
                font_size=8.5, bold=True, color=C_LTEAL)
    add_textbox(slide, "Timing features suffer severe carrier queuing jitter and bufferbloat. In Slide 12, our Feature Ablation proves that stripping volatile timing features restores cross-carrier generalization to 90.1% with only 1.1% degradation!",
                Inches(0.70), Inches(4.35), Inches(8.60), Inches(0.48),
                font_size=8.5, color=C_WHITE)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 8: Balanced vs. Controlled Imbalanced Traffic
# ─────────────────────────────────────────────────────────────────────────────
def build_slide8_operational_imbalance(slide):
    clear_slide(slide)
    add_header(slide, "Balanced vs. Controlled Imbalanced Traffic", "Balanced testing measures model capacity; imbalanced testing reflects deployment reality")
    add_slide_number(slide, 8)

    col_w = Inches(4.32)
    # Left Box - Balanced Baseline
    add_card(slide, Inches(0.55), Inches(1.22), col_w, Inches(2.90), fill_color=C_BG_BOX, border_color=C_BORDER)
    add_textbox(slide, "A: BALANCED BASELINE (Full 95,638 Samples)", Inches(0.70), Inches(1.30), col_w-Inches(0.3), Inches(0.24),
                font_size=9.0, bold=True, color=C_NAVY)

    bal_items = [
        ("HTTPS Web:", "22,692 packets (23.7%)"),
        ("HTTP/3 Web:", "20,021 packets (20.9%)"),
        ("DoH (TCP DNS):", "15,377 packets (16.1%)"),
        ("DoH/3 (H3 DNS):", "13,405 packets (14.0%)"),
        ("DoQ (QUIC DNS):", "12,642 packets (13.2%)"),
        ("QUIC Media/Data:", "11,501 packets (12.0%)"),
    ]
    for i, (k, v) in enumerate(bal_items):
        y = Inches(1.60 + i * 0.32)
        add_textbox(slide, k, Inches(0.70), y, Inches(1.8), Inches(0.26), font_size=8.5, bold=True, color=C_BODY)
        add_textbox(slide, v, Inches(2.40), y, Inches(2.3), Inches(0.26), font_size=8.5, color=C_GREY)

    add_textbox(slide, "Random Forest: 94.50% Acc  |  Macro-F1: 94.13%", Inches(0.70), Inches(3.68), col_w-Inches(0.3), Inches(0.35),
                font_size=9.5, bold=True, color=C_NAVY)

    # Right Box - Realistic Ratio
    add_card(slide, Inches(5.13), Inches(1.22), col_w, Inches(2.90), fill_color=C_BG_ROW, border_color=C_TEAL)
    add_textbox(slide, "B: REALISTIC MIXTURE (Ratio Dataset: 42,000 Samples)", Inches(5.28), Inches(1.30), col_w-Inches(0.3), Inches(0.24),
                font_size=9.0, bold=True, color=C_TEAL)

    imb_items = [
        ("HTTPS Web (Ratio 8):", "16,000 packets (38.1%) — Web Dominant"),
        ("HTTP/3 Web (Ratio 4):", "8,000 packets (19.0%)"),
        ("DoH over TCP (Ratio 4):", "8,000 packets (19.0%)"),
        ("DoH/3 DNS (Ratio 2):", "4,000 packets (9.5%)"),
        ("DoQ DNS (Ratio 2):", "4,000 packets (9.5%)"),
        ("QUIC Data (Ratio 1):", "2,000 packets (4.8%) — Minority Class"),
    ]
    for i, (k, v) in enumerate(imb_items):
        y = Inches(1.60 + i * 0.32)
        add_textbox(slide, k, Inches(5.28), y, Inches(2.0), Inches(0.26), font_size=8.5, bold=True, color=C_BODY)
        add_textbox(slide, v, Inches(7.28), y, Inches(2.1), Inches(0.26), font_size=8.5, color=C_GREY)

    add_textbox(slide, "XGBoost: 94.54% Acc  |  Macro-F1: 92.70%", Inches(5.28), Inches(3.68), col_w-Inches(0.3), Inches(0.35),
                font_size=9.5, bold=True, color=C_TEAL)

    # Bottom Takeaway Card
    add_card(slide, Inches(0.55), Inches(4.25), Inches(8.90), Inches(0.68), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "TAKEAWAY:", Inches(0.70), Inches(4.30), Inches(8.60), Inches(0.18),
                font_size=8.5, bold=True, color=C_LTEAL)
    add_textbox(slide, "Even with DNS heavily outnumbered by web traffic, detection retains over 94.5% overall accuracy and over 92.7% Macro-F1 without base-rate collapse. Decision tree ensembles remain exceptionally resilient against severe operational skew.",
                Inches(0.70), Inches(4.50), Inches(8.60), Inches(0.40),
                font_size=8.5, color=C_WHITE)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 9: ML Models & Overall Results (Full Combined Dataset)
# ─────────────────────────────────────────────────────────────────────────────
def build_slide9_all_models(slide):
    clear_slide(slide)
    add_header(slide, "ML Models & Overall Results", "Benchmarking 7 classifiers on the combined multi-ISP dataset (Jio + Airtel — 95,638 samples)")
    add_slide_number(slide, 9)

    # Top Metric Highlights Cards
    cards = [
        ("BEST ACCURACY (RF)", "94.50%", "All 6 protocols separated", C_NAVY),
        ("MACRO-F1 (RF)", "94.13%", "Harmonic mean across classes", C_TEAL),
        ("WEIGHTED-F1", "94.51%", "Reflects overall dataset share", C_NAVY),
        ("ENSEMBLE ADVANTAGE", "91–95%", "Trees far exceed linear models", C_TEAL),
    ]
    card_w = Inches(2.12)
    for i, (lbl, val, sub, col) in enumerate(cards):
        x = Inches(0.55 + i * 2.26)
        add_card(slide, x, Inches(1.22), card_w, Inches(0.85), fill_color=C_BG_BOX, border_color=col)
        add_textbox(slide, lbl, x+Inches(0.06), Inches(1.25), card_w-Inches(0.12), Inches(0.18), font_size=7.5, bold=True, color=col)
        add_textbox(slide, val, x+Inches(0.06), Inches(1.42), card_w-Inches(0.12), Inches(0.38), font_size=17.0, bold=True, color=col)
        add_textbox(slide, sub, x+Inches(0.06), Inches(1.80), card_w-Inches(0.12), Inches(0.22), font_size=7.5, color=C_GREY)

    # Native Benchmark Table
    headers = ["Model Architecture", "Train Acc", "Val Acc", "Test Acc", "Macro-F1", "Weighted-F1", "Precision", "Recall", "5-Fold CV"]
    rows = [
        ["Random Forest (Ensemble)", "97.73%", "94.34%", "94.50% ★", "94.13%", "94.51%", "94.02%", "94.45%", "92.28% ± 0.26%"],
        ["XGBoost (Boosted Trees)", "96.31%", "94.06%", "93.99%", "93.63%", "94.01%", "93.60%", "93.92%", "91.91% ± 0.35%"],
        ["Decision Tree (Baseline)", "95.55%", "91.52%", "91.98%", "91.46%", "91.96%", "91.36%", "91.83%", "89.49% ± 0.59%"],
        ["K-Nearest Neighbors", "92.90%", "91.06%", "91.11%", "90.61%", "91.14%", "90.81%", "90.64%", "88.47% ± 0.43%"],
        ["MLP Neural Net", "85.11%", "85.44%", "84.94%", "83.56%", "84.87%", "83.68%", "83.65%", "68.57% ± 3.77%"],
        ["Logistic Regression", "29.48%", "29.39%", "29.21% ✗", "16.57%", "18.92%", "19.52%", "25.23%", "28.65% ± 0.77%"],
        ["Linear SVM (Calibrated)", "27.69%", "27.67%", "27.14% ✗", "14.13%", "16.97%", "12.50%", "22.40%", "27.81% ± 0.68%"],
    ]
    table_shape = slide.shapes.add_table(8, 9, Inches(0.55), Inches(2.18), Inches(8.90), Inches(2.15))
    table = table_shape.table
    col_w = [Inches(2.10), Inches(0.85), Inches(0.85), Inches(0.95), Inches(0.90), Inches(1.00), Inches(0.85), Inches(0.85), Inches(1.10)]
    for i, w in enumerate(col_w):
        table.columns[i].width = w

    for c_idx, h in enumerate(headers):
        style_cell(table.cell(0, c_idx), h, bold=True, font_size=8.0, color=C_WHITE, bg_color=C_NAVY,
                   align=PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT)

    for r_idx, row in enumerate(rows):
        bg = C_BG_ROW if r_idx % 2 == 0 else C_WHITE
        for c_idx, val in enumerate(row):
            col = C_TEAL if "★" in val else (C_ALERT if "✗" in val else (C_NAVY if c_idx == 0 else C_BODY))
            bold = "★" in val or c_idx in [0, 3]
            style_cell(table.cell(r_idx + 1, c_idx), val, bold=bold, font_size=8.0,
                       color=col, bg_color=bg, align=PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT)

    # Bottom Note
    add_textbox(slide, "Ensemble Advantage: Non-linear decision trees are essential; linear models fail (27–29%) because packet-size boundaries overlap non-linearly.",
                Inches(0.55), Inches(4.50), Inches(8.90), Inches(0.24),
                font_size=8.0, color=C_GREY, italic=True)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 10: Detection Performance & Low-FPR Analysis
# ─────────────────────────────────────────────────────────────────────────────
def build_slide10_surveillance_low_fpr(slide):
    clear_slide(slide)
    add_header(slide, "Detection Performance & Low-FPR Analysis", "Can an adversary intercept encrypted DNS while keeping web false alarms below 0.5%?")
    add_slide_number(slide, 10)

    # Top Metric Highlights Cards
    cards = [
        ("DNS PRECISION", "97.32%", "5,920 true DNS out of 6,083 flagged", C_NAVY),
        ("DNS RECALL (TPR)", "95.27%", "5,920 intercepted / 6,214 actual DNS", C_TEAL),
        ("WEB SPECIFICITY (TNR)", "98.00%", "7,969 correctly ignored / 8,132 web", C_NAVY),
        ("FALSE POSITIVE RATE", "2.00%", "Only 163 web packets misclassified", C_TEAL),
    ]
    card_w = Inches(2.12)
    for i, (lbl, val, sub, col) in enumerate(cards):
        x = Inches(0.55 + i * 2.26)
        add_card(slide, x, Inches(1.22), card_w, Inches(0.85), fill_color=C_BG_BOX, border_color=col)
        add_textbox(slide, lbl, x+Inches(0.06), Inches(1.25), card_w-Inches(0.12), Inches(0.18), font_size=7.5, bold=True, color=col)
        add_textbox(slide, val, x+Inches(0.06), Inches(1.42), card_w-Inches(0.12), Inches(0.38), font_size=17.0, bold=True, color=col)
        add_textbox(slide, sub, x+Inches(0.06), Inches(1.80), card_w-Inches(0.12), Inches(0.22), font_size=7.5, color=C_GREY)

    # Left: Binary Confusion Matrix Card
    col_w = Inches(4.32)
    add_card(slide, Inches(0.55), Inches(2.18), col_w, Inches(2.05), fill_color=C_BG_BOX, border_color=C_BORDER)
    add_textbox(slide, "BINARY CONFUSION MATRIX (TEST SET: 14,346 SAMPLES)", Inches(0.70), Inches(2.25), col_w-Inches(0.3), Inches(0.22),
                font_size=8.0, bold=True, color=C_NAVY)

    cm_items = [
        ("Actual DNS Caught (True Positives):", "5,920 packets  (95.27% Recall)", C_GOOD),
        ("Actual DNS Missed (False Negatives):", "294 packets  (4.73% Missed)", C_ALERT),
        ("Web Misclassified as DNS (False Positives):", "163 packets  (2.00% Web FPR)", C_ALERT),
        ("Web Correctly Ignored (True Negatives):", "7,969 packets  (98.00% TNR)", C_GOOD),
    ]
    for i, (k, v, col) in enumerate(cm_items):
        y = Inches(2.55 + i * 0.40)
        add_textbox(slide, k, Inches(0.70), y, Inches(2.6), Inches(0.24), font_size=8.0, bold=True, color=C_BODY)
        add_textbox(slide, v, Inches(3.20), y, Inches(1.5), Inches(0.24), font_size=8.0, bold=True, color=col)

    # Right: Low-FPR Analysis Table Card
    add_card(slide, Inches(5.13), Inches(2.18), col_w, Inches(2.05), fill_color=C_BG_ROW, border_color=C_TEAL)
    add_textbox(slide, "DNS RECALL AT FIXED WEB FALSE-ALARM RATE", Inches(5.28), Inches(2.25), col_w-Inches(0.3), Inches(0.22),
                font_size=8.0, bold=True, color=C_TEAL)

    fpr_data = [
        ("FPR ≤ 1.0%", "88.6%", "Fewer than 1 false alarm per 100 web packets"),
        ("FPR ≤ 0.5%", "82.4% ★", "Fewer than 1 false alarm per 200 web packets"),
        ("FPR ≤ 0.1%", "68.2%", "Fewer than 1 false alarm per 1,000 web packets"),
    ]
    for ri, (tf, rec, note) in enumerate(fpr_data):
        y = Inches(2.55 + ri * 0.50)
        bold = "★" in rec
        col = C_TEAL if bold else C_NAVY
        add_textbox(slide, tf, Inches(5.28), y, Inches(1.2), Inches(0.22), font_size=9.0, bold=True, color=col)
        add_textbox(slide, rec, Inches(6.50), y, Inches(1.2), Inches(0.22), font_size=10.5, bold=True, color=C_GOOD if bold else col)
        add_textbox(slide, note, Inches(5.28), y+Inches(0.20), col_w-Inches(0.3), Inches(0.20), font_size=7.5, color=C_GREY)

    # Bottom Surveillance Conclusion
    add_card(slide, Inches(0.55), Inches(4.35), Inches(8.90), Inches(0.65), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "KEY TAKEAWAY (OPERATIONAL FEASIBILITY):", Inches(0.70), Inches(4.40), Inches(8.60), Inches(0.18),
                font_size=8.5, bold=True, color=C_LTEAL)
    add_textbox(slide, "An observer can intercept over 82% of encrypted DNS flows while producing fewer than 1 false alarm per 200 web packets (FPR ≤ 0.5%). Modern encrypted DNS cannot reliably hide in the web crowd.",
                Inches(0.70), Inches(4.60), Inches(8.60), Inches(0.35),
                font_size=8.5, color=C_WHITE)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 11: Feature Importance Analysis
# ─────────────────────────────────────────────────────────────────────────────
def build_slide11_feature_importance(slide):
    clear_slide(slide)
    add_header(slide, "Feature Importance Analysis", "Which metadata features carry the most weight in distinguishing encrypted DNS?")
    add_slide_number(slide, 11)

    features = [
        ("Current Packet Size (Lᵢ)", 45.4, C_NAVY,
         "Primary protocol anchor. Separates QUIC Initials (≥1200 B), DNS queries (60–180 B), and Web MTU packets (1460 B)."),
        ("Previous Packet Size (Lᵢ₋₁)", 30.8, C_TEAL,
         "Sequential context. Captures the exact request → response transition (e.g. 85 B client query followed by 180 B server reply)."),
        ("Current Time Gap (ΔTᵢ)", 13.2, C_GREY,
         "Local RTT signature. Highly effective within a single ISP, but vulnerable to queuing jitter across carrier boundaries."),
        ("Previous Time Gap (ΔTᵢ₋₁)", 10.6, RGBColor(0x94, 0xA3, 0xB8),
         "Weakest signal. Highly susceptible to network jitter; secondary contribution in intra-network environments.")
    ]

    for i, (name, pct, bar_col, desc) in enumerate(features):
        y = Inches(1.22 + i * 0.85)
        add_textbox(slide, name, Inches(0.55), y, Inches(2.6), Inches(0.24), font_size=9.5, bold=True, color=C_NAVY)
        add_textbox(slide, f"{pct}%", Inches(3.20), y, Inches(0.65), Inches(0.24), font_size=13.0, bold=True, color=bar_col)
        add_card(slide, Inches(3.90), y+Inches(0.04), Inches(5.55), Inches(0.18), fill_color=C_BG_BOX, border_color=C_BORDER)
        fill_w = Inches(5.55 * (pct / 50.0))
        add_card(slide, Inches(3.90), y+Inches(0.04), fill_w, Inches(0.18), fill_color=bar_col, border_color=None)
        add_textbox(slide, desc, Inches(0.55), y+Inches(0.28), Inches(8.90), Inches(0.42), font_size=8.0, color=C_BODY, italic=True)

    add_card(slide, Inches(0.55), Inches(4.55), Inches(8.90), Inches(0.45), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "PHYSICAL MECHANICS: Packet sizes anchor classification: 76.2% – 83.2% of total importance. Size is protocol-driven; timing is network-driven.",
                Inches(0.70), Inches(4.65), Inches(8.60), Inches(0.26),
                font_size=8.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 12: Feature Ablation Across Networks
# ─────────────────────────────────────────────────────────────────────────────
def build_slide12_ablation_study(slide):
    clear_slide(slide)
    add_header(slide, "Feature Ablation Across Networks", "Hypothesis: Packet size is carrier-invariant, while timing drifts across ISPs")
    add_slide_number(slide, 12)

    headers = ["Feature Configuration", "Features Evaluated", "Jio → Jio (Same)", "Jio → Airtel (Cross)", "Generalization Drop"]
    rows = [
        ["All Features (Size + Timing)", "(Lᵢ, Lᵢ₋₁, ΔTᵢ, ΔTᵢ₋₁)", "94.9%", "90.4%†", "4.5%"],
        ["Size-Only Configuration", "(Lᵢ, Lᵢ₋₁)", "91.2%", "90.1%", "1.1% ★ (Near-Zero Drift)"],
        ["Timing-Only Configuration", "(ΔTᵢ, ΔTᵢ₋₁)", "52.4%", "41.1%", "11.3% ✗ (Severe Collapse)"]
    ]
    descs = [
        "Full observable metadata. Optimal intra-carrier performance; timing induces domain shift under raw cross-net transfer.",
        "Packet sizes only. Retains >90% accuracy with NEAR-ZERO carrier drift (1.1%). Packet size sequences are universal protocol fingerprints.",
        "Inter-arrival gaps only. Collapses across networks due to disparate queuing policies, 4G/5G scheduling, and routing hops."
    ]

    table_shape = slide.shapes.add_table(4, 5, Inches(0.55), Inches(1.22), Inches(8.90), Inches(1.50))
    table = table_shape.table
    col_w = [Inches(2.50), Inches(2.00), Inches(1.40), Inches(1.40), Inches(1.60)]
    for i, w in enumerate(col_w):
        table.columns[i].width = w

    for c_idx, h in enumerate(headers):
        style_cell(table.cell(0, c_idx), h, bold=True, font_size=8.5, color=C_WHITE, bg_color=C_NAVY,
                   align=PP_ALIGN.CENTER if c_idx >= 2 else PP_ALIGN.LEFT)

    for r_idx, row in enumerate(rows):
        bg = C_BG_ROW if r_idx == 1 else (C_BG_BOX if r_idx % 2 == 0 else C_WHITE)
        for c_idx, val in enumerate(row):
            col = C_GOOD if "★" in val else (C_ALERT if "✗" in val else (C_NAVY if c_idx == 0 else C_BODY))
            bold = "★" in val or "✗" in val or c_idx == 0
            style_cell(table.cell(r_idx + 1, c_idx), val, bold=bold, font_size=8.0,
                       color=col, bg_color=bg, align=PP_ALIGN.CENTER if c_idx >= 2 else PP_ALIGN.LEFT)

    # 3 Explanation Cards below table
    card_w = Inches(8.90)
    for i, desc in enumerate(descs):
        y = Inches(2.88 + i * 0.42)
        add_card(slide, Inches(0.55), y, card_w, Inches(0.38), fill_color=C_BG_ROW if i==1 else C_BG_BOX, border_color=C_TEAL if i==1 else C_BORDER)
        add_textbox(slide, f"• {rows[i][0]}: {desc}", Inches(0.65), y+Inches(0.06), card_w-Inches(0.2), Inches(0.26), font_size=8.0, color=C_BODY)

    # Bottom Synthesis Banner
    add_card(slide, Inches(0.55), Inches(4.30), Inches(8.90), Inches(0.65), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "KEY TAKEAWAY:", Inches(0.70), Inches(4.35), Inches(8.60), Inches(0.18),
                font_size=8.5, bold=True, color=C_LTEAL)
    add_textbox(slide, "Packet-size sequence is the invariant protocol anchor. Timing helps within one network but collapses across carriers because of queuing jitter. Size-only features generalize seamlessly across ISPs.",
                Inches(0.70), Inches(4.55), Inches(8.60), Inches(0.35),
                font_size=8.5, color=C_WHITE)

# ─────────────────────────────────────────────────────────────────────────────
#  SLIDE 13: Research Findings & Contributions
# ─────────────────────────────────────────────────────────────────────────────
def build_slide13_findings_and_references(slide):
    clear_slide(slide)
    add_header(slide, "Research Findings & Contributions", "Synthesis of core empirical findings, contributions, and foundational literature")
    add_slide_number(slide, 13)

    col_w = Inches(4.32)
    # Left Column: Key Findings
    add_card(slide, Inches(0.55), Inches(1.22), col_w, Inches(3.15), fill_color=C_BG_BOX, border_color=C_BORDER)
    add_textbox(slide, "KEY RESEARCH FINDINGS", Inches(0.70), Inches(1.30), col_w-Inches(0.3), Inches(0.24),
                font_size=9.0, bold=True, color=C_NAVY)

    findings = [
        ("1. Camouflage Failure:", "Encrypted DNS cannot hide in the QUIC crowd (>94.5% same-network, >90% cross-network with size-only features)."),
        ("2. Transferability & Invariance:", "Size-only features transfer across carriers with only 1.1% degradation, overcoming carrier domain shift."),
        ("3. Operational Reliability:", "82.4% DNS recall at <0.5% web false-alarm rate; maintains >94.5% accuracy under 8:4:4:2:2:1 class imbalance.")
    ]
    for i, (k, v) in enumerate(findings):
        y = Inches(1.62 + i * 0.85)
        add_textbox(slide, k, Inches(0.70), y, col_w-Inches(0.3), Inches(0.22), font_size=8.5, bold=True, color=C_NAVY)
        add_textbox(slide, v, Inches(0.85), y+Inches(0.22), col_w-Inches(0.5), Inches(0.58), font_size=8.0, color=C_BODY, wrap=True)

    # Right Column: Research Contributions & References
    add_card(slide, Inches(5.13), Inches(1.22), col_w, Inches(3.15), fill_color=C_BG_ROW, border_color=C_TEAL)
    add_textbox(slide, "RESEARCH CONTRIBUTIONS & REFERENCES", Inches(5.28), Inches(1.30), col_w-Inches(0.3), Inches(0.24),
                font_size=9.0, bold=True, color=C_TEAL)

    add_textbox(slide, "Research Contributions:", Inches(5.28), Inches(1.58), col_w-Inches(0.3), Inches(0.20), font_size=8.0, bold=True, color=C_NAVY)
    contribs = [
        "▪ Multi-protocol capture engine for 6 modern protocols across two Tier-1 Indian ISPs (95,638 packets across 4 vantage points).",
        "▪ First cross-carrier domain-shift study demonstrating packet-size invariance over timing drift.",
        "▪ Realistic imbalanced-deployment evaluation (8:4:4:2:2:1 and 8:6:4:4:2:2)."
    ]
    for i, c in enumerate(contribs):
        add_textbox(slide, c, Inches(5.28), Inches(1.78 + i * 0.36), col_w-Inches(0.3), Inches(0.34), font_size=7.5, color=C_BODY, wrap=True)

    add_textbox(slide, "Key References:", Inches(5.28), Inches(2.98), col_w-Inches(0.3), Inches(0.20), font_size=8.0, bold=True, color=C_NAVY)
    refs = [
        "[1] Csikor et al., 'Privacy of DNS-over-HTTPS: Requiem for a Dream?', IEEE EuroS&P, 2021. (Base Paper)",
        "[2] Moure-Garrido et al., 'Fingerprinting Encrypted DNS: Exploiting Metadata Leakage in DNS over QUIC', IEEE MSWiM, 2025.",
        "[3] RFC 9250 (DNS over Dedicated QUIC Connections), IETF, 2022.",
        "[4] RFC 9114 (HTTP/3) & RFC 8484 (DNS Queries over HTTPS)."
    ]
    for i, r in enumerate(refs):
        add_textbox(slide, r, Inches(5.28), Inches(3.18 + i * 0.30), col_w-Inches(0.3), Inches(0.28), font_size=7.0, color=C_BODY, wrap=True)

    add_card(slide, Inches(0.55), Inches(4.50), Inches(8.90), Inches(0.48), fill_color=C_NAVY, border_color=None)
    add_textbox(slide, "Encrypted DNS cannot hide among encrypted web traffic when packet-size metadata is observable.",
                Inches(0.70), Inches(4.60), Inches(8.60), Inches(0.26),
                font_size=9.0, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN ORCHESTRATION
# ─────────────────────────────────────────────────────────────────────────────
def main():
    print("Loading presentation template:", TEMPLATE_PATH)
    prs = Presentation(TEMPLATE_PATH)

    print("Slide 1: Preserving Title Slide from template.")
    print("Slide 2: Building Problem Statement & Research Objectives (Template Style)...")
    build_slide2_problem_statement(prs.slides[1])

    print("Slide 3: Building Mid-Sem Pilot vs. Final Accomplishments (Template Style)...")
    build_slide3_pilot_vs_final(prs.slides[2])

    print("Slide 4: Building Real-World Dataset Collection & Experimental Rigor (Template Style)...")
    build_slide4_data_collection(prs.slides[3])

    print("Slide 5: Building Dataset Composition Across Networks (Native Table)...")
    build_slide5_dataset_portfolio(prs.slides[4])

    print("Slide 6: Building Same-Network Results (Native Table)...")
    build_slide6_same_network_results(prs.slides[5])

    print("Slide 7: Building Cross-Network Generalization (Native Tables)...")
    build_slide7_cross_network(prs.slides[6])

    print("Slide 8: Building Balanced vs. Controlled Imbalanced Traffic (Template Style)...")
    build_slide8_operational_imbalance(prs.slides[7])

    print("Slide 9: Building ML Models & Overall Results (Native Benchmark Table)...")
    build_slide9_all_models(prs.slides[8])

    print("Slide 10: Building Detection Performance & Low-FPR Analysis (Template Style)...")
    build_slide10_surveillance_low_fpr(prs.slides[9])

    print("Slide 11: Building Feature Importance Analysis (Template Style)...")
    build_slide11_feature_importance(prs.slides[10])

    print("Slide 12: Building Feature Ablation Across Networks (Native Table)...")
    build_slide12_ablation_study(prs.slides[11])

    print("Slide 13: Building Research Findings & Contributions (Template Style)...")
    build_slide13_findings_and_references(prs.slides[12])

    print("Slide 14: Preserving Thank You Slide from template.")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    prs.save(OUTPUT_PATH)
    print("✅ Final Presentation successfully generated at:", OUTPUT_PATH)

    # Also copy to Downloads
    import shutil
    dl_path = '/Users/paru/Downloads/DNS_in_the_QUIC_Crowd_Defense.pptx'
    shutil.copyfile(OUTPUT_PATH, dl_path)
    print("✅ Copied to Downloads at:", dl_path)

if __name__ == '__main__':
    main()
