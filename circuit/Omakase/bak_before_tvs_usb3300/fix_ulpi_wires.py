import re
import uuid
from pathlib import Path

path = Path(r"C:\proj\Omakase\circuit\Omakase\SocBoard.kicad_sch")
text = path.read_text(encoding="utf-8")

remove_segs = {
    (444.5, 196.85, 441.96, 196.85),
    (444.5, 191.77, 441.96, 191.77),
    (444.5, 201.93, 449.58, 201.93),
    (444.5, 209.55, 444.5, 213.36),
    (434.34, 195.58, 434.34, 200.66),
    (434.34, 187.96, 434.34, 191.77),
    (434.34, 191.77, 449.58, 191.77),
    (459.74, 191.77, 449.58, 191.77),
    (434.34, 194.31, 434.34, 187.96),
    (434.34, 187.96, 434.34, 176.53),
    (441.96, 201.93, 441.96, 196.85),
    (441.96, 196.85, 441.96, 191.77),
    (441.96, 191.77, 441.96, 184.15),
    (449.58, 201.93, 449.58, 196.85),
    (449.58, 196.85, 454.66, 196.85),
    (459.74, 196.85, 454.66, 196.85),
    (454.66, 196.85, 454.66, 194.31),
    (454.66, 194.31, 459.74, 194.31),
}

wire_re = re.compile(
    r"(\t\(wire\n"
    r"\t\t\(pts\n"
    r"\t\t\t\(xy ([0-9.]+) ([0-9.]+)\) \(xy ([0-9.]+) ([0-9.]+)\)\n"
    r"\t\t\)\n"
    r"\t\t\(stroke\n"
    r"\t\t\t\(width 0\)\n"
    r"\t\t\t\(type default\)\n"
    r"\t\t\)\n"
    r"\t\t\(uuid \"[^\"]+\"\)\n"
    r"\t\)\n)"
)

removed = 0
out = []
last = 0
for m in wire_re.finditer(text):
    seg2 = (float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)))
    seg3 = (float(m.group(4)), float(m.group(5)), float(m.group(2)), float(m.group(3)))
    if seg2 in remove_segs or seg3 in remove_segs:
        out.append(text[last : m.start()])
        last = m.end()
        removed += 1
text2 = "".join(out) + text[last:]
print("removed", removed)

present = set()
for m in wire_re.finditer(text2):
    present.add(
        (float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)))
    )
    present.add(
        (float(m.group(4)), float(m.group(5)), float(m.group(2)), float(m.group(3)))
    )

need = [
    (441.96, 201.93, 441.96, 184.15),
    (434.34, 194.31, 434.34, 176.53),
]
chunk = ""
added = 0
for a, b, c, d in need:
    if (a, b, c, d) not in present and (c, d, a, b) not in present:
        uid = str(uuid.uuid4())
        chunk += (
            "\t(wire\n"
            "\t\t(pts\n"
            f"\t\t\t(xy {a} {b}) (xy {c} {d})\n"
            "\t\t)\n"
            "\t\t(stroke\n"
            "\t\t\t(width 0)\n"
            "\t\t\t(type default)\n"
            "\t\t)\n"
            f'\t\t(uuid "{uid}")\n'
            "\t)\n"
        )
        added += 1

if chunk:
    insert_at = text2.find("\t(wire\n")
    text2 = text2[:insert_at] + chunk + text2[insert_at:]
print("added", added)

path.write_text(text2, encoding="utf-8")
print("size", path.stat().st_size)
