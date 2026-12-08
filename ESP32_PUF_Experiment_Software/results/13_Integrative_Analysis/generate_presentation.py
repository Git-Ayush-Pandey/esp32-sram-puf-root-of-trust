import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ==============================================================================
# PRESENTATION CONFIGURATION & COLOR SYSTEM
# ==============================================================================

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]

# Professional High-Contrast Palette
C_DARK_NAVY = RGBColor(15, 23, 42)       # #0f172a
C_ACCENT_BLUE = RGBColor(2, 132, 199)     # #0284c7
C_TEXT_DARK = RGBColor(30, 41, 59)        # #1e293b
C_TEXT_MUTED = RGBColor(100, 116, 139)    # #64748b
C_BG_CARD = RGBColor(248, 250, 252)       # #f8fafc
C_BORDER = RGBColor(226, 232, 240)        # #e2e8f0
C_GREEN = RGBColor(22, 101, 52)           # #166534
C_RED = RGBColor(185, 28, 28)             # #b91c1c
C_AMBER = RGBColor(180, 83, 9)            # #b45309
C_WHITE = RGBColor(255, 255, 255)
C_LIGHT_BLUE = RGBColor(239, 246, 255)
C_LIGHT_GREEN = RGBColor(240, 253, 244)
C_LIGHT_RED = RGBColor(254, 242, 242)

FIGURES_DIR = Path(__file__).resolve().parent / "figures"

# ==============================================================================
# HELPER FUNCTIONS FOR SLIDE BUILDING
# ==============================================================================

def add_header(slide, title_text, category_text="ESP32 SRAM-PUF BTP — PHASE 1 TECHNICAL PRESENTATION"):
    # Header bar
    header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.9))
    tf = header_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    # Category / Super-title
    p0 = tf.paragraphs[0]
    p0.text = category_text.upper()
    p0.font.size = Pt(9.5)
    p0.font.bold = True
    p0.font.color.rgb = C_ACCENT_BLUE
    p0.space_after = Pt(2)
    
    # Title
    p1 = tf.add_paragraph()
    p1.text = title_text
    p1.font.size = Pt(20)
    p1.font.bold = True
    p1.font.color.rgb = C_DARK_NAVY

    # Footer
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.0), Inches(11.733), Inches(0.35))
    ftf = footer_box.text_frame
    ftf.word_wrap = True
    ftf.margin_left = ftf.margin_top = ftf.margin_right = ftf.margin_bottom = 0
    fp = ftf.paragraphs[0]
    fp.text = "Department of Computer Science & Engineering / Electrical Engineering • B.Tech Project Evaluation"
    fp.font.size = Pt(8.5)
    fp.font.color.rgb = C_TEXT_MUTED

def add_card(slide, left, top, width, height, bg_color=C_BG_CARD, border_color=C_BORDER):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    return shape

def add_speaker_notes(slide, notes_text):
    notes_slide = slide.notes_slide
    text_frame = notes_slide.notes_text_frame
    text_frame.text = notes_text

# ==============================================================================
# SLIDE 1: TITLE SLIDE
# ==============================================================================
slide1 = prs.slides.add_slide(blank_layout)
# Dark background container
bg = add_card(slide1, Inches(0.6), Inches(0.6), Inches(12.133), Inches(6.3), bg_color=C_DARK_NAVY, border_color=C_DARK_NAVY)

tb = slide1.shapes.add_textbox(Inches(1.2), Inches(1.2), Inches(10.933), Inches(5.0))
tf = tb.text_frame
tf.word_wrap = True

p_tag = tf.paragraphs[0]
p_tag.text = "B.TECH PROJECT • PHASE-1 TECHNICAL EVALUATION"
p_tag.font.size = Pt(12)
p_tag.font.bold = True
p_tag.font.color.rgb = C_ACCENT_BLUE
p_tag.space_after = Pt(14)

p_title = tf.add_paragraph()
p_title.text = "Experimental Characterization of ESP32 Uninitialized SRAM-PUFs for IoT Authentication"
p_title.font.size = Pt(27)
p_title.font.bold = True
p_title.font.color.rgb = C_WHITE
p_title.space_after = Pt(12)

p_sub = tf.add_paragraph()
p_sub.text = "Comprehensive Empirical Review of Startup SRAM Behavior across 9 ESP32 Devices, 9,000 Power-Cycle Captures, Multi-Threshold Stability Masking, and Authentication Feasibility"
p_sub.font.size = Pt(13)
p_sub.font.color.rgb = RGBColor(203, 213, 225)
p_sub.space_after = Pt(28)

p_meta = tf.add_paragraph()
p_meta.text = "Candidate: B.Tech Major Project Research Team\nPlatform: ESP32-WROOM-32 (40nm CMOS) | Dataset: 9 Devices × 1,000 Readings = 9,000 Readings (7.08 Billion Bits)"
p_meta.font.size = Pt(10.5)
p_meta.font.color.rgb = C_ACCENT_BLUE

add_speaker_notes(slide1, """SPEAKER NOTES — SLIDE 1: TITLE & INTRO
Good morning, respected professors and committee members.
Today, I am presenting the Phase-1 experimental findings of our B.Tech project on 'Experimental Characterization of ESP32 Uninitialized SRAM Physical Unclonable Functions for IoT Device Authentication.'

In this phase, we set out to answer a foundational hardware security question: Can the natural startup behavior of uninitialized on-chip SRAM in commercial off-the-shelf ESP32 microcontrollers serve as a reliable, device-unique fingerprint for cryptographic authentication?

To answer this rigorously, we built an automated deep-sleep acquisition pipeline, captured 1,000 power-up SRAM readings from each of 9 physical ESP32 chips (totaling 9,000 readings and over 7 billion observed bits), and conducted a 12-stage information-theoretic and statistical characterization. Today, I will walk you through our experimental architecture, statistical findings, threshold trade-offs, and our Phase-2 deployment roadmap.""")

# ==============================================================================
# SLIDE 2: THE PROBLEM STATEMENT & IOT IDENTITY CHALLENGE
# ==============================================================================
slide2 = prs.slides.add_slide(blank_layout)
add_header(slide2, "The IoT Security Dilemma: Stored Keys vs. Silicon Fingerprints", "1. Problem & Motivation")

# Left Card: Traditional Approach
add_card(slide2, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2), bg_color=C_LIGHT_RED, border_color=RGBColor(254, 202, 202))
tb_left = slide2.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_left.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Traditional Stored Secrets (Vulnerable)"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = C_RED
p.space_after = Pt(10)

bullets_l = [
    ("Non-Volatile Memory Storage", "Secret keys stored in Flash, EEPROM, or Battery-backed RAM remain permanently present even when powered off."),
    ("Physical Extraction Risks", "Low-cost IoT edge nodes deployed in untrusted environments are vulnerable to decapping, bus probing, power analysis, and side-channel readout."),
    ("Supply-Chain & Cloning", "Pre-provisioning symmetrical keys during manufacturing is expensive, insecure, and susceptible to cloning / firmware extraction."),
    ("Attack Surface", "If the non-volatile storage is read once, the entire device identity is irrevocably compromised.")
]
for title, desc in bullets_l:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(11)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(6)

# Right Card: Hardware PUF Approach
add_card(slide2, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_LIGHT_GREEN, border_color=RGBColor(187, 247, 208))
tb_right = slide2.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_right.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Physical Unclonable Function (PUF)"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = C_GREEN
p.space_after = Pt(10)

bullets_r = [
    ("Key Generated on Demand", "Secrets are not stored in memory; they are generated dynamically from deep-silicon hardware properties at power-up and vanish upon reset."),
    ("Silicon Biometric", "Exploits microscopic, sub-micron manufacturing variations (transistor threshold voltage mismatches) that are uncontrollable and unclonable even by the manufacturer."),
    ("Zero Hardware Cost on COTS MCUs", "Utilizes existing on-chip standard SRAM arrays—requiring zero custom security chips, dedicated crypto coprocessors, or extra silicon real estate."),
    ("Tamper-Evident", "Any physical tampering or decapping alters the delicate capacitance and threshold voltages, destroying the underlying response.")
]
for title, desc in bullets_r:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(11)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(6)

add_speaker_notes(slide2, """SPEAKER NOTES — SLIDE 2: MOTIVATION
In modern IoT architectures, devices are frequently placed in physically accessible, untrusted environments—such as smart meters, environmental sensors, or industrial edge nodes.

Traditionally, authentication relies on secret cryptographic keys programmed into non-volatile Flash or EEPROM. However, non-volatile storage is inherently vulnerable to physical extraction techniques like side-channel probing, glitching, or flash dumping.

Physical Unclonable Functions (PUFs) solve this fundamental flaw by treating the chip's internal silicon as a digital biometric. Rather than storing a secret key, the device reconstructs its identity dynamically from microscopic, random manufacturing variations at boot time. When power is removed, the key disappears. Because standard SRAM is already present on virtually every microcontroller, an SRAM-PUF provides a zero-additional-cost hardware root of trust.""")

# ==============================================================================
# SLIDE 3: SRAM-PUF WORKING PRINCIPLE
# ==============================================================================
slide3 = prs.slides.add_slide(blank_layout)
add_header(slide3, "SRAM Cell Bistability & Threshold Voltage Mismatch", "2. Physical Working Principle")

# Left Column: Theory & Explanation
add_card(slide3, Inches(0.8), Inches(1.5), Inches(6.0), Inches(5.2))
tb = slide3.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.6), Inches(4.8))
tf = tb.text_frame
tf.word_wrap = True

p = tf.paragraphs[0]
p.text = "How an Uninitialized 6T SRAM Cell Operates"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(8)

points = [
    ("6T Cell Cross-Coupled Inverters", "A standard SRAM cell consists of two cross-coupled CMOS inverters forming a positive-feedback bistable loop (Node Q and Q_bar)."),
    ("Microscopic Process Variation", "During fabrication (TSMC 40nm), chemical dopant fluctuations, gate oxide thickness, and channel length vary randomly at the atomic scale."),
    ("Threshold Voltage Mismatch (ΔV_th)", "This causes slight transistor strength mismatches: Transistor M1 conducts marginally faster or slower than Transistor M3."),
    ("Power-Up Race Condition", "When power is applied (VDD ramp), both inverters begin in an unstable meta-stable state. The stronger inverter pulls its output to VDD faster, snapping the cell into a deterministic state (0 or 1)."),
    ("Unclonability", "This settling preference is permanent to that individual cell, physically random across the chip, and impossible to replicate even on the same silicon wafer.")
]
for title, desc in points:
    p_t = tf.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right Column: Key Takeaways & Math
add_card(slide3, Inches(7.1), Inches(1.5), Inches(5.4), Inches(5.2), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_r = slide3.shapes.add_textbox(Inches(7.3), Inches(1.7), Inches(5.0), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Theoretical Expectations vs. Realities"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(10)

r_points = [
    ("Ideal Intrinsic Bias", "Across millions of cells, the startup state should show ~50% probability of 1s and 0s macroscopically."),
    ("Ideal Spatial Uniqueness", "Two different chips should share ~50% Hamming distance across their uninitialized SRAM arrays."),
    ("Physical Noise Challenge", "Thermal noise and supply rail ripple can cause a subset of cells with near-zero ΔV_th to flip probabilistically (~5–10% raw noise rate)."),
    ("Scientific Objective", "Phase 1 must measure exactly how stable, how unique, and how entropy-rich these raw startup states are on real ESP32 hardware.")
]
for title, desc in r_points:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(11)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(8)

add_speaker_notes(slide3, """SPEAKER NOTES — SLIDE 3: WORKING PRINCIPLE
To understand the physics behind our project, consider a standard 6-transistor (6T) SRAM cell. It consists of two cross-coupled inverters.

In theory, these two inverters are designed to be perfectly symmetric. But in reality, due to deep-submicron manufacturing variations in the 40nm TSMC process, minor dopant fluctuations induce a threshold voltage mismatch (Delta V_th) between the transistors.

When the ESP32 wakes from deep sleep and power ramps up, a race condition occurs. The inverter with the slightly stronger conduction pulls its output high first, latching the cell into either a '0' or a '1'.

This startup preference is hardwired into the silicon lattice. However, because thermal noise can perturb weakly-biased cells, a key part of our investigation is separating the rock-solid, deterministic cells from the noisy ones.""")

# ==============================================================================
# SLIDE 4: PHASE-1 OBJECTIVES & SCIENTIFIC SCOPE
# ==============================================================================
slide4 = prs.slides.add_slide(blank_layout)
add_header(slide4, "Phase-1 Experimental Goals & Boundary of Investigation", "3. Research Objectives")

# 4 Objective Cards in a 2x2 Grid
cards_data = [
    ("1. Dataset Integrity & Scalability", "Establish a rigorous, zero-loss automated acquisition protocol across 9 physical ESP32 boards capturing 1,000 independent power cycles per board (9,000 total captures, 7.08 billion bits).", C_BG_CARD, C_BORDER),
    ("2. Raw Baseline Characterization", "Measure unassisted intra-device repeatability (noise/BER), inter-device uniqueness, macroscopic bit balance, and spatial min-entropy without applying any artificial filtering.", C_BG_CARD, C_BORDER),
    ("3. Stable-Bit Selection & Masking", "Evaluate multi-threshold stability filtering (99.0%, 99.5%, 99.9%, 99.99%) to determine whether temporal noise can be suppressed while preserving inter-chip uniqueness.", C_LIGHT_BLUE, RGBColor(191, 219, 254)),
    ("4. Authentication & Feasibility", "Execute full single-enrollment authentication simulations (FAR/FRR/EER/ROC) and evaluate whether the available stable entropy supports a practical 4 KiB (32,768-bit) PUF response.", C_LIGHT_GREEN, RGBColor(187, 247, 208))
]

positions = [
    (Inches(0.8), Inches(1.5), Inches(5.6), Inches(2.5)),
    (Inches(6.8), Inches(1.5), Inches(5.7), Inches(2.5)),
    (Inches(0.8), Inches(4.3), Inches(5.6), Inches(2.4)),
    (Inches(6.8), Inches(4.3), Inches(5.7), Inches(2.4))
]

for (title, text, bg_c, brd_c), (l, t, w, h) in zip(cards_data, positions):
    add_card(slide4, l, t, w, h, bg_color=bg_c, border_color=brd_c)
    tb = slide4.shapes.add_textbox(l + Inches(0.2), t + Inches(0.2), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_DARK_NAVY
    p.space_after = Pt(6)
    p2 = tf.add_paragraph()
    p2.text = text
    p2.font.size = Pt(10.5)
    p2.font.color.rgb = C_TEXT_DARK

add_speaker_notes(slide4, """SPEAKER NOTES — SLIDE 4: OBJECTIVES & SCOPE
Our Phase-1 research had four core technical objectives:

First, build an automated, zero-loss acquisition framework and collect an empirical dataset large enough for statistical significance (9 devices x 1,000 deep-sleep cycles).
Second, establish the raw, unassisted baseline: measure raw intra-device noise (Hamming Distance), inter-device uniqueness, and spatial entropy.
Third, evaluate stability selection: can we mathematically filter out noisy cells and achieve near-zero bit error rate while maintaining high cross-device uniqueness?
Fourth, test authentication feasibility: conduct synthetic authentication simulations (FAR, FRR, EER, ROC curves) and evaluate whether ESP32 SRAM provides enough entropy for a 4 KiB (32,768-bit) response.

Crucially, in Phase 1, our goal was empirical characterization—determining what the physical hardware actually delivers before writing cryptographic firmware in Phase 2.""")

# ==============================================================================
# SLIDE 5: EXPERIMENTAL HARDWARE & PLATFORM
# ==============================================================================
slide5 = prs.slides.add_slide(blank_layout)
add_header(slide5, "Hardware Platform: 9 Commercial ESP32-WROOM-32 Chips", "4. Experimental Setup")

add_card(slide5, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide5.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Device & Fabrication Specifications"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(8)

specs = [
    ("Silicon Architecture", "Espressif ESP32-D0WDQ6 (dual-core Xtensa 32-bit LX6, up to 240 MHz)."),
    ("Fabrication Process", "TSMC 40nm CMOS process node with high-density 6T SRAM cells."),
    ("On-Chip SRAM Capacity", "520 KiB internal SRAM partitioned into SRAM0, SRAM1, and SRAM2."),
    ("Hardware Identity Tracking", "Each of the 9 boards is uniquely identified and tracked via its factory-burned 48-bit eFuse MAC address stored in `device_registry.json`."),
    ("Power Control via Deep Sleep", "ESP32 enters deep-sleep mode where the digital core and SRAM power domains are completely unpowered and drained, then re-powered upon wake-up.")
]
for title, desc in specs:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Dataset Matrix Table Card
add_card(slide5, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_BG_CARD)
tb_r = slide5.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Phase-1 Experimental Dataset Parameters"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(8)

dataset_rows = [
    ("Completed Devices", "9 physical ESP32 boards (`device_01` to `device_09`)"),
    ("Power Cycles / Device", "1,000 deep-sleep cycles per device"),
    ("Total Completed Readings", "9,000 valid captures (zero missing/corrupted)"),
    ("Active PUF Memory / Read", "96 KiB (80 KiB PUF-A + 16 KiB PUF-C)"),
    ("Bits Observed per Read", "786,432 bits"),
    ("Total Bits Analyzed", "7,077,888,000 bits (7.08 Billion)"),
    ("Host-MCU Link", "High-speed UART framing @ 115,200 baud with CRC32"),
    ("Ambient Environment", "Controlled laboratory environment (~25°C, 3.3V VDD)")
]
for label, val in dataset_rows:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {label}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = val
    p_t.space_after = Pt(4)

add_speaker_notes(slide5, """SPEAKER NOTES — SLIDE 5: HARDWARE SETUP
For our experimental platform, we utilized 9 commercial ESP32-WROOM-32 modules built on TSMC's 40nm CMOS process.

To guarantee that our dataset tracks distinct physical hardware, our acquisition software reads each board's immutable factory eFuse MAC address and registers it permanently as device_01 through device_09.

We subjected each of the 9 physical boards to 1,000 repeated deep-sleep power cycles. Deep sleep is critical because it powers down the digital core and SRAM domains, forcing the memory cells to discharge completely. Upon waking, the cells power up from zero state, generating an authentic, unassisted startup reading.

Across all 9 devices, we gathered 9,000 complete readings—representing over 7.07 billion captured bits.""")

# ==============================================================================
# SLIDE 6: FINALIZED MEMORY ARCHITECTURE (v2.3 MEMORY MAP)
# ==============================================================================
slide6 = prs.slides.add_slide(blank_layout)
add_header(slide6, "Finalized Memory Architecture: The 96 KiB v2.3 Memory Map", "5. Memory Map & Layout")

# Left: Memory Map Explanation
add_card(slide6, Inches(0.8), Inches(1.5), Inches(6.0), Inches(5.2))
tb_l = slide6.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.6), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "SRAM Partitioning & Region Selection"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

mem_points = [
    ("ESP32 SRAM Complexity", "ESP32 has 520 KiB SRAM, but much of it is overwritten during early ROM bootloader execution, stack setup, and FreeRTOS startup."),
    ("PUF-A (80 KiB = 655,360 bits)", "Address: `0x3FFC71F8` – `0x3FFDB1F8`. Located in high SRAM1. Completely untouched by early bootloader code, providing our largest contiguous entropy pool."),
    ("PUF-C (16 KiB = 131,072 bits)", "Address: `0x3FFB9A20` – `0x3FFBDA20`. Located in upper SRAM0. Verified completely uninitialized across deep-sleep boots."),
    ("Why Region B was Removed", "In early prototype revisions (v1.x), an intermediate Region B was tested. Memory audits proved Region B overlapped with IRAM code segments, causing corruption. It was permanently excised in v2.3."),
    ("Combined PUF Workspace", "Total 96 KiB (98,304 bytes = 786,432 bits) of pristine, uninitialized SRAM per capture.")
]
for title, desc in mem_points:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(4)

# Right: Memory Map Diagram Box
add_card(slide6, Inches(7.1), Inches(1.5), Inches(5.4), Inches(5.2), bg_color=C_BG_CARD)
tb_r = slide6.shapes.add_textbox(Inches(7.3), Inches(1.7), Inches(5.0), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "SRAM Memory Map Layout (v2.3)"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(8)

layout_blocks = [
    ("0x3FFB9A20 - 0x3FFBDA20", "PUF-C: 16 KiB (131,072 bits)", C_LIGHT_BLUE, C_ACCENT_BLUE),
    ("0x3FFBDA20 - 0x3FFC71F8", "EXCLUDED: Bootloader / System Stack", C_LIGHT_RED, C_RED),
    ("0x3FFC71F8 - 0x3FFDB1F8", "PUF-A: 80 KiB (655,360 bits)", C_LIGHT_GREEN, C_GREEN),
]
for addr, label, bg_c, txt_c in layout_blocks:
    p_b = tf_r.add_paragraph()
    p_b.text = f"[{addr}]\n➔ {label}"
    p_b.font.size = Pt(11)
    p_b.font.bold = True
    p_b.font.color.rgb = txt_c
    p_b.space_after = Pt(10)

p_summary = tf_r.add_paragraph()
p_summary.text = "Summary: Total 96 KiB active PUF memory. Clean memory boundaries guaranteed across all 9,000 experimental captures."
p_summary.font.size = Pt(10)
p_summary.font.color.rgb = C_TEXT_DARK

add_speaker_notes(slide6, """SPEAKER NOTES — SLIDE 6: MEMORY MAP
One of the most critical engineering challenges in SRAM-PUF research is ensuring that the memory being read is truly uninitialized startup data rather than bootloader artifacts.

The ESP32 ROM bootloader executes before user code and initializes stacks, vectors, and variables. Through rigorous memory map audits (Memory Map Revision v2.3), we carved out two pristine, non-contiguous memory regions:
PUF-A: 80 KiB (655,360 bits) in SRAM1.
PUF-C: 16 KiB (131,072 bits) in SRAM0.

Earlier in development, a third region, Region B, was tested. However, linker audits revealed that Region B overlapped with dynamic instruction RAM (IRAM). We permanently removed Region B to eliminate contamination.

Thus, our finalized v2.3 memory map captures exactly 96 KiB (786,432 bits) of genuine uninitialized SRAM on every boot.""")

# ==============================================================================
# SLIDE 7: ACQUISITION METHODOLOGY & EXPERIMENTAL PIPELINE
# ==============================================================================
slide7 = prs.slides.add_slide(blank_layout)
add_header(slide7, "Automated Acquisition Protocol & Integrity Architecture", "6. Data Acquisition")

# 5 Step Flow Horizontal Cards
steps = [
    ("Step 1: Deep Sleep Wake", "ESP32 wakes from deep sleep. Core & SRAM power up from discharged 0V state.", Inches(0.8)),
    ("Step 2: Early SRAM Dump", "Firmware captures PUF-A (80 KiB) and PUF-C (16 KiB) before C runtime heap init.", Inches(3.2)),
    ("Step 3: Framing & CRC32", "Streams data over UART in 22-byte framed packets protected by CRC32 checksums.", Inches(5.6)),
    ("Step 4: Host Verification", "Host Python client validates CRC32, packet sequence, and eFuse MAC registration.", Inches(8.0)),
    ("Step 5: Atomic Storage", "Writes `A.bin`, `C.bin`, and `metadata.json` atomically. Triggers next deep-sleep cycle.", Inches(10.4))
]

for title, desc, left in steps:
    add_card(slide7, left, Inches(1.5), Inches(2.2), Inches(3.5), bg_color=C_BG_CARD)
    tb = slide7.shapes.add_textbox(left + Inches(0.12), Inches(1.65), Inches(1.96), Inches(3.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(11.5)
    p.font.bold = True
    p.font.color.rgb = C_DARK_NAVY
    p.space_after = Pt(6)
    p2 = tf.add_paragraph()
    p2.text = desc
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_TEXT_DARK

# Bottom Card: Reliability & Recovery Features
add_card(slide7, Inches(0.8), Inches(5.2), Inches(11.8), Inches(1.5), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_bot = slide7.shapes.add_textbox(Inches(1.0), Inches(5.35), Inches(11.4), Inches(1.2))
tf_b = tb_bot.text_frame
tf_b.word_wrap = True
p = tf_b.paragraphs[0]
p.text = "Acquisition Reliability & Failure-Recovery Architecture"
p.font.size = Pt(12)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(4)

p2 = tf_b.add_paragraph()
p2.text = "• CRC32 Validation on every packet eliminates serial bit corruption. • Automatic retransmission & timeout recovery handles dropped frames. • Atomic disk writes prevent partial reading directories. • 1,000 continuous readings executed unattended per device with zero data loss across all 9 devices."
p2.font.size = Pt(10)
p2.font.color.rgb = C_TEXT_DARK

add_speaker_notes(slide7, """SPEAKER NOTES — SLIDE 7: ACQUISITION PROTOCOL
Collecting 9,000 readings reliably over serial requires robust communication engineering.

Our acquisition pipeline operates in 5 strict stages:
1. The ESP32 wakes from deep sleep after a complete power discharge.
2. In the very first lines of user code, the firmware copies the raw SRAM from regions A and C into a transmission buffer before any dynamic memory allocation occurs.
3. The data is framed into structured packets with a 22-byte header and a hardware-verified CRC32 checksum.
4. The host acquisition software validates the checksum, verifies the device's eFuse MAC address, and confirms packet ordering.
5. The host writes the binary files atomically to disk alongside timestamped metadata, then signals the ESP32 to enter the next deep-sleep cycle.

This automated protocol ran unattended across 9 boards, achieving a 100% success rate with zero missing or corrupted frames.""")

# ==============================================================================
# SLIDE 8: 12-STAGE PHASE-1 ANALYSIS PIPELINE
# ==============================================================================
slide8 = prs.slides.add_slide(blank_layout)
add_header(slide8, "12-Stage Comprehensive Phase-1 Analysis Framework", "7. Analysis Pipeline")

# Left Column: Pipeline Breakdown
add_card(slide8, Inches(0.8), Inches(1.5), Inches(5.8), Inches(5.2))
tb_l = slide8.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.4), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Modular 4-Phase Analytical Architecture"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

phases = [
    ("Phase I: Baseline Raw Characterization (01–08)", "Evaluates raw binaries: Data Integrity (01), Raw Statistics & Balance (02), Intra-Device Noise (03), Inter-Device Uniqueness (04), Single-Device Stability (05), Bit Bias (06), Entropy (07), and Population Bit States (08)."),
    ("Phase II: Stable-Bit Selection (09)", "Evaluates candidate temporal stability thresholds (99.0%, 99.5%, 99.9%, 99.99%) and exports common stable bit masks (`common_all_devices_mask.npy`)."),
    ("Phase III: Filtered Characterization & Auth (10–11)", "Applies candidate masks directly to raw readings to measure filtered intra/inter HD (10) and simulates single-enrollment authentication (11)."),
    ("Phase IV: Synthesis & Meta-Audit (12–13)", "Aggregates all metrics into consistency-checked comparison tables (12) and executes an independent scientific audit (13).")
]
for title, desc in phases:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(9.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(4)

# Right Column: Dependency Hierarchy Card
add_card(slide8, Inches(6.9), Inches(1.5), Inches(5.6), Inches(5.2), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_r = slide8.shapes.add_textbox(Inches(7.1), Inches(1.7), Inches(5.2), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Analysis Pipeline Dependency Flow"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(8)

p_flow = tf_r.add_paragraph()
p_flow.text = """Raw Dataset (data_v2: 9 devices × 1000 readings)
  │
  ├── Analysis 01: Data Integrity [Independent]
  ├── Analysis 02: Raw Statistics [Independent]
  ├── Analysis 03: Intra HD [Independent]
  ├── Analysis 04: Inter HD [Independent]
  ├── Analysis 05: Bit Stability [Independent]
  ├── Analysis 06: Bit Bias [Independent]
  ├── Analysis 07: Entropy [Independent]
  └── Analysis 08: Population Bit State [Independent]
           │
           ▼
      Analysis 09: Stable-Bit Mask Generation
           │
           ├── Analysis 10: Filtered PUF Characterization
           └── Analysis 11: Authentication Simulation
                    │
                    ▼
               Analysis 12: Summary & Consistency Check
                    │
                    ▼
               Analysis 13: Integrative Scientific Audit"""
p_flow.font.size = Pt(9.5)
p_flow.font.name = "Courier New"
p_flow.font.color.rgb = C_TEXT_DARK

add_speaker_notes(slide8, """SPEAKER NOTES — SLIDE 8: ANALYSIS PIPELINE
To analyze our 7 billion captured bits, we built a modular 12-stage analysis pipeline divided into four distinct phases:

In Phase I (Analyses 01 through 08), each script reads the raw binary dataset independently to establish unassisted baseline metrics: data integrity, raw bit balance, intra-chip noise, inter-chip uniqueness, and entropy.
In Phase II (Analysis 09), we evaluate temporal stability thresholds and generate candidate stable-bit masks.
In Phase III (Analyses 10 and 11), these candidate masks are applied directly to the raw bitstreams to quantify filtered noise suppression and simulate single-enrollment device authentication.
Finally, in Phase IV (Analyses 12 and 13), we verify mathematical consistency across all prior stages and synthesize our final conclusions.

Let us now review the exact empirical results from each of these analyses.""")

# ==============================================================================
# SLIDE 9: ANALYSIS 01 — DATA INTEGRITY & ZERO-LOSS VERIFICATION
# ==============================================================================
slide9 = prs.slides.add_slide(blank_layout)
add_header(slide9, "Analysis 01: Data Integrity & Zero-Loss Verification", "8. Analysis 01: Integrity")

add_card(slide9, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide9.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Integrity Audit Scope & Validation"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(8)

audit_pts = [
    ("Why Integrity Comes First", "Before computing statistical metrics, we must prove mathematically that no dropped packets, zero-byte truncations, or corrupted headers exist in the dataset."),
    ("Binary Size Verification", "Checked all 9,000 files in PUF-A: every single file is exactly 81,920 bytes. Checked all 9,000 files in PUF-C: every single file is exactly 16,384 bytes."),
    ("Metadata Object Validation", "All 9,000 `metadata.json` files were parsed as valid JSON objects containing valid eFuse MAC IDs, timestamps, and sequence numbers."),
    ("Directory Sequence Integrity", "Validated continuous monotonic naming (`reading_0001` to `reading_1000`) per device. Zero missing numbers, zero unexpected files, zero duplicate readings.")
]
for title, desc in audit_pts:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(6)

# Right Column: Audit Scorecard Card
add_card(slide9, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_LIGHT_GREEN, border_color=RGBColor(187, 247, 208))
tb_r = slide9.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Analysis 01 Audit Scorecard"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = C_GREEN
p.space_after = Pt(10)

scores = [
    ("Target Devices Expected", "9 devices"),
    ("Target Devices Validated", "9 devices (100%)"),
    ("Readings Expected per Device", "1,000 readings"),
    ("Readings Validated per Device", "1,000 readings (100%)"),
    ("Total Binary Files Inspected", "18,000 files (9,000 A + 9,000 C)"),
    ("Missing / Truncated Files", "0 (0.00%)"),
    ("Metadata Corruption Count", "0 (0.00%)"),
    ("Final Integrity Status", "PASS — 100% COMPLETE & VALID")
]
for label, val in scores:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {label}: "
    p_t.font.bold = True
    p_t.font.size = Pt(11)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = val
    p_t.space_after = Pt(5)

add_speaker_notes(slide9, """SPEAKER NOTES — SLIDE 9: DATA INTEGRITY
Analysis 01 establishes our baseline data integrity. In experimental research, calculating statistics on incomplete or corrupted data produces invalid conclusions.

Analysis 01 verified every single file across all 9 devices:
- All 9,000 PUF-A files are exactly 81,920 bytes.
- All 9,000 PUF-C files are exactly 16,384 bytes.
- All 9,000 metadata files are structurally valid JSON objects.
- Directory indexing is 100% complete without a single missing reading or duplicate.

With zero corrupted files and zero dropped frames, the dataset passed with an absolute PASS rating, providing a solid foundation for statistical characterization.""")

# ==============================================================================
# SLIDE 10: ANALYSIS 02 — RAW RESPONSE STATISTICS & BIT BALANCE
# ==============================================================================
slide10 = prs.slides.add_slide(blank_layout)
add_header(slide10, "Analysis 02: Raw Response Statistics & Macroscopic Bit Balance", "9. Analysis 02: Bit Balance")

add_card(slide10, Inches(0.8), Inches(1.5), Inches(6.0), Inches(5.2))
tb_l = slide10.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.6), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Macroscopic Bit Balance vs. Per-Bit Noise"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

points_02 = [
    ("Macroscopic 50/50 Balance", "Across all 9 devices and 9,000 readings, the global probability of a bit settling to '1' is P(1) = 50.0330% in PUF-A and P(1) = 50.0216% in PUF-C."),
    ("No Global Silicon Skew", "Proves that the manufacturing process does not possess a global systemic bias pulling all cells towards 0 or 1."),
    ("Per-Bit Tri-State Decomposition", "Analyzing each bit position individually across 1,000 power cycles reveals three distinct cell behaviors:"),
    ("  1. Always-Zero Cells (~33.6%)", "Cells with strong physical bias pulling them to 0 on 1,000 out of 1,000 boots."),
    ("  2. Always-One Cells (~33.7%)", "Cells with strong physical bias pulling them to 1 on 1,000 out of 1,000 boots."),
    ("  3. Variable / Noisy Cells (~32.7%)", "Weakly-biased cells whose power-up state fluctuates due to thermal and power-rail noise.")
]
for title, desc in points_02:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: " if not title.startswith(" ") else f"    {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(3)

# Right Column: Data Summary Table
add_card(slide10, Inches(7.1), Inches(1.5), Inches(5.4), Inches(5.2), bg_color=C_BG_CARD)
tb_r = slide10.shapes.add_textbox(Inches(7.3), Inches(1.7), Inches(5.0), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Raw Response Summary Metrics"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(8)

table_data_02 = [
    ("Metric", "PUF-A (80 KiB)", "PUF-C (16 KiB)"),
    ("Total Observed Bits", "5,898,240,000", "1,179,648,000"),
    ("Mean P(1) Population", "50.0330%", "50.0216%"),
    ("Mean P(0) Population", "49.9670%", "49.9784%"),
    ("Always-Zero Bits / Dev", "220,435 (33.64%)", "44,107 (33.65%)"),
    ("Always-One Bits / Dev", "220,859 (33.70%)", "44,204 (33.73%)"),
    ("Variable Bits / Dev", "214,066 (32.66%)", "42,761 (32.62%)"),
    ("Variable Range Across Devs", "31.86% – 33.74%", "31.85% – 33.62%")
]
for row in table_data_02:
    p_t = tf_r.add_paragraph()
    if row[0] == "Metric":
        p_t.text = f"{row[0]:<22} | {row[1]:<16} | {row[2]}"
        p_t.font.bold = True
        p_t.font.size = Pt(9.5)
        p_t.font.color.rgb = C_DARK_NAVY
    else:
        p_t.text = f"• {row[0]}: {row[1]} (A) / {row[2]} (C)"
        p_t.font.size = Pt(9.5)
        p_t.font.color.rgb = C_TEXT_DARK
    p_t.space_after = Pt(3)

p_warn = tf_r.add_paragraph()
p_warn.text = "\nCRITICAL SCIENTIFIC INSIGHT: Macroscopic 50/50 bit balance is a necessary property, but it does NOT prove cryptographic randomness. It proves absence of global electrical skew."
p_warn.font.size = Pt(9)
p_warn.font.bold = True
p_warn.font.color.rgb = C_AMBER

add_speaker_notes(slide10, """SPEAKER NOTES — SLIDE 10: RAW STATISTICS
In Analysis 02, we examined the macroscopic bit balance and per-bit behavior across all readings.

Macroscopically, the probability of a bit powering up as '1' is 50.033% in PUF-A and 50.022% in PUF-C. This near-perfect 50/50 balance confirms that the fabrication process does not suffer from systemic electrical skew.

However, when we look at individual bit positions across 1,000 power cycles per device, we find a clear tri-state distribution:
- Approximately 33.6% of cells are permanently biased to '0'.
- Approximately 33.7% of cells are permanently biased to '1'.
- Approximately 32.7% of cells are variable or noisy.

A critical point for academic evaluation: Macroscopic 50/50 balance does not mean the output is cryptographically random. It simply characterizes the physical behavior of the silicon.""")

# ==============================================================================
# SLIDE 11: ANALYSIS 03 — INTRA-DEVICE HAMMING DISTANCE (RAW NOISE)
# ==============================================================================
slide11 = prs.slides.add_slide(blank_layout)
add_header(slide11, "Analysis 03: Raw Intra-Device Hamming Distance & Noise", "10. Analysis 03: Intra HD")

add_card(slide11, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide11.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Exhaustive Intra-Chip Pairwise Methodology"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

points_03 = [
    ("Exhaustive Evaluation", "To avoid sampling bias, we compute all unique pairs among 1,000 readings: C(1000, 2) = 499,500 pairs per device per region (4.5M comparisons per region)."),
    ("Population Mean Raw Intra HD", "PUF-A: 5.8410% ± 0.104% (38,279.6 bits)\nPUF-C: 5.8379% ± 0.098% (7,651.9 bits)"),
    ("Raw Bit Error Rate (BER)", "The raw baseline BER of unassisted ESP32 SRAM is ~5.84%—well within the standard 5–10% range expected of COTS SRAM PUFs."),
    ("Device 06 Noise Level", "Device 06 exhibited the highest intra-device noise (6.034% in A, 6.068% in C), representing a slightly noisier silicon sample."),
    ("Device 04 Standard Deviation", "Device 04 showed elevated variance (sigma = 1,677 bits vs. ~500 bits in others), caused by occasional multi-bit burst flips during power transients.")
]
for title, desc in points_03:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(4)

# Right: Per-Device Intra HD Table
add_card(slide11, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_BG_CARD)
tb_r = slide11.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Per-Device Raw Intra-Device HD (PUF-A & PUF-C)"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(6)

device_table_03 = [
    ("Device", "PUF-A Mean HD (%)", "PUF-C Mean HD (%)"),
    ("device_01", "5.8662%", "5.7769%"),
    ("device_02", "5.8019%", "5.8477%"),
    ("device_03", "5.7193%", "5.7872%"),
    ("device_04", "5.8671% (σ=1677)", "5.8661% (σ=250)"),
    ("device_05", "5.8279%", "5.8219%"),
    ("device_06 (Max)", "6.0344%", "6.0680%"),
    ("device_07 (Min)", "5.6901%", "5.7150%"),
    ("device_08", "5.8910%", "5.8348%"),
    ("device_09", "5.8711%", "5.8236%"),
    ("Mean Baseline", "5.8410%", "5.8379%")
]
for row in device_table_03:
    p_t = tf_r.add_paragraph()
    if row[0] in ["Device", "Mean Baseline"]:
        p_t.text = f"{row[0]:<16} | {row[1]:<20} | {row[2]}"
        p_t.font.bold = True
        p_t.font.size = Pt(9.5)
        p_t.font.color.rgb = C_DARK_NAVY if row[0] == "Device" else C_ACCENT_BLUE
    else:
        p_t.text = f"• {row[0]:<14}: {row[1]:<18} | {row[2]}"
        p_t.font.size = Pt(9)
        p_t.font.color.rgb = C_TEXT_DARK
    p_t.space_after = Pt(2)

add_speaker_notes(slide11, """SPEAKER NOTES — SLIDE 11: INTRA-DEVICE HD
In Analysis 03, we evaluated intra-device repeatability. For a secure PUF, repeated readings from the same physical device should be nearly identical.

Instead of comparing consecutive pairs, we conducted an exhaustive evaluation of all 499,500 unique reading pairs for each device.
- In PUF-A, the population mean intra-device Hamming Distance is 5.8410%.
- In PUF-C, the population mean intra-device Hamming Distance is 5.8379%.

This tells us that unassisted raw ESP32 SRAM has an inherent Bit Error Rate (BER) of approximately 5.84%.
Device-to-device variation is minimal: Device 07 showed the lowest noise at 5.69%, while Device 06 showed the highest at 6.03%. In Device 04, we observed occasional burst variance due to power transients.

This 5.84% noise rate confirms that raw SRAM cannot be used directly as a cryptographic key without error mitigation, motivating our stable-bit selection in later analyses.""")

# ==============================================================================
# SLIDE 12: ANALYSIS 04 — INTER-DEVICE HAMMING DISTANCE (RAW UNIQUENESS)
# ==============================================================================
slide12 = prs.slides.add_slide(blank_layout)
add_header(slide12, "Analysis 04: Raw Inter-Device Hamming Distance & Uniqueness", "11. Analysis 04: Inter HD")

add_card(slide12, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide12.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Exhaustive Cross-Device Uniqueness Audit"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

points_04 = [
    ("Exhaustive Cross-Comparison Space", "Evaluated all 36 unique device pairs C(9, 2). For each pair: 1,000 readings × 1,000 readings = 1,000,000 comparisons. Total 72,000,000 comparisons across A+C."),
    ("PUF-A Mean Inter HD: 49.5660%", "Standard deviation σ = 0.3984%. Range across all 36 pairs: 48.640% (`dev_02` vs `dev_03`) to 50.217% (`dev_07` vs `dev_08`)."),
    ("PUF-C Mean Inter HD: 49.5955%", "Standard deviation σ = 0.3306%. Range across all 36 pairs: 49.002% (`dev_03` vs `dev_05`) to 50.250% (`dev_08` vs `dev_09`)."),
    ("Near-Ideal 50% Distribution", "The inter-device HD is tightly centered around 49.57%, demonstrating that different ESP32 chips produce highly independent startup states.")
]
for title, desc in points_04:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Chart Image or Comparison Card
if (FIGURES_DIR / "fig_raw_hd_comparison.png").exists():
    slide12.shapes.add_picture(str(FIGURES_DIR / "fig_raw_hd_comparison.png"), Inches(6.8), Inches(1.5), width=Inches(5.7))
    add_card(slide12, Inches(6.8), Inches(5.1), Inches(5.7), Inches(1.6), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
    tb_c = slide12.shapes.add_textbox(Inches(7.0), Inches(5.2), Inches(5.3), Inches(1.4))
    tf_c = tb_c.text_frame
    tf_c.word_wrap = True
    p = tf_c.paragraphs[0]
    p.text = "Raw Separation Margin: ~42.6% Delta"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = C_ACCENT_BLUE
    p2 = tf_c.add_paragraph()
    p2.text = "Even prior to filtering, the gap between worst-case intra HD (6.03%) and worst-case inter HD (48.64%) is 42.61%, proving strong native physical differentiation."
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_TEXT_DARK
else:
    add_card(slide12, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2))

add_speaker_notes(slide12, """SPEAKER NOTES — SLIDE 12: INTER-DEVICE HD
Analysis 04 evaluates spatial uniqueness: when comparing two different ESP32 chips, does their SRAM behave like two independent random variables?

We compared all 36 unique device pairs across 72 million total comparisons.
- In PUF-A, the mean inter-device Hamming Distance is 49.5660% (std dev 0.398%).
- In PUF-C, the mean inter-device Hamming Distance is 49.5955% (std dev 0.331%).

The theoretical optimum for two completely independent binary bitstreams is 50.00%. The slight 0.43% negative offset is expected in silicon due to minor shared layout geometries.

As shown in the graph, even before applying any stability filtering, there is a massive 42.6% separation gap between the intra-device noise distribution (~5.8%) and the inter-device distribution (~49.6%). This empirically confirms high uniqueness within our tested population.""")

# ==============================================================================
# SLIDE 13: ANALYSIS 05 — SINGLE-DEVICE BIT STABILITY DISTRIBUTIONS
# ==============================================================================
slide13 = prs.slides.add_slide(blank_layout)
add_header(slide13, "Analysis 05: Single-Device Stability & Location Specificity", "12. Analysis 05: Stability")

add_card(slide13, Inches(0.8), Inches(1.5), Inches(6.0), Inches(5.2))
tb_l = slide13.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.6), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Single-Device Stability Formulation"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

points_05 = [
    ("Mathematical Definition", "For each bit position i on a single device across 1,000 readings:\nS_i = max(P_i(1), 1 - P_i(1)) = max(P_i(1), P_i(0))\n• S = 1.0 (100% stable) | S = 0.5 (maximally noisy)."),
    ("Threshold ≥ 99.00% (≤10 flips / 1,000 reads)", "Retains ~76.36% of bits in A (500,430 bits) and ~76.42% in C (100,166 bits) on individual devices."),
    ("Threshold ≥ 99.50% (≤5 flips / 1,000 reads)", "Retains ~74.07% of bits in A (485,394 bits) and ~74.10% in C (97,118 bits) on individual devices."),
    ("Threshold ≥ 99.90% (≤1 flip / 1,000 reads)", "Retains ~70.06% of bits in A (459,159 bits) and ~70.07% in C (91,841 bits) on individual devices."),
    ("Threshold ≥ 99.99% (0 flips / 1,000 reads)", "Retains ~67.28% of bits in A (440,937 bits) and ~67.29% in C (88,198 bits) on individual devices.")
]
for title, desc in points_05:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(4)

# Right: Vital Distinction Card
add_card(slide13, Inches(7.1), Inches(1.5), Inches(5.4), Inches(5.2), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_r = slide13.shapes.add_textbox(Inches(7.3), Inches(1.7), Inches(5.0), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "CRITICAL ARCHITECTURAL DISTINCTION"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(8)

p_body = tf_r.add_paragraph()
p_body.text = """Individual-Device Stability vs. Common-Location Stability:

1. Individual-Device Stability (Analysis 05):
On any SINGLE ESP32, over 440,000 bits (~67%) are 100% stable (0 flips across 1,000 boots).

2. Location Disagreement:
A physical bit location that is 100% stable on Device 01 may be noisy on Device 02, and vice-versa.

3. System Implication:
In a production deployment, each ESP32 can store its own device-specific enrollment mask, giving each device access to >400,000 stable bits—vastly exceeding the 22,234 bits available when forcing all devices to share identical physical SRAM locations."""
p_body.font.size = Pt(9.5)
p_body.font.color.rgb = C_TEXT_DARK

add_speaker_notes(slide13, """SPEAKER NOTES — SLIDE 13: BIT STABILITY
Analysis 05 characterizes bit stability on individual chips. Stability S_i is defined as the maximum of P(1) and P(0) over 1,000 readings.

On any individual ESP32:
- At the 99.0% threshold (10 or fewer flips per 1,000 boots), approximately 76.4% of SRAM bits are stable.
- Even at the strict 99.99% threshold (0 flips out of 1,000 boots), over 67.2% of bits—more than 440,000 bits per chip—are 100% stable.

Here is a vital architectural distinction for our evaluation:
A cell can be 100% stable on Device 01 even if that exact physical SRAM address is unstable on Device 02. In our intended Phase-2 architecture, each device will use its own device-specific enrollment mask. This means each chip has access to over 440,000 stable bits, providing immense entropy overhead.""")

# ==============================================================================
# SLIDE 14: ANALYSES 06 & 07 — SPATIAL BIT BIAS & MIN-ENTROPY EVALUATION
# ==============================================================================
slide14 = prs.slides.add_slide(blank_layout)
add_header(slide14, "Analyses 06 & 07: Spatial Bit Bias & Min-Entropy Evaluation", "13. Bias & Entropy")

add_card(slide14, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide14.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Analysis 06: Spatial Bias & Uniformity"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

pts_06 = [
    ("Cross-Device P(1) Uniformity", "Mean P(1) across chips: 0.50033 (A) and 0.50022 (C)."),
    ("High Cross-Device Std Dev", "Cross-device standard deviation is σ_P = 0.4377 in A and 0.4379 in C (close to theoretical maximum of 0.50), proving that bit values vary widely across chips."),
    ("Minimal Identical Bits", "Only 114 bits in PUF-A (0.0174%) and 19 bits in PUF-C (0.0145%) have identical values across all 9 devices."),
    ("Uniform Spatial Distribution", "No localized clustering of biased cells was observed across the physical SRAM address space.")
]
for title, desc in pts_06:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Analysis 07 Entropy Card
add_card(slide14, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_r = slide14.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Analysis 07: Shannon & Min-Entropy"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(6)

pts_07 = [
    ("Shannon Entropy vs. Min-Entropy", "Shannon entropy H(p) measures average uncertainty; Min-entropy H_∞(p) = -log2(max(p, 1-p)) measures worst-case predictability against an optimal adversary."),
    ("Mean Spatial Shannon Entropy", "PUF-A: 0.9188 bits/bit | PUF-C: 0.9193 bits/bit (ideal = 1.0). Over 54.6% of bits have Shannon entropy ≥ 0.95."),
    ("Mean Spatial Min-Entropy (H_∞)", "PUF-A: 0.6780 bits/bit | PUF-C: 0.6786 bits/bit (ideal = 1.0). Over 87,600 bits in A have H_∞ ≥ 0.90."),
    ("Cryptographic Key Extraction Implication", "A min-entropy of ~0.678 bits/bit guarantees that applying a universal hash function / HKDF over 512–1024 PUF bits will extract a full-entropy 256-bit cryptographic key.")
]
for title, desc in pts_07:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

add_speaker_notes(slide14, """SPEAKER NOTES — SLIDE 14: BIAS & ENTROPY
Analyses 06 and 07 evaluate spatial bias and cryptographic entropy across the device population.

In Analysis 06, we found that the cross-device standard deviation is 0.4377 (approaching the theoretical ideal of 0.50). Only 114 bits out of 655,360 in PUF-A (0.017%) were identical across all 9 devices, proving high inter-device variation.

In Analysis 07, we evaluated information-theoretic entropy. While Shannon entropy is high at 0.919 bits per bit, cryptographers rely on Min-Entropy (H-infinity) to assess worst-case predictability.
The measured min-entropy is 0.6780 bits per bit in PUF-A and 0.6786 bits per bit in PUF-C.

This high min-entropy guarantees that our PUF response contains ample physical randomness to seed a cryptographic key derivation function (KDF) to extract a full-entropy 256-bit secret key.""")

# ==============================================================================
# SLIDE 15: ANALYSIS 08 — POPULATION-LEVEL BIT-STATE CHARACTERIZATION
# ==============================================================================
slide15 = prs.slides.add_slide(blank_layout)
add_header(slide15, "Analysis 08: Population-Level Bit-State Characterization", "14. Population Bit States")

add_card(slide15, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide15.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Population Classification Principles"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

pts_08 = [
    ("Objective", "Classify every physical SRAM cell across all 9 chips simultaneously to understand multi-chip stability patterns."),
    ("All-9 Stable with Device Variation", "Physical cells that meet the stability threshold on all 9 devices AND exhibit different startup values across devices. These are entropy-rich candidates."),
    ("All-9 Stable & Same Value (Constant)", "Physical cells that are stable on all 9 devices but settle to the EXACT SAME value on every device (e.g. manufacturing layout bias). These must be identified and discarded."),
    ("Partial Population Stability", "Cells that are stable on ≥8 or ≥7 devices. If device-specific masking is used, these cells become fully usable.")
]
for title, desc in pts_08:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Population Data Table
add_card(slide15, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_BG_CARD)
tb_r = slide15.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Population Bit Breakdown (PUF-A & PUF-C)"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(6)

pop_table = [
    ("Category (PUF-A = 655,360 bits)", "T ≥ 99.0%", "T ≥ 99.5%", "T ≥ 99.99%"),
    ("Stable on ALL 9 Devices", "57,658", "44,006", "18,639"),
    ("• All-9 Stable + Device-Varying", "57,316", "43,747", "18,525"),
    ("• All-9 Stable + Constant (Zero Entropy)", "342", "259", "114"),
    ("Stable on ≥ 8 Devices", "219,231", "182,802", "100,013"),
    ("Stable on ≥ 7 Devices", "418,342", "376,377", "257,457"),
    ("Category (PUF-C = 131,072 bits)", "T ≥ 99.0%", "T ≥ 99.5%", "T ≥ 99.99%"),
    ("Stable on ALL 9 Devices", "11,652", "8,904", "3,728"),
    ("• All-9 Stable + Device-Varying", "11,572", "8,840", "3,709"),
    ("• All-9 Stable + Constant", "80", "64", "19")
]
for row in pop_table:
    p_t = tf_r.add_paragraph()
    if "Category" in row[0]:
        p_t.text = f"\n{row[0]}"
        p_t.font.bold = True
        p_t.font.size = Pt(9.5)
        p_t.font.color.rgb = C_DARK_NAVY
    else:
        p_t.text = f"{row[0]:<30}: {row[1]:<8} | {row[2]:<8} | {row[3]}"
        p_t.font.size = Pt(8.5)
        p_t.font.color.rgb = C_TEXT_DARK
    p_t.space_after = Pt(2)

add_speaker_notes(slide15, """SPEAKER NOTES — SLIDE 15: POPULATION BIT STATES
Analysis 08 classifies SRAM bit positions across the entire 9-device population simultaneously.

At the 99.5% threshold:
- In PUF-A, 44,006 bits are stable across all 9 devices simultaneously. Of these, 43,747 bits vary across chips (high entropy), while only 259 bits are constant (zero entropy).
- In PUF-C, 8,904 bits are stable across all 9 devices, with 8,840 varying across chips.

Notice the lines for 'Stable on at least 8 devices' (over 182,000 bits) and 'Stable on at least 7 devices' (over 376,000 bits).
This confirms that if we use device-specific enrollment masks rather than forcing all devices into an identical intersection mask, the usable bit yield increases by nearly an order of magnitude.""")

# ==============================================================================
# SLIDE 16: ANALYSIS 09 — COMMON STABLE-BIT SELECTION & MASKING
# ==============================================================================
slide16 = prs.slides.add_slide(blank_layout)
add_header(slide16, "Analysis 09: Stable-Bit Selection & Mask Generation", "15. Masking Tradeoffs")

add_card(slide16, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide16.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Candidate Stability Thresholds"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

pts_09 = [
    ("Threshold ≥ 99.00%", "Common Bits: 69,310 (A+C) | Device-Varying: 68,888 bits (8.76%)\nMean Pairwise HD: 49.26% | Mean Stability: 0.99956"),
    ("Threshold ≥ 99.50% (RECOMMENDED)", "Common Bits: 52,910 (A+C) | Device-Varying: 52,587 bits (6.69%)\nMean Pairwise HD: 49.22% | Mean Stability: 0.99979"),
    ("Threshold ≥ 99.90%", "Common Bits: 31,946 (A+C) | Device-Varying: 31,749 bits (4.04%)\nMean Pairwise HD: 49.21% | Mean Stability: 0.99996"),
    ("Threshold ≥ 99.99%", "Common Bits: 22,367 (A+C) | Device-Varying: 22,234 bits (2.83%)\nMean Pairwise HD: 49.16% | Mean Stability: 1.00000")
]
for title, desc in pts_09:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}:\n"
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Chart Image or Stability Tradeoff Card
if (FIGURES_DIR / "fig_stability_tradeoff.png").exists():
    slide16.shapes.add_picture(str(FIGURES_DIR / "fig_stability_tradeoff.png"), Inches(6.8), Inches(1.5), width=Inches(5.7))
    add_card(slide16, Inches(6.8), Inches(5.1), Inches(5.7), Inches(1.6), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
    tb_c = slide16.shapes.add_textbox(Inches(7.0), Inches(5.2), Inches(5.3), Inches(1.4))
    tf_c = tb_c.text_frame
    tf_c.word_wrap = True
    p = tf_c.paragraphs[0]
    p.text = "Why Threshold 99.50% is Optimal"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = C_ACCENT_BLUE
    p2 = tf_c.add_paragraph()
    p2.text = "Threshold 99.50% provides 52,587 usable bits—comfortably exceeding the 32,768 bits needed for 4 KiB with a 60.5% safety margin, while cutting raw BER from 5.84% to 0.0418%."
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_TEXT_DARK
else:
    add_card(slide16, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2))

add_speaker_notes(slide16, """SPEAKER NOTES — SLIDE 16: STABLE-BIT SELECTION
Analysis 09 evaluates the fundamental engineering trade-off in PUF design: stability threshold vs. usable bit yield.

If we choose the 99.99% threshold (zero flips across 1,000 boots), we get perfect reliability, but the usable common bit count drops to 22,234 bits in combined A+C, which cannot support a full 4 KiB (32,768-bit) response under an intersection mask.
Conversely, if we choose the 99.00% threshold, we get 68,888 usable bits, but the error rate is slightly higher at 0.086%.

The sweet spot is Threshold >= 99.50%:
It yields 52,587 usable device-varying bits in A+C (a 60.5% surplus above 4 KiB), while maintaining an inherent Bit Error Rate of only 0.0418% (1 flip per 2,392 bits). Furthermore, the inter-device HD remains high at 49.22%.""")

# ==============================================================================
# SLIDE 17: ANALYSIS 10 — FILTERED PUF RESPONSE CHARACTERIZATION
# ==============================================================================
slide17 = prs.slides.add_slide(blank_layout)
add_header(slide17, "Analysis 10: Filtered PUF Response & Noise Suppression", "16. Filtered Characterization")

add_card(slide17, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide17.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Exhaustive Filtered Response Audit"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

pts_10 = [
    ("Direct Raw Masking", "Analysis 10 applies the candidate masks directly to raw byte streams and computes exhaustive intra HD (4.5M pairs) and inter HD (36M pairs)."),
    ("Massive Noise Suppression", "At T ≥ 99.50%, filtered genuine intra HD plummets from 5.8410% to 0.0418% (PUF-A) and 0.0422% (PUF-C)—a 139.7x error reduction!"),
    ("Preserved Spatial Uniqueness", "Filtered inter-device HD remains 49.2470% (PUF-A) and 49.0785% (PUF-C), retaining over 99.3% of raw spatial uniqueness."),
    ("Colossal Separation Ratio", "The separation between genuine intra HD and impostor inter HD is 49.21%, yielding an Impostor-to-Genuine HD Ratio of 1,179.3x.")
]
for title, desc in pts_10:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Filtered Comparison Table
add_card(slide17, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_BG_CARD)
tb_r = slide17.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Filtered Performance Across Thresholds"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(6)

table_10 = [
    ("Threshold", "Selected Bits", "Genuine HD (%)", "Impostor HD (%)", "Separation Ratio"),
    ("PUF-A 99.00%", "57,658", "0.0865%", "49.2766%", "569.6x"),
    ("PUF-A 99.50%", "44,006", "0.0418%", "49.2470%", "1,179.3x"),
    ("PUF-A 99.90%", "26,573", "0.0078%", "49.2345%", "6,325.1x"),
    ("PUF-A 99.99%", "18,639", "0.0000%", "49.1785%", "∞ (Zero Error)"),
    ("PUF-C 99.00%", "11,652", "0.0860%", "49.1512%", "571.4x"),
    ("PUF-C 99.50%", "8,904", "0.0422%", "49.0785%", "1,162.7x"),
    ("PUF-C 99.90%", "5,373", "0.0080%", "49.0840%", "6,136.4x"),
    ("PUF-C 99.99%", "3,728", "0.0000%", "49.0939%", "∞ (Zero Error)")
]
for row in table_10:
    p_t = tf_r.add_paragraph()
    if row[0] == "Threshold":
        p_t.text = f"{row[0]:<14} | {row[1]:<12} | {row[2]:<14} | {row[3]:<14}"
        p_t.font.bold = True
        p_t.font.size = Pt(9)
        p_t.font.color.rgb = C_DARK_NAVY
    else:
        p_t.text = f"• {row[0]:<12}: {row[2]:<10} gen | {row[3]:<10} imp ({row[4]})"
        p_t.font.size = Pt(8.5)
        p_t.font.color.rgb = C_TEXT_DARK
    p_t.space_after = Pt(2)

add_speaker_notes(slide17, """SPEAKER NOTES — SLIDE 17: FILTERED CHARACTERIZATION
In Analysis 10, we measure what happens when the candidate stable-bit masks are applied directly to raw power-up data.

The results are dramatic:
At the 99.50% threshold, the genuine intra-device Hamming Distance drops from 5.84% down to 0.0418% in PUF-A and 0.0422% in PUF-C. That is a nearly 140-fold reduction in bit error rate!
Meanwhile, the inter-device distance remains rock-solid at 49.25%, yielding an impostor-to-genuine separation ratio of nearly 1,180 to 1.

At the 99.99% threshold, the genuine Hamming distance is 0.0000%—meaning zero bit flips were observed across 4.5 million pairwise evaluations under test conditions.
This demonstrates that stable-bit selection effectively isolates deterministic silicon cells.""")

# ==============================================================================
# SLIDE 18: ANALYSIS 11 — AUTHENTICATION SIMULATION, ROC & EER
# ==============================================================================
slide18 = prs.slides.add_slide(blank_layout)
add_header(slide18, "Analysis 11: Authentication Simulation, ROC Analysis & EER", "17. Authentication Simulation")

add_card(slide18, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide18.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Single-Enrollment Authentication Model"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

pts_11 = [
    ("Enrollment Protocol", "Reading 0001 of each device is designated as the stored reference template R_enroll. All remaining 999 readings serve as verification attempts."),
    ("Comparison Space", "• Genuine Attempts: 9 devices × 999 verification readings = 8,991 genuine comparisons.\n• Impostor Attempts: 9 devices × 8 foreign devices × 1,000 readings = 72,000 impostor comparisons."),
    ("Observed EER = 0.0000%", "False Acceptance Rate (FAR) = 0.00% and False Rejection Rate (FRR) = 0.00% across all evaluated thresholds (99.0%, 99.5%, 99.9%, 99.99%)."),
    ("Empirical ROC AUC = 1.0000", "Trapezoidal integration confirms perfect separation between genuine and impostor distributions under tested laboratory conditions."),
    ("Optimal Decision Threshold (τ)", "At T ≥ 99.50%, optimal decision boundary is τ = 2.463% (1,084 bits in A) and τ = 1.247% (111 bits in C).")
]
for title, desc in pts_11:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(9.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(4)

# Right: Chart Image or Separation Card
if (FIGURES_DIR / "fig_filtered_separation.png").exists():
    slide18.shapes.add_picture(str(FIGURES_DIR / "fig_filtered_separation.png"), Inches(6.8), Inches(1.5), width=Inches(5.7))
    add_card(slide18, Inches(6.8), Inches(5.1), Inches(5.7), Inches(1.6), bg_color=C_LIGHT_GREEN, border_color=RGBColor(187, 247, 208))
    tb_c = slide18.shapes.add_textbox(Inches(7.0), Inches(5.2), Inches(5.3), Inches(1.4))
    tf_c = tb_c.text_frame
    tf_c.word_wrap = True
    p = tf_c.paragraphs[0]
    p.text = "Scientifically Defensible Interpretation"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    p2 = tf_c.add_paragraph()
    p2.text = "Result: 'Zero observed authentication errors under tested laboratory conditions.' We explicitly avoid claiming 'guaranteed zero error worldwide', recognizing that thermal/voltage swings require error correction."
    p2.font.size = Pt(9.5)
    p2.font.color.rgb = C_TEXT_DARK
else:
    add_card(slide18, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2))

add_speaker_notes(slide18, """SPEAKER NOTES — SLIDE 18: AUTHENTICATION SIMULATION
Analysis 11 models realistic device authentication using a single-enrollment protocol. Reading_0001 of each device acts as its enrolled reference template.
We then tested 8,991 genuine verification attempts and 72,000 impostor attempts.

As shown in the separation graph:
- The genuine distribution is clustered near 0.04% HD.
- The impostor distribution is clustered near 49.22% HD.
- The separation margin is a massive 49.18% wide.

Because there is zero overlap between the two curves, the observed False Acceptance Rate (FAR), False Rejection Rate (FRR), and Equal Error Rate (EER) are all exactly 0.0000%, and the ROC Area Under Curve (AUC) is 1.0000.

An important note for technical evaluation: We state this precisely as 'zero observed errors under tested experimental conditions.' We do NOT claim 'guaranteed zero error in production,' because real-world temperature drifts will introduce additional noise that requires the Fuzzy Extractor we plan for Phase 2.""")

# ==============================================================================
# SLIDE 19: MASTER INTEGRATED EXPERIMENTAL RESULTS TABLE
# ==============================================================================
slide19 = prs.slides.add_slide(blank_layout)
add_header(slide19, "Master Phase-1 Comparison Table: Integrated Multi-Threshold Metrics", "18. Master Results Table")

# Table Card
add_card(slide19, Inches(0.8), Inches(1.5), Inches(11.733), Inches(5.2))
tb_tbl = slide19.shapes.add_textbox(Inches(1.0), Inches(1.65), Inches(11.333), Inches(4.8))
tf_t = tb_tbl.text_frame
tf_t.word_wrap = True

p = tf_t.paragraphs[0]
p.text = "Consolidated Phase-1 Experimental Findings (Analyses 01 – 12)"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

master_rows = [
    ("Region", "Thr %", "Selected Bits", "Usable Bits", "Genuine HD", "Impostor HD", "Separation", "EER %", "AUC", "4 KiB Feasibility"),
    ("A", "99.0%", "57,658", "57,316", "0.0865%", "49.2766%", "49.1901%", "0.00%", "1.0", "YES (1.75x)"),
    ("A", "99.5%", "44,006", "43,747", "0.0418%", "49.2470%", "49.2053%", "0.00%", "1.0", "YES (1.33x)"),
    ("A", "99.9%", "26,573", "26,414", "0.0078%", "49.2345%", "49.2267%", "0.00%", "1.0", "NO  (0.81x)"),
    ("A", "99.99%", "18,639", "18,525", "0.0000%", "49.1785%", "49.1785%", "0.00%", "1.0", "NO  (0.57x)"),
    ("C", "99.0%", "11,652", "11,572", "0.0860%", "49.1512%", "49.0652%", "0.00%", "1.0", "NO  (0.35x)"),
    ("C", "99.5%", "8,904", "8,840", "0.0422%", "49.0785%", "49.0363%", "0.00%", "1.0", "NO  (0.27x)"),
    ("C", "99.9%", "5,373", "5,335", "0.0080%", "49.0840%", "49.0760%", "0.00%", "1.0", "NO  (0.16x)"),
    ("C", "99.99%", "3,728", "3,709", "0.0000%", "49.0939%", "49.0939%", "0.00%", "1.0", "NO  (0.11x)"),
    ("A+C", "99.0%", "69,310", "68,888", "0.0864%", "49.2550%", "49.1686%", "0.00%", "1.0", "YES (2.10x)"),
    ("A+C", "99.5%", "52,910", "52,587", "0.0418%", "49.2182%", "49.1764%", "0.00%", "1.0", "OPTIMAL (1.60x)"),
    ("A+C", "99.9%", "31,946", "31,749", "0.0078%", "49.2091%", "49.2013%", "0.00%", "1.0", "MARGINAL (0.97x)"),
    ("A+C", "99.99%", "22,367", "22,234", "0.0000%", "49.1644%", "49.1644%", "0.00%", "1.0", "NO  (0.68x)")
]
for row in master_rows:
    p_t = tf_t.add_paragraph()
    line = f"{row[0]:<5} | {row[1]:<7} | {row[2]:<13} | {row[3]:<11} | {row[4]:<10} | {row[5]:<11} | {row[6]:<10} | {row[7]:<5} | {row[8]:<3} | {row[9]}"
    p_t.text = line
    p_t.font.name = "Courier New"
    if row[0] == "Region":
        p_t.font.bold = True
        p_t.font.size = Pt(8.5)
        p_t.font.color.rgb = C_DARK_NAVY
    elif "OPTIMAL" in row[9]:
        p_t.font.bold = True
        p_t.font.size = Pt(8.5)
        p_t.font.color.rgb = C_GREEN
    else:
        p_t.font.size = Pt(8)
        p_t.font.color.rgb = C_TEXT_DARK
    p_t.space_after = Pt(1)

add_speaker_notes(slide19, """SPEAKER NOTES — SLIDE 19: MASTER COMPARISON TABLE
This master comparison table consolidates our entire Phase-1 experimental investigation across all regions and stability thresholds.

Key takeaways from this table:
1. Region PUF-C alone (16 KiB) yields between 3,709 and 11,572 usable bits, which is insufficient on its own for a 4 KiB (32,768-bit) response.
2. Region PUF-A alone (80 KiB) yields 43,747 usable bits at 99.5%, which can support a 4 KiB response with 33.5% overhead.
3. Combining PUF-A and PUF-C (96 KiB) at the 99.50% threshold provides 52,587 usable device-varying bits—a 60.5% safety surplus above 4 KiB—with an inherent bit error rate of only 0.0418% and zero observed authentication errors (EER=0.00%, AUC=1.0).

This table serves as our authoritative quantitative benchmark as we transition into Phase 2.""")

# ==============================================================================
# SLIDE 20: SCIENTIFIC CLAIMS AUDIT — DEMONSTRATED VS. FUTURE WORK
# ==============================================================================
slide20 = prs.slides.add_slide(blank_layout)
add_header(slide20, "Scientific Claims Boundary: What Was Proven vs. What Was Not", "19. Claims Audit")

# Left Column: Demonstrated
add_card(slide20, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2), bg_color=C_LIGHT_GREEN, border_color=RGBColor(187, 247, 208))
tb_l = slide20.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Claims We CAN Defend (Demonstrated)"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_GREEN
p.space_after = Pt(8)

dem_pts = [
    ("Device-Specific Behavior", "ESP32 SRAM startup states exhibit genuine physical device-dependence across 9 physical boards."),
    ("High Empirical Uniqueness", "Cross-device HD averages 49.57% across 72 million comparisons, confirming strong spatial differentiation."),
    ("Substantial Noise Suppression", "Stable-bit masking reduces raw BER from 5.84% to 0.0418% (>139x suppression) across 1,000 power cycles per chip."),
    ("Sufficient Min-Entropy for 4 KiB", "Over 52,500 usable device-varying bits exist at 99.5% threshold in combined A+C."),
    ("Authentication Separation", "Zero observed errors (FAR=0%, FRR=0%, EER=0%) in single-enrollment simulation under laboratory conditions.")
]
for title, desc in dem_pts:
    p_t = tf_l.add_paragraph()
    p_t.text = f"✔ {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right Column: Not Demonstrated / Claims to Avoid
add_card(slide20, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_LIGHT_RED, border_color=RGBColor(254, 202, 202))
tb_r = slide20.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Claims We MUST NOT Make (Future Work)"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_RED
p.space_after = Pt(8)

not_dem_pts = [
    ("NO 'Zero Error Guaranteed'", "Zero observed errors in 9,000 lab readings does NOT guarantee zero errors across millions of chips under extreme temperature swings (-40°C to +85°C)."),
    ("NO 'Universal Global Uniqueness'", "Testing 9 chips proves high empirical uniqueness in our cohort, but mathematical uniqueness across millions of chips requires larger population lot testing."),
    ("NO 'Production Crypto Ready'", "Raw stable bits are NOT a finished cryptographic key. A key generator requires a deployed Fuzzy Extractor (error correction + entropy smoothing)."),
    ("NO 'Physical Tamper Resistance'", "Resistance to sophisticated EM side-channel probing or laser fault injection was not evaluated in Phase 1.")
]
for title, desc in not_dem_pts:
    p_t = tf_r.add_paragraph()
    p_t.text = f"✖ {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

add_speaker_notes(slide20, """SPEAKER NOTES — SLIDE 20: SCIENTIFIC CLAIMS AUDIT
In academic research, knowing the boundaries of your claims is just as important as the results themselves.

On the left, we list what we have definitively demonstrated:
- ESP32 SRAM exhibits device-specific behavior.
- High empirical uniqueness (~49.57% HD across 72M comparisons).
- Stable-bit masking cuts error rates by nearly 140-fold.
- Ample usable bits exist for a 4 KiB response.
- Authentication simulation achieved zero observed errors under test conditions.

On the right, we explicitly acknowledge what Phase 1 has NOT yet demonstrated:
- We do not claim 'guaranteed zero error in production'—temperature swings (-40°C to +85°C) and voltage fluctuations will introduce noise that requires error correction.
- We do not claim 'global mathematical uniqueness for every ESP32 worldwide'—that requires scaling beyond our 9-device sample.
- We do not claim a finished cryptographic key generator—a full Fuzzy Extractor must be implemented in firmware in Phase 2.""")

# ==============================================================================
# SLIDE 21: PUF RESPONSE SIZING & THRESHOLD ASSESSMENT
# ==============================================================================
slide21 = prs.slides.add_slide(blank_layout)
add_header(slide21, "PUF Sizing & Selection: 4 KiB vs. 8 KiB Feasibility", "20. Sizing Assessment")

add_card(slide21, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide21.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Feasibility Analysis of a 4 KiB Response"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

pts_21 = [
    ("4 KiB = 32,768 Bits Requirement", "To support a 4 KiB raw PUF response, the memory regions must supply ≥ 32,768 device-varying stable bits."),
    ("PUF-A Alone (80 KiB)", "• At 99.0%: 57,316 bits (175% of target — Supported)\n• At 99.5%: 43,747 bits (133% of target — Supported)\n• At 99.9%: 26,414 bits (81% of target — Insufficient)"),
    ("PUF-C Alone (16 KiB)", "• Yields 3,709 to 11,572 usable bits across all thresholds $\to$ Cannot support 4 KiB alone. Functions as auxiliary entropy pool."),
    ("Combined PUF-A + PUF-C (96 KiB)", "• At 99.0%: 68,888 bits (210% of target — Supported)\n• At 99.5%: 52,587 bits (160% of target — OPTIMAL)\n• At 99.9%: 31,749 bits (97% of target — Marginal)")
]
for title, desc in pts_21:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: " if not title.startswith("•") else f"  {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(4)

# Right: PUF Response vs Cryptographic Key Card
add_card(slide21, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_r = slide21.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "PUF Response Material vs. Secret Key"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(8)

pts_key = [
    ("PUF Material ≠ Cryptographic Key", "A 4 KiB (32,768-bit) PUF response is NOT the secret key itself. It represents the raw physical entropy pool."),
    ("Why 4 KiB of PUF Material?", "1. Error Correction Syndrome Overhead: BCH/Golay codes consume parity bits to correct physical bit flips.\n2. Min-Entropy Compression: Since spatial min-entropy is ~0.678 bits/bit, we need ~384–512 PUF bits to extract 256 bits of pure cryptographic entropy.\n3. Challenge-Response Slicing: Allows deriving multiple independent nonces / sub-keys."),
    ("Target Cryptographic Key Size", "The final cryptographic key derived in Phase 2 will be standard 256-bit AES / HMAC-SHA256, derived via HKDF.")
]
for title, desc in pts_key:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

add_speaker_notes(slide21, """SPEAKER NOTES — SLIDE 21: SIZING ASSESSMENT
A key question for our project evaluation is: Does the experimental data support a practical 4 KiB (32,768-bit) PUF response?

Our analysis confirms:
- PUF-C alone (16 KiB raw) only yields up to 11,572 usable bits, so it cannot support 4 KiB by itself.
- PUF-A alone (80 KiB raw) provides 43,747 usable bits at 99.5%, supporting 4 KiB with 33% overhead.
- Combining PUF-A and PUF-C provides 52,587 usable bits at 99.5%, giving a generous 60.5% safety margin.

Crucially, professors often ask: 'Why do you need a 4 KiB PUF response if the final key is only 256 bits?'
The answer is: 4 KiB refers to the raw PUF entropy material. Because raw SRAM has spatial min-entropy of ~0.68 bits/bit, and because error-correcting codes (BCH) consume parity helper data, a 4 KiB entropy pool ensures that we can comfortably generate multiple 256-bit cryptographic keys without compromising security.""")

# ==============================================================================
# SLIDE 22: INTENDED PHASE-2 CRYPTOGRAPHIC ARCHITECTURE
# ==============================================================================
slide22 = prs.slides.add_slide(blank_layout)
add_header(slide22, "Phase-2 Cryptographic Authentication Architecture", "21. Future Architecture")

# Top Workflow Flowchart Card
add_card(slide22, Inches(0.8), Inches(1.5), Inches(11.733), Inches(2.2), bg_color=C_DARK_NAVY, border_color=C_DARK_NAVY)
tb_top = slide22.shapes.add_textbox(Inches(1.0), Inches(1.65), Inches(11.333), Inches(1.9))
tf_top = tb_top.text_frame
tf_top.word_wrap = True

p = tf_top.paragraphs[0]
p.text = "END-TO-END EMBEDDED PUF AUTHENTICATION PIPELINE (PHASE 2)"
p.font.size = Pt(12)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(6)

p_flow = tf_top.add_paragraph()
p_flow.text = "ESP32 Uninitialized SRAM Dump (96 KiB)\n  ➔ Apply Device-Specific Enrollment Mask\n  ➔ Fuzzy Extractor Key Reproduction: Rep(R', HelperData W) ➔ Error-Corrected Response R\n  ➔ Entropy Extraction: HKDF-SHA256(R, Salt) ➔ Stable 256-bit Symmetric Key K\n  ➔ Challenge-Response Handshake: Server Nonce C ➔ Compute Response = HMAC-SHA256(K, C)\n  ➔ Server Verification & Zero-Knowledge Accept / Reject"
p_flow.font.size = Pt(10)
p_flow.font.name = "Courier New"
p_flow.font.color.rgb = C_WHITE

# Bottom Left: Fuzzy Extractor Detail
add_card(slide22, Inches(0.8), Inches(3.9), Inches(5.6), Inches(2.8))
tb_bl = slide22.shapes.add_textbox(Inches(1.0), Inches(4.05), Inches(5.2), Inches(2.5))
tf_bl = tb_bl.text_frame
tf_bl.word_wrap = True

p = tf_bl.paragraphs[0]
p.text = "1. Fuzzy Extractor (Error Correction)"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(4)

bl_pts = [
    ("Enrollment Gen(R)", "Generates secret key K and public helper data W (syndrome) stored on server."),
    ("Reproduction Rep(R', W)", "Uses helper data W and lightweight BCH(255, k, t) decoder on ESP32 to correct residual bit flips in R'."),
    ("Zero Information Leakage", "Helper data W leaks zero information about the generated key K.")
]
for title, desc in bl_pts:
    p_t = tf_bl.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(9.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(3)

# Bottom Right: Cryptographic Binding Detail
add_card(slide22, Inches(6.8), Inches(3.9), Inches(5.7), Inches(2.8), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_br = slide22.shapes.add_textbox(Inches(7.0), Inches(4.05), Inches(5.3), Inches(2.5))
tf_br = tb_br.text_frame
tf_br.word_wrap = True

p = tf_br.paragraphs[0]
p.text = "2. Cryptographic Binding & Handshake"
p.font.size = Pt(13)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(4)

br_pts = [
    ("Entropy Smoothing (HKDF)", "Compresses the error-corrected response R into a uniform 256-bit key K using HKDF (RFC 5869)."),
    ("Hardware Acceleration", "Binds derived key directly into ESP32 hardware AES/HMAC engine (`esp_crypto_lock`)."),
    ("Ephemeral Key Lifecycle", "Key exists in volatile registers only during authentication handshake and is zeroized immediately after.")
]
for title, desc in br_pts:
    p_t = tf_br.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(9.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(3)

add_speaker_notes(slide22, """SPEAKER NOTES — SLIDE 22: PHASE-2 ARCHITECTURE
In Phase 2, we will implement the full embedded cryptographic architecture shown on this slide.

The pipeline operates in two phases:
1. Factory Enrollment: We capture baseline SRAM readings, generate the device-specific stable-bit mask, and compute the Fuzzy Extractor helper data (syndrome W) using a lightweight BCH error-correcting code. The helper data is stored publicly.
2. Real-Time Authentication: When the ESP32 powers up in the field, it reads its SRAM, applies its mask, and uses the reproduction algorithm Rep(R', W) to correct any residual bit flips.
Next, HKDF-SHA256 smooths the entropy into a uniform 256-bit symmetric key.
When the server sends a random nonce challenge C, the ESP32 computes HMAC-SHA256(K, C) using its on-chip hardware crypto accelerator and returns the response. The key is immediately wiped from memory.

This ensures mutual authentication with zero stored keys on the IoT device.""")

# ==============================================================================
# SLIDE 23: LIMITATIONS & PHASE-2 ENGINEERING ROADMAP
# ==============================================================================
slide23 = prs.slides.add_slide(blank_layout)
add_header(slide23, "Phase-1 Limitations & Phase-2 Engineering Roadmap", "22. Limitations & Roadmap")

add_card(slide23, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.2))
tb_l = slide23.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(4.8))
tf_l = tb_l.text_frame
tf_l.word_wrap = True

p = tf_l.paragraphs[0]
p.text = "Identified Experimental Limitations"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(6)

lim_pts = [
    ("Device Population Size", "Current dataset tested 9 physical ESP32 chips. While statistically significant (>72M comparisons), broader multi-lot fabrication scaling is desirable."),
    ("Environmental Testing", "All readings were captured under ambient room temperature (~25°C) and nominal supply voltage (3.3V). Thermal and voltage sweeps were not executed in Phase 1."),
    ("Silicon Aging & NBTI", "Long-term silicon wear-out (Negative Bias Temperature Instability / Hot Carrier Injection) was not modeled."),
    ("Offline Simulation vs. Firmware", "Authentication was verified via post-processing distance simulation rather than on-chip interactive protocol exchange.")
]
for title, desc in lim_pts:
    p_t = tf_l.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

# Right: Phase-2 Roadmap Card
add_card(slide23, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.2), bg_color=C_LIGHT_BLUE, border_color=RGBColor(191, 219, 254))
tb_r = slide23.shapes.add_textbox(Inches(7.0), Inches(1.7), Inches(5.3), Inches(4.8))
tf_r = tb_r.text_frame
tf_r.word_wrap = True

p = tf_r.paragraphs[0]
p.text = "Phase-2 Deliverables & Research Roadmap"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = C_ACCENT_BLUE
p.space_after = Pt(6)

road_pts = [
    ("1. Firmware Fuzzy Extractor Implementation", "Implement embedded BCH(255, k, t) encoder/decoder in C++ to achieve autonomous on-chip key reconstruction."),
    ("2. Environmental Chamber Sweeps", "Subject ESP32 chips to thermal chamber testing (-40°C to +85°C) and voltage droop testing (3.0V to 3.6V) to quantify worst-case environmental BER."),
    ("3. Hardware-Accelerated Protocol Deployment", "Implement end-to-end mutual authentication over TLS/MQTT using on-chip HMAC-SHA256 hardware acceleration."),
    ("4. Population Scaling", "Expand test cohort across multiple fabrication batches to validate cross-wafer uniqueness.")
]
for title, desc in road_pts:
    p_t = tf_r.add_paragraph()
    p_t.text = f"• {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

add_speaker_notes(slide23, """SPEAKER NOTES — SLIDE 23: LIMITATIONS & ROADMAP
To ensure scientific rigor, we have documented all experimental limitations alongside our Phase-2 roadmap.

Limitations of Phase 1:
1. Cohort size: 9 chips tested.
2. Environment: Room temperature (~25°C) and nominal 3.3V power.
3. Aging: Silicon degradation over 10-year periods was not modeled.
4. Offline verification: Authentication was simulated on recorded binaries.

Our Phase-2 Roadmap directly addresses these limitations:
- Step 1: Implement an on-chip Fuzzy Extractor (BCH decoder) in C++ firmware.
- Step 2: Test the chips inside a thermal chamber from -40°C to +85°C to measure environmental BER under hostile conditions.
- Step 3: Deploy the live challenge-response protocol over MQTT/TLS using the ESP32's built-in hardware crypto accelerators.
- Step 4: Expand the device cohort to test additional wafer lots.""")

# ==============================================================================
# SLIDE 24: PHASE-1 CONCLUSION & EVALUATION SUMMARY
# ==============================================================================
slide24 = prs.slides.add_slide(blank_layout)
add_header(slide24, "Phase-1 Conclusion: Feasibility Confirmed & Ready for Phase 2", "23. Conclusion")

add_card(slide24, Inches(0.8), Inches(1.5), Inches(11.733), Inches(5.2), bg_color=C_BG_CARD)
tb = slide24.shapes.add_textbox(Inches(1.1), Inches(1.7), Inches(11.133), Inches(4.8))
tf = tb.text_frame
tf.word_wrap = True

p = tf.paragraphs[0]
p.text = "Summary of Phase-1 Scientific Achievements"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = C_DARK_NAVY
p.space_after = Pt(10)

concl_points = [
    ("Empirical Feasibility Established", "Phase 1 successfully proved, under tested experimental conditions, that uninitialized SRAM in COTS ESP32 microcontrollers exhibits substantial device-specific, repeatable behavior suitable as a hardware PUF primitive."),
    ("Robust Dataset Foundation", "Captured 9,000 valid readings across 9 physical boards (7.08 billion bits) with 100% data integrity and zero packet loss."),
    ("High Spatial Uniqueness", "Demonstrated an average inter-device Hamming distance of 49.57% across 72,000,000 pairwise comparisons, approaching the theoretical 50.0% optimum."),
    ("Effective Noise Mitigation", "Stable-bit masking at ≥ 99.50% suppresses Bit Error Rate from 5.84% to 0.0418% (>139x suppression) while retaining 52,587 usable device-varying bits (60.5% surplus for 4 KiB response)."),
    ("Perfect Authentication Separation", "Simulated single-enrollment authentication achieved 0.0000% EER and 1.0000 ROC AUC with a 49.2% decision separation margin."),
    ("Phase-2 Readiness", "The empirical evidence confirms that ESP32 SRAM-PUF is viable, and the project is fully prepared to advance into firmware Fuzzy Extractor development, cryptographic key derivation, and thermal chamber testing.")
]
for title, desc in concl_points:
    p_t = tf.add_paragraph()
    p_t.text = f"✔ {title}: "
    p_t.font.bold = True
    p_t.font.size = Pt(10.5)
    p_t.font.color.rgb = C_TEXT_DARK
    p_t.add_run().text = desc
    p_t.space_after = Pt(5)

add_speaker_notes(slide24, """SPEAKER NOTES — SLIDE 24: CONCLUSION
In conclusion, Phase 1 of our B.Tech project has achieved all of its core objectives.

We have experimentally proven that uninitialized SRAM in commercial ESP32 microcontrollers provides a reliable, unclonable silicon fingerprint:
- Inter-device uniqueness is near-ideal at 49.57%.
- Raw intra-device noise of 5.84% is successfully suppressed to 0.0418% using stability masking.
- Combined memory regions provide over 52,500 usable stable bits, comfortably exceeding our 4 KiB requirement.
- Authentication simulation demonstrated perfect separation with zero observed errors.

The empirical evidence strongly justifies advancing to Phase 2, where we will build the firmware Fuzzy Extractor, derive live 256-bit cryptographic keys, and conduct environmental stress testing.

Thank you very much. I am now ready to answer questions from the committee.""")

# Save Presentation
out_pptx_path = Path("ESP32_SRAM_PUF_Phase1_Technical_Presentation.pptx")
prs.save(out_pptx_path)
print("Presentation successfully created at:", out_pptx_path.resolve())

# Also save copy in results/13_Integrative_Analysis/
copy_path = Path("results/13_Integrative_Analysis/ESP32_SRAM_PUF_Phase1_Technical_Presentation.pptx")
prs.save(copy_path)
print("Copy saved at:", copy_path.resolve())
