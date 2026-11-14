"""Attach KiCad ngspice models to HeadCircuit.kicad_sch. One-shot, idempotent."""
import shutil
import uuid
from pathlib import Path

ROOT = Path(r"C:\proj\Omakase\circuit\Omakase")
SCH = ROOT / "HeadCircuit.kicad_sch"
LIB = "${KIPRJMOD}/spice/headcircuit.lib"

PROP = """\t\t(property "{name}" "{value}"
\t\t\t(at 0 0 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(hide yes)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t)
\t\t\t)
\t\t)
"""


def uid():
    return str(uuid.uuid4())


def find_matching(text, start):
    depth = 0
    for j, ch in enumerate(text[start:], start):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return j + 1
    raise RuntimeError("unbalanced")


def insert_lib_props(text, symbol, props):
    token = f'(symbol "{symbol}"'
    start = text.find(token)
    if start < 0:
        raise SystemExit(f"missing symbol {symbol}")
    end = find_matching(text, start)
    block = text[start:end]
    child = block.find('\n\t\t\t(symbol "')
    if child < 0:
        child = block.find('\n\t\t(symbol "')
    if child < 0:
        raise SystemExit(f"no child symbol in {symbol}")
    header = block[:child]
    added = []
    for name, value in props.items():
        if f'(property "{name}"' in header:
            continue
        added.append(PROP.format(name=name, value=value))
    if not added:
        return text
    return text[: start + child] + "\n" + "".join(added) + text[start + child :]


def instance_blocks(text, lib_end):
    idx = lib_end
    while True:
        k = text.find("\n\t(symbol\n", idx)
        if k < 0:
            return
        start = k + 1
        end = find_matching(text, start)
        yield start, end
        idx = end


def reference_of(block):
    key = '(property "Reference" "'
    i = block.find(key)
    if i < 0:
        return None
    j = i + len(key)
    return block[j : block.find('"', j)]


def add_instance_props(block, props):
    if '(property "Sim.Device"' in block:
        return block
    pin = block.find('\n\t\t(pin "')
    if pin < 0:
        pin = block.find("\n\t\t(instances")
    if pin < 0:
        raise SystemExit("instance has no pin/instances")
    return block[:pin] + "\n" + "".join(PROP.format(name=n, value=v) for n, v in props.items()) + block[pin:]


def main():
    backup = ROOT / "HeadCircuit.kicad_sch.bak_before_spice"
    if not backup.exists():
        shutil.copy2(SCH, backup)
    text = SCH.read_text(encoding="utf-8")
    original_len = len(text)
    if original_len < 500_000 or not text.startswith("(kicad_sch"):
        raise SystemExit("schematic does not look intact")

    lib_models = {
        "Amplifier_Operational:NE5532": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "hc_opamp_dual",
            "Sim.Library": LIB,
            "Sim.Pins": "1=out1 2=in1- 3=in1+ 4=vee 5=in2+ 6=in2- 7=out2 8=vcc",
            "Sim.Params": "POLE=100 GAIN=100k VOFF=0.5m ROUT=20",
        },
        "Amplifier_Operational:OPA1656ID": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "hc_opamp_dual",
            "Sim.Library": LIB,
            "Sim.Pins": "1=out1 2=in1- 3=in1+ 4=vee 5=in2+ 6=in2- 7=out2 8=vcc",
            "Sim.Params": "POLE=530 GAIN=100k VOFF=0.5m ROUT=10",
        },
        "Amplifier_Operational:OPA1612AxD": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "hc_opamp_dual",
            "Sim.Library": LIB,
            "Sim.Pins": "1=out1 2=in1- 3=in1+ 4=vee 5=in2+ 6=in2- 7=out2 8=vcc",
            "Sim.Params": "POLE=400 GAIN=100k VOFF=0.1m ROUT=10",
        },
        "Audio:PCM3060": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "PCM3060",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28",
        },
        "Potentiometer_Digital:DS1882E": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "DS1882E",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16",
        },
        "Regulator_Linear:L78L05_SOT89": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "L78L05",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3",
        },
        "Regulator_Linear:L79L05_SOT89": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "L79L05",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3",
        },
        "Regulator_Linear:LM317L_SOT-89": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "LM317L",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3",
        },
        "Regulator_Linear:LM337_SOT223": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "LM337",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3",
        },
        "Transistor_BJT:BD139": {
            "Sim.Library": LIB,
            "Sim.Name": "BD139",
            "Sim.Type": "GUMMELPOON",
        },
        "Transistor_BJT:BD140": {
            "Sim.Library": LIB,
            "Sim.Name": "BD140",
            "Sim.Type": "GUMMELPOON",
        },
        "Transistor_FET:BSS138": {
            "Sim.Device": "NMOS",
            "Sim.Type": "VDMOS",
            "Sim.Name": "BSS138",
            "Sim.Library": LIB,
            "Sim.Pins": "1=G 2=S 3=D",
        },
        "Transistor_FET:BSS84": {
            "Sim.Device": "PMOS",
            "Sim.Type": "VDMOS",
            "Sim.Name": "BSS84",
            "Sim.Library": LIB,
            "Sim.Pins": "1=G 2=S 3=D",
        },
        "Diode:BAT54A": {
            "Sim.Device": "SUBCKT",
            "Sim.Name": "BAT54A",
            "Sim.Library": LIB,
            "Sim.Pins": "1 2 3",
        },
    }
    for symbol, props in lib_models.items():
        text = insert_lib_props(text, symbol, props)

    connectors = {
        "J1": ("PLAY_HEAD", "1 2 3 4"),
        "J2": ("PWR3", "1 2 3"),
        "J3": ("SOC13", "1 2 3 4 5 6 7 8 9 10 11 12 13"),
        "J4": ("SIG2", "1 2"),
        "J5": ("SIG3", "1 2 3"),
        "J6": ("ERASE_HEAD", "1 2"),
        "J7": ("REC_HEAD", "1 2 3 4"),
    }

    lib_end = find_matching(text, text.find("(lib_symbols"))
    pieces = []
    cursor = 0
    found = set()
    for start, end in instance_blocks(text, lib_end):
        block = text[start:end]
        ref = reference_of(block)
        pieces.append(text[cursor:start])
        if ref in connectors:
            name, pins = connectors[ref]
            block = add_instance_props(
                block,
                {
                    "Sim.Device": "SUBCKT",
                    "Sim.Name": name,
                    "Sim.Library": LIB,
                    "Sim.Pins": pins,
                },
            )
            found.add(ref)
        pieces.append(block)
        cursor = end
    pieces.append(text[cursor:])
    text = "".join(pieces)
    missing = set(connectors) - found
    if missing:
        raise SystemExit(f"connectors not found: {missing}")

    if '(symbol "Simulation_SPICE:VDC"' not in text:
        vdc = vdc_symbol()
        lib_start = text.find("(lib_symbols")
        lib_end = find_matching(text, lib_start)
        text = text[: lib_end - 1] + vdc + text[lib_end - 1 :]

    if '(property "Reference" "V18"' not in text:
        extra = sim_sources()
        marker = "\n\t(embedded_fonts no)\n)\n"
        if not text.endswith(marker):
            raise SystemExit("unexpected schematic ending")
        text = text[: -len(marker)] + extra + marker

    if text.count("(") != text.count(")"):
        raise SystemExit("paren mismatch after edit")
    if len(text) < original_len:
        raise SystemExit("schematic shrank, refusing to write")
    if "DS1882E" not in text or "OPA1656" not in text:
        raise SystemExit("content check failed")
    SCH.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {SCH} chars {len(text)} (was {original_len})")


def vdc_symbol():
    return f"""
\t\t(symbol "Simulation_SPICE:VDC"
\t\t\t(pin_numbers (hide yes))
\t\t\t(pin_names (offset 0.0254))
\t\t\t(exclude_from_sim no)
\t\t\t(in_bom no)
\t\t\t(on_board no)
\t\t\t(in_pos_files no)
\t\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t\t(property "Reference" "V"
\t\t\t\t(at 2.54 2.54 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(effects (font (size 1.27 1.27)) (justify left))
\t\t\t)
\t\t\t(property "Value" "1"
\t\t\t\t(at 2.54 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(effects (font (size 1.27 1.27)) (justify left))
\t\t\t)
\t\t\t(property "Footprint" ""
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t)
\t\t\t(property "Datasheet" ""
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t)
\t\t\t(property "Description" "SPICE DC voltage source"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t)
\t\t\t(property "Sim.Pins" "1=+ 2=-"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t)
\t\t\t(property "Sim.Type" "DC"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t)
\t\t\t(property "Sim.Device" "V"
\t\t\t\t(at 0 0 0)
\t\t\t\t(show_name no)
\t\t\t\t(do_not_autoplace no)
\t\t\t\t(hide yes)
\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t)
\t\t\t(symbol "VDC_0_1"
\t\t\t\t(circle (center 0 0) (radius 2.54)
\t\t\t\t\t(stroke (width 0.254) (type default))
\t\t\t\t\t(fill (type background))
\t\t\t\t)
\t\t\t\t(text "+" (at 0 1.905 0) (effects (font (size 1.27 1.27))))
\t\t\t)
\t\t\t(symbol "VDC_1_1"
\t\t\t\t(pin passive line (at 0 5.08 270) (length 2.54)
\t\t\t\t\t(name "+" (effects (font (size 1.27 1.27))))
\t\t\t\t\t(number "1" (effects (font (size 1.27 1.27))))
\t\t\t\t)
\t\t\t\t(pin passive line (at 0 -5.08 90) (length 2.54)
\t\t\t\t\t(name "-" (effects (font (size 1.27 1.27))))
\t\t\t\t\t(number "2" (effects (font (size 1.27 1.27))))
\t\t\t\t)
\t\t\t)
\t\t\t(embedded_fonts no)
\t\t)
"""


def glabel(name, x, y):
    return f"""\t(global_label "{name}"
\t\t(shape bidirectional)
\t\t(at {x} {y} 0)
\t\t(effects (font (size 1.27 1.27)) (justify left))
\t\t(uuid "{uid()}")
\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}"
\t\t\t(at {x} {y} 0)
\t\t\t(effects (font (size 1.27 1.27)) (justify left) (hide yes))
\t\t)
\t)
"""


def source(ref, value, x, y):
    return f"""\t(symbol
\t\t(lib_id "Simulation_SPICE:VDC")
\t\t(at {x} {y} 0)
\t\t(unit 1)
\t\t(body_style 1)
\t\t(exclude_from_sim no)
\t\t(in_bom no)
\t\t(on_board no)
\t\t(in_pos_files no)
\t\t(dnp no)
\t\t(uuid "{uid()}")
\t\t(property "Reference" "{ref}"
\t\t\t(at {x + 3.81} {y - 2.54} 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Value" "{value}"
\t\t\t(at {x + 3.81} {y} 0)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at {x} {y} 0)
\t\t\t(hide yes)
\t\t\t(show_name no)
\t\t\t(do_not_autoplace no)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(pin "1" (uuid "{uid()}"))
\t\t(pin "2" (uuid "{uid()}"))
\t\t(instances
\t\t\t(project "HeadCircuit"
\t\t\t\t(path "/71885d2f-6132-478e-bec7-4d8c18a5cf57"
\t\t\t\t\t(reference "{ref}")
\t\t\t\t\t(unit 1)
\t\t\t\t)
\t\t\t)
\t\t)
\t)
"""


def sim_sources():
    # Symbol y is up. Pin 1 sits 5.08 mm above the anchor, pin 2 below.
    note = f"""\t(text "SPICE: V18/V18N はシミュレーション専用電源。再生ヘッドは 1mV AC。"
\t\t(exclude_from_sim yes)
\t\t(at 12.7 12.7 0)
\t\t(effects (font (size 1.27 1.27)) (justify left))
\t\t(uuid "{uid()}")
\t)
\t(text ".ac dec 20 20 100k"
\t\t(exclude_from_sim no)
\t\t(at 12.7 17.78 0)
\t\t(effects (font (size 1.27 1.27)) (justify left))
\t\t(uuid "{uid()}")
\t)
"""
    # V18: + at +18V, - at GND. Anchor (25.4, 38.1) -> pin1 y=33.02, pin2 y=43.18
    # V18N: + at GND, - at -18V so the rail is 18 V below ground.
    return (
        note
        + source("V18", "18", 25.4, 38.1)
        + glabel("+18V", 25.4, 33.02)
        + glabel("GND", 25.4, 43.18)
        + source("V18N", "18", 50.8, 38.1)
        + glabel("GND", 50.8, 33.02)
        + glabel("-18V", 50.8, 43.18)
    )


def dump_connectors():
    text = SCH.read_text(encoding="utf-8")
    lib_end = find_matching(text, text.find("(lib_symbols"))
    for start, end in instance_blocks(text, lib_end):
        block = text[start:end]
        ref = reference_of(block)
        if ref and ref.startswith("J"):
            lib = block.split('(lib_id "', 1)[1].split('"', 1)[0]
            pins = [p.split('"')[1] for p in block.split('(pin "')[1:]]
            print(ref, lib, pins)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "dump":
        dump_connectors()
    else:
        main()
