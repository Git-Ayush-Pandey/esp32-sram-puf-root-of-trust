r"""
create_presentation.py — Generates Professional Technical PowerPoint Presentation
===================================================================================
Generates 'ESP32_SRAM_PUF_Progress_Report.pptx' for B.Tech project review with
the professor, based strictly on verified repository data and current v2.3 architecture.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# --- Color Palette Constants ---
C_DARK_BG = RGBColor(15, 23, 42)      # Deep Slate / Navy (#0F172A)
C_DARK_CARD = RGBColor(30, 41, 59)    # Dark Card (#1E293B)
C_LIGHT_BG = RGBColor(248, 250, 252)  # Light Slate Canvas (#F8FAFC)
C_CARD_BG = RGBColor(255, 255, 255)   # Pure White Card (#FFFFFF)
C_CARD_ALT = RGBColor(241, 245, 249)  # Light Card Alt (#F1F5F9)
C_PRIMARY = RGBColor(37, 99, 235)     # Royal Blue (#2563EB)
C_PRIMARY_LIGHT = RGBColor(96, 165, 250) # Sky Blue (#60A5FA)
C_TEXT_MAIN = RGBColor(15, 23, 42)    # Deep Text (#0F172A)
C_TEXT_MUTED = RGBColor(100, 116, 139)# Muted Gray (#64748B)
C_TEXT_WHITE = RGBColor(255, 255, 255)# White Text
C_ACCENT_GREEN = RGBColor(16, 185, 129)# Emerald Green (#10B981)
C_ACCENT_AMBER = RGBColor(245, 158, 11)# Amber (#F59E0B)
C_ACCENT_RED = RGBColor(239, 68, 68)  # Coral Red (#EF4444)
C_BORDER = RGBColor(226, 232, 240)    # Border Gray (#E2E8F0)


def create_base_slide(prs, title: str, category: str = "B.Tech Project Progress Review — ESP32 SRAM-PUF"):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    
    # Background fill
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = C_LIGHT_BG
    bg.line.fill.background()
    
    # Header container
    header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.9))
    tf = header_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    # Category tag
    p_cat = tf.paragraphs[0]
    p_cat.text = category.upper()
    p_cat.font.size = Pt(9.5)
    p_cat.font.bold = True
    p_cat.font.color.rgb = C_PRIMARY
    p_cat.space_after = Pt(2)
    
    # Main Title
    p_title = tf.add_paragraph()
    p_title.text = title
    p_title.font.size = Pt(22)
    p_title.font.bold = True
    p_title.font.color.rgb = C_TEXT_MAIN
    
    # Subtle header divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.35), Inches(11.733), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()
    
    # Footer
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.0), Inches(11.7), Inches(0.3))
    ftf = footer_box.text_frame
    ftf.margin_left = ftf.margin_top = ftf.margin_right = ftf.margin_bottom = 0
    fp = ftf.paragraphs[0]
    fp.text = "ESP32 SRAM-PUF Authentication Platform  |  Architecture Revision v2.3 (96 KiB)  |  Technical Progress Report"
    fp.font.size = Pt(8.5)
    fp.font.color.rgb = C_TEXT_MUTED
    
    return slide


def add_card(slide, left, top, width, height, bg_color=C_CARD_BG, border_color=C_BORDER):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    if border_color:
        card.line.color.rgb = border_color
        card.line.width = Pt(1)
    else:
        card.line.fill.background()
    return card


def add_bullet(tf, text, bold_prefix="", level=0, pt_size=12, color=C_TEXT_MAIN, space_after=6):
    p = tf.add_paragraph() if len(tf.paragraphs[0].text) > 0 else tf.paragraphs[0]
    p.level = level
    p.space_after = Pt(space_after)
    
    if bold_prefix:
        r_bold = p.add_run()
        r_bold.text = bold_prefix + " "
        r_bold.font.bold = True
        r_bold.font.size = Pt(pt_size)
        r_bold.font.color.rgb = color
        
    r_text = p.add_run()
    r_text.text = text
    r_text.font.bold = False
    r_text.font.size = Pt(pt_size)
    r_text.font.color.rgb = color


def build_presentation(output_path: Path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # =========================================================================
    # SLIDE 1: Title Slide (Dark Theme)
    # =========================================================================
    slide1 = prs.slides.add_slide(prs.slide_layouts[6])
    bg1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = C_DARK_BG
    bg1.line.fill.background()
    
    # Accent decorative bar
    bar = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(1.6), Inches(0.12), Inches(3.6))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_PRIMARY_LIGHT
    bar.line.fill.background()
    
    t_box = slide1.shapes.add_textbox(Inches(1.5), Inches(1.5), Inches(10.5), Inches(3.8))
    tf1 = t_box.text_frame
    tf1.word_wrap = True
    
    p = tf1.paragraphs[0]
    p.text = "B.TECH PROJECT TECHNICAL STATUS REPORT"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_PRIMARY_LIGHT
    p.space_after = Pt(10)
    
    p = tf1.add_paragraph()
    p.text = "SRAM-Based Physical Unclonable Function (PUF)\nfor Device Authentication"
    p.font.size = Pt(30)
    p.font.bold = True
    p.font.color.rgb = C_TEXT_WHITE
    p.space_after = Pt(14)
    
    p = tf1.add_paragraph()
    p.text = "Hardware Experimental Platform & Acquisition Architecture on ESP32 Silicon"
    p.font.size = Pt(16)
    p.font.color.rgb = RGBColor(203, 213, 225)
    p.space_after = Pt(20)
    
    # Metadata card at bottom
    add_card(slide1, Inches(1.2), Inches(5.4), Inches(10.9), Inches(1.2), bg_color=C_DARK_CARD, border_color=RGBColor(51, 65, 85))
    meta_box = slide1.shapes.add_textbox(Inches(1.4), Inches(5.5), Inches(10.5), Inches(1.0))
    mtf = meta_box.text_frame
    mtf.word_wrap = True
    
    p = mtf.paragraphs[0]
    p.text = "Current State: Production Architecture Revision v2.3  |  96 KiB Verified SRAM Map (PUF-A: 80K + PUF-C: 16K)"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = C_ACCENT_GREEN
    p.space_after = Pt(4)
    
    p = mtf.add_paragraph()
    p.text = "Target Platform: ESP32-D0WDQ6 (Xtensa LX6)  •  Core: ESP-IDF 5.x / Arduino Core 3.3.11  •  Transport: Framed UART with CRC32"
    p.font.size = Pt(10)
    p.font.color.rgb = RGBColor(148, 163, 184)

    # =========================================================================
    # SLIDE 2: Project Objective & Scientific Motivation
    # =========================================================================
    s2 = create_base_slide(prs, "Project Objective & Scientific Motivation")
    
    # 3 Cards Layout
    w = Inches(3.7)
    h = Inches(5.0)
    
    # Card 1: The Core Concept
    add_card(s2, Inches(0.8), Inches(1.6), w, h)
    tb1 = s2.shapes.add_textbox(Inches(1.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb1.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Silicon Fingerprinting", bold_prefix="01 |", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Uninitialized SRAM power-up state is governed by microscopic, uncontrollable process variations during semiconductor fabrication.", bold_prefix="Physical Mismatch:", pt_size=11, space_after=10)
    add_bullet(tf, "Cross-coupled inverters in each 6T SRAM cell settle probabilistically into a preferential '0' or '1' state.", bold_prefix="Bistable Behavior:", pt_size=11, space_after=10)
    add_bullet(tf, "Acts as an unclonable silicon fingerprint intrinsic to each physical IC without requiring non-volatile key burning.", bold_prefix="Intrinsic Security:", pt_size=11)

    # Card 2: Two-Phase Scope
    add_card(s2, Inches(4.8), Inches(1.6), w, h)
    tb2 = s2.shapes.add_textbox(Inches(5.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb2.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Two-Phase Research Plan", bold_prefix="02 |", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Extract, characterize, and mathematically validate SRAM physical behavior across real silicon boards under thermal and reset conditions.", bold_prefix="Phase 1 (Current):", pt_size=11, space_after=10)
    add_bullet(tf, "Evaluate cell stability, intra-device reliability, and inter-device Hamming distance on real hardware.", bold_prefix="Statistical Characterization:", pt_size=11, space_after=10)
    add_bullet(tf, "Build a challenge-response authentication engine and fuzzy extractor/helper data generator for secure device enrollment.", bold_prefix="Phase 2 (Next):", pt_size=11)

    # Card 3: Key Distinction
    add_card(s2, Inches(8.8), Inches(1.6), w, h, bg_color=C_CARD_ALT)
    tb3 = s2.shapes.add_textbox(Inches(9.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb3.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Engineering Focus", bold_prefix="03 |", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "The project explicitly rejects simulated or synthetic PUF data in favor of physical measurements from real commercial microcontrollers.", bold_prefix="100% Real Hardware:", pt_size=11, space_after=10)
    add_bullet(tf, "SRAM on commercial SoCs (ESP32) is heavily shared with the RTOS, bootloader, cache, and heap.", bold_prefix="Practical Constraints:", pt_size=11, space_after=10)
    add_bullet(tf, "Overcoming memory ownership conflicts without breaking RTOS operation is a prerequisite to valid PUF characterization.", bold_prefix="Key Challenge:", pt_size=11)

    # =========================================================================
    # SLIDE 3: Initial Approach & Experimental Platform
    # =========================================================================
    s3 = create_base_slide(prs, "Initial Approach & Experimental Platform")
    
    # Left Box: Hardware Platform Specs
    add_card(s3, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_left = s3.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_left.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Hardware Platform Specifications", bold_prefix="Target Device:", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Espressif ESP32-D0WDQ6 (Xtensa dual-core 32-bit LX6 @ 240 MHz).", bold_prefix="Microcontroller:", pt_size=11, space_after=8)
    add_bullet(tf, "520 KiB internal SRAM (divided across SRAM0, SRAM1, SRAM2, and RTC fast/slow memories).", bold_prefix="Internal Memory:", pt_size=11, space_after=8)
    add_bullet(tf, "Factory-programmed eFuse MAC address utilized as immutable physical ground-truth device ID.", bold_prefix="Device Identity:", pt_size=11, space_after=8)
    add_bullet(tf, "USB-to-UART serial interface operating at 115,200 baud with RTS/DTR reset control.", bold_prefix="Communication Link:", pt_size=11, space_after=8)
    add_bullet(tf, "Dual-mode experimental cycle supporting software reboot and deep sleep power collapse.", bold_prefix="Power Modes:", pt_size=11)

    # Right Box: Initial Conception vs Reality
    add_card(s3, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_right = s3.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_right.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Initial Hypothesis vs Practical Reality", bold_prefix="System Co-Design:", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "We expected to easily map a large contiguous ~200 KiB SRAM chunk, read it over UART, and perform statistical tests.", bold_prefix="Initial Assumption:", pt_size=11, space_after=10)
    add_bullet(tf, "Commercial ESP-IDF runtime fiercely competes for memory: bootloader stacks, dynamic FreeRTOS heap allocations, and ROM variables overwrite SRAM before user firmware can read it.", bold_prefix="Discovered Reality:", pt_size=11, space_after=10)
    add_bullet(tf, "Memory reconnaissance and deterministic carve-out became the foundational technical problem.", bold_prefix="Core Insight:", pt_size=11, color=C_ACCENT_AMBER)

    # =========================================================================
    # SLIDE 4: Memory Reconnaissance — The Critical Challenge
    # =========================================================================
    s4 = create_base_slide(prs, "Memory Reconnaissance — Resolving Runtime Ownership")
    
    # 2 Wide Columns
    add_card(s4, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_l4 = s4.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_l4.text_frame
    tf.word_wrap = True
    add_bullet(tf, "The 'Free Map' Illusion", bold_prefix="Linker vs Runtime:", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "A memory region appearing 'empty' in a linker map does NOT mean it is available at runtime.", bold_prefix="Critical Rule:", pt_size=11, color=C_ACCENT_RED, space_after=10)
    add_bullet(tf, "FreeRTOS dynamically initializes heap heaps across all DRAM unassigned at compile time (`_heap_start` to `0x40000000`).", bold_prefix="Heap Expansion:", pt_size=11, space_after=10)
    add_bullet(tf, "ROM routines, Wi-Fi/BT controllers, and CPU cache MMU claim fixed physical addresses prior to application execution.", bold_prefix="ROM Reserved Blocks:", pt_size=11, space_after=10)
    add_bullet(tf, "Reading an unreserved heap block yields dynamic allocation artifacts (malloc debris) rather than intrinsic physical PUF states.", bold_prefix="Contamination Hazard:", pt_size=11)

    add_card(s4, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_r4 = s4.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_r4.text_frame
    tf.word_wrap = True
    add_bullet(tf, "ESP32 Memory Regions Investigated", bold_prefix="Reconnaissance Scope:", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Contains `.dram0.data`, `.dram0.bss`, and dynamic heap. Safe only if explicitly carved out from heap caps.", bold_prefix="DRAM (SRAM2: 0x3FFB0000+):", pt_size=11, space_after=10)
    add_bullet(tf, "Houses exception vectors and fast code. Overlaps `.iram0.text`. Complex memory-protection issues.", bold_prefix="IRAM (SRAM1: 0x40080000+):", pt_size=11, space_after=10)
    add_bullet(tf, "Retains data across deep sleep. Extremely small (8 KiB) and reserved for RTC drivers.", bold_prefix="RTC Fast/Slow Memory:", pt_size=11, space_after=10)
    add_bullet(tf, "Used by ROM bootloader; attempting to use it caused immediate boot crashes.", bold_prefix="ROM Data (0x3FF9E000):", pt_size=11, color=C_ACCENT_RED)

    # =========================================================================
    # SLIDE 5: Linker + Runtime Memory Reservation Mechanism
    # =========================================================================
    s5 = create_base_slide(prs, "Dual-Tier Memory Protection: Linker + Heap Exclusion")
    
    # 2 Cards: Left for Linker NOLOAD, Right for SOC_RESERVE
    add_card(s5, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_l5 = s5.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_l5.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Tier 1: Linker Script Section Placement", bold_prefix="Static Guarantee:", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Dedicated custom linker script (`puf_sram_v2.ld`) defines explicit `MEMORY { ORIGIN = ..., LENGTH = ... }` blocks.", bold_prefix="Explicit Placement:", pt_size=11, space_after=10)
    add_bullet(tf, "Sections `.puf_a` and `.puf_c` marked as `(NOLOAD)` so they occupy physical SRAM without inflating firmware flash binary.", bold_prefix="NOLOAD Directives:", pt_size=11, space_after=10)
    add_bullet(tf, "Exported symbols `_puf_a_start`, `_puf_a_end`, `_puf_c_start`, `_puf_c_end` guarantee absolute compile-time boundaries.", bold_prefix="Exported Boundaries:", pt_size=11, space_after=10)
    add_bullet(tf, "Prevents other static variables/objects from encroaching on PUF space.", bold_prefix="Static Collision Defense:", pt_size=11)

    add_card(s5, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_r5 = s5.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_r5.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Tier 2: Runtime Heap Reservation", bold_prefix="Dynamic Exclusion:", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Macro `SOC_RESERVE_MEMORY_REGION(start, end, tag)` compiles into `.reserved_memory_address` in `.rodata`.", bold_prefix="ESP-IDF Macro:", pt_size=11, space_after=10)
    add_bullet(tf, "During `heap_caps_init()`, the FreeRTOS allocator reads the table and permanently excludes the range from the heap pool.", bold_prefix="Heap Exemption:", pt_size=11, space_after=10)
    add_bullet(tf, "Guarantees zero `malloc()` / `new` calls will ever touch the PUF memory blocks under any workload.", bold_prefix="Runtime Protection:", pt_size=11, space_after=10)
    add_bullet(tf, "Independent reservations for PUF-A (`0x3FFC71F8`) and PUF-C (`0x3FFB9A20`).", bold_prefix="Dual Invocations:", pt_size=11, color=C_ACCENT_GREEN)

    # =========================================================================
    # SLIDE 6: Evolution of the Memory Map
    # =========================================================================
    s6 = create_base_slide(prs, "Evolution of the Memory Map: Lessons from Silicon")
    
    # 3 Evolution Cards
    w = Inches(3.7)
    h = Inches(5.0)
    
    add_card(s6, Inches(0.8), Inches(1.6), w, h)
    tb = s6.shapes.add_textbox(Inches(1.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Phase 1: Exploratory Layout", bold_prefix="Initial (~144 KiB):", pt_size=13, color=C_TEXT_MUTED, space_after=12)
    add_bullet(tf, "A = 64 KiB, B = 64 KiB (IRAM), C = 16 KiB.", bold_prefix="Target Allocation:", pt_size=10, space_after=8)
    add_bullet(tf, "PUF-B overlapped `.iram0.text` by 1,720 bytes! Reading it dumped live flash cache exception handlers.", bold_prefix="Flaw Discovered:", pt_size=10, color=C_ACCENT_RED, space_after=8)
    add_bullet(tf, "PUF-C was positioned in ROM-reserved zone.", bold_prefix="Secondary Flaw:", pt_size=10, color=C_ACCENT_RED, space_after=8)
    add_bullet(tf, "Linker scripts used `INSERT AFTER` which silently relocated sections.", bold_prefix="Linker Failure:", pt_size=10)

    add_card(s6, Inches(4.8), Inches(1.6), w, h)
    tb = s6.shapes.add_textbox(Inches(5.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Phase 2: Centered Layout", bold_prefix="v2.1 (~128 KiB):", pt_size=13, color=C_ACCENT_AMBER, space_after=12)
    add_bullet(tf, "A = 64 KiB (DRAM), B = 32 KiB (Centered IRAM), C = 32 KiB (DRAM).", bold_prefix="Target Allocation:", pt_size=10, space_after=8)
    add_bullet(tf, "Shifted PUF-B to `0x40094000` to leave ~16 KiB clearance above `_iram_end`.", bold_prefix="Refinement:", pt_size=10, space_after=8)
    add_bullet(tf, "IRAM reservation at runtime proved unstable across diverse firmware builds. Fragmented memory carve-outs caused boot assertions.", bold_prefix="Remaining Issue:", pt_size=10, color=C_ACCENT_AMBER, space_after=8)
    add_bullet(tf, "IRAM is fundamentally ill-suited for safe PUF carve-out on ESP32.", bold_prefix="Conclusion:", pt_size=10)

    add_card(s6, Inches(8.8), Inches(1.6), w, h, bg_color=C_CARD_BG, border_color=C_ACCENT_GREEN)
    tb = s6.shapes.add_textbox(Inches(9.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Phase 3: Production Layout", bold_prefix="v2.3 (96 KiB Final):", pt_size=13, color=C_ACCENT_GREEN, space_after=12)
    add_bullet(tf, "PUF-A = 80 KiB (DRAM) + PUF-C = 16 KiB (DRAM). Total = 96 KiB (98,304 bytes).", bold_prefix="Target Allocation:", pt_size=10, space_after=8)
    add_bullet(tf, "Region B (IRAM) completely removed for rock-solid stability.", bold_prefix="Major Decision:", pt_size=10, color=C_PRIMARY, space_after=8)
    add_bullet(tf, "100% verified across static ELF checks, heap initialization, and hardware readout.", bold_prefix="Certification:", pt_size=10, color=C_ACCENT_GREEN, space_after=8)
    add_bullet(tf, "Conservative validated layout preferred over maximum unsafe size.", bold_prefix="Philosophy:", pt_size=10, color=C_PRIMARY)

    # =========================================================================
    # SLIDE 7: Why Region B (IRAM) Was Discarded
    # =========================================================================
    s7 = create_base_slide(prs, "Engineering Decision: Why Region B Was Discarded")
    
    add_card(s7, Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.0))
    tb7 = s7.shapes.add_textbox(Inches(1.2), Inches(1.8), Inches(11.0), Inches(4.5))
    tf = tb7.text_frame
    tf.word_wrap = True
    
    add_bullet(tf, "Instruction RAM (IRAM / SRAM1) Architectural Conflicts", bold_prefix="Technical Rationale:", pt_size=14, color=C_PRIMARY, space_after=14)
    add_bullet(tf, "Region B resided in IRAM (`0x40080000`–`0x400A0000`), which is physically tied to the Xtensa CPU instruction bus and cache controller.", bold_prefix="1. Architecture Mismatch:", pt_size=11, space_after=12)
    add_bullet(tf, "The ESP32 FreeRTOS kernel dynamically places interrupt service routines (ISRs), flash cache page handlers, and panic handlers into IRAM at boot time.", bold_prefix="2. Kernel Competition:", pt_size=11, space_after=12)
    add_bullet(tf, "While DRAM has native `SOC_RESERVE_MEMORY_REGION` support for heap isolation, IRAM does not participate in standard DRAM heap management in the same way, making dynamic safety assertions fragile.", bold_prefix="3. Lack of Native Heap Exclusion:", pt_size=11, space_after=12)
    add_bullet(tf, "Minor changes in compiler optimization or SDK libraries would shift `_iram_end` and silently corrupt PUF-B data or cause kernel panics.", bold_prefix="4. Firmware Growth Vulnerability:", pt_size=11, space_after=14)
    
    # Highlight quote box
    add_card(s7, Inches(1.2), Inches(5.3), Inches(10.9), Inches(1.0), bg_color=C_CARD_ALT, border_color=C_PRIMARY)
    q_box = s7.shapes.add_textbox(Inches(1.4), Inches(5.4), Inches(10.5), Inches(0.8))
    qtf = q_box.text_frame
    qp = qtf.paragraphs[0]
    qp.text = "CORE ENGINEERING PRINCIPLE: \"A conservative, 100% validated memory map was chosen over maximizing raw memory size. A PUF must guarantee zero runtime corruption above all else.\""
    qp.font.size = Pt(11.5)
    qp.font.bold = True
    qp.font.color.rgb = C_PRIMARY

    # =========================================================================
    # SLIDE 8: Final Production v2.3 Memory Map
    # =========================================================================
    s8 = create_base_slide(prs, "Production v2.3 Memory Map Specifications")
    
    # Left: Summary Table
    table_shape = s8.shapes.add_table(5, 5, Inches(0.8), Inches(1.6), Inches(7.5), Inches(2.8))
    table = table_shape.table
    table.columns[0].width = Inches(1.2)
    table.columns[1].width = Inches(1.6)
    table.columns[2].width = Inches(1.4)
    table.columns[3].width = Inches(1.5)
    table.columns[4].width = Inches(1.8)
    
    headers = ["Region", "Start Address", "Size (KiB)", "Size (Bytes)", "Status"]
    for i, name in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = name
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_PRIMARY
        p = cell.text_frame.paragraphs[0]
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = C_TEXT_WHITE
        
    rows = [
        ["PUF-A", "0x3FFC71F8", "80 KiB", "81,920 B", "RETAINED (DRAM)"],
        ["PUF-B", "0x40094000", "32 KiB", "32,768 B", "DISCARDED (IRAM)"],
        ["PUF-C", "0x3FFB9A20", "16 KiB", "16,384 B", "RETAINED (DRAM)"],
        ["TOTAL", "Active: A + C", "96 KiB", "98,304 B", "786,432 BITS"],
    ]
    for r_idx, row_data in enumerate(rows, 1):
        for c_idx, val in enumerate(row_data):
            cell = table.cell(r_idx, c_idx)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_CARD_BG if r_idx % 2 == 1 else C_CARD_ALT
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(10)
            if r_idx == 4:
                p.font.bold = True
                p.font.color.rgb = C_PRIMARY
            elif c_idx == 4 and "DISCARDED" in val:
                p.font.color.rgb = C_ACCENT_RED
            elif c_idx == 4:
                p.font.color.rgb = C_ACCENT_GREEN
                
    # Right: Key Map Properties Card
    add_card(s8, Inches(8.6), Inches(1.6), Inches(3.9), Inches(5.0))
    tb_r8 = s8.shapes.add_textbox(Inches(8.8), Inches(1.8), Inches(3.5), Inches(4.5))
    tf = tb_r8.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Architectural Properties", bold_prefix="v2.3 Map Rules:", pt_size=13, color=C_PRIMARY, space_after=10)
    add_bullet(tf, "PUF-A and PUF-C are physically separate DRAM blocks.", bold_prefix="Non-Contiguous:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Two distinct `SOC_RESERVE_MEMORY_REGION` invocations (`puf_a_v23` and `puf_c_v23`).", bold_prefix="Dual Reservation:", pt_size=10.5, space_after=8)
    add_bullet(tf, "DRAM SRAM2 zone, safely below dynamic heap watermark.", bold_prefix="PUF-A Zone:", pt_size=10.5, space_after=8)
    add_bullet(tf, "DRAM SRAM2 lower zone, safely above ROM vectors.", bold_prefix="PUF-C Zone:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Total raw PUF entropy: 786,432 physical SRAM bits per board.", bold_prefix="Total Yield:", pt_size=10.5, color=C_ACCENT_GREEN)

    # Bottom Callout
    add_card(s8, Inches(0.8), Inches(4.7), Inches(7.5), Inches(1.9), bg_color=C_CARD_ALT)
    tb_b8 = s8.shapes.add_textbox(Inches(1.0), Inches(4.8), Inches(7.1), Inches(1.6))
    tf = tb_b8.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Readout Framing Breakdown (96 KiB Total)", bold_prefix="Frame Structure:", pt_size=12, color=C_PRIMARY, space_after=6)
    add_bullet(tf, "80 frames × 1024 bytes = 81,920 bytes (Sequence 0 to 79)", bold_prefix="• Region A:", pt_size=10.5, space_after=4)
    add_bullet(tf, "16 frames × 1024 bytes = 16,384 bytes (Sequence 0 to 15)", bold_prefix="• Region C:", pt_size=10.5, space_after=4)
    add_bullet(tf, "Exact total: 96 frames transmitted sequentially per READ_ALL command.", bold_prefix="• Total Stream:", pt_size=10.5, color=C_ACCENT_GREEN)

    # =========================================================================
    # SLIDE 9: Firmware & Host Software Architecture
    # =========================================================================
    s9 = create_base_slide(prs, "Firmware & Host Protocol Architecture")
    
    # 4 Pipeline Stage Cards
    w = Inches(2.7)
    h = Inches(5.0)
    
    stages = [
        ("1. ESP32 Silicon", "Physical Acquisition", [
            ("SRAM Extraction:", "Direct pointer dereferencing of uninitialized DRAM"),
            ("Regions:", "PUF-A (80 KiB) and PUF-C (16 KiB)"),
            ("Chunking:", "Segmented into 1024-byte payloads"),
            ("Identification:", "Queries eFuse MAC and RTC reset reason"),
        ]),
        ("2. Protocol V2", "Framed Transport", [
            ("Magic Header:", "0xAA55DEAD (4 bytes)"),
            ("Header Size:", "22 bytes packed struct"),
            ("Fields:", "Version, Type, Region, Measurement ID, Seq, Total"),
            ("Integrity:", "IEEE 802.3 CRC32 calculated over header + payload"),
        ]),
        ("3. Host Python", "Storage & Registry", [
            ("Client:", "`serial_client.py` UART driver"),
            ("MAC Mapping:", "`device_registry.json` persistently maps MAC to `device_01`"),
            ("Directory:", "`data_v2/device_xx/<condition>/`"),
            ("Artifacts:", "Raw `A.bin`, `C.bin`, and JSON metadata"),
        ]),
        ("4. Analysis", "Statistical Suite", [
            ("Engine:", "`analysis.py` automated pipeline"),
            ("Metrics:", "Hamming distance, bit stability, SHA-256 hashes"),
            ("Output:", "`full_latest.json`"),
            ("Repeatability:", "Deterministic reproducible evaluation"),
        ]),
    ]
    
    for idx, (title, subtitle, bullets) in enumerate(stages):
        x = Inches(0.8) + idx * Inches(2.95)
        add_card(s9, x, Inches(1.6), w, h)
        tb = s9.shapes.add_textbox(x + Inches(0.2), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        add_bullet(tf, subtitle, bold_prefix=title, pt_size=12, color=C_PRIMARY, space_after=10)
        for b_prefix, b_text in bullets:
            add_bullet(tf, b_text, bold_prefix=b_prefix, pt_size=9.5, space_after=6)

    # =========================================================================
    # SLIDE 10: Multi-Tier Verification & Testing
    # =========================================================================
    s10 = create_base_slide(prs, "Multi-Tier Verification & Testing Pipeline")
    
    add_card(s10, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_l10 = s10.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_l10.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Automated Static Verification (`check_linker_gate.py`)", bold_prefix="Static Tier:", pt_size=13, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Parses ELF section table (`readelf -S`) to verify `.puf_a` (80 KiB) and `.puf_c` (16 KiB) exist with `NOBITS` flag.", bold_prefix="1. Section Headers:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Inspects symbol table (`readelf -s` / `nm -n`) to verify exact start/end boundary symbols.", bold_prefix="2. Symbol Alignment:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Scans the entire linker map to guarantee zero overlapping memory sections.", bold_prefix="3. Overlap Detection:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Confirms `puf_reservation_v2.cpp.o` symbols are linked into `.reserved_memory_address`.", bold_prefix="4. Heap Symbols:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Enforces 15/15 automated checks before flashing.", bold_prefix="Gate Result:", pt_size=10.5, color=C_ACCENT_GREEN)

    add_card(s10, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_r10 = s10.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_r10.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Hardware Dynamic Verification", bold_prefix="Dynamic Tier:", pt_size=13, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Tests basic UART link and magic word framing.", bold_prefix="• `test_ping.py`:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Validates MAC address, CPU frequency, reset reason, and firmware identity (`esp32_puf_acquisition_v2.3_96k`).", bold_prefix="• `test_info.py`:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Extracts complete 96 KiB stream: 96 × 1024-byte frames received with 0 CRC errors and 0 unexpected frames.", bold_prefix="• `test_read_all.py`:", pt_size=10.5, color=C_ACCENT_GREEN, space_after=8)
    add_bullet(tf, "Validates timer wakeup from deep sleep and RTC sleep counter incrementing.", bold_prefix="• `test_deep_sleep_hardware.py`:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Ensures runtime heap integrity without memory corruption.", bold_prefix="• Runtime Assertions:", pt_size=10.5)

    # =========================================================================
    # SLIDE 11: Experimental Acquisition Conditions
    # =========================================================================
    s11 = create_base_slide(prs, "Experimental Acquisition Conditions")
    
    # Left Card: Software Reset
    add_card(s11, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_l11 = s11.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_l11.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Control / Baseline Condition", bold_prefix="A. Software Reset (`ESP.restart()`)", pt_size=13, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Digital core warm reboot via software instruction (`ESP_RST_SW`).", bold_prefix="Mechanism:", pt_size=11, space_after=10)
    add_bullet(tf, "Internal SRAM power rails remain continuously energized; cross-coupled inverters do not undergo complete physical discharge.", bold_prefix="Power Rail State:", pt_size=11, space_after=10)
    add_bullet(tf, "Serves as a vital baseline/control condition to differentiate intrinsic silicon power-up settling from warm-reboot data retention.", bold_prefix="Purpose:", pt_size=11, space_after=10)
    add_bullet(tf, "Executed via dedicated script: `python -m acquisition.acquire_software_reset --count 5`.", bold_prefix="Runner Script:", pt_size=11, color=C_PRIMARY)

    # Right Card: Deep Sleep
    add_card(s11, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_r11 = s11.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_r11.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Primary PUF Characterization Condition", bold_prefix="B. Hardware Deep Sleep (`esp_deep_sleep_start()`)", pt_size=13, color=C_ACCENT_GREEN, space_after=12)
    add_bullet(tf, "Complete digital core power-down; internal SRAM0, SRAM1, and SRAM2 power domains are shut off.", bold_prefix="Mechanism:", pt_size=11, space_after=10)
    add_bullet(tf, "SRAM cell voltages collapse to 0V. Upon timer wakeup, cross-coupled cell pairs race to settle into preferential states.", bold_prefix="Power Rail State:", pt_size=11, space_after=10)
    add_bullet(tf, "The primary experimental condition for extracting real, unclonable PUF responses and evaluating noise entropy.", bold_prefix="Purpose:", pt_size=11, space_after=10)
    add_bullet(tf, "Executed via dedicated script: `python -m acquisition.acquire_deep_sleep --count 50`.", bold_prefix="Runner Script:", pt_size=11, color=C_ACCENT_GREEN)

    # =========================================================================
    # SLIDE 12: Automated Statistical Analysis Pipeline
    # =========================================================================
    s12 = create_base_slide(prs, "Automated Statistical Analysis Pipeline")
    
    add_card(s12, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_l12 = s12.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_l12.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Interactive & Unified Tool (`analysis.py`)", bold_prefix="Architecture:", pt_size=13, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Select target device (`device_01`) and condition (`software_reset`, `deep_sleep`, or `all`).", bold_prefix="1. Device Selection:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Computes full battery of statistical tests automatically in a single unified run.", bold_prefix="2. Unified Execution:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Calculates exact bit-level Hamming distance for all $N(N-1)/2$ pairwise combinations.", bold_prefix="3. Pairwise Hamming:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Identifies completely invariant bits across all $N$ power cycles (fully stable bits).", bold_prefix="4. Stability Evaluation:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Generates SHA-256 hashes of all reading files to detect frame corruption.", bold_prefix="5. Hash Integrity:", pt_size=10.5)

    add_card(s12, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_r12 = s12.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_r12.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Deterministic Reporting", bold_prefix="Analysis Output:", pt_size=13, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "`data_v2/device_01/analysis/full_latest.json` stores complete JSON results.", bold_prefix="Primary Artifact:", pt_size=10.5, space_after=8)
    add_bullet(tf, "`hamming_latest.json` and `stability_latest.json` maintain focused metrics.", bold_prefix="Secondary Artifacts:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Results are overwritten on each run to ensure the latest dataset state is always reflected without stale version fragmentation.", bold_prefix="Overwriting Model:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Console output formats rich tables showing min, mean, max HD and stable bit counts.", bold_prefix="Console Reporting:", pt_size=10.5)

    # =========================================================================
    # SLIDE 13: Experimental Results on Real ESP32 Hardware
    # =========================================================================
    s13 = create_base_slide(prs, "Experimental Results on Real ESP32 Hardware")
    
    # Results Table
    table_shape = s13.shapes.add_table(5, 7, Inches(0.8), Inches(1.6), Inches(11.7), Inches(2.8))
    t = table_shape.table
    t.columns[0].width = Inches(1.8)
    t.columns[1].width = Inches(1.1)
    t.columns[2].width = Inches(1.3)
    t.columns[3].width = Inches(1.6)
    t.columns[4].width = Inches(1.8)
    t.columns[5].width = Inches(1.8)
    t.columns[6].width = Inches(2.3)
    
    headers = ["Condition", "Region", "Readings", "Total Bits", "Fully Stable Bits", "Unstable Bits", "Mean Pairwise HD"]
    for i, name in enumerate(headers):
        cell = t.cell(0, i)
        cell.text = name
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_PRIMARY
        p = cell.text_frame.paragraphs[0]
        p.font.bold = True
        p.font.size = Pt(10)
        p.font.color.rgb = C_TEXT_WHITE
        
    res_rows = [
        ["Software Reset", "A (80 KiB)", "4", "655,360", "582,787 (88.93%)", "72,573 (11.07%)", "6.0785%  (min: 5.95%, max: 6.25%)"],
        ["Software Reset", "C (16 KiB)", "4", "131,072", "116,824 (89.13%)", "14,248 (10.87%)", "5.9569%  (min: 5.85%, max: 6.11%)"],
        ["Deep Sleep", "A (80 KiB)", "20", "655,360", "529,531 (80.80%)", "125,829 (19.20%)", "5.8341%  (min: 5.72%, max: 6.06%)"],
        ["Deep Sleep", "C (16 KiB)", "20", "131,072", "106,217 (81.04%)", "24,855 (18.96%)", "5.7277%  (min: 5.53%, max: 6.00%)"],
    ]
    for r_idx, row_data in enumerate(res_rows, 1):
        for c_idx, val in enumerate(row_data):
            cell = t.cell(r_idx, c_idx)
            cell.text = val
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_CARD_BG if r_idx % 2 == 1 else C_CARD_ALT
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(9.5)
            if c_idx == 4:
                p.font.bold = True
                p.font.color.rgb = C_ACCENT_GREEN
            elif c_idx == 6:
                p.font.bold = True
                p.font.color.rgb = C_PRIMARY

    # Bottom Analysis Note Card
    add_card(s13, Inches(0.8), Inches(4.7), Inches(11.7), Inches(1.9), bg_color=C_CARD_ALT)
    tb_b13 = s13.shapes.add_textbox(Inches(1.0), Inches(4.8), Inches(11.3), Inches(1.6))
    tf = tb_b13.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Key Statistical Observations from Real ESP32 Dataset (`device_01`)", bold_prefix="Interpretation:", pt_size=12, color=C_PRIMARY, space_after=6)
    add_bullet(tf, "In Deep Sleep over 20 power cycles, ~80.8% of all bits (~635,748 bits across A+C) NEVER flipped once. These form the stable PUF core.", bold_prefix="1. High Intrinsic Stability:", pt_size=10.5, space_after=4)
    add_bullet(tf, "Mean intra-device fractional Hamming distance is ~5.73% to 5.83%, demonstrating consistent physical repeatability with ~5.8% environmental/thermal noise.", bold_prefix="2. Low Intra-Device Noise:", pt_size=10.5, space_after=4)
    add_bullet(tf, "'Fully Stable Bits' is an all-or-nothing metric across $N=20$ trials. Per-bit average reliability is significantly higher (~94.2%).", bold_prefix="3. Metric Strictness:", pt_size=10.5, color=C_PRIMARY)

    # =========================================================================
    # SLIDE 14: Interpretation & Scientific Rigor
    # =========================================================================
    s14 = create_base_slide(prs, "Scientific Rigor & Behavioral Interpretation")
    
    # 3 Column Cards
    w = Inches(3.7)
    h = Inches(5.0)
    
    add_card(s14, Inches(0.8), Inches(1.6), w, h)
    tb = s14.shapes.add_textbox(Inches(1.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Reset Dynamics", bold_prefix="01 |", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Software reset maintains partial SRAM charge, leading to slightly higher observed stability in small samples (~89%).", bold_prefix="Warm vs Cold:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Deep sleep fully drains capacitive charge, allowing true physical quantum/thermal startup settling (~80.8% across 20 cycles).", bold_prefix="Physical Depletion:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Deep sleep is the scientifically valid PUF characterization condition.", bold_prefix="Conclusion:", pt_size=10.5, color=C_ACCENT_GREEN)

    add_card(s14, Inches(4.8), Inches(1.6), w, h)
    tb = s14.shapes.add_textbox(Inches(5.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Sample Size Scaling", bold_prefix="02 |", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "With $N=4$ readings, strict stability appeared ~89%. With $N=20$ readings, strict stability settled to ~80.8%.", bold_prefix="Strict Metric Effect:", pt_size=10.5, space_after=8)
    add_bullet(tf, "As $N$ grows, the probability of an intermediate bit flipping at least once increases, isolating truly frozen silicon cells.", bold_prefix="Noise Isolation:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Demonstrates why large-sample scaling (50 → 100 → 500) is essential for enrollment masking.", bold_prefix="Key Takeaway:", pt_size=10.5, color=C_PRIMARY)

    add_card(s14, Inches(8.8), Inches(1.6), w, h, bg_color=C_CARD_ALT)
    tb = s14.shapes.add_textbox(Inches(9.0), Inches(1.8), w - Inches(0.4), h - Inches(0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Scientific Integrity", bold_prefix="03 |", pt_size=14, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "We do not claim 100% stability; real silicon exhibits thermal noise and intermediate bistability.", bold_prefix="No Unsupported Claims:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Distinguishing intrinsic PUF settling from bootloader/SDK memory initialization was verified via linker NOLOAD and heap checks.", bold_prefix="Firmware Isolation:", pt_size=10.5, space_after=8)
    add_bullet(tf, "All numbers presented derive from unmanipulated physical ESP32 measurements.", bold_prefix="Data Provenance:", pt_size=10.5, color=C_ACCENT_GREEN)

    # =========================================================================
    # SLIDE 15: Current Status & Project Roadmap
    # =========================================================================
    s15 = create_base_slide(prs, "Current Status & Next Project Milestones")
    
    # Left: Completed Milestones
    add_card(s15, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.0))
    tb_l15 = s15.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(5.0), Inches(4.5))
    tf = tb_l15.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Completed Milestones (Phase 1)", bold_prefix="Status: ACHIEVED", pt_size=13, color=C_ACCENT_GREEN, space_after=12)
    add_bullet(tf, "Full memory reconnaissance & heap conflict resolution.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "Dual-tier linker placement + runtime heap reservation.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "Production v2.3 memory map (96 KiB: PUF-A + PUF-C).", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "Chunked framing protocol (V2) with IEEE CRC32.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "15-point automated static & dynamic linker safety gate.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "Hardware tests for PING, INFO, READ_ALL, and deep sleep.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "Automated acquisition runners & statistical analysis tool.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN, space_after=6)
    add_bullet(tf, "Real hardware pilot data collection & validation on `device_01`.", bold_prefix="✓", pt_size=10.5, color=C_ACCENT_GREEN)

    # Right: Upcoming Milestones
    add_card(s15, Inches(6.8), Inches(1.6), Inches(5.7), Inches(5.0))
    tb_r15 = s15.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.1), Inches(4.5))
    tf = tb_r15.text_frame
    tf.word_wrap = True
    add_bullet(tf, "Upcoming Milestones (Phase 2 Roadmap)", bold_prefix="Next Steps:", pt_size=13, color=C_PRIMARY, space_after=12)
    add_bullet(tf, "Scale deep-sleep acquisition: $N = 50 \\rightarrow 100 \\rightarrow 500 \\rightarrow 1000$ readings on `device_01`.", bold_prefix="1. Large-Scale Scaling:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Acquire identical datasets across `device_02`, `device_03`, etc. to measure inter-device Hamming distance (target: ~50%).", bold_prefix="2. Multi-Device Uniqueness:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Extract highly stable bits ($p_{flip} < 10^{-3}$) to create enrollment masks.", bold_prefix="3. Stable Bit Selection:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Implement BCH/Reed-Solomon Error Correcting Codes (ECC) with helper data generation.", bold_prefix="4. Fuzzy Extractor Design:", pt_size=10.5, space_after=8)
    add_bullet(tf, "Build challenge-response protocol for secure hardware key provisioning.", bold_prefix="5. Authentication Engine:", pt_size=10.5)

    # =========================================================================
    # SLIDE 16: Final Technical Conclusion (Dark Theme)
    # =========================================================================
    slide16 = prs.slides.add_slide(prs.slide_layouts[6])
    bg16 = slide16.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg16.fill.solid()
    bg16.fill.fore_color.rgb = C_DARK_BG
    bg16.line.fill.background()
    
    t_box16 = slide16.shapes.add_textbox(Inches(1.2), Inches(1.0), Inches(10.9), Inches(1.2))
    tf16 = t_box16.text_frame
    tf16.word_wrap = True
    p = tf16.paragraphs[0]
    p.text = "PROJECT SUMMARY & TECHNICAL CONCLUSION"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_PRIMARY_LIGHT
    p.space_after = Pt(4)
    p = tf16.add_paragraph()
    p.text = "Key Takeaways from the Physical PUF Implementation"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = C_TEXT_WHITE
    
    # 3 Summary Cards
    w = Inches(3.45)
    h = Inches(4.3)
    
    conclusions = [
        ("From Theory to Silicon", [
            "Overcame commercial RTOS/heap memory ownership conflicts on ESP32.",
            "Established a reliable, dual-tier memory reservation architecture.",
            "Validated physical acquisition on real hardware with zero heap corruption.",
        ]),
        ("Validated v2.3 Architecture", [
            "96 KiB (786,432 bits) extracted from runtime-isolated DRAM regions (A+C).",
            "Conservative design prioritized physical stability over unsafe IRAM carve-outs.",
            "Framed UART transport with IEEE CRC32 guarantees 100% data integrity.",
        ]),
        ("Clear Path to Authentication", [
            "Characterized baseline stability (~80.8% fully stable bits, ~5.8% mean HD).",
            "Deep sleep established as the primary physical PUF excitation mode.",
            "Platform is fully prepared for large-sample collection and fuzzy extractor design.",
        ]),
    ]
    
    for idx, (head, points) in enumerate(conclusions):
        x = Inches(1.2) + idx * Inches(3.75)
        add_card(slide16, x, Inches(2.3), w, h, bg_color=C_DARK_CARD, border_color=RGBColor(51, 65, 85))
        tb = slide16.shapes.add_textbox(x + Inches(0.2), Inches(2.5), w - Inches(0.4), h - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        add_bullet(tf, head, pt_size=13, color=C_PRIMARY_LIGHT, space_after=12)
        for pt in points:
            add_bullet(tf, pt, bold_prefix="•", pt_size=10.5, color=RGBColor(226, 232, 240), space_after=8)
            
    prs.save(str(output_path))
    print(f"[SUCCESS] Presentation generated: {output_path}")


if __name__ == "__main__":
    out_file = Path("ESP32_SRAM_PUF_Progress_Report.pptx")
    build_presentation(out_file)
