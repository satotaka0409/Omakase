#!/usr/bin/env python3
"""
Record path: wire-connected schematic (no local-label net stitching).
Global labels kept only for sheet-level nets: DAC_VOUT, ±15V_REC, ±18V, SPI, BIAS_INJ.
"""
from __future__ import annotations

import math
import re
import shutil
import uuid
from pathlib import Path

SCH = Path(r"C:\proj\Omakase\circuit\Omakase\Omakase.kicad_sch")
BAK = Path(r"C:\proj\Omakase\circuit\Omakase\Omakase.kicad_sch.bak_before_rec")
LIB = Path(r"C:\Users\satot\AppData\Local\Programs\KiCad\10.0\share\kicad\symbols")
GRID = 1.27


def uid() -> str:
    return str(uuid.uuid4())


def fmt(n: float) -> str:
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def g(n: float) -> float:
    return round(round(n / GRID) * GRID, 2)


def abs_pin(at, local, ang=0):
    """Symbol local (x right, y up) -> sheet (x right, y down)."""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    lx, ly = local
    rx = lx * c - ly * s
    ry = lx * s + ly * c
    return round(at[0] + rx, 2), round(at[1] - ry, 2)


def P(at, local, ang=0):
    return abs_pin(at, local, ang)


def extract_symbol(path: Path, name: str) -> str:
    t = path.read_text(encoding="utf-8")
    start = t.find(f'(symbol "{name}"')
    if start < 0:
        raise RuntimeError(name)
    if start and t[start - 1] == "\t":
        start -= 1
    d = 0
    j = start
    while j < len(t):
        if t[j] == "(":
            d += 1
        elif t[j] == ")":
            d -= 1
            if d == 0:
                j += 1
                if j < len(t) and t[j] == "\n":
                    j += 1
                b = t[start:j]
                return b if b.startswith("\t") else "\t" + b
        j += 1
    raise RuntimeError("unclosed")


def ensure_libs(sch: str) -> str:
    needed = [
        ("Potentiometer_Digital:AD5290", "Potentiometer_Digital.kicad_sym", "AD5290"),
        ("Device:Q_NPN", "Device.kicad_sym", "Q_NPN"),
        ("Device:Q_PNP", "Device.kicad_sym", "Q_PNP"),
    ]
    m = re.search(r"\t\(lib_symbols\n", sch)
    start = m.start()
    d = 0
    j = start
    while j < len(sch):
        if sch[j] == "(":
            d += 1
        elif sch[j] == ")":
            d -= 1
            if d == 0:
                ins = j
                break
        j += 1
    existing = set(re.findall(r'\(symbol "([^"]+)"', sch[start:ins]))
    extras = []
    for lib_id, fname, short in needed:
        if lib_id in existing:
            continue
        b = extract_symbol(LIB / fname, short)
        b = b.replace(f'(symbol "{short}"\n', f'(symbol "{lib_id}"\n', 1)
        extras.append(b if b.endswith("\n") else b + "\n")
        print("embed", lib_id)
    return sch[:ins] + "".join(extras) + sch[ins:] if extras else sch


def text(p, s, size=1.27):
    x, y = p
    esc = s.replace("\\", "\\\\").replace('"', '\\"')
    return (
        f'\t(text "{esc}"\n\t\t(exclude_from_sim no)\n\t\t(at {fmt(x)} {fmt(y)} 0)\n'
        f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size} {size})\n\t\t\t)\n\t\t)\n"
        f'\t\t(uuid "{uid()}")\n\t)\n'
    )


def glabel(p, name, ang=0, shape="line"):
    x, y = p
    return (
        f'\t(global_label "{name}"\n\t\t(shape {shape})\n'
        f"\t\t(at {fmt(x)} {fmt(y)} {ang})\n\t\t(fields_autoplaced yes)\n"
        f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n"
        f"\t\t\t(justify {'right' if ang == 180 else 'left'})\n\t\t)\n"
        f'\t\t(uuid "{uid()}")\n'
        f'\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}"\n'
        f"\t\t\t(at {fmt(x)} {fmt(y)} 0)\n"
        f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n"
        f"\t\t\t\t(hide yes)\n\t\t\t)\n\t\t)\n\t)\n"
    )


def wire(a, b):
    if a == b:
        return ""
    return (
        "\t(wire\n\t\t(pts\n"
        f"\t\t\t(xy {fmt(a[0])} {fmt(a[1])}) (xy {fmt(b[0])} {fmt(b[1])})\n"
        "\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n"
        f'\t\t(uuid "{uid()}")\n\t)\n'
    )


def junction(p):
    return (
        f"\t(junction\n\t\t(at {fmt(p[0])} {fmt(p[1])})\n\t\t(diameter 0)\n"
        f'\t\t(color 0 0 0 0)\n\t\t(uuid "{uid()}")\n\t)\n'
    )


def wpath(*pts):
    out = []
    for a, b in zip(pts, pts[1:]):
        out.append(wire(a, b))
    return out


def manhattan(a, b, via_y=None, via_x=None):
    """Orthogonal route a->b. Prefer via_y (horizontal then vertical) or via_x."""
    if a[0] == b[0] or a[1] == b[1]:
        return wpath(a, b)
    if via_y is not None:
        mid1 = (a[0], via_y)
        mid2 = (b[0], via_y)
        return wpath(a, mid1, mid2, b)
    if via_x is not None:
        mid1 = (via_x, a[1])
        mid2 = (via_x, b[1])
        return wpath(a, mid1, mid2, b)
    # default: horizontal first then vertical
    mid = (b[0], a[1])
    return wpath(a, mid, b)


PINS = {
    "Device:R": ["1", "2"],
    "Device:R_Variable": ["1", "2"],
    "Device:C": ["1", "2"],
    "Device:C_Small": ["1", "2"],
    "Device:D_Small": ["1", "2"],
    "Device:Q_NPN": ["1", "2", "3"],
    "Device:Q_PNP": ["1", "2", "3"],
    "power:GND": ["1"],
    "Connector_Generic:Conn_01x02": ["1", "2"],
    "Amplifier_Operational:NE5532": ["1", "2", "3", "4", "5", "6", "7", "8"],
    "Regulator_Linear:LM317L_SOT-89": ["1", "2", "3"],
    "Regulator_Linear:LM337_SOT223": ["1", "2", "3"],
    "Potentiometer_Digital:AD5290": [str(i) for i in range(1, 11)],
}


def sym(lib_id, ref, value, at, ang=0, unit=1):
    x, y = at
    pins = "".join(f'\t\t(pin "{p}"\n\t\t\t(uuid "{uid()}")\n\t\t)\n' for p in PINS.get(lib_id, []))
    return f"""\t(symbol
\t\t(lib_id "{lib_id}")
\t\t(at {fmt(x)} {fmt(y)} {ang})
\t\t(unit {unit})
\t\t(body_style 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(dnp no)
\t\t(fields_autoplaced yes)
\t\t(uuid "{uid()}")
\t\t(property "Reference" "{ref}"
\t\t\t(at {fmt(x + 3.81)} {fmt(y - 3.81)} 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t\t(justify left)
\t\t\t)
\t\t)
\t\t(property "Value" "{value}"
\t\t\t(at {fmt(x + 3.81)} {fmt(y - 1.27)} 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t\t(justify left)
\t\t\t)
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at {fmt(x)} {fmt(y)} 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at {fmt(x)} {fmt(y)} 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
\t\t(property "Description" ""
\t\t\t(at {fmt(x)} {fmt(y)} 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
{pins}\t\t(instances
\t\t\t(project "Omakase"
\t\t\t\t(path "/71885d2f-6132-478e-bec7-4d8c18a5cf57"
\t\t\t\t\t(reference "{ref}")
\t\t\t\t\t(unit {unit})
\t\t\t\t)
\t\t\t)
\t\t)
\t)
"""


R0 = {"1": (0, 3.81), "2": (0, -3.81)}
C0 = {"1": (0, 3.81), "2": (0, -3.81)}
CS = {"1": (0, 2.54), "2": (0, -2.54)}
DS = {"K": (2.54, 0), "A": (-2.54, 0)}
NE = {"+": (-7.62, 2.54), "-": (-7.62, -2.54), "out": (7.62, 0)}
NEC = {"V+": (-2.54, 7.62), "V-": (-2.54, -7.62)}
AD = {
    "A": (10.16, 5.08), "B": (10.16, -5.08), "W": (10.16, 0),
    "VSS": (2.54, -12.7), "GND": (-2.54, -12.7), "VDD": (0, 10.16),
    "CS": (-10.16, -5.08), "CLK": (-10.16, 0), "SDI": (-10.16, 5.08), "SDO": (-10.16, 2.54),
}
QN = {"B": (-5.08, 0), "C": (2.54, 5.08), "E": (2.54, -5.08)}
QP = {"B": (-5.08, 0), "C": (2.54, 5.08), "E": (2.54, -5.08)}
CONN = {"1": (-5.08, 0), "2": (-5.08, -2.54)}
LM317 = {"ADJ": (0, -7.62), "VO": (7.62, 0), "VI": (-7.62, 0)}
LM337 = {"ADJ": (0, 7.62), "VI": (-7.62, 0), "VO": (7.62, 0)}
GND_PIN = {"1": (0, 0)}


def channel(ox, oy, ch, pref):
    items = [text((ox, oy - g(12.7)), f"REC {ch}  Diff->AD5290->EQ(3180/120)->I-drive  [wired]", 1.27)]

    # --- placements (spread so pins never coincide) ---
    cin_p = (ox + g(25.4), oy)
    cin_n = (ox + g(25.4), oy + g(12.7))
    rb_p = (ox + g(40.64), oy - g(12.7))
    rb_n = (ox + g(40.64), oy + g(25.4))
    gnd1 = (ox + g(40.64), oy + g(38.1))
    rin_p = (ox + g(53.34), oy)
    rin_n = (ox + g(53.34), oy + g(12.7))
    u_diff = (ox + g(76.2), oy + g(6.35))
    rfg = (ox + g(76.2), oy - g(12.7))
    rg = (ox + g(63.5), oy + g(25.4))
    rser = (ox + g(99.06), oy + g(6.35))
    u_vol = (ox + g(127.0), oy + g(6.35))
    rs = (ox + g(157.48), oy + g(6.35))
    u_eq = (ox + g(185.42), oy + g(6.35))
    rp = (ox + g(172.72), oy + g(25.4))
    ceq = (ox + g(198.12), oy + g(25.4))
    rf = (ox + g(185.42), oy - g(12.7))
    gnd2 = (ox + g(172.72), oy + g(40.64))
    rin_i = (ox + g(210.82), oy + g(6.35))
    u_drv = (ox + g(238.76), oy + g(6.35))
    rf_i = (ox + g(238.76), oy - g(15.24))
    rbase = (ox + g(254.0), oy + g(6.35))
    qn = (ox + g(274.32), oy - g(6.35))
    qp = (ox + g(274.32), oy + g(19.05))
    ren = (ox + g(287.02), oy - g(6.35))
    rep = (ox + g(287.02), oy + g(19.05))
    cout = (ox + g(309.88), oy + g(6.35))
    jh = (ox + g(348.0), oy + g(6.35))
    sense = (ox + g(330.2), oy + g(25.4))
    gnd3 = (ox + g(330.2), oy + g(40.64))

    items += [
        glabel((ox, oy), f"DAC_VOUT{ch}+", 0, "input"),
        glabel((ox, oy + g(12.7)), f"DAC_VOUT{ch}-", 0, "input"),
        sym("Device:C", f"C{pref}1", "10u", cin_p, 90),
        sym("Device:C", f"C{pref}2", "10u", cin_n, 90),
        sym("Device:R", f"R{pref}1", "100K", rb_p, 90),
        sym("Device:R", f"R{pref}2", "100K", rb_n, 90),
        sym("power:GND", f"#PWR{pref}1", "GND", gnd1),
        sym("Device:R", f"R{pref}3", "10K", rin_p, 90),
        sym("Device:R", f"R{pref}4", "10K", rin_n, 90),
        sym("Amplifier_Operational:NE5532", f"U{pref}1", "NE5532", u_diff, 0, 1),
        sym("Device:R", f"R{pref}5", "10K", rfg, 90),
        sym("Device:R", f"R{pref}6", "10K", rg, 90),
        sym("Device:R", f"R{pref}7", "100", rser, 90),
        sym("Potentiometer_Digital:AD5290", f"U{pref}2", "AD5290", u_vol),
        sym("Device:R", f"R{pref}8", "12.4K", rs, 90),
        sym("Amplifier_Operational:NE5532", f"U{pref}3", "NE5532", u_eq, 0, 1),
        sym("Device:R", f"R{pref}9", "316K", rp, 90),
        sym("Device:C", f"C{pref}3", "0.01u", ceq, 90),
        sym("Device:R", f"R{pref}10", "12.4K", rf, 90),
        sym("power:GND", f"#PWR{pref}2", "GND", gnd2),
        sym("Device:R", f"R{pref}11", "10K", rin_i, 90),
        sym("Amplifier_Operational:NE5532", f"U{pref}4", "NE5532", u_drv, 0, 1),
        sym("Device:R", f"R{pref}12", "1K", rf_i, 90),
        sym("Device:R", f"R{pref}13", "22", rbase, 90),
        sym("Device:Q_NPN", f"Q{pref}1", "2SC1815", qn, 180),
        sym("Device:Q_PNP", f"Q{pref}2", "2SA1015", qp, 0),
        sym("Device:R", f"R{pref}14", "10", ren, 90),
        sym("Device:R", f"R{pref}15", "10", rep, 90),
        sym("Device:C", f"C{pref}4", "47u", cout, 90),
        sym("Device:R", f"R{pref}16", "100", sense, 90),
        sym("Connector_Generic:Conn_01x02", f"J{pref}1", f"REC_{ch}", jh),
        sym("power:GND", f"#PWR{pref}3", "GND", gnd3),
        text((ox + g(309.88), oy - g(12.7)), "BIAS_INJ later", 1.0),
    ]

    # pin endpoints
    dac_p = (ox, oy)
    dac_n = (ox, oy + g(12.7))
    cin_p_L, cin_p_R = P(cin_p, R0["1"], 90), P(cin_p, R0["2"], 90)
    cin_n_L, cin_n_R = P(cin_n, R0["1"], 90), P(cin_n, R0["2"], 90)
    rb_p_L, rb_p_R = P(rb_p, R0["1"], 90), P(rb_p, R0["2"], 90)
    rb_n_L, rb_n_R = P(rb_n, R0["1"], 90), P(rb_n, R0["2"], 90)
    rin_p_L, rin_p_R = P(rin_p, R0["1"], 90), P(rin_p, R0["2"], 90)
    rin_n_L, rin_n_R = P(rin_n, R0["1"], 90), P(rin_n, R0["2"], 90)
    ud_p, ud_m, ud_o = P(u_diff, NE["+"]), P(u_diff, NE["-"]), P(u_diff, NE["out"])
    rfg_L, rfg_R = P(rfg, R0["1"], 90), P(rfg, R0["2"], 90)
    rg_L, rg_R = P(rg, R0["1"], 90), P(rg, R0["2"], 90)
    rser_L, rser_R = P(rser, R0["1"], 90), P(rser, R0["2"], 90)
    ad_a, ad_b, ad_w = P(u_vol, AD["A"]), P(u_vol, AD["B"]), P(u_vol, AD["W"])
    ad_gnd = P(u_vol, AD["GND"])
    rs_L, rs_R = P(rs, R0["1"], 90), P(rs, R0["2"], 90)
    ue_p, ue_m, ue_o = P(u_eq, NE["+"]), P(u_eq, NE["-"]), P(u_eq, NE["out"])
    rp_L, rp_R = P(rp, R0["1"], 90), P(rp, R0["2"], 90)
    ceq_L, ceq_R = P(ceq, C0["1"], 90), P(ceq, C0["2"], 90)
    rf_L, rf_R = P(rf, R0["1"], 90), P(rf, R0["2"], 90)
    rini_L, rini_R = P(rin_i, R0["1"], 90), P(rin_i, R0["2"], 90)
    udrv_p, udrv_m, udrv_o = P(u_drv, NE["+"]), P(u_drv, NE["-"]), P(u_drv, NE["out"])
    rfi_L, rfi_R = P(rf_i, R0["1"], 90), P(rf_i, R0["2"], 90)
    rb_L, rb_R = P(rbase, R0["1"], 90), P(rbase, R0["2"], 90)
    qn_b, qn_c, qn_e = P(qn, QN["B"], 180), P(qn, QN["C"], 180), P(qn, QN["E"], 180)
    qp_b, qp_c, qp_e = P(qp, QP["B"], 0), P(qp, QP["C"], 0), P(qp, QP["E"], 0)
    ren_L, ren_R = P(ren, R0["1"], 90), P(ren, R0["2"], 90)
    rep_L, rep_R = P(rep, R0["1"], 90), P(rep, R0["2"], 90)
    cout_L, cout_R = P(cout, C0["1"], 90), P(cout, C0["2"], 90)
    jh1, jh2 = P(jh, CONN["1"]), P(jh, CONN["2"])
    sense_L, sense_R = P(sense, R0["1"], 90), P(sense, R0["2"], 90)

    # --- DAC -> coupling ---
    items += wpath(dac_p, cin_p_L)
    items += wpath(dac_n, cin_n_L)

    # --- AC+ node: cin_p_R, rb_p pin2 (AC), rin_p_L ---
    j_acp = cin_p_R
    items.append(junction(j_acp))
    items += manhattan(j_acp, rb_p_R, via_x=j_acp[0])
    items.append(junction(rb_p_R))
    items += wpath(j_acp, rin_p_L)
    items.append(junction(rin_p_L))
    # GND for rb_p: leave pin horizontally then down (never vertical through other pins)
    items += wpath(rb_p_L, (rb_p_L[0] - g(5.08), rb_p_L[1]), (rb_p_L[0] - g(5.08), gnd1[1]), gnd1)
    items.append(junction(gnd1))

    # --- AC- node: cin_n_R, rb_n pin1 (AC), rin_n_L ---
    j_acn = cin_n_R
    items.append(junction(j_acn))
    items += manhattan(j_acn, rb_n_L, via_x=j_acn[0])
    items.append(junction(rb_n_L))
    items += wpath(j_acn, rin_n_L)
    items.append(junction(rin_n_L))
    # GND for rb_n: leave right pin horizontally then down
    items += wpath(rb_n_R, (rb_n_R[0] + g(5.08), rb_n_R[1]), (rb_n_R[0] + g(5.08), gnd1[1]), gnd1)
    items.append(junction(gnd1))

    # --- Rin to opamp +/- (stay on pin Y; never run vertical on input pin X) ---
    items += wpath(rin_p_R, (ud_p[0], rin_p_R[1]), ud_p)
    items += wpath(rin_n_R, (ud_m[0], rin_n_R[1]), ud_m)

    # --- feedback rfg: out <-> -  (route left of body, not on input column) ---
    items += wpath(ud_o, (ud_o[0], rfg[1]), rfg_L)
    items.append(junction(ud_o))
    # from rfg right down/around to - pin: go below then into pin
    fb_y = ud_m[1]
    items += wpath(rfg_R, (rfg_R[0], fb_y), (ud_m[0] - g(2.54), fb_y), (ud_m[0] - g(2.54), ud_m[1]), ud_m)
    items.append(junction(ud_m))

    # rg: + to GND — leave + pin horizontally first, then down (offset X)
    off_x = ud_p[0] - g(5.08)
    items += wpath(ud_p, (off_x, ud_p[1]), (off_x, rg[1]), rg_L)
    items.append(junction(ud_p))
    items += manhattan(rg_R, gnd1, via_y=gnd1[1])
    items.append(junction(gnd1))

    # --- series to digipot A ---
    items += wpath(ud_o, rser_L)
    items.append(junction(ud_o))
    items += wpath(rser_R, ad_a)

    # --- digipot B/GND/W ---
    items += manhattan(ad_b, gnd1, via_y=gnd1[1])
    items.append(junction(gnd1))
    items += manhattan(ad_gnd, gnd1, via_y=gnd1[1])
    items.append(junction(gnd1))

    # power/SPI globals on digipot
    items.append(glabel(P(u_vol, AD["VDD"]), "+15V_REC", 270, "input"))
    items.append(glabel(P(u_vol, AD["VSS"]), "-15V_REC", 90, "input"))
    items.append(glabel(P(u_vol, AD["CS"]), f"REC_VOL_{ch}_CS", 180, "input"))
    items.append(glabel(P(u_vol, AD["CLK"]), f"REC_VOL_{ch}_CLK", 180, "input"))
    items.append(glabel(P(u_vol, AD["SDI"]), f"REC_VOL_{ch}_SDI", 180, "input"))
    items.append(glabel(P(u_vol, AD["SDO"]), f"REC_VOL_{ch}_SDO", 180, "output"))

    # --- W -> Rs -> EQ inverting node ---
    items += wpath(ad_w, rs_L)
    j_em = ue_m
    # EM bus left of - pin; +→GND uses a different X so verticals never share a column
    em_bus = (ue_m[0] - g(5.08), ue_m[1])
    items += wpath(rs_R, (rs_R[0], em_bus[1]), em_bus, j_em)
    items.append(junction(j_em))
    items.append(junction(em_bus))
    items += wpath(em_bus, (em_bus[0], rp_L[1]), rp_L)
    items.append(junction(em_bus))
    items += wpath(em_bus, (em_bus[0], ceq_L[1]), ceq_L)
    items.append(junction(em_bus))
    items += manhattan(rp_R, gnd2, via_y=gnd2[1])
    items.append(junction(gnd2))
    items += manhattan(ceq_R, gnd2, via_y=gnd2[1])
    items.append(junction(gnd2))
    # + → GND on column further left (not em_bus X)
    eq_gnd_x = ue_p[0] - g(10.16)
    items += wpath(ue_p, (eq_gnd_x, ue_p[1]), (eq_gnd_x, gnd2[1]), gnd2)
    items.append(junction(gnd2))
    # Rf: out <-> EM
    items += wpath(ue_o, (ue_o[0], rf[1]), rf_L)
    items.append(junction(ue_o))
    items += wpath(rf_R, (rf_R[0], em_bus[1]), em_bus)
    items.append(junction(em_bus))

    # --- EQ out -> Rin_i -> driver - ---
    items += wpath(ue_o, rini_L)
    items.append(junction(ue_o))
    j_im = udrv_m
    im_bus = (udrv_m[0] - g(5.08), udrv_m[1])
    items += wpath(rini_R, (rini_R[0], im_bus[1]), im_bus, j_im)
    items.append(junction(j_im))
    items.append(junction(im_bus))
    drv_gnd_x = udrv_p[0] - g(10.16)
    items += wpath(udrv_p, (drv_gnd_x, udrv_p[1]), (drv_gnd_x, gnd2[1]), gnd2)
    items.append(junction(gnd2))

    # --- driver out -> rbase -> bases ---
    items += wpath(udrv_o, rb_L)
    items += wpath(rb_R, qn_b)
    items.append(junction(qn_b))
    items += manhattan(qn_b, qp_b, via_x=qn_b[0])
    items.append(junction(qp_b))

    # collectors to rails (global)
    items.append(glabel(qn_c, "+15V_REC", 270, "input"))
    items.append(glabel(qp_c, "-15V_REC", 90, "input"))

    # emitters -> Re -> PP node
    items += wpath(qn_e, ren_L)
    items += wpath(qp_e, rep_L)
    j_pp = cout_L
    items += manhattan(ren_R, j_pp, via_y=j_pp[1])
    items.append(junction(j_pp))
    items += manhattan(rep_R, j_pp, via_y=j_pp[1])
    items.append(junction(j_pp))

    # cout -> bias/head hot
    j_hot = cout_R
    items += wpath(j_hot, jh1)
    items.append(junction(j_hot))
    items.append(glabel(j_hot, f"BIAS_INJ_{ch}", 0, "bidirectional"))

    # cold / sense / feedback
    j_cold = jh2
    items.append(junction(j_cold))
    items += manhattan(j_cold, sense_L, via_y=sense_L[1])
    items.append(junction(sense_L))
    items += manhattan(sense_R, gnd3, via_y=gnd3[1])
    items.append(junction(gnd3))
    # Rf_i: cold <-> IM (join at im_bus, not vertical through + pin)
    items += manhattan(rfi_L, j_cold, via_y=j_cold[1])
    items.append(junction(j_cold))
    items += wpath(rfi_R, (rfi_R[0], im_bus[1]), im_bus)
    items.append(junction(im_bus))

    # --- power units + bypass (wired) ---
    for i, uref in enumerate([f"U{pref}1", f"U{pref}3", f"U{pref}4"]):
        at = (ox + g(20.32) + i * g(35.56), oy + g(55.88))
        items.append(sym("Amplifier_Operational:NE5532", uref, "NE5532", at, 0, 3))
        vp = P(at, NEC["V+"])
        vm = P(at, NEC["V-"])
        items.append(glabel(vp, "+15V_REC", 0, "input"))
        items.append(glabel(vm, "-15V_REC", 0, "input"))
        bp = (at[0] + g(15.24), at[1] - g(5.08))
        bn = (at[0] + g(15.24), at[1] + g(5.08))
        bg = (at[0] + g(15.24), at[1])
        items.append(sym("Device:C_Small", f"C{pref}{20 + i * 2}", "0.1u", bp, 0))
        items.append(sym("Device:C_Small", f"C{pref}{21 + i * 2}", "0.1u", bn, 0))
        items.append(sym("power:GND", f"#PWR{pref}b{i}", "GND", bg))
        bp1, bp2 = P(bp, CS["1"]), P(bp, CS["2"])
        bn1, bn2 = P(bn, CS["1"]), P(bn, CS["2"])
        items += wpath(vp, bp1)
        items.append(junction(vp))
        items += wpath(bp2, bg)
        items.append(junction(bg))
        items += wpath(bg, bn1)
        items.append(junction(bg))
        items += wpath(bn2, vm)
        items.append(junction(vm))

    # unused B: follower
    for uref, atx in [
        (f"U{pref}1", ox + g(114.3)),
        (f"U{pref}3", ox + g(160.02)),
        (f"U{pref}4", ox + g(205.74)),
    ]:
        at = (atx, oy + g(55.88))
        items.append(sym("Amplifier_Operational:NE5532", uref, "NE5532", at, 0, 2))
        bp, bm, bo = P(at, NE["+"]), P(at, NE["-"]), P(at, NE["out"])
        items += manhattan(bp, gnd2, via_y=gnd2[1])
        items.append(junction(gnd2))
        items += wpath(bm, bo)

    # filter empty strings
    return [x for x in items if x]


def psu(ox, oy):
    items = [text((ox, oy - g(10.16)), "REC PSU  +15V_REC / -15V_REC  (independent)", 1.27)]
    u_p = (ox + g(45.72), oy)
    u_n = (ox + g(45.72), oy + g(45.72))
    r21 = (ox + g(60.96), oy + g(13.97))
    r22 = (ox + g(45.72), oy + g(24.13))
    r23 = (ox + g(60.96), oy + g(31.75))
    r24 = (ox + g(45.72), oy + g(40.64))
    c25 = (ox + g(17.78), oy)
    c26 = (ox + g(88.9), oy + g(13.97))
    c27 = (ox + g(101.6), oy)
    c28 = (ox + g(17.78), oy + g(45.72))
    c29 = (ox + g(88.9), oy + g(31.75))
    c30 = (ox + g(101.6), oy + g(45.72))
    d3 = (ox + g(72.39), oy)
    d4 = (ox + g(72.39), oy + g(45.72))
    gnd = (ox + g(33.02), oy + g(34.29))
    g_out_p = (ox + g(116.84), oy)
    g_out_n = (ox + g(116.84), oy + g(45.72))
    g_in_p = (ox, oy)
    g_in_n = (ox, oy + g(45.72))

    items += [
        glabel(g_in_p, "+18V", 0, "input"),
        glabel(g_in_n, "-18V", 0, "input"),
        glabel(g_out_p, "+15V_REC", 0, "output"),
        glabel(g_out_n, "-15V_REC", 0, "output"),
        sym("Device:C", "C25", "4.7u", c25, 0),
        sym("Regulator_Linear:LM317L_SOT-89", "U6", "LM317L", u_p),
        sym("Device:R", "R21", "240", r21, 90),
        sym("Device:R_Variable", "R22", "3.3K", r22),
        sym("Device:D_Small", "D3", "1N4002", d3, 180),
        sym("Device:C", "C26", "10u", c26, 0),
        sym("Device:C_Small", "C27", "0.1u", c27, 0),
        sym("Device:C", "C28", "4.7u", c28, 0),
        sym("Regulator_Linear:LM337_SOT223", "U7", "LM337", u_n),
        sym("Device:R", "R23", "240", r23, 90),
        sym("Device:R_Variable", "R24", "3.3K", r24),
        sym("Device:D_Small", "D4", "1N4002", d4, 0),
        sym("Device:C", "C29", "10u", c29, 0),
        sym("Device:C_Small", "C30", "0.1u", c30, 0),
        sym("power:GND", "#PWR20", "GND", gnd),
    ]

    vi_p, vo_p, adj_p = P(u_p, LM317["VI"]), P(u_p, LM317["VO"]), P(u_p, LM317["ADJ"])
    vi_n, vo_n, adj_n = P(u_n, LM337["VI"]), P(u_n, LM337["VO"]), P(u_n, LM337["ADJ"])
    r21_L, r21_R = P(r21, R0["1"], 90), P(r21, R0["2"], 90)
    r22_1, r22_2 = P(r22, R0["1"]), P(r22, R0["2"])
    r23_L, r23_R = P(r23, R0["1"], 90), P(r23, R0["2"], 90)
    r24_1, r24_2 = P(r24, R0["1"]), P(r24, R0["2"])
    c25_1, c25_2 = P(c25, C0["1"]), P(c25, C0["2"])
    c26_1, c26_2 = P(c26, C0["1"]), P(c26, C0["2"])
    c27_1, c27_2 = P(c27, CS["1"]), P(c27, CS["2"])
    c28_1, c28_2 = P(c28, C0["1"]), P(c28, C0["2"])
    c29_1, c29_2 = P(c29, C0["1"]), P(c29, C0["2"])
    c30_1, c30_2 = P(c30, CS["1"]), P(c30, CS["2"])
    d3_k, d3_a = P(d3, DS["K"], 180), P(d3, DS["A"], 180)
    d4_a, d4_k = P(d4, DS["A"]), P(d4, DS["K"])

    # +18V in
    items += wpath(g_in_p, vi_p)
    items.append(junction(vi_p))
    items += manhattan(c25_1, vi_p, via_y=vi_p[1])
    items.append(junction(vi_p))
    items += manhattan(c25_2, gnd, via_y=gnd[1])
    items.append(junction(gnd))

    # +15V out rail
    items += wpath(vo_p, g_out_p)
    items.append(junction(vo_p))
    items += manhattan(r21_L, vo_p, via_y=vo_p[1])
    items.append(junction(vo_p))
    items += manhattan(c26_1, vo_p, via_y=c26_1[1])
    items.append(junction(c26_1))
    items += wpath(c26_1, c27_1) if False else manhattan(c27_1, vo_p, via_y=vo_p[1])
    items.append(junction(vo_p))
    items += manhattan(c26_2, gnd, via_y=gnd[1])
    items.append(junction(gnd))
    items += manhattan(c27_2, gnd, via_y=gnd[1])
    items.append(junction(gnd))
    # ADJ
    items += manhattan(adj_p, r21_R, via_y=adj_p[1])
    items.append(junction(adj_p))
    items += manhattan(adj_p, r22_1, via_x=adj_p[0])
    items.append(junction(adj_p))
    items += manhattan(r22_2, gnd, via_y=gnd[1])
    items.append(junction(gnd))
    # diode across (both to +15 for placeholder presence — wire A and K to vo)
    items += manhattan(d3_k, vo_p, via_y=vo_p[1])
    items.append(junction(vo_p))
    items += manhattan(d3_a, vo_p, via_y=vo_p[1])
    items.append(junction(vo_p))

    # -18V in
    items += wpath(g_in_n, vi_n)
    items.append(junction(vi_n))
    items += manhattan(c28_2, vi_n, via_y=vi_n[1])
    items.append(junction(vi_n))
    items += manhattan(c28_1, gnd, via_y=gnd[1])
    items.append(junction(gnd))

    # -15V out
    items += wpath(vo_n, g_out_n)
    items.append(junction(vo_n))
    items += manhattan(r23_R, vo_n, via_y=vo_n[1])
    items.append(junction(vo_n))
    items += manhattan(c29_2, vo_n, via_y=c29_2[1])
    items.append(junction(c29_2))
    items += manhattan(c30_2, vo_n, via_y=vo_n[1])
    items.append(junction(vo_n))
    items += manhattan(c29_1, gnd, via_y=gnd[1])
    items.append(junction(gnd))
    items += manhattan(c30_1, gnd, via_y=gnd[1])
    items.append(junction(gnd))
    items += manhattan(adj_n, r23_L, via_y=adj_n[1])
    items.append(junction(adj_n))
    items += manhattan(adj_n, r24_1, via_x=adj_n[0])
    items.append(junction(adj_n))
    items += manhattan(r24_2, gnd, via_y=gnd[1])
    items.append(junction(gnd))
    items += manhattan(d4_a, vo_n, via_y=vo_n[1])
    items.append(junction(vo_n))
    items += manhattan(d4_k, vo_n, via_y=vo_n[1])
    items.append(junction(vo_n))

    return [x for x in items if x]


def strip_bad_vout_wire(sch: str) -> str:
    pat = re.compile(
        r"\t\(wire\n\t\t\(pts\n\t\t\t\(xy 210\.82 105\.41\) \(xy 210\.82 123\.19\)\n"
        r"\t\t\)\n\t\t\(stroke\n\t\t\t\(width 0\)\n\t\t\t\(type default\)\n\t\t\)\n"
        r"\t\t\(uuid \"[^\"]+\"\)\n\t\)\n"
    )
    sch2, n = pat.subn("", sch, count=1)
    print("stripped bad VOUTL+ wire", n)
    return sch2


def main():
    shutil.copy2(BAK, SCH)
    sch = SCH.read_text(encoding="utf-8")
    sch = re.sub(r'\(paper "[^"]+"\)', '(paper "A2")', sch, count=1)
    sch = ensure_libs(sch)
    sch = strip_bad_vout_wire(sch)

    m = re.search(r'\(lib_id "Audio:PCM3060"\)\s*\(at ([-\d.]+) ([-\d.]+)', sch)
    u2 = (float(m.group(1)), float(m.group(2)))

    Y0 = g(177.8)
    OX_PSU = g(7.62)
    OX_CH = g(127.0)

    items = [text((OX_PSU, Y0 - g(22.86)), "=== RECORD HEAD PATH (wired) ===", 2.0)]
    items += psu(OX_PSU, Y0)
    items += channel(OX_CH, Y0, "R", "R")
    items += channel(OX_CH, Y0 + g(114.3), "L", "L")

    for net, ly in [("DAC_VOUTR-", 2.54), ("DAC_VOUTR+", 5.08), ("DAC_VOUTL-", 10.16), ("DAC_VOUTL+", 12.7)]:
        pin = (round(u2[0] + 12.7, 2), round(u2[1] - ly, 2))
        lab = (round(u2[0] + g(38.1), 2), pin[1])
        items.append(wire(pin, lab))
        items.append(glabel(lab, net, 0, "output"))

    chunk = "".join(items)
    ins = sch.find("\t(sheet_instances")
    if ins < 0:
        ins = sch.find("\t(embedded_fonts")
    SCH.write_text(sch[:ins] + chunk + sch[ins:], encoding="utf-8")
    print("wrote OK", "U2", u2, "Y0", Y0)


if __name__ == "__main__":
    main()
