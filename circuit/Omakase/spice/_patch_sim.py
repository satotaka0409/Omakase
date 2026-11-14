"""Safely attach Sim.* properties and refresh headcircuit.lib wrappers.
Does NOT rewrite the whole schematic — only inserts property blocks.
"""
from __future__ import annotations

import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCH = ROOT / "HeadCircuit.kicad_sch"
LIB = ROOT / "spice" / "headcircuit.lib"
BACKUP = SCH.with_suffix(SCH.suffix + ".bak_before_sim_props")

# Dual opamp KiCad pin order matches: OUTA INA- INA+ VEE INB+ INB- OUTB VCC
DUAL_OP_PINS = "1=1 2=2 3=3 4=4 5=5 6=6 7=7 8=8"
# FET symbol G=1 S=2 D=3 ; vendor subckt D G S
FET_PINS = "1=2 2=3 3=1"
# BJT symbol E=1 C=2 B=3 ; SPICE Q is C B E → 1=3 2=1 3=2
BJT_PINS = "1=3 2=1 3=2"

# value -> sim config (applied to each instance with that Value)
SIM_BY_VALUE = {
    "NE5532": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "hc_ne5532",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": DUAL_OP_PINS,
    },
    "OPA1612AxD": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "hc_opa1612",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": DUAL_OP_PINS,
    },
    "OPA1656ID": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "hc_opa1656",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": DUAL_OP_PINS,
    },
    "BSS138": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "BSS138",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": FET_PINS,
    },
    "BSS84": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "BSS84",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": FET_PINS,
    },
    "BD139": {
        "Sim.Device": "NPN",
        "Sim.Pins": BJT_PINS,
        # model BD139 comes from included headcircuit.lib via sheet .include
    },
    "BD140": {
        "Sim.Device": "PNP",
        "Sim.Pins": BJT_PINS,
    },
    "BAT54A": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "BAT54A",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3",  # K1 K2 A typical for BAT54A
    },
    "L78L05_SOT89": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "L78L05",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3",  # OUT GND IN
    },
    "L79L05_SOT89": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "L79L05",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3",  # GND VI VO
    },
    "LM317L_SOT-89": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "LM317L",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3",  # ADJ VO VI
    },
    "LM337_SOT223": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "LM337",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3",  # ADJ VI VO
    },
    "PCM3060": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "PCM3060",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": (
            "1=1 2=2 3=3 4=4 5=5 6=6 7=7 8=8 9=9 10=10 11=11 12=12 "
            "13=13 14=14 15=15 16=16 17=17 18=18 19=19 20=20 21=21 "
            "22=22 23=23 24=24 25=25 26=26 27=27 28=28"
        ),
    },
    "DS1882E": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "DS1882E",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": (
            "1=1 2=2 3=3 4=4 5=5 6=6 7=7 8=8 9=9 10=10 "
            "11=11 12=12 13=13 14=14 15=15 16=16"
        ),
    },
}

# Connectors by Reference
SIM_BY_REF = {
    "J1": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "PLAY_HEAD",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3 4=4",
    },
    "J5": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "ERASE_HEAD",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2",
    },
    "J6": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "REC_HEAD",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3 4=4",
    },
    "J2": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "PWR3",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3",
    },
    "J3": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "SOC13",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2 3=3 4=4 5=5 6=6 7=7 8=8 9=9 10=10 11=11 12=12 13=13",
    },
    "J4": {
        "Sim.Device": "SUBCKT",
        "Sim.Name": "SIG2",
        "Sim.Library": "spice/headcircuit.lib",
        "Sim.Pins": "1=1 2=2",
    },
}


def write_headcircuit_lib() -> None:
    """Rewrite lib with vendor includes + dual wrappers. Keep stubs for unavailable parts."""
    text = f"""* HeadCircuit SPICE models (ngspice / KiCad).
* Vendor sources under spice/vendor/. Paths are relative to the project directory.

.include spice/vendor/ti_opa161x/OPA161x.LIB
.include spice/vendor/ti_opa1656_real/OPA1656.LIB
.include spice/vendor/ne5532_ti_macromodel.lib
.include spice/vendor/diodes_BSS138W.spice.txt
.include spice/vendor/diodes_BSS84V.spice.txt
.include spice/vendor/st_BD139_pspice.lib
.include spice/vendor/st_BD140_pspice.lib

* Dual wrappers: KiCad pin order OUTA INA- INA+ VEE INB+ INB- OUTB VCC
.subckt hc_ne5532 out1 inm1 inp1 vee inp2 inm2 out2 vcc
X1 inp1 inm1 vcc vee out1 NE5532_1
X2 inp2 inm2 vcc vee out2 NE5532_1
.ends

.subckt hc_opa1612 out1 inm1 inp1 vee inp2 inm2 out2 vcc
X1 inp1 inm1 vcc vee out1 OPA161x
X2 inp2 inm2 vcc vee out2 OPA161x
.ends

.subckt hc_opa1656 out1 inm1 inp1 vee inp2 inm2 out2 vcc
X1 inp1 inm1 vcc vee out1 OPA1656
X2 inp2 inm2 vcc vee out2 OPA1656
.ends

* Diodes Inc MOSFET models are D-G-S; wrap to keep name BSS138/BSS84.
.subckt BSS138 D G S
X1 D G S BSS138W
.ends

.subckt BSS84 D G S
X1 D G S BSS84V
.ends

.model BAT54 D(IS=1e-7 N=1.05 RS=4 CJO=10p VJ=0.35 M=0.4 BV=30)
.model 1N4148W D(IS=2.5n RS=0.6 N=1.7 CJO=4p M=0.33 TT=5n BV=100)
.model 1N4002 D(IS=7n RS=0.04 N=1.5 CJO=25p M=0.33 TT=5u BV=100 IBV=5u)

* Common-anode dual Schottky. Pins: K1 K2 A
.subckt BAT54A K1 K2 A
D1 A K1 BAT54
D2 A K2 BAT54
.ends

* Regulators: behavioral stand-ins (no public unencrypted vendor SPICE found).
.subckt L78L05 OUT GND IN
Vreg OUT GND DC 5
Rin IN GND 100k
.ends

.subckt L79L05 GND VI VO
Vreg VO GND DC -5
Rin VI GND 100k
.ends

.subckt LM317L ADJ VO VI
Eref VO ADJ VALUE = {{1.25}}
Rpass VI VO 0.3
.ends

.subckt LM337 ADJ VI VO
Eref ADJ VO VALUE = {{1.25}}
Rpass VO VI 0.3
.ends

* Quiescent stand-in (full PCM3060 SPICE not published).
.subckt PCM3060 MC MD DOUT LRCK1 BCK1 SCKI1 VDD DGND SCKI2 BCK2 LRCK2 DIN ZEROR ZEROL RST SGND VOUTRM VOUTRP VOUTLM VOUTLP VCOM AGND2 AGND1 VCC VINL VINR MS MODE
Vcom VCOM AGND1 DC 2.5
Eorp VOUTRP AGND1 VCOM AGND1 1
Eorm VOUTRM AGND1 VCOM AGND1 1
Eolp VOUTLP AGND1 VCOM AGND1 1
Eolm VOUTLM AGND1 VCOM AGND1 1
RinL VINL AGND1 20k
RinR VINR AGND1 20k
Rag AGND2 AGND1 0.01
Rsg SGND DGND 0.01
R1 MC DGND 10Meg
R2 MD DGND 10Meg
R3 DOUT DGND 10Meg
R4 LRCK1 DGND 10Meg
R5 BCK1 DGND 10Meg
R6 SCKI1 DGND 10Meg
R7 SCKI2 DGND 10Meg
R8 BCK2 DGND 10Meg
R9 LRCK2 DGND 10Meg
R10 DIN DGND 10Meg
R11 ZEROR DGND 10Meg
R12 ZEROL DGND 10Meg
R13 RST DGND 10Meg
R14 MS DGND 10Meg
R15 MODE DGND 10Meg
Rvdd VDD DGND 100k
Rvcc VCC AGND1 100k
.ends

* Mid-scale linear stand-in for DS1882 (no public SPICE).
.subckt DS1882E GND A2 A1 VM A0 W0 L0 H0 L1 H1 W1 CE SDA SCL VCC VDD
Rh0a H0 W0 22.5k
Rh0b W0 L0 22.5k
Rh1a H1 W1 22.5k
Rh1b W1 L1 22.5k
Ra2 A2 GND 10Meg
Ra1 A1 GND 10Meg
Ra0 A0 GND 10Meg
Rce CE VDD 10Meg
Rsda SDA VDD 10Meg
Rscl SCL VDD 10Meg
Rvm VM GND 10Meg
.ends

.subckt PWR3 1 2 3
V33 1 2 DC 3.3
V12 3 2 DC 12
.ends

.subckt PLAY_HEAD 1 2 3 4
VacR 1 2 DC 0 AC 1m
VacL 4 3 DC 0 AC 1m
Rb2 2 0 10Meg
Rb3 3 0 10Meg
.ends

.subckt REC_HEAD 1 2 3 4
Rh1 1 2 300
Lh1 1 2 80m
Rh4 4 3 300
Lh4 4 3 80m
.ends

* SONY TC-K222ESA erase head equivalent (P/N 1-543-836-11)
* Service: Ierase=110±10mA, fosc=160±6kHz; L≈300uH with C56=3.3nF, Rs≈4Ω
.subckt ERASE_HEAD 1 2
Rs 1 mid 4
Ls mid 2 300u
.ends

.subckt SIG2 1 2
Vin 1 0 DC 0
Rfloat 2 0 1G
.ends

.subckt SIG3 1 2 3
Va 1 2 DC 0
Vb 3 2 DC 0
.ends

.subckt SOC13 1 2 3 4 5 6 7 8 9 10 11 12 13
R1 1 0 10Meg
R2 2 0 10Meg
R3 3 0 10Meg
R4 4 0 10Meg
R5 5 0 10Meg
R6 6 0 10Meg
R7 7 0 10Meg
R8 8 0 10Meg
R9 9 0 10Meg
R10 10 0 10Meg
R11 11 0 10Meg
R12 12 0 10Meg
R13 13 0 10Meg
.ends
"""
    LIB.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {LIB} ({LIB.stat().st_size} bytes)")


def prop_block(name: str, value: str, at: str = "0 0 0") -> str:
    return (
        f'\t\t(property "{name}" "{value}"\n'
        f"\t\t\t(at {at})\n"
        f"\t\t\t(hide yes)\n"
        f"\t\t\t(show_name no)\n"
        f"\t\t\t(do_not_autoplace no)\n"
        f"\t\t\t(effects\n"
        f"\t\t\t\t(font\n"
        f"\t\t\t\t\t(size 1.27 1.27)\n"
        f"\t\t\t\t)\n"
        f"\t\t\t)\n"
        f"\t\t)\n"
    )


def strip_sim_props(block: str) -> str:
    """Remove only Sim.* property s-expr blocks (tight match, no spanning)."""
    out = []
    i = 0
    marker = '\t\t(property "Sim.'
    while True:
        j = block.find(marker, i)
        if j < 0:
            out.append(block[i:])
            break
        out.append(block[i:j])
        # find matching close at indent of this property: line that is exactly '\t\t)'
        k = j
        depth = 0
        end = None
        while k < len(block):
            if block.startswith("\t\t(property ", k) or (
                k == j and block.startswith(marker, k)
            ):
                # start of this property
                pass
            # scan char by char for this property only
            if block[k] == "(":
                depth += 1
            elif block[k] == ")":
                depth -= 1
                if depth == 0:
                    end = k + 1
                    break
            k += 1
        if end is None:
            out.append(block[j:])
            break
        # skip trailing newline after property
        if end < len(block) and block[end] == "\n":
            end += 1
        i = end
    return "".join(out)


def upsert_sim_props(block: str, props: dict[str, str]) -> str:
    """Insert or replace Sim.* properties inside one symbol instance block."""
    block = strip_sim_props(block)
    insert_at = None
    for marker in ('\t\t(pin "', "\t\t(instances"):
        i = block.find(marker)
        if i >= 0 and (insert_at is None or i < insert_at):
            insert_at = i
    if insert_at is None:
        return block
    at = "0 0 0"
    m = re.search(r'\(property "Reference" "[^"]*"\s*\n\s*\(at ([^\)]+)\)', block)
    if m:
        at = m.group(1).strip()
    injected = "".join(prop_block(k, v, at) for k, v in props.items())
    return block[:insert_at] + injected + block[insert_at:]


def iter_symbol_instances(text: str):
    """Yield (start, end, block) for top-level symbol instances only."""
    key = "\n\t(symbol\n\t\t(lib_id "
    start = 0
    while True:
        i = text.find(key, start)
        if i < 0:
            return
        # find end: next top-level symbol or sheet_instances / end
        next_i = text.find(key, i + 1)
        end_markers = ["\n\t(sheet_instances", "\n\t(embedded_fonts", "\n)"]
        end = len(text)
        if next_i >= 0:
            end = next_i
        for em in end_markers:
            j = text.find(em, i + 1)
            if j >= 0:
                end = min(end, j)
        block = text[i:end]
        # trim to closing \n\t) of this symbol
        # last \n\t) before end
        close = block.rfind("\n\t)")
        if close >= 0:
            block = block[: close + 3]  # include \n\t)
            end = i + close + 3
        yield i, end, block
        start = end


def patch_schematic(text: str) -> tuple[str, int]:
    count = 0
    pieces: list[str] = []
    last = 0
    for start, end, block in iter_symbol_instances(text):
        pieces.append(text[last:start])
        rm = re.search(r'\(property "Reference" "([^"]+)"', block)
        vm = re.search(r'\(property "Value" "([^"]+)"', block)
        if not rm:
            pieces.append(block)
            last = end
            continue
        ref = rm.group(1)
        val = vm.group(1) if vm else ""
        props = None
        if ref in SIM_BY_REF:
            props = SIM_BY_REF[ref]
        elif val in SIM_BY_VALUE:
            props = SIM_BY_VALUE[val]
        if props:
            new_block = upsert_sim_props(block, props)
            # never allow a target block to shrink (props add size)
            if len(new_block) < len(block):
                raise RuntimeError(f"block shrank for {ref}: {len(block)}->{len(new_block)}")
            pieces.append(new_block)
            count += 1
        else:
            pieces.append(block)
        last = end
    pieces.append(text[last:])
    new = "".join(pieces)

    if "(text_spice)" not in new:
        spice_text = f"""\t(text ".include spice/headcircuit.lib\\n.ac dec 20 10 200k\\n.tran 1u 2m"
\t\t(exclude_from_sim no)
\t\t(at 20 20 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uuid.uuid4()}")
\t\t(text_spice)
\t)
"""
        marker = "\t(sheet_instances"
        i = new.rfind(marker)
        if i < 0:
            raise RuntimeError("sheet_instances not found")
        new = new[:i] + spice_text + new[i:]
        count += 1
    return new, count


def main() -> None:
    write_headcircuit_lib()
    if not BACKUP.exists():
        shutil.copy2(SCH, BACKUP)
        print(f"backup {BACKUP}")
    else:
        print(f"backup exists {BACKUP}")

    original = SCH.read_bytes()
    text = original.decode("utf-8")
    if text.count("(") != text.count(")"):
        raise SystemExit("refusing: unbalanced parens in original")

    new_text, n = patch_schematic(text)
    if new_text.count("(") != new_text.count(")"):
        raise SystemExit("refusing to write: unbalanced parens after patch")
    new_bytes = new_text.encode("utf-8")
    if len(new_bytes) <= len(original):
        raise SystemExit(
            f"refusing to write: size did not grow {len(original)} -> {len(new_bytes)}"
        )
    SCH.write_bytes(new_bytes)
    print(f"patched {SCH}: {len(original)} -> {len(new_bytes)} bytes, updates={n}")


if __name__ == "__main__":
    main()
