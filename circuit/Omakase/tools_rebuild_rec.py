#!/usr/bin/env python3
"""
Record path v4: KiCad Y-down pin math, 1.27mm grid, DAC stubs on real VOUT pins.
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
    # Prefer clean grid values
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def g(n: float) -> float:
    """Snap to 1.27mm grid."""
    return round(round(n / GRID) * GRID, 2)


def abs_pin(at, local, ang=0):
    """Symbol local (x right, y up) -> sheet (x right, y down)."""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    lx, ly = local
    rx = lx * c - ly * s
    ry = lx * s + ly * c
    return round(at[0] + rx, 2), round(at[1] - ry, 2)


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


def label(p, name, ang=0):
    x, y = p
    return (
        f'\t(label "{name}"\n\t\t(at {fmt(x)} {fmt(y)} {ang})\n'
        f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n"
        f"\t\t\t(justify {'right' if ang == 180 else 'left'} bottom)\n\t\t)\n"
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
    return (
        "\t(wire\n\t\t(pts\n"
        f"\t\t\t(xy {fmt(a[0])} {fmt(a[1])}) (xy {fmt(b[0])} {fmt(b[1])})\n"
        "\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n"
        f'\t\t(uuid "{uid()}")\n\t)\n'
    )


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


# Symbol locals (x right, y up) — from KiCad libs / AnalogCircuit usage
R0 = {"1": (0, 3.81), "2": (0, -3.81)}
C0 = {"1": (0, 3.81), "2": (0, -3.81)}
CS = {"1": (0, 2.54), "2": (0, -2.54)}  # Device:C_Small
DS = {"K": (2.54, 0), "A": (-2.54, 0)}  # Device:D_Small ang0: K right?
NE = {"+": (-7.62, 2.54), "-": (-7.62, -2.54), "out": (7.62, 0)}
NEC = {"V+": (-2.54, 7.62), "V-": (-2.54, -7.62)}
AD = {
    "A": (10.16, 5.08), "B": (10.16, -5.08), "W": (10.16, 0),
    "VSS": (2.54, -12.7), "GND": (-2.54, -12.7), "VDD": (0, 10.16),
    "CS": (-10.16, -5.08), "CLK": (-10.16, 0), "SDI": (-10.16, 5.08), "SDO": (-10.16, 2.54),
}
# Q_NPN/PNP: 1=C? Check — KiCad Device:Q_NPN pin1=E? Actually pin 1=collector in some; verify via ERC after
# Standard KiCad Q_NPN: pin1=C (top), pin2=B (left), pin3=E (bottom) — locals from lib:
QN = {"B": (-5.08, 0), "C": (2.54, 5.08), "E": (2.54, -5.08)}  # may need remap to pin numbers
QP = {"B": (-5.08, 0), "C": (2.54, 5.08), "E": (2.54, -5.08)}
D0 = {"A": (-3.81, 0), "K": (3.81, 0)}  # D_Small: pin1=K? will label both ends of net carefully
CONN = {"1": (-5.08, 0), "2": (-5.08, -2.54)}
LM317 = {"ADJ": (0, -7.62), "VO": (7.62, 0), "VI": (-7.62, 0)}
LM337 = {"ADJ": (0, 7.62), "VI": (-7.62, 0), "VO": (7.62, 0)}


def L(at, local, ang, net, label_ang=0):
    return label(abs_pin(at, local, ang), net, label_ang)


def G(at, local, ang, net, g_ang=0, shape="line"):
    return glabel(abs_pin(at, local, ang), net, g_ang, shape)


def channel(ox, oy, ch, pref):
    items = [text((ox, oy - g(12.7)), f"REC {ch}  Diff->AD5290->EQ(3180/120)->I-drive", 1.27)]
    P = pref

    cin_p, cin_n = (ox + g(25.4), oy), (ox + g(25.4), oy + g(12.7))
    rb_p, rb_n = (ox + g(40.64), oy - g(10.16)), (ox + g(40.64), oy + g(25.4))
    gnd = (ox + g(40.64), oy + g(38.1))
    u_diff = (ox + g(63.5), oy + g(6.35))
    rin_p, rin_n = (ox + g(48.26), oy), (ox + g(48.26), oy + g(12.7))
    rfg, rg = (ox + g(63.5), oy - g(12.7)), (ox + g(55.88), oy + g(25.4))
    rser = (ox + g(85.09), oy + g(6.35))
    u_vol = (ox + g(110.49), oy + g(6.35))
    rs = (ox + g(135.89), oy + g(6.35))
    u_eq = (ox + g(160.02), oy + g(6.35))
    rp, ceq = (ox + g(149.86), oy + g(25.4)), (ox + g(168.91), oy + g(25.4))
    rf = (ox + g(160.02), oy - g(12.7))
    gnd2 = (ox + g(149.86), oy + g(38.1))
    rin_i = (ox + g(180.34), oy + g(6.35))
    u_drv = (ox + g(205.74), oy + g(6.35))
    rf_i = (ox + g(205.74), oy - g(13.97))
    rbase = (ox + g(220.98), oy + g(6.35))
    qn, qp = (ox + g(241.3), oy - g(6.35)), (ox + g(241.3), oy + g(17.78))
    ren, rep = (ox + g(254.0), oy - g(6.35)), (ox + g(254.0), oy + g(17.78))
    cout = (ox + g(275.59), oy + g(6.35))
    jh = (ox + g(309.88), oy + g(6.35))
    sense = (ox + g(294.64), oy + g(25.4))
    gnd3 = (ox + g(294.64), oy + g(40.64))

    items += [
        glabel((ox, oy), f"DAC_VOUT{ch}+", 0, "input"),
        glabel((ox, oy + g(12.7)), f"DAC_VOUT{ch}-", 0, "input"),
        sym("Device:C", f"C{pref}1", "10u", cin_p, 90),
        sym("Device:C", f"C{pref}2", "10u", cin_n, 90),
        sym("Device:R", f"R{pref}1", "100K", rb_p, 90),
        sym("Device:R", f"R{pref}2", "100K", rb_n, 90),
        sym("power:GND", f"#PWR{pref}1", "GND", gnd),
        label(gnd, "GND"),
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
        label(gnd2, "GND"),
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
        sym("Connector_Generic:Conn_01x02", f"J{pref}", f"REC_{ch}", jh),
        sym("power:GND", f"#PWR{pref}3", "GND", gnd3),
        label(gnd3, "GND"),
        text((ox + g(284.48), oy - g(11.43)), "bias inject later (NC)", 1.0),
    ]

    n = {
        "dac_p": f"DAC_VOUT{ch}+",
        "dac_n": f"DAC_VOUT{ch}-",
        "ac_p": f"{P}_ACP",
        "ac_n": f"{P}_ACN",
        "diff_o": f"{P}_DIFF",
        "vol_o": f"{P}_VOL",
        "eq_o": f"{P}_EQ",
        "drv_o": f"{P}_DRV",
        "pp": f"{P}_PP",
        "cold": f"{P}_COLD",
        "gnd": "GND",
        "vp": "+15V_REC",
        "vm": "-15V_REC",
    }

    # C@90: pin1 left (DAC side), pin2 right (AC side) with corrected transform
    items += [
        wire((ox, oy), abs_pin(cin_p, R0["1"], 90)),
        wire((ox, oy + g(12.7)), abs_pin(cin_n, R0["1"], 90)),
        L(cin_p, R0["2"], 90, n["ac_p"]),
        L(cin_n, R0["2"], 90, n["ac_n"]),
        L(rb_p, R0["2"], 90, n["ac_p"]),
        L(rb_p, R0["1"], 90, n["gnd"]),
        L(rb_n, R0["1"], 90, n["ac_n"]),
        L(rb_n, R0["2"], 90, n["gnd"]),
        L(rin_p, R0["1"], 90, n["ac_p"]),
        L(rin_p, R0["2"], 90, f"{P}_DP"),
        L(rin_n, R0["1"], 90, n["ac_n"]),
        L(rin_n, R0["2"], 90, f"{P}_DM"),
        L(u_diff, NE["+"], 0, f"{P}_DP"),
        L(u_diff, NE["-"], 0, f"{P}_DM"),
        L(u_diff, NE["out"], 0, n["diff_o"]),
        L(rfg, R0["1"], 90, n["diff_o"]),
        L(rfg, R0["2"], 90, f"{P}_DM"),
        L(rg, R0["1"], 90, f"{P}_DP"),
        L(rg, R0["2"], 90, n["gnd"]),
        L(rser, R0["1"], 90, n["diff_o"]),
        L(rser, R0["2"], 90, f"{P}_VA"),
        L(u_vol, AD["A"], 0, f"{P}_VA"),
        L(u_vol, AD["B"], 0, n["gnd"]),
        L(u_vol, AD["W"], 0, n["vol_o"]),
        G(u_vol, AD["VDD"], 0, n["vp"], 270, "input"),
        G(u_vol, AD["VSS"], 0, n["vm"], 90, "input"),
        L(u_vol, AD["GND"], 0, n["gnd"]),
        G(u_vol, AD["CS"], 0, f"REC_VOL_{ch}_CS", 180, "input"),
        G(u_vol, AD["CLK"], 0, f"REC_VOL_{ch}_CLK", 180, "input"),
        G(u_vol, AD["SDI"], 0, f"REC_VOL_{ch}_SDI", 180, "input"),
        G(u_vol, AD["SDO"], 0, f"REC_VOL_{ch}_SDO", 180, "output"),
        L(rs, R0["1"], 90, n["vol_o"]),
        L(rs, R0["2"], 90, f"{P}_EM"),
        L(u_eq, NE["-"], 0, f"{P}_EM"),
        L(u_eq, NE["+"], 0, n["gnd"]),
        L(u_eq, NE["out"], 0, n["eq_o"]),
        L(rp, R0["1"], 90, f"{P}_EM"),
        L(rp, R0["2"], 90, n["gnd"]),
        L(ceq, C0["1"], 90, f"{P}_EM"),
        L(ceq, C0["2"], 90, n["gnd"]),
        L(rf, R0["1"], 90, n["eq_o"]),
        L(rf, R0["2"], 90, f"{P}_EM"),
        L(rin_i, R0["1"], 90, n["eq_o"]),
        L(rin_i, R0["2"], 90, f"{P}_IM"),
        L(u_drv, NE["-"], 0, f"{P}_IM"),
        L(u_drv, NE["+"], 0, n["gnd"]),
        L(u_drv, NE["out"], 0, n["drv_o"]),
        L(rbase, R0["1"], 90, n["drv_o"]),
        L(rbase, R0["2"], 90, f"{P}_BASE"),
        L(qn, QN["B"], 180, f"{P}_BASE"),
        L(qp, QP["B"], 0, f"{P}_BASE"),
        G(qn, QN["C"], 180, n["vp"], 270, "input"),
        G(qp, QP["C"], 0, n["vm"], 90, "input"),
        L(qn, QN["E"], 180, f"{P}_EN"),
        L(qp, QP["E"], 0, f"{P}_EP"),
        L(ren, R0["1"], 90, f"{P}_EN"),
        L(ren, R0["2"], 90, n["pp"]),
        L(rep, R0["1"], 90, f"{P}_EP"),
        L(rep, R0["2"], 90, n["pp"]),
        L(cout, C0["1"], 90, n["pp"]),
        L(cout, C0["2"], 90, f"BIAS_INJ_{ch}"),
        L(jh, CONN["1"], 0, f"BIAS_INJ_{ch}"),
        L(jh, CONN["2"], 0, n["cold"]),
        L(sense, R0["1"], 90, n["cold"]),
        L(sense, R0["2"], 90, n["gnd"]),
        L(rf_i, R0["1"], 90, n["cold"]),
        L(rf_i, R0["2"], 90, f"{P}_IM"),
        glabel(abs_pin(cout, C0["2"], 90), f"BIAS_INJ_{ch}", 0, "bidirectional"),
    ]

    for i, uref in enumerate([f"U{pref}1", f"U{pref}3", f"U{pref}4"]):
        at = (ox + g(20.32) + i * g(30.48), oy + g(55.88))
        items.append(sym("Amplifier_Operational:NE5532", uref, "NE5532", at, 0, 3))
        items.append(G(at, NEC["V+"], 0, n["vp"], 0, "input"))
        items.append(G(at, NEC["V-"], 0, n["vm"], 0, "input"))
        bp = (at[0] + g(12.7), at[1] - g(5.08))
        bn = (at[0] + g(12.7), at[1] + g(5.08))
        bg = (at[0] + g(12.7), at[1])
        items.append(sym("Device:C_Small", f"C{pref}b{i}p", "0.1u", bp, 0))
        items.append(sym("Device:C_Small", f"C{pref}b{i}n", "0.1u", bn, 0))
        items.append(sym("power:GND", f"#PWR{pref}b{i}", "GND", bg))
        items.append(label(bg, n["gnd"]))
        items.append(L(bp, CS["1"], 0, n["vp"]))
        items.append(L(bp, CS["2"], 0, n["gnd"]))
        items.append(L(bn, CS["1"], 0, n["gnd"]))
        items.append(L(bn, CS["2"], 0, n["vm"]))

    for uref, at in [
        (f"U{pref}1", (ox + g(101.6), oy + g(55.88))),
        (f"U{pref}3", (ox + g(160.02), oy + g(55.88))),
        (f"U{pref}4", (ox + g(205.74), oy + g(55.88))),
    ]:
        items.append(sym("Amplifier_Operational:NE5532", uref, "NE5532", at, 0, 2))
        items.append(L(at, NE["+"], 0, n["gnd"]))
        items.append(L(at, NE["-"], 0, f"{P}_{uref}_BF"))
        items.append(L(at, NE["out"], 0, f"{P}_{uref}_BF"))

    return items


def psu(ox, oy):
    items = [text((ox, oy - g(10.16)), "REC PSU  +15V_REC / -15V_REC  (independent)", 1.27)]
    items += [
        glabel((ox, oy), "+18V", 0, "input"),
        glabel((ox, oy + g(45.72)), "-18V", 0, "input"),
        sym("Device:C", "C25", "4.7u", (ox + g(17.78), oy), 0),
        sym("Regulator_Linear:LM317L_SOT-89", "U6", "LM317L", (ox + g(45.72), oy)),
        sym("Device:R", "R21", "240", (ox + g(60.96), oy + g(13.97)), 90),
        sym("Device:R_Variable", "R22", "3.3K", (ox + g(45.72), oy + g(24.13))),
        sym("Device:D_Small", "D3", "1N4002", (ox + g(72.39), oy), 180),
        sym("Device:C", "C26", "10u", (ox + g(88.9), oy + g(13.97)), 0),
        sym("Device:C_Small", "C27", "0.1u", (ox + g(101.6), oy), 0),
        glabel((ox + g(116.84), oy), "+15V_REC", 0, "output"),
        sym("Device:C", "C28", "4.7u", (ox + g(17.78), oy + g(45.72)), 0),
        sym("Regulator_Linear:LM337_SOT223", "U7", "LM337", (ox + g(45.72), oy + g(45.72))),
        sym("Device:R", "R23", "240", (ox + g(60.96), oy + g(31.75)), 90),
        sym("Device:R_Variable", "R24", "3.3K", (ox + g(45.72), oy + g(40.64))),
        sym("Device:D_Small", "D4", "1N4002", (ox + g(72.39), oy + g(45.72)), 0),
        sym("Device:C", "C29", "10u", (ox + g(88.9), oy + g(31.75)), 0),
        sym("Device:C_Small", "C30", "0.1u", (ox + g(101.6), oy + g(45.72)), 0),
        glabel((ox + g(116.84), oy + g(45.72)), "-15V_REC", 0, "output"),
        sym("power:GND", "#PWR20", "GND", (ox + g(33.02), oy + g(34.29))),
        label((ox + g(33.02), oy + g(34.29)), "GND"),
        L((ox + g(45.72), oy), LM317["VI"], 0, "+18V"),
        L((ox + g(45.72), oy), LM317["VO"], 0, "+15V_REC"),
        L((ox + g(45.72), oy), LM317["ADJ"], 0, "REC_ADJ_P"),
        L((ox + g(60.96), oy + g(13.97)), R0["1"], 90, "+15V_REC"),
        L((ox + g(60.96), oy + g(13.97)), R0["2"], 90, "REC_ADJ_P"),
        L((ox + g(45.72), oy + g(24.13)), R0["1"], 0, "REC_ADJ_P"),
        L((ox + g(45.72), oy + g(24.13)), R0["2"], 0, "GND"),
        L((ox + g(45.72), oy + g(45.72)), LM337["VI"], 0, "-18V"),
        L((ox + g(45.72), oy + g(45.72)), LM337["VO"], 0, "-15V_REC"),
        L((ox + g(45.72), oy + g(45.72)), LM337["ADJ"], 0, "REC_ADJ_N"),
        L((ox + g(60.96), oy + g(31.75)), R0["1"], 90, "REC_ADJ_N"),
        L((ox + g(60.96), oy + g(31.75)), R0["2"], 90, "-15V_REC"),
        L((ox + g(45.72), oy + g(40.64)), R0["1"], 0, "REC_ADJ_N"),
        L((ox + g(45.72), oy + g(40.64)), R0["2"], 0, "GND"),
        L((ox + g(17.78), oy), C0["1"], 0, "+18V"),
        L((ox + g(17.78), oy), C0["2"], 0, "GND"),
        L((ox + g(17.78), oy + g(45.72)), C0["1"], 0, "GND"),
        L((ox + g(17.78), oy + g(45.72)), C0["2"], 0, "-18V"),
        L((ox + g(88.9), oy + g(13.97)), C0["1"], 0, "+15V_REC"),
        L((ox + g(88.9), oy + g(13.97)), C0["2"], 0, "GND"),
        L((ox + g(88.9), oy + g(31.75)), C0["1"], 0, "GND"),
        L((ox + g(88.9), oy + g(31.75)), C0["2"], 0, "-15V_REC"),
        L((ox + g(101.6), oy), CS["1"], 0, "+15V_REC"),
        L((ox + g(101.6), oy), CS["2"], 0, "GND"),
        L((ox + g(101.6), oy + g(45.72)), CS["1"], 0, "GND"),
        L((ox + g(101.6), oy + g(45.72)), CS["2"], 0, "-15V_REC"),
        # protection diodes (both ends on rail for now — presence only)
        L((ox + g(72.39), oy), DS["K"], 180, "+15V_REC"),
        L((ox + g(72.39), oy), DS["A"], 180, "+15V_REC"),
        L((ox + g(72.39), oy + g(45.72)), DS["A"], 0, "-15V_REC"),
        L((ox + g(72.39), oy + g(45.72)), DS["K"], 0, "-15V_REC"),
        # wire PSU output glabels to VO pins
        wire(abs_pin((ox + g(45.72), oy), LM317["VO"], 0), (ox + g(116.84), oy)),
        wire(abs_pin((ox + g(45.72), oy + g(45.72)), LM337["VO"], 0), (ox + g(116.84), oy + g(45.72))),
        wire((ox, oy), abs_pin((ox + g(45.72), oy), LM317["VI"], 0)),
        wire((ox, oy + g(45.72)), abs_pin((ox + g(45.72), oy + g(45.72)), LM337["VI"], 0)),
    ]
    return items


def strip_bad_vout_wire(sch: str) -> str:
    """Remove bak wire that wrongly left former (pre Y-fix) VOUTL+ pad into analog bus."""
    # Exact wire from bak: (210.82, 105.41) -> (210.82, 123.19)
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

    # On-grid record section
    Y0 = g(177.8)  # 1.27*140
    OX_PSU = g(7.62)
    OX_CH = g(127.0)

    items = [text((OX_PSU, Y0 - g(22.86)), "=== RECORD HEAD PATH (AnalogCircuit.mdc) ===", 2.0)]
    items += psu(OX_PSU, Y0)
    items += channel(OX_CH, Y0, "R", "R")
    items += channel(OX_CH, Y0 + g(104.14), "L", "L")

    # DAC VOUT stubs — KiCad Y-down: abs_y = u2_y - local_y
    # Symbol locals (y up): R- +2.54, R+ +5.08, L- +10.16, L+ +12.7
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
    for net, ly in [("R-", 2.54), ("R+", 5.08), ("L-", 10.16), ("L+", 12.7)]:
        print(" stub", net, (u2[0] + 12.7, u2[1] - ly))


if __name__ == "__main__":
    main()
