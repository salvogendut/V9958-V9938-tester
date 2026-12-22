"""MSX cartridge tester: connection table, placement and edge-connector footprint.

Used by aux_projects.py. Run this file directly to rewrite the footprint.
"""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FOOTPRINT = "MSX_Slot_Edge_2x25_P2.54mm"

# MSX cartridge slot. Odd contacts are on the solder side and even contacts on
# the component side; contact 1/2 is at the right seen from the component side.
SLOT = {
    1:"~CS1", 2:"~CS2", 3:"~CS12", 4:"~SLTSL", 5:"RSV1", 6:"~RFSH", 7:"~WAIT",
    8:"~INT", 9:"~M1", 10:"~BUSDIR", 11:"~IORQ", 12:"~MREQ", 13:"~WR",
    14:"~RD", 15:"~RESET", 16:"RSV2", 17:"A9", 18:"A15", 19:"A11", 20:"A10",
    21:"A7", 22:"A6", 23:"A12", 24:"A8", 25:"A14", 26:"A13", 27:"A1", 28:"A0",
    29:"A3", 30:"A2", 31:"A5", 32:"A4", 33:"D1", 34:"D0", 35:"D3", 36:"D2",
    37:"D5", 38:"D4", 39:"D7", 40:"D6", 41:"GND", 42:"CLOCK", 43:"GND",
    44:"SW1", 45:"+5V", 46:"SW2", 47:"+5V", 48:"+12V", 49:"SOUNDIN", 50:"-12V",
}
AHC138 = {
    1:"A", 2:"B", 3:"C", 4:"~G2A", 5:"~G2B", 6:"G1", 7:"~Y7", 8:"GND",
    9:"~Y6", 10:"~Y5", 11:"~Y4", 12:"~Y3", 13:"~Y2", 14:"~Y1", 15:"~Y0", 16:"VCC",
}
SCHOTTKY = {1:"K", 2:"A"}

HOLE = "MSX_Locating_Hole_4.9mm"

# Mechanical positions are (mm right of the contact centre, mm above the board's
# bottom edge), seen from the component side. The lower outline and the holes for
# the shell posts follow the WonderTANG and MSXhdmi_tn20k cartridges. The tab for
# the Pico is WonderTANG's FPGA tab and stays above a standard shell. The right
# edge is the narrowest full-width design found (MSX-CONNECTOR, MSXgoauldSD).
LEFT, RIGHT, TOP = -55.24, 43.81, 89.53
LOWER_LEFT, STEP = -45.09, 22.86
TONGUE, SHOULDER = 32.51, 10.16
TAB, SHELL_TOP = -4.45, 65.41
CONTACT_LOW, CONTACT_HIGH = 0.45, 8.89
HOLES = {"H1":(-28.1, 21.05), "H2":(28.1, 15.95)}
OUTLINE = [(LEFT, TOP), (TAB, TOP), (TAB, SHELL_TOP), (RIGHT, SHELL_TOP),
           (RIGHT, SHOULDER), (TONGUE, SHOULDER), (TONGUE, 0.6), (TONGUE-0.6, 0),
           (0.6-TONGUE, 0), (-TONGUE, 0.6), (-TONGUE, SHOULDER),
           (LOWER_LEFT, SHOULDER), (LOWER_LEFT, STEP), (LEFT, STEP)]


def at(x, up):
    """Mechanical position to board coordinates."""
    return round(x - LEFT, 3), round(TOP - up, 3)


W, H = RIGHT - LEFT, TOP
CX = -LEFT
FINGER_Y = at(0, (CONTACT_LOW + CONTACT_HIGH)/2)[1]


def components(comp):
    axial = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
    disc = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
    dip20 = "Package_DIP:DIP-20_W7.62mm_LongPads"
    c = []
    # GP0-12 address, GP13-20 data, GP21 ROM select, GP22 /INT, GP27 clock.
    pico = {3:"GND", 8:"GND", 13:"GND", 18:"GND", 23:"GND", 28:"GND", 33:"GND",
            38:"GND", 36:"+3V3", 39:"VSYS", 27:"ROMSEL_N", 29:"MON_INT_N",
            31:"LED_GREEN", 32:"MON_CLOCK", 34:"LED_RED"}
    gpio_pin = [1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26]
    for gpio, pin in enumerate(gpio_pin):
        pico[pin] = f"P_A{gpio}" if gpio < 13 else f"P_D{gpio-13}"
    c.append(comp("A1", "RaspberryPi_Pico", "Raspberry Pi Pico",
                  "Module:RaspberryPi_Pico_Common_THT", pico))

    def buffer(ref, a_side, b_side, enable):
        # DIR is tied high: pins 2-9 are inputs and pins 18-11 are outputs.
        nets = {1:"+3V3", 10:"GND", 19:enable, 20:"+3V3"}
        for i, (a, b) in enumerate(zip(a_side, b_side)):
            nets[2+i] = a
            if b:
                nets[18-i] = b
        c.append(comp(ref, "SN74LVC245A", "SN74LVC245AN", dip20, nets))

    buffer("U1", [f"A{i}" for i in range(8)], [f"P_A{i}" for i in range(8)], "GND")
    buffer("U2", [f"A{i}" for i in range(8, 13)] + ["INT_N", "CLOCK", "GND"],
           [f"P_A{i}" for i in range(8, 13)] + ["MON_INT_N", "MON_CLOCK", None], "GND")
    buffer("U3", [f"P_D{i}" for i in range(7, -1, -1)],
           [f"D{i}" for i in range(7, -1, -1)], "ROMSEL_N")
    # /Y2 = reads of #4000-#5FFF in this slot, and only while the MSX has power.
    c.append(comp("U4", "SN74AHC138", "SN74AHC138N", "Package_DIP:DIP-16_W7.62mm_LongPads", {
        1:"A13", 2:"A14", 3:"A15", 4:"SLTSL_N", 5:"RD_N", 6:"SLOT_5V", 8:"GND",
        13:"ROMSEL_N", 16:"+3V3"}))

    slot = {4:"SLTSL_N", 8:"INT_N", 14:"RD_N", 17:"A9", 18:"A15", 19:"A11",
            20:"A10", 21:"A7", 22:"A6", 23:"A12", 24:"A8", 25:"A14", 26:"A13",
            27:"A1", 28:"A0", 29:"A3", 30:"A2", 31:"A5", 32:"A4", 33:"D1",
            34:"D0", 35:"D3", 36:"D2", 37:"D5", 38:"D4", 39:"D7", 40:"D6",
            41:"GND", 42:"CLOCK", 43:"GND", 44:"SW", 45:"SLOT_5V", 46:"SW",
            47:"SLOT_5V"}
    c.append(comp("J1", "MSX_Slot", "MSX SLOT", f"V9958-Tester:{FOOTPRINT}", slot))

    c.append(comp("D1", "D_Schottky", "1N5817",
                  "Diode_THT:D_DO-41_SOD81_P7.62mm_Horizontal", {1:"VSYS", 2:"SLOT_5V"}))
    c.append(comp("R1", "R", "470", axial, {1:"LED_GREEN", 2:"LED_G_A"}))
    c.append(comp("R2", "R", "470", axial, {1:"LED_RED", 2:"LED_R_A"}))
    c.append(comp("R3", "R", "2.2k", axial, {1:"SLOT_5V", 2:"GND"}))
    led = "LED_THT:LED_D5.0mm"
    c.append(comp("D2", "LED", "GREEN PASS", led, {1:"GND", 2:"LED_G_A"}))
    c.append(comp("D3", "LED", "RED FAIL", led, {1:"GND", 2:"LED_R_A"}))
    for ref in ("C1", "C2", "C3", "C4"):
        c.append(comp(ref, "C", "100n", disc, {1:"+3V3", 2:"GND"}))
    c.append(comp("C5", "CP", "10uF", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
                  {1:"VSYS", 2:"GND"}))
    for ref in HOLES:
        c.append(comp(ref, "MountingHole", "SHELL POST", f"V9958-Tester:{HOLE}", {}))
    return c


def project(comp, pico, lvc245):
    return {
        "date":"2026-12-22", "name":"V9958-Tester-MSX-Cartridge",
        "directory":REPO/"msx-cartridge",
        "title":"MSX V9938/V9958 Cartridge Tester", "rev":"C0.2 PROTOTYPE",
        "company":"(c) salvogendut 2026", "components":components(comp),
        "symbols":{"RaspberryPi_Pico":pico, "SN74LVC245A":lvc245,
                   "SN74AHC138":AHC138, "MSX_Slot":SLOT, "D_Schottky":SCHOTTKY},
        "size":(W, H),
        "outline":[at(*point) for point in OUTLINE],
        "pour_bottom":at(0, CONTACT_HIGH + 0.7)[1],         # no ground pour between the contacts
        "route_inset":0.15,
        "silk_blocked":[(12, 69.4, 14.2, 71.6),        # D1 cathode mark
                        (at(TAB, 0)[0]-0.5, 0, W, at(0, SHELL_TOP)[1]+0.5),
                        (0, at(0, STEP)[1]-0.5, at(LOWER_LEFT, 0)[0]+0.5, H),
                        (0, at(0, SHOULDER)[1]-0.5, W, H)],
        "notes":["All parts except the edge contacts are through-hole.",
                 "Switch the MSX off before inserting or removing the cartridge.",
                 "Prototype/unvalidated: verify mechanical fit and bus timing before relying on results."],
        "comment":"Switch the MSX off before inserting",
        "paper":"A3",
        "sheet_positions":{
            "J1":(63.5,90.17), "U1":(147.32,63.5), "U2":(147.32,114.3), "A1":(226.06,90.17),
            "U3":(309.88,63.5), "U4":(309.88,114.3),
            **{ref:(40.64 + 50.8*(i % 7), 170.18 + 30.48*(i // 7)) for i, ref in enumerate(
                ["D1","R3","C5","C1","C2","C3","C4","R1","D2","R2","D3","H1","H2"])},
        },
        "positions":{
            # Same pin span as WonderTANG's module. USB faces left, past the edge.
            "A1":(1.25,19.98,90), "J1":(CX,FINGER_Y,0),
            "U1":(10,39.9,0), "U2":(27,39.9,0), "U3":(44,39.9,0), "U4":(61,42.4,0),
            "C1":(11.3,34,0), "C2":(28.3,34,0), "C3":(45.3,34,0), "C4":(62.3,36.5,0),
            "C5":(3.5,30,0), "D1":(13,72.5,0), "R3":(13,77,0),
            "D2":(78,30,0), "D3":(89,30,0), "R1":(78,40,0), "R2":(78,47,0),
            **{ref:(*at(*spot), 0) for ref, spot in HOLES.items()},
        },
        "silk":[
            ("V9938/V9958 MSX CARTRIDGE TESTER",56,68.5,1.2,0),
            ("REV C0.2 PROTOTYPE",56,71.5,0.9,0), ("(c) salvogendut 2026",56,74,0.9,0),
            ("MSX OFF BEFORE INSERTING",56,77,1.0,0),
        ],
        "ref_positions":{}, "hide_refs":["J1","H1","H2"], "models":{"D2":("LED_D5.0mm.step", "LED_D5.0mm_Green.step")}, "full_zone_pads":[("A1","18"), ("A1","23"), ("C1","2")],
        "power_nets":["/+3V3","/VSYS","/SLOT_5V","/GND"],
    }


def write_footprints():
    length = round(CONTACT_HIGH - CONTACT_LOW, 2)
    edge = length/2 + 0.25
    lines = [f'(footprint "{FOOTPRINT}"', '  (version 20240108)',
             '  (generator "v9958-tester-generator")', '  (layer "F.Cu")',
             '  (descr "MSX cartridge edge, 50 contacts, 1.6 mm PCB, odd contacts on the back")',
             '  (attr smd exclude_from_pos_files exclude_from_bom)',
             '  (property "Reference" "J" (at 0 -6 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
             '  (property "Value" "MSX_Slot" (at 0 6 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for pin in range(1, 51):
        x = 30.48 - 2.54*((pin-1)//2)
        side = "B" if pin % 2 else "F"
        lines.append(f'  (pad "{pin}" connect rect (at {x:.2f} 0) (size 1.5 {length}) '
                     f'(layers "{side}.Cu" "{side}.Mask"))')
    for side in "FB":
        lines.append(f'  (fp_rect (start -32 {-edge:.2f}) (end 32 {edge:.2f}) (stroke (width 0.05) '
                     f'(type solid)) (fill none) (layer "{side}.CrtYd"))')
    lines.append(')')
    path = REPO/"V9958-Tester.pretty"/f"{FOOTPRINT}.kicad_mod"
    path.write_text("\n".join(lines) + "\n")
    text = "(effects (font (size 1 1) (thickness 0.15)))"
    (path.parent/f"{HOLE}.kicad_mod").write_text(f'''(footprint "{HOLE}"
  (version 20240108)
  (generator "v9958-tester-generator")
  (layer "F.Cu")
  (descr "Hole for an MSX cartridge shell post")
  (attr exclude_from_pos_files exclude_from_bom)
  (property "Reference" "H" (at 0 -5 0) (layer "F.SilkS") {text})
  (property "Value" "SHELL POST" (at 0 5 0) (layer "F.Fab") {text})
  (pad "" np_thru_hole circle (at 0 0) (size 4.9 4.9) (drill 4.9) (layers "*.Cu" "*.Mask"))
  (fp_circle (center 0 0) (end 3.5 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_circle (center 0 0) (end 3.5 0) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd"))
)
''')


if __name__ == "__main__":
    write_footprints()
