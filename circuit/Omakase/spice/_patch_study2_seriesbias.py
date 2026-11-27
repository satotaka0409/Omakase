"""Series-LC 120kHz bias injection into record head (SpiceStudy_2).

Audio: amp -- C3 -- R9 -- OUTPUT -- L3 -- R10 -- GND
Bias:  V3(SIN 120k) -- L4(1mH) -- C5(1.8n) -- OUTPUT
Remove C4 bridge amp->OUTPUT (was neither good audio nor head resonance).
I1 -> 1kHz audio probe current.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

SCH = Path(__file__).resolve().parents[1] / "SpiceStudy_2.kicad_sch"


def del_wire(t: str, x1: str, y1: str, x2: str, y2: str) -> tuple[str, int]:
    pat = (
        rf"\t\(wire\n\t\t\(pts\n\t\t\t\(xy {re.escape(x1)} {re.escape(y1)}\) "
        rf"\(xy {re.escape(x2)} {re.escape(y2)}\)\n\t\t\)\n"
        rf"\t\t\(stroke\n\t\t\t\(width 0\)\n\t\t\t\(type default\)\n\t\t\)\n"
        rf'\t\t\(uuid "[^"]+"\)\n\t\)\n'
    )
    return re.subn(pat, "", t, count=1)


def prop(name: str, value: str, at: str, hide: bool = False, justify_left: bool = False) -> str:
    lines = [f'\t\t(property "{name}" "{value}"', f"\t\t\t(at {at})"]
    if hide:
        lines.append("\t\t\t(hide yes)")
    lines += [
        "\t\t\t(show_name no)",
        "\t\t\t(do_not_autoplace no)",
        "\t\t\t(effects",
        "\t\t\t\t(font",
        "\t\t\t\t\t(size 1.27 1.27)",
        "\t\t\t\t)",
    ]
    if justify_left:
        lines.append("\t\t\t\t(justify left)")
    lines += ["\t\t\t)", "\t\t)"]
    return "\n".join(lines)


def main() -> None:
    raw = SCH.read_bytes()
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    t = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    assert t.count("(") == t.count(")")

    if 'Reference" "V3"' in t:
        raise SystemExit("V3 already present — abort to avoid double edit")

    # I1: audio 1kHz (bias moves to V3)
    t2, n = re.subn(
        r'(property "Sim\.Params" ")dc=0 ampl=1m f=120k([^"]*)(")',
        r"\1dc=0 ampl=1m f=1k\2\3",
        t,
        count=2,
    )
    if n == 0:
        t2, n = re.subn(
            r'(property "Sim\.Params" ")dc=0 ampl=1m f=120k td=0 theta=0 phase=0 ac=1(")',
            r"\1dc=0 ampl=1m f=1k td=0 theta=0 phase=0 ac=1\2",
            t,
            count=2,
        )
    t = t2
    print("I1->1k replacements", n)

    # Remove C4 symbol only (find Reference first, then enclosing symbol)
    c4ref = t.find('(property "Reference" "C4"')
    if c4ref >= 0:
        s = t.rfind("\n\t(symbol\n", 0, c4ref)
        e = t.find("\n\t)\n", c4ref)
        if s < 0 or e < 0:
            raise SystemExit("C4 symbol bounds not found")
        e = e + 4  # include \n\t)\n
        chunk = t[s:e]
        if "Reference\" \"C4\"" not in chunk or chunk.count("(") != chunk.count(")"):
            raise SystemExit("C4 chunk invalid")
        t = t[:s] + t[e:]
        print("C4 symbol removed, bytes", len(chunk))
    else:
        print("C4 not found (ok)")

    # Remove wires that likely fed series C4 on y=104.14
    for a, b, c, d in (
        ("152.4", "104.14", "160.02", "104.14"),
        ("160.02", "104.14", "163.83", "104.14"),
        ("163.83", "104.14", "165.1", "104.14"),
        ("165.1", "104.14", "175.26", "104.14"),
        ("160.02", "104.14", "165.1", "104.14"),
        ("162.56", "104.14", "165.1", "104.14"),
        ("165.1", "104.14", "168.91", "104.14"),
    ):
        t, dn = del_wire(t, a, b, c, d)
        if dn:
            print(f"del wire ({a},{b})-({c},{d})")

    # Keep (175.26,104.14)-(193.04,104.14) if present for OUTPUT rail from R9 junction

    u = {k: str(uuid.uuid4()) for k in (
        "v3", "v3p1", "v3p2",
        "l4", "l4p1", "l4p2",
        "c5", "c5p1", "c5p2",
        "gnd", "gndp",
        "w1", "w2", "w3", "w4", "w5", "w6",
        "lbl", "note",
    )}

    # Layout (right of OUTPUT):
    # OUTPUT 193.04,104.14 -- C5@205.74,104.14,90 -- mid -- L4@218.44,104.14,90 -- nB -- V3+
    # V3 at 227.33,110.49; V3- to GND
    # C_Small @90: pins x±2.54 → C5 center 205.74 → pins 203.2 / 208.28
    # L @90: pins x±3.81 → L4 center 218.44 → pins 214.63 / 222.25
    # Wire OUTPUT(193.04)- (203.2); (208.28)-(214.63); (222.25)-(227.33,104.14)-(227.33, V3+)

    parts: list[str] = []

    # C5 = 1.8nF
    parts += [
        "\t(symbol",
        '\t\t(lib_id "Device:C_Small")',
        "\t\t(at 205.74 104.14 90)",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        "\t\t(fields_autoplaced yes)",
        f'\t\t(uuid "{u["c5"]}")',
        prop("Reference", "C5", "205.74 97.79 90"),
        prop("Value", "1.8n", "205.74 100.33 90"),
        prop("Footprint", "", "205.74 104.14 0", hide=True),
        prop("Datasheet", "", "205.74 104.14 0", hide=True),
        prop("Description", "Bias series C, with L4 resonate @120kHz", "205.74 104.14 0", hide=True),
        f'\t\t(pin "1"',
        f'\t\t\t(uuid "{u["c5p1"]}")',
        "\t\t)",
        f'\t\t(pin "2"',
        f'\t\t\t(uuid "{u["c5p2"]}")',
        "\t\t)",
        "\t\t(instances",
        '\t\t\t(project "SpiceStudy_2"',
        '\t\t\t\t(path "/2e2e2eea-0f1b-4a1b-ad77-c7e8d3cca0a9"',
        '\t\t\t\t\t(reference "C5")',
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]

    # L4 = 1mH
    parts += [
        "\t(symbol",
        '\t\t(lib_id "Device:L")',
        "\t\t(at 218.44 104.14 90)",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        "\t\t(fields_autoplaced yes)",
        f'\t\t(uuid "{u["l4"]}")',
        prop("Reference", "L4", "218.44 97.79 90"),
        prop("Value", "1m", "218.44 100.33 90"),
        prop("Footprint", "", "218.44 104.14 0", hide=True),
        prop("Datasheet", "", "218.44 104.14 0", hide=True),
        prop("Description", "Bias series L, with C5 resonate @120kHz", "218.44 104.14 0", hide=True),
        f'\t\t(pin "1"',
        f'\t\t\t(uuid "{u["l4p1"]}")',
        "\t\t)",
        f'\t\t(pin "2"',
        f'\t\t\t(uuid "{u["l4p2"]}")',
        "\t\t)",
        "\t\t(instances",
        '\t\t\t(project "SpiceStudy_2"',
        '\t\t\t\t(path "/2e2e2eea-0f1b-4a1b-ad77-c7e8d3cca0a9"',
        '\t\t\t\t\t(reference "L4")',
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]

    # V3 bias SIN 120kHz (reuse VDC symbol + Sim.Type SIN)
    parts += [
        "\t(symbol",
        '\t\t(lib_id "Simulation_SPICE:VDC")',
        "\t\t(at 227.33 110.49 0)",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        "\t\t(fields_autoplaced yes)",
        f'\t\t(uuid "{u["v3"]}")',
        prop("Reference", "V3", "231.14 109.09 0", justify_left=True),
        prop("Value", "BIAS120k", "231.14 111.63 0", justify_left=True),
        prop("Footprint", "", "227.33 110.49 0", hide=True),
        prop("Datasheet", "", "227.33 110.49 0", hide=True),
        prop("Description", "Bias oscillator 120kHz into head via L4-C5", "227.33 110.49 0", hide=True),
        prop("Sim.Pins", "1=+ 2=-", "227.33 110.49 0", hide=True),
        prop("Sim.Type", "SIN", "227.33 110.49 0", hide=True),
        prop("Sim.Device", "V", "227.33 110.49 0", hide=True, justify_left=True),
        prop("Sim.Params", "dc=0 ampl=5 f=120k td=0 theta=0 phase=0 ac=1", "231.14 114.3 0", justify_left=True),
        f'\t\t(pin "1"',
        f'\t\t\t(uuid "{u["v3p1"]}")',
        "\t\t)",
        f'\t\t(pin "2"',
        f'\t\t\t(uuid "{u["v3p2"]}")',
        "\t\t)",
        "\t\t(instances",
        '\t\t\t(project "SpiceStudy_2"',
        '\t\t\t\t(path "/2e2e2eea-0f1b-4a1b-ad77-c7e8d3cca0a9"',
        '\t\t\t\t\t(reference "V3")',
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]

    # GND for V3-
    parts += [
        "\t(symbol",
        '\t\t(lib_id "power:GND")',
        "\t\t(at 227.33 127 0)",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        "\t\t(fields_autoplaced yes)",
        f'\t\t(uuid "{u["gnd"]}")',
        prop("Reference", "#PWR09", "227.33 128.27 0", hide=True),
        prop("Value", "GND", "227.33 131.826 0", justify_left=True),
        prop("Footprint", "", "227.33 127 0", hide=True),
        prop("Datasheet", "", "227.33 127 0", hide=True),
        prop("Description", "GND power symbol", "227.33 127 0", hide=True),
        f'\t\t(pin "1"',
        f'\t\t\t(uuid "{u["gndp"]}")',
        "\t\t)",
        "\t\t(instances",
        '\t\t\t(project "SpiceStudy_2"',
        '\t\t\t\t(path "/2e2e2eea-0f1b-4a1b-ad77-c7e8d3cca0a9"',
        '\t\t\t\t\t(reference "#PWR09")',
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]

    # Wires: OUTPUT-C5-L4-V3+, V3- to GND
    # VDC pin1 (+) typically above center: 110.49-5.08?=105.41 or 3.81
    # From V1 geometry in KiCad, pin + is often at y = at_y - 3.81 for unit...
    # Check exported pin: use wire to 227.33,104.14 then down to V3 - safer connect mid.
    # V1 at 87.63: looking at typical, pin1 at top = 87.63-5.08=82.55 for some symbols.
    # Simulation_SPICE VDC: pin 1 at (0, 3.81) relative → absolute y = 110.49-3.81 = 106.68 for + if pin at +y in symbol... 
    # Actually in eeschema, (at x y) and pin (at 0 3.81) means pin at y-3.81 if rotation 0? 
    # pin local (0, 3.81) with symbol at (227.33, 110.49) → world (227.33, 110.49-3.81)=(227.33, 106.68) for default y-down... 
    # KiCad Y increases downward! pin at (0, -5.08) or (0, 5.08)?
    # From I1 ISIN at 110.49, INPUT label at 104.14 - current flows from above.
    # V1 + is toward +15V connection upward (smaller y).
    # Use wires to 227.33,106.68 and 227.33,114.3 and adjust if netlist wrong.

    # VDC pin1(+) at local y=+5.08 → sheet y = 110.49-5.08 = 105.41
    # VDC pin2(-) at local y=-5.08 → sheet y = 110.49+5.08 = 115.57
    wire_pts = [
        ("193.04", "104.14", "203.2", "104.14", u["w1"]),
        ("208.28", "104.14", "214.63", "104.14", u["w2"]),
        ("222.25", "104.14", "227.33", "104.14", u["w3"]),
        ("227.33", "104.14", "227.33", "105.41", u["w4"]),  # to V3+
        ("227.33", "115.57", "227.33", "127", u["w5"]),  # V3- to GND
    ]
    for x1, y1, x2, y2, uid in wire_pts:
        parts += [
            "\t(wire",
            "\t\t(pts",
            f"\t\t\t(xy {x1} {y1}) (xy {x2} {y2})",
            "\t\t)",
            "\t\t(stroke",
            "\t\t\t(width 0)",
            "\t\t\t(type default)",
            "\t\t)",
            f'\t\t(uuid "{uid}")',
            "\t)",
        ]

    parts += [
        '\t(label "BIAS"',
        "\t\t(at 227.33 100.33 0)",
        "\t\t(effects",
        "\t\t\t(font",
        "\t\t\t\t(size 1.27 1.27)",
        "\t\t\t)",
        "\t\t\t(justify left bottom)",
        "\t\t)",
        f'\t\t(uuid "{u["lbl"]}")',
        "\t)",
        '\t(text "BIAS: V3=5Vpk 120kHz -- L4=1mH -- C5=1.8n --> HEAD. Audio: C3+R9 (20-25kHz)."',
        "\t\t(exclude_from_sim no)",
        "\t\t(at 200.66 96.52 0)",
        "\t\t(effects",
        "\t\t\t(font",
        "\t\t\t\t(size 1.016 1.016)",
        "\t\t\t)",
        "\t\t\t(justify left bottom)",
        "\t\t)",
        f'\t\t(uuid "{u["note"]}")',
        "\t)",
    ]

    block = "\n".join(parts) + "\n"
    assert block.count("(") == block.count(")"), block.count("(") - block.count(")")

    i = t.rfind("\t(sheet_instances")
    t = t[:i] + block + t[i:]
    assert t.count("(") == t.count(")")

    # Update notes if old strings exist
    t = t.replace(
        "I1=120kHz BIAS。C4=22p||L3=80mH @120kHz共振。音声: C3=10u+R9=1k→OUTPUT(20-25kHz通過)。",
        "I1=1kHz音声。BIAS=V3 120kHz→L4+C5直列共振でHEAD注入。音声=C3+R9。",
    )

    out = t.encode("utf-8")
    if nl == b"\r\n":
        out = out.replace(b"\n", b"\r\n")
    # Must grow: removed ~2k C4, added bias chain ~6k+
    if len(out) < len(raw) - 500:
        raise SystemExit(f"refusing unexpected shrink {len(raw)}->{len(out)}")
    if 'Reference" "C3"' not in t or 'Reference" "L3"' not in t:
        raise SystemExit("safety: C3/L3 missing after edit")
    if 'Reference" "V3"' not in t or 'Reference" "L4"' not in t or 'Reference" "C5"' not in t:
        raise SystemExit("safety: V3/L4/C5 missing")
    SCH.write_bytes(out)
    print(f"OK {len(raw)} -> {len(out)}")


if __name__ == "__main__":
    main()
