"""SpiceStudy_2: I1 f=120kHz; OUTPUT series L3=80mH + R9=300 (TC-K222ESA REC)."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCH = ROOT / "SpiceStudy_2.kicad_sch"
BAK = sorted(ROOT.glob("SpiceStudy_2.kicad_sch.bak_before_rechead_*"))[-1]


def main() -> None:
    # Always start from known-good backup
    raw_bak = BAK.read_bytes()
    SCH.write_bytes(raw_bak)
    raw = SCH.read_bytes()
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    t = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    assert t.count("(") == t.count(")")

    t, n = re.subn(
        r'(property "Sim\.Params" ")dc=0 ampl=1m f=1k ac=1(")',
        r"\1dc=0 ampl=1m f=120k ac=1\2",
        t,
    )
    print("I1 replacements", n)
    assert n >= 1

    t = t.replace(
        "I1=電流ドライブ(dc=0,ampl=1m,ac=1)。ACはV(IN)とV(OUT)が重なるのが正常。",
        "I1=電流ドライブ(dc=0,ampl=1m,f=120k,ac=1)。OUTPUT=TC-K222ESA録音ヘッド(L3=80mH+R9=300)。",
    )

    m = re.search(
        r"\n\t\(symbol\n\t\t\(lib_id \"Device:R_Small\"\)\n\t\t\(at 157\.48 107\.95 0\)\n"
        r"[\s\S]*?\(property \"Reference\" \"R9\"[\s\S]*?\n\t\)",
        t,
    )
    assert m
    r9 = m.group(0)
    r9 = r9.replace('(property "Value" "1k"', '(property "Value" "300"', 1)
    r9 = r9.replace("157.48 107.95", "157.48 119.38")
    r9 = re.sub(
        r'(\(property "Reference" "R9"\n\t\t\t\(at )[^)\n]+\)',
        r"\g<1>160.02 118.1099 0)",
        r9,
        count=1,
    )
    r9 = re.sub(
        r'(\(property "Value" "300"\n\t\t\t\(at )[^)\n]+\)',
        r"\g<1>160.02 120.6499 0)",
        r9,
        count=1,
    )
    assert r9.count("(") == r9.count(")")
    t = t[: m.start()] + r9 + t[m.end() :]
    print("R9 -> 300 @ 119.38")

    old_g = '(lib_id "power:GND")\n\t\t(at 157.48 113.03 0)'
    new_g = '(lib_id "power:GND")\n\t\t(at 157.48 127 0)'
    assert old_g in t
    t = t.replace(old_g, new_g, 1)

    for a, b in (("110.49", "113.03"), ("104.14", "105.41")):
        pat = (
            rf"\t\(wire\n\t\t\(pts\n\t\t\t\(xy 157\.48 {a}\) \(xy 157\.48 {b}\)\n\t\t\)\n"
            rf"\t\t\(stroke\n\t\t\t\(width 0\)\n\t\t\t\(type default\)\n\t\t\)\n"
            rf'\t\t\(uuid "[^"]+"\)\n\t\)\n'
        )
        t, dn = re.subn(pat, "", t, count=1)
        print(f"del wire {a}-{b}", dn)
        assert dn == 1

    u = {k: str(uuid.uuid4()) for k in ("l3", "p1", "p2", "w1", "w2", "note")}

    def prop(name: str, value: str, at: str, hide: bool = False) -> str:
        lines = [
            f'\t\t(property "{name}" "{value}"',
            f"\t\t\t(at {at})",
        ]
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
        if not hide:
            lines.append("\t\t\t\t(justify left)")
        lines += ["\t\t\t)", "\t\t)"]
        return "\n".join(lines)

    parts: list[str] = [
        "\t(symbol",
        '\t\t(lib_id "Device:L")',
        "\t\t(at 157.48 107.95 0)",
        "\t\t(unit 1)",
        "\t\t(body_style 1)",
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(dnp no)",
        "\t\t(fields_autoplaced yes)",
        f'\t\t(uuid "{u["l3"]}")',
        prop("Reference", "L3", "160.02 106.6799 0"),
        prop("Value", "80m", "160.02 109.2199 0"),
        prop("Footprint", "", "157.48 107.95 0", hide=True),
        prop("Datasheet", "", "157.48 107.95 0", hide=True),
        prop("Description", "TC-K222ESA LA record head Ls", "157.48 107.95 0", hide=True),
        f'\t\t(pin "1"',
        f'\t\t\t(uuid "{u["p1"]}")',
        "\t\t)",
        f'\t\t(pin "2"',
        f'\t\t\t(uuid "{u["p2"]}")',
        "\t\t)",
        "\t\t(instances",
        '\t\t\t(project "SpiceStudy_2"',
        '\t\t\t\t(path "/2e2e2eea-0f1b-4a1b-ad77-c7e8d3cca0a9"',
        '\t\t\t\t\t(reference "L3")',
        "\t\t\t\t\t(unit 1)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]
    for uid, y1, y2 in ((u["w1"], "111.76", "116.84"), (u["w2"], "121.92", "127")):
        parts += [
            "\t(wire",
            "\t\t(pts",
            f"\t\t\t(xy 157.48 {y1}) (xy 157.48 {y2})",
            "\t\t)",
            "\t\t(stroke",
            "\t\t\t(width 0)",
            "\t\t\t(type default)",
            "\t\t)",
            f'\t\t(uuid "{uid}")',
            "\t)",
        ]
    parts += [
        '\t(text "TC-K222ESA REC 1ch: L3=80mH + R9=300"',
        "\t\t(exclude_from_sim no)",
        "\t\t(at 162.56 104.14 0)",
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
    assert 'Reference" "R9"' in t
    assert 'Reference" "L3"' in t
    assert "f=120k" in t

    out = t.encode("utf-8")
    if nl == b"\r\n":
        out = out.replace(b"\n", b"\r\n")
    SCH.write_bytes(out)
    print(f"OK {len(raw)} -> {len(out)}")


if __name__ == "__main__":
    main()
