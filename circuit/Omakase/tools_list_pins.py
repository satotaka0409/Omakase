import re
from pathlib import Path

text = Path(r"C:\proj\Omakase\circuit\Omakase\HeadCircuit.kicad_sch").read_text(encoding="utf-8")
start = text.find("(lib_symbols")
depth = 0
end = None
for j, ch in enumerate(text[start:], start):
    if ch == "(":
        depth += 1
    elif ch == ")":
        depth -= 1
        if depth == 0:
            end = j + 1
            break
lib = text[start:end]
idx = 0
while True:
    k = lib.find('(symbol "', idx)
    if k < 0:
        break
    d = 0
    for ch in lib[:k]:
        d += (ch == "(") - (ch == ")")
    if d == 1:
        name = lib[k + 9 : lib.find('"', k + 9)]
        dd = 0
        block_end = None
        for j, ch in enumerate(lib[k:], k):
            if ch == "(":
                dd += 1
            elif ch == ")":
                dd -= 1
                if dd == 0:
                    block_end = j + 1
                    break
        block = lib[k:block_end]
        info = []
        seen = set()
        for p in re.finditer(r"\(pin\s+\w+\s+\w+", block):
            sub = block[p.start() : p.start() + 600]
            num = re.search(r'\(number "([^"]+)"', sub)
            nam = re.search(r'\(name "([^"]*)"', sub)
            if num and num.group(1) not in seen:
                seen.add(num.group(1))
                info.append(f"{num.group(1)}:{nam.group(1) if nam else ''}")
        print(name)
        print("  " + ", ".join(info))
    idx = k + 8
