import re
import uuid
from pathlib import Path

path = Path(r"C:\proj\Omakase\circuit\Omakase\SocBoard.kicad_sch")
text = path.read_text(encoding="utf-8")

remove = {
    (525.78, 163.83, 525.78, 186.69),
    (525.78, 186.69, 525.78, 196.85),
    (525.78, 196.85, 525.78, 204.47),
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

out = []
last = 0
removed = 0
for m in wire_re.finditer(text):
    seg2 = (float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)))
    seg3 = (float(m.group(4)), float(m.group(5)), float(m.group(2)), float(m.group(3)))
    if seg2 in remove or seg3 in remove:
        out.append(text[last : m.start()])
        last = m.end()
        removed += 1
text2 = "".join(out) + text[last:]
print("removed", removed)

# ensure continuous +3.3V vertical exists as in backup
need = (525.78, 204.47, 525.78, 163.83)
present = False
for m in wire_re.finditer(text2):
    seg2 = (float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)))
    seg3 = (float(m.group(4)), float(m.group(5)), float(m.group(2)), float(m.group(3)))
    if seg2 == need or seg3 == need:
        present = True
if not present:
    uid = str(uuid.uuid4())
    a, b, c, d = need
    chunk = (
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
    insert_at = text2.find("\t(wire\n")
    text2 = text2[:insert_at] + chunk + text2[insert_at:]
    print("restored +3.3V vertical")
else:
    print("+3.3V vertical already present")

path.write_text(text2, encoding="utf-8")
print("size", path.stat().st_size)
