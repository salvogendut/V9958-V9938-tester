"""Adapter that puts the cartridge tester's Pico on an MSXhdmi_tn20k cartridge PCB.

It plugs into the holes of the Tang Nano 20K and carries what that board lacks
compared with our own cartridge. The Pico pins are the same, so the firmware is too.
Used by aux_projects.py. Run this file directly to rewrite the footprint.
"""

from msx_cartridge import AHC138, REPO, SCHOTTKY

FOOTPRINT = "Tang_Nano_20k_Host_Header"

# Signals of the Tang Nano 20K holes on the MSXhdmi_tn20k PCB (its "_33" nets).
# WR carries /INT once U4 pin 5 has been rewired to slot contact 8.
HOST = {
    1:"A7", 2:"A6", 3:"NC", 4:"A5", 5:"A4", 6:"A3", 7:"A2", 8:"A1", 9:"A0",
    10:"D7", 11:"D6", 12:"D5", 13:"D4", 14:"D3", 15:"D2", 16:"D1", 17:"D0",
    18:"DATADIR", 19:"+3V3", 20:"GND", 21:"~MREQ", 22:"~IORQ", 23:"~RD",
    24:"~WR (~INT)", 25:"+3V3", 26:"GND", 27:"NC", 28:"~RESET", 29:"CLOCK",
    30:"~SLTSL", 31:"A8", 32:"A9", 33:"A10", 34:"A11", 35:"A12", 36:"A13",
    37:"A14", 38:"A15", 39:"GND", 40:"+5V",
}
W, H = 50.8, 53.0
PICO_ROW = 19.98                    # pins 1-20; the USB end overhangs the left edge
HOST_ROW = PICO_ROW + 7.62          # Tang pins 1-20, right to left
ROW_SPACING = 20.32


def components(comp, cartridge_parts):
    axial = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
    disc = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
    led = "LED_THT:LED_D5.0mm"
    # Same Pico wiring as our own cartridge, so the same UF2 runs on both.
    pico = next(part for part in cartridge_parts if part["ref"] == "A1")
    c = [comp("A1", pico["symbol"], pico["value"], pico["footprint"], pico["nets"])]
    host = {n: f"P_{name}" for n, name in HOST.items()
            if name[0] in "AD" and name[1:].isdigit() and name not in ("A13", "A14", "A15")}
    host |= {36:"A13", 37:"A14", 38:"A15", 30:"SLTSL_N", 23:"RD_N", 24:"MON_INT_N",
             29:"MON_CLOCK", 19:"+3V3", 25:"+3V3", 20:"GND", 26:"GND", 39:"GND",
             40:"SLOT_5V", 18:"GND"}    # DIR low: U3 only passes Pico data to the slot
    c.append(comp("J1", "Tang_Host", "TO TANG NANO HOLES", f"V9958-Tester:{FOOTPRINT}", host))
    # /Y2 = reads of #4000-#5FFF in this slot, and only while the MSX has power.
    c.append(comp("U5", "SN74AHC138", "SN74AHC138N", "Package_DIP:DIP-16_W7.62mm_LongPads", {
        1:"A13", 2:"A14", 3:"A15", 4:"SLTSL_N", 5:"RD_N", 6:"SLOT_5V", 8:"GND",
        13:"ROMSEL_N", 16:"+3V3"}))
    c.append(comp("D1", "D_Schottky", "1N5817",
                  "Diode_THT:D_DO-41_SOD81_P7.62mm_Horizontal", {1:"VSYS", 2:"SLOT_5V"}))
    c.append(comp("R2", "R", "470", axial, {1:"LED_GREEN", 2:"LED_G_A"}))
    c.append(comp("R3", "R", "470", axial, {1:"LED_RED", 2:"LED_R_A"}))
    c.append(comp("R4", "R", "2.2k", axial, {1:"SLOT_5V", 2:"GND"}))
    c.append(comp("D2", "LED", "GREEN PASS", led, {1:"GND", 2:"LED_G_A"}))
    c.append(comp("D3", "LED", "RED FAIL", led, {1:"GND", 2:"LED_R_A"}))
    c.append(comp("C7", "C", "100n", disc, {1:"+3V3", 2:"GND"}))
    c.append(comp("C8", "CP", "10uF", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
                  {1:"VSYS", 2:"GND"}))
    c.append(comp("TP1", "TestPoint", "ROMSEL",
                  "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm", {1:"ROMSEL_N"}))
    return c


def project(comp, pico, cartridge):
    return {
        "date":"2026-12-23", "name":"V9958-Tester-TN20K-Adapter",
        "directory":REPO/"msx-tn20k-adapter",
        "title":"Pico Adapter for MSXhdmi_tn20k Cartridge", "rev":"T0.1 PROTOTYPE",
        "company":"(c) salvogendut 2026",
        "components":components(comp, cartridge["components"]),
        "symbols":{"RaspberryPi_Pico":pico, "Tang_Host":HOST,
                   "SN74AHC138":AHC138, "D_Schottky":SCHOTTKY},
        "size":(W, H), "route_inset":0.15, "route_clearance":0.25, "power_width":0.45,
        "silk_blocked":[(0, row-0.9, W, row+0.9) for row in (HOST_ROW, HOST_ROW+ROW_SPACING)],
        "notes":["Plugs into the Tang Nano 20K holes of an MSXhdmi_tn20k cartridge PCB.",
                 "Host U3 pin 19: lift from the board and wire to TP1 (ROMSEL).",
                 "Host U4 pin 5: lift from the board and wire to slot contact 8 (/INT).",
                 "Prototype/unvalidated. Do not insert before both changes are made and checked."],
        "comment":"Switch the MSX off before inserting",
        "paper":"A3",
        "sheet_positions":{
            "J1":(83.82,90.17), "A1":(210.82,90.17), "U5":(327.66,63.5),
            **{ref:(66.04 + 50.8*(i % 6), 180.34 + 30.48*(i // 6)) for i, ref in enumerate(
                ["D1","R4","C8","C7","R2","D2","R3","D3","TP1"])},
        },
        "positions":{
            "A1":(W-1.27,PICO_ROW-17.78,270), "J1":(W-1.27,HOST_ROW,0),
            "D2":(2.9,36.6,0), "D3":(2.9,43.25,0), "R2":(3,30.6,0), "R3":(17,30.6,0),
            "U5":(20,45,90), "C7":(30,30.6,0), "C8":(43,38,0),
            # Below the lower pin row, still clear of the host's U1 and C3.
            "R4":(11,50.8,0), "D1":(40.7,51,0), "TP1":(23.6,50.8,0),
        },
        "silk":[
            ("PICO ADAPTER FOR MSXhdmi_tn20k",26,6.5,1.0,0),
            ("REV T0.1 PROTOTYPE",26,8.7,0.8,0), ("(c) salvogendut 2026",26,10.6,0.8,0),
            ("LIFT U3 PIN 19, WIRE TO TP1",26,13.2,0.9,0),
            ("LIFT U4 PIN 5, WIRE TO SLOT 8",26,15.2,0.9,0),
        ],
        "ref_positions":{"TP1":(26.4,50.8)}, "hide_refs":["J1"],
        "models":{"D2":("LED_D5.0mm.step", "LED_D5.0mm_Green.step")},
        "full_zone_pads":[("A1","8"), ("A1","18"), ("A1","23"), ("C7","2")],
        "power_nets":["/+3V3","/VSYS","/SLOT_5V","/GND"],
    }


def write_footprint():
    text = "(effects (font (size 1 1) (thickness 0.15)))"
    lines = [f'(footprint "{FOOTPRINT}"', '  (version 20240108)',
             '  (generator "v9958-tester-generator")', '  (layer "F.Cu")',
             '  (descr "Two 1x20 pin strips under the board, in the place of a Tang Nano 20K")',
             '  (attr through_hole)',
             f'  (property "Reference" "J" (at -24.13 3 0) (layer "F.SilkS") {text})',
             f'  (property "Value" "Tang_Host" (at -24.13 17 0) (layer "F.Fab") {text})']
    for pin in range(1, 41):
        x = -2.54*(pin-1) if pin <= 20 else -2.54*(40-pin)
        y = 0 if pin <= 20 else ROW_SPACING
        shape = "rect" if pin == 1 else "circle"
        lines.append(f'  (pad "{pin}" thru_hole {shape} (at {x:.2f} {y:.2f}) (size 1.6 1.6) '
                     '(drill 1) (layers "*.Cu" "*.Mask"))')
    for y in (0, ROW_SPACING):
        for side in "FB":
            lines.append(f'  (fp_rect (start -49.5 {y-1.2:.2f}) (end 1.24 {y+1.2:.2f}) (stroke '
                         f'(width 0.05) (type solid)) (fill none) (layer "{side}.CrtYd"))')
        lines.append('  (model "${KICAD10_3DMODEL_DIR}/Connector_PinHeader_2.54mm.3dshapes/'
                     'PinHeader_1x20_P2.54mm_Vertical.step"\n'
                     f'    (offset (xyz 0 {-y:.2f} -1.6)) (scale (xyz 1 1 1)) (rotate (xyz 180 0 -90)))')
    lines.append(')')
    path = REPO/"V9958-Tester.pretty"/f"{FOOTPRINT}.kicad_mod"
    path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    write_footprint()
