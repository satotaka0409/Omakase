import re
from pathlib import Path

path = Path(r"C:\proj\Omakase\circuit\Omakase\SocBoard.kicad_sch")
text = path.read_text(encoding="utf-8")

# Remove local labels VDD1.8 / VDDA1.8
label_re = re.compile(
    r"\t\(label \"(?:VDD1\.8|VDDA1\.8)\"\n"
    r"(?:.*\n){1,20}?"
    r"\t\)\n",
    re.M,
)
text2, nlab = label_re.subn("", text)
print("removed labels", nlab)

# Remove leftover stubs near U4 1.8V pins if orphaned
remove_wires = {
    (459.74, 196.85, 457.2, 196.85),
    (459.74, 194.31, 457.2, 194.31),
    (459.74, 191.77, 457.2, 191.77),
    (528.32, 193.04, 540.0, 190.5),
    (540.0, 182.88, 540.0, 180.34),
    (523.24, 196.85, 525.78, 196.85),
    (523.24, 186.69, 525.78, 186.69),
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
for m in wire_re.finditer(text2):
    seg2 = (float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5)))
    seg3 = (float(m.group(4)), float(m.group(5)), float(m.group(2)), float(m.group(3)))
    if seg2 in remove_wires or seg3 in remove_wires:
        out.append(text2[last : m.start()])
        last = m.end()
        removed += 1
text3 = "".join(out) + text2[last:]
print("removed wires", removed)

# Do NOT remove pre-existing +3.3V vertical at 525.78
path.write_text(text3, encoding="utf-8")
print("size", path.stat().st_size)

# sanity
for key in ["lib_symbols", "SD24C-01F", "ULPI_CK", "R27", "VDD1.8", "C24"]:
    print(key, text3.count(key))
