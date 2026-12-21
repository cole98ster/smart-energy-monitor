"""Generate the Rev A KiCad schematic and two-layer PCB.

Run with KiCad's bundled Python (pcbnew is required). The CAD files are also
checked into the repository so editing them does not require this generator.
"""
from pathlib import Path
import os
import uuid
import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "hardware"
LIB = Path(os.environ.get("KICAD_FOOTPRINT_DIR", r"C:\Program Files\KiCad\10.0\share\kicad\footprints"))
TB = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
R = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
PARTS = {
    # ref: value, footprint, position mm, rotation, pad-to-net mapping
    "J1": ("SUPPLY", TB, (108, 84), 0, {1: "VIN", 2: "GND"}),
    "J2": ("LOAD", TB, (143, 84), 0, {1: "VOUT", 2: "GND"}),
    "R1": ("0.1R 1W 1%", "Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder", (127, 86), 0, {1: "VIN", 2: "VOUT"}),
    "R2": ("10R", R, (133, 92), 0, {1: "VIN", 2: "SENSE+"}),
    "R3": ("10R", R, (133, 96), 0, {1: "VOUT", 2: "SENSE-"}),
    "U1": ("INA219BID", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", (125, 101), 0, {1: "GND", 2: "GND", 3: "SDA", 4: "SCL", 5: "3V3", 6: "GND", 7: "SENSE-", 8: "SENSE+"}),
    "C1": ("100nF", "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder", (133, 105), 0, {1: "3V3", 2: "GND"}),
    "R4": ("4.7k", R, (115, 105), 0, {1: "3V3", 2: "SDA"}),
    "R5": ("4.7k", R, (115, 109), 0, {1: "3V3", 2: "SCL"}),
    "J3": ("ESP32 I2C", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", (126, 115), 90, {1: "3V3", 2: "GND", 3: "SDA", 4: "SCL"}),
}

def mm(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))

def build_pcb(symbol_ids):
    board = p.BOARD()
    nets = {}
    pads = {}
    for name in sorted({n for part in PARTS.values() for n in part[4].values()}):
        nets[name] = p.NETINFO_ITEM(board, "/" + name)
        board.Add(nets[name])
    for ref, (value, footprint, pos, angle, mapping) in PARTS.items():
        library, name = footprint.split(":")
        fp = p.FootprintLoad(str(LIB / f"{library}.pretty"), name)
        if not fp:
            raise ValueError(footprint)
        fp.SetFPID(p.LIB_ID(library, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        path = p.KIID_PATH()
        path.push_back(p.KIID(symbol_ids[ref]))
        fp.SetPath(path)
        fp.SetPosition(mm(*pos))
        fp.SetOrientationDegrees(angle)
        fp.Value().SetVisible(False)
        board.Add(fp)
        for pad in fp.Pads():
            num = int(pad.GetNumber())
            pad.SetNet(nets[mapping[num]])
            point = pad.GetPosition()
            pads[(ref, num)] = (p.ToMM(point.x), p.ToMM(point.y))

    def trace(net, points, width=0.3, layer=p.F_Cu):
        for start, end in zip(points, points[1:]):
            if start == end:
                continue
            track = p.PCB_TRACK(board)
            track.SetStart(mm(*start))
            track.SetEnd(mm(*end))
            track.SetWidth(p.FromMM(width))
            track.SetLayer(layer)
            track.SetNet(nets[net])
            board.Add(track)

    def via(net, point):
        item = p.PCB_VIA(board)
        item.SetPosition(mm(*point))
        item.SetWidth(p.FromMM(0.8))
        item.SetDrill(p.FromMM(0.4))
        item.SetViaType(p.VIATYPE_THROUGH)
        item.SetLayerPair(p.F_Cu, p.B_Cu)
        item.SetNet(nets[net])
        board.Add(item)

    def pad(ref, number):
        return pads[(ref, number)]

    # High-current path and independent sense taps at shunt pads.
    trace("VIN", [pad("J1", 1), (108, 90), (119.95, 90), pad("R1", 1)], 1.5)
    trace("VOUT", [pad("R1", 2), (141, 86), pad("J2", 1)], 1.5)
    trace("VIN", [pad("R1", 1), (123.95, 92), pad("R2", 1)])
    trace("VOUT", [pad("R1", 2), (130.05, 89)])
    via("VOUT", (130.05, 89))
    trace("VOUT", [(130.05, 89), (130.05, 96)], layer=p.B_Cu)
    via("VOUT", (130.05, 96))
    trace("VOUT", [(130.05, 96), pad("R3", 1)])
    trace("SENSE+", [pad("R2", 2), (137, 92), (137, 98), (128.57, 98), pad("U1", 8)])
    trace("SENSE-", [pad("R3", 2), (135.5, 96)])
    via("SENSE-", (135.5, 96))
    trace("SENSE-", [(135.5, 96), (131.2, 100.365)], layer=p.B_Cu)
    via("SENSE-", (131.2, 100.365))
    trace("SENSE-", [(131.2, 100.365), pad("U1", 7)])

    trace("GND", [pad("U1", 1), pad("U1", 2), (120.5, 100.365)])
    via("GND", (120.5, 100.365))
    trace("GND", [pad("U1", 6), (129.3, 101.635)])
    via("GND", (129.3, 101.635))
    trace("GND", [pad("C1", 2), (135.5, 105)])
    via("GND", (135.5, 105))
    trace("3V3", [pad("U1", 5), (129.57, 105), pad("C1", 1)])
    trace("3V3", [pad("U1", 5), (126, 104.38), (126, 113), pad("J3", 1)])
    trace("3V3", [pad("R4", 1), pad("R5", 1), (114, 113), (126, 113)])

    trace("SDA", [pad("U1", 3), (121, 101.635), (117.635, 105), pad("R4", 2)])
    via("SDA", (121, 101.635))
    trace("SDA", [(121, 101.635), (131.08, 111.715), pad("J3", 3)], layer=p.B_Cu)
    trace("SCL", [pad("U1", 4), (121, 102.905), (119, 104.905), (119, 108), (118, 109), pad("R5", 2)])
    via("SCL", (119, 108))
    trace("SCL", [(119, 108), (121, 110), (121, 117.5), (133.62, 117.5), pad("J3", 4)], layer=p.B_Cu)
    for a, b in zip([(103, 76), (154, 76), (154, 120), (103, 120)],
                    [(154, 76), (154, 120), (103, 120), (103, 76)]):
        line = p.PCB_SHAPE(board)
        line.SetShape(p.SHAPE_T_SEGMENT)
        line.SetStart(mm(*a))
        line.SetEnd(mm(*b))
        line.SetLayer(p.Edge_Cuts)
        line.SetWidth(p.FromMM(0.05))
        board.Add(line)
    for label, point in [("DC ENERGY / REV A", (129, 79)), ("+ IN -", (110.5, 90.5)),
                         ("+ LOAD -", (145.5, 90.5)), ("3V3", (126, 117.8)), ("GND", (128.54, 117.8)),
                         ("SDA", (131.08, 117.8)), ("SCL", (133.62, 117.8))]:
        text = p.PCB_TEXT(board)
        text.SetText(label)
        text.SetPosition(mm(*point))
        text.SetTextSize(mm(0.8, 0.8))
        text.SetTextThickness(p.FromMM(0.15))
        text.SetLayer(p.F_SilkS)
        board.Add(text)
    zone = p.ZONE(board)
    zone.SetLayer(p.B_Cu)
    zone.SetNet(nets["GND"])
    zone.SetLocalClearance(p.FromMM(0.3))
    zone.SetThermalReliefGap(p.FromMM(0.35))
    zone.SetThermalReliefSpokeWidth(p.FromMM(0.5))
    poly = zone.Outline()
    poly.NewOutline()
    for point in [(103.5, 76.5), (153.5, 76.5), (153.5, 119.5), (103.5, 119.5)]:
        poly.Append(*mm(*point))
    board.Add(zone)
    p.ZONE_FILLER(board).Fill(board.Zones())
    p.SaveBoard(str(OUT / "energy_monitor.kicad_pcb"), board)

def build_schematic():
    """Create a self-contained KiCad schematic with embedded local symbols."""
    def uid():
        return str(uuid.uuid4())

    def prop(name, value, x, y, hide=False):
        return (f'(property "{name}" "{value}" (at {x} {y} 0) '
                f'(effects (font (size 1.27 1.27)) {"(hide yes)" if hide else ""}))')

    # Each entry: symbol location and pins (number, label, relative x/y, angle, type).
    def two_pins():
        return [(1, "1", -5.08, 0, 0, "passive"), (2, "2", 5.08, 0, 180, "passive")]

    layout = {
        "J1": ((38.1, 45.72), [(1, "IN+", -10.16, 1.27, 0, "passive"), (2, "IN-", -10.16, -1.27, 0, "passive")]),
        "J2": ((160.02, 45.72), [(1, "OUT+", 10.16, 1.27, 180, "passive"), (2, "OUT-", 10.16, -1.27, 180, "passive")]),
        "R1": ((99.06, 45.72), two_pins()),
        "R2": ((63.5, 66.04), two_pins()), "R3": ((63.5, 78.74), two_pins()),
        "U1": ((119.38, 78.74), [(8, "IN+", -15.24, 5.08, 0, "input"), (7, "IN-", -15.24, 2.54, 0, "input"),
                                    (5, "VS", -15.24, 0, 0, "power_in"), (6, "GND", -15.24, -2.54, 0, "power_in"),
                                    (3, "SDA", 15.24, 5.08, 180, "bidirectional"), (4, "SCL", 15.24, 2.54, 180, "input"),
                                    (2, "A0", 15.24, 0, 180, "input"), (1, "A1", 15.24, -2.54, 180, "input")]),
        "C1": ((63.5, 96.52), two_pins()), "R4": ((157.48, 66.04), two_pins()),
        "R5": ((157.48, 96.52), two_pins()),
        "J3": ((223.52, 78.74), [(1, "3V3", -12.7, 3.81, 0, "power_out"), (2, "GND", -12.7, 1.27, 0, "power_out"),
                                 (3, "SDA", -12.7, -1.27, 0, "bidirectional"), (4, "SCL", -12.7, -3.81, 0, "passive")]),
    }
    root_id = uid()
    library = []
    instances = []
    library_file = []
    symbol_ids = {}
    for ref, (value, footprint, _, _, mapping) in PARTS.items():
        (x, y), pins = layout[ref]
        symbol_name = f"{ref}_{value.split()[0].replace('.', '_')}"
        lib_id = f"EnergyMonitor:{symbol_name}"
        is_passive = ref.startswith(("R", "C"))
        half_width = 2.54 if is_passive else abs(pins[0][2]) - 2.54
        half_height = 1.27 if is_passive else max(abs(pin[3]) for pin in pins) + 1.27
        pin_defs = []
        for number, name, px, py, angle, kind in pins:
            pin_length = 4.445 if ref == "C1" else 2.54
            pin_defs.append(f'(pin {kind} line (at {px} {py} {angle}) (length {pin_length}) '
                            f'(name "{name}" (effects (font (size 1.0 1.0)))) '
                            f'(number "{number}" (effects (font (size 0.9 0.9)))))')
        graphic = (f'(rectangle (start {-half_width} {half_height}) (end {half_width} {-half_height}) '
                   '(stroke (width 0.254) (type default)) (fill (type background)))')
        if ref == "C1":
            graphic = " ".join(f'(polyline (pts (xy {x} -1.6) (xy {x} 1.6)) '
                               '(stroke (width 0.254) (type default)) (fill (type none)))' for x in (-0.635, 0.635))
        body = (f'(pin_names (offset 0.5) {"(hide yes)" if is_passive else ""}) '
                f'{"(pin_numbers (hide yes))" if is_passive else ""} (exclude_from_sim no) (in_bom yes) (on_board yes) '
                f'{prop("Reference", ref[0], 0, half_height + 2.54)} '
                f'{prop("Value", value, 0, -half_height - 2.54)} '
                f'{prop("Footprint", footprint, 0, 0, True)} '
                f'(symbol "{symbol_name}_0_1" {graphic}) '
                f'(symbol "{symbol_name}_1_1" {" ".join(pin_defs)})')
        library.append(f'(symbol "{lib_id}" {body})')
        library_file.append(f'(symbol "{symbol_name}" {body})')
        instance_id = uid()
        symbol_ids[ref] = instance_id
        inst = (f'(symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) '
                f'(uuid "{instance_id}") {prop("Reference", ref, x, y - half_height - 2.54)} '
                f'{prop("Value", value, x, y + half_height + 2.54)} '
                f'{prop("Footprint", footprint, x, y, True)} '
                f'(instances (project "energy_monitor" (path "/{root_id}" (reference "{ref}") (unit 1)))))')
        instances.append(inst)
        for number, _, px, py, angle, _ in pins:
            sx, sy = x + px, y - py
            ex = sx - 5.08 if angle == 0 else sx + 5.08
            label_angle = 180 if angle == 0 else 0
            justify = "right" if angle == 0 else "left"
            instances.append(f'(wire (pts (xy {sx:.2f} {sy:.2f}) (xy {ex:.2f} {sy:.2f})) '
                             f'(stroke (width 0) (type default)) (uuid "{uid()}"))')
            instances.append(f'(label "{mapping[number]}" (at {ex:.2f} {sy:.2f} {label_angle}) '
                             f'(effects (font (size 1.27 1.27)) (justify {justify} bottom)) (uuid "{uid()}"))')

    for text, x, y in [("CURRENT PATH | 0-12V DC, 1A maximum", 99.06, 30.48),
                      ("MONITOR AND I2C | USB-powered ESP32 supplies 3.3V", 129.54, 55.88),
                      ("J3 to ESP32: 1=3V3, 2=GND, 3=GPIO21, 4=GPIO22", 129.54, 113.03),
                      ("Use a current-limited isolated DC supply. Never connect mains.", 129.54, 120.65)]:
        instances.append(f'(text "{text}" (at {x} {y} 0) (effects (font (size 1.8 1.8))) (uuid "{uid()}"))')

    (OUT / "energy_monitor.kicad_sch").write_text(
        f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{root_id}") (paper "A4") '
        '(title_block (title "Smart DC Energy Monitor") (rev "A") (comment 1 "Prototype / verify before fabrication")) '
        f'(lib_symbols {" ".join(library)}) {" ".join(instances)} (sheet_instances (path "/" (page "1"))))', encoding="utf-8")
    (OUT / "energy_monitor.kicad_sym").write_text(
        f'(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor") {" ".join(library_file)})', encoding="utf-8")
    (OUT / "sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "EnergyMonitor") (type "KiCad") '
                                        '(uri "${KIPRJMOD}/energy_monitor.kicad_sym") (options "") (descr "Rev A custom symbols")))', encoding="utf-8")
    return symbol_ids


if __name__ == "__main__":
    build_pcb(build_schematic())
