"""Fix SpiceStudy_2: 22pF across head for 120kHz resonance; audio via C3+R9.

Does not use KiCad MCP. Restores from bak_before_biasres if available is NOT
done automatically — edits current file in place after size/paren checks.
"""
from __future__ import annotations

import re
import uuid  # noqa: F401 — used for new wire uuids
from pathlib import Path

SCH = Path(__file__).resolve().parents[1] / "SpiceStudy_2.kicad_sch"


def del_wire(t: str, x1: str, y1: str, x2: str, y2: str) -> tuple[str, int]:
    pat = (
        rf"\t\(wire\n\t\t\(pts\n\t\t\t\(xy {x1} {y1}\) \(xy {x2} {y2}\)\n\t\t\)\n"
        rf"\t\t\(stroke\n\t\t\t\(width 0\)\n\t\t\t\(type default\)\n\t\t\)\n"
        rf'\t\t\(uuid "[^"]+"\)\n\t\)\n'
    )
    return re.subn(pat, "", t, count=1)


def main() -> None:
    raw = SCH.read_bytes()
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    t = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    assert t.count("(") == t.count(")")

    # Ensure I1 is 120k
    if "f=120k" not in t and "f=1k" in t:
        t, n = re.subn(
            r'(property "Sim\.Params" ")dc=0 ampl=1m f=1k ac=1(")',
            r"\1dc=0 ampl=1m f=120k ac=1\2",
            t,
        )
        print("I1->120k", n)

    # Remove series-C4 feed wires on y=104.14 (left of C4 and right stub to junction)
    for a, b, c, d in (
        ("152.4", "104.14", "160.02", "104.14"),
        ("165.1", "104.14", "175.26", "104.14"),
    ):
        t, n = del_wire(t, a, b, c, d)
        print(f"del wire ({a},{b})-({c},{d})", n)

    # Rewrite C4 block: move to right of head column, vertical, still 22p
    m = re.search(
        r"\n\t\(symbol\n\t\t\(lib_id \"Device:C_Small\"\)\n\t\t\(at 162\.56 104\.14 90\)\n"
        r"[\s\S]*?\(property \"Reference\" \"C4\"[\s\S]*?\n\t\)",
        t,
    )
    assert m, "C4 not found at expected position"
    old_c4 = m.group(0)
    assert old_c4.count("(") == old_c4.count(")")

    # New position: x=200.66, center y=115.57, angle 0 (vertical)
    # pins at y=115.57±2.54 → 113.03 and 118.11; wire to OUTPUT and GND
    c4 = old_c4
    c4 = c4.replace("(at 162.56 104.14 90)", "(at 200.66 115.57 0)", 1)
    c4 = re.sub(
        r'(\(property "Reference" "C4"\n\t\t\t\(at )[^)\n]+\)',
        r"\g<1>203.2 114.2999 0)",
        c4,
        count=1,
    )
    c4 = re.sub(
        r'(\(property "Value" "22p"\n\t\t\t\(at )[^)\n]+\)',
        r"\g<1>203.2 116.8399 0)",
        c4,
        count=1,
    )
    # hidden property ats
    c4 = c4.replace("162.56 104.14", "200.66 115.57")
    c4 = c4.replace("172.72 104.14", "200.66 115.57")
    # Description may have been only occurrence of 172.72
    assert c4.count("(") == c4.count(")")
    t = t[: m.start()] + c4 + t[m.end() :]
    print("C4 moved to OUTPUT||GND column")

    # Add wires: OUTPUT(193.04,104.14) -> (200.66,104.14) -> (200.66,113.03) C4 pin
    # C4 pin2 (200.66,118.11) -> (200.66,127) -> GND(193.04,127)
    if "(xy 200.66 104.14)" not in t:
        u = [str(uuid.uuid4()) for _ in range(4)]
        wires = f"""\t(wire
\t\t(pts
\t\t\t(xy 193.04 104.14) (xy 200.66 104.14)
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u[0]}")
\t)
\t(wire
\t\t(pts
\t\t\t(xy 200.66 104.14) (xy 200.66 113.03)
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u[1]}")
\t)
\t(wire
\t\t(pts
\t\t\t(xy 200.66 118.11) (xy 200.66 127)
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u[2]}")
\t)
\t(wire
\t\t(pts
\t\t\t(xy 200.66 127) (xy 193.04 127)
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type default)
\t\t)
\t\t(uuid "{u[3]}")
\t)
"""
        assert wires.count("(") == wires.count(")")
        i = t.rfind("\t(sheet_instances")
        t = t[:i] + wires + t[i:]
        print("C4 resonance wires added")

    # Update annotation texts
    t = t.replace(
        "I1=120kHz。録音ヘッド共振: C68=22p+L3=80mH→120kHz。音声: R75=1k経由(20Hz-25kHz)。",
        "I1=120kHz BIAS。C4=22p||L3=80mH @120kHz共振。音声: C3=10u+R9=1k→OUTPUT(20-25kHz通過)。",
    )
    t = t.replace(
        "TC-K222ESA REC: L3=80mH+R9=300, C68=22p @120kHz共振 / R75=1k 音声",
        "TC-K222ESA REC: Head=L3+R10, Cres=C4(22p)||head@120kHz / Audio=C3+R9",
    )

    assert t.count("(") == t.count(")")
    out = t.encode("utf-8")
    if nl == b"\r\n":
        out = out.replace(b"\n", b"\r\n")
    # allow small shrink from deleted wires, but not catastrophic
    if len(out) < len(raw) * 0.9:
        raise SystemExit(f"refusing large shrink {len(raw)}->{len(out)}")
    SCH.write_bytes(out)
    print(f"wrote {len(raw)} -> {len(out)}")


if __name__ == "__main__":
    main()
