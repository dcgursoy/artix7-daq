"""Signals that cross sheets in the Artix7_DAQ schematic.

Every child sheet takes its PORTS and IO from here, so the names and I/O types
on both ends of a connection can only change together. Directions are seen from
the sheet that owns the port. Supply rails are global power ports, never sheet
entries.

Naming: upper case, active low ends in _N, differential pairs end in _P and _N
(Altium's differential pair rule needs that suffix).
"""

# Global supply nets and the power port style each one is drawn with
POWER_NETS = {
    "VBUS": "bar",
    "+5V0": "bar",
    "+1V0": "bar",
    "+1V8": "bar",
    "+3V3": "bar",
    "+1V35": "bar",
    "+2V5": "bar",
    "+1V8_AVDD": "bar",
    "+1V8_DRVDD": "bar",
    "+1V8_VCCADC": "bar",
    "+3V3_ANA": "bar",
    "VTT_DDR": "bar",
    "VREF_DDR": "bar",
    "GND": "power_ground",
    "GNDADC": "signal_ground",
}

# (module, sheet symbol name, file name)
SHEETS = [
    ("sheet_01_power", "Power", "01_Power.SchDoc"),
    ("sheet_02_config", "Config_JTAG_USB", "02_Config_JTAG_USB.SchDoc"),
    ("sheet_03_fpga", "FPGA_Banks", "03_FPGA_Banks.SchDoc"),
    ("sheet_04_ddr3l", "DDR3L", "04_DDR3L.SchDoc"),
    ("sheet_05_adc", "ADC_AFE", "05_ADC_AFE.SchDoc"),
    ("sheet_06_clocking", "Clocking", "06_Clocking.SchDoc"),
    ("sheet_07_ethernet", "Ethernet", "07_Ethernet.SchDoc"),
]
TOP_FILE = "Artix7_DAQ.SchDoc"

IN, OUT, BI = "input", "output", "bidirectional"


def _pairs(names, io):
    return {f"{n}_{s}": io for n in names for s in ("P", "N")}


ADC_DATA = [f"ADC_D{ch}{b}" for ch in "AB" for b in range(0, 14, 2)]  # 7 pairs per channel, two bits each

PORTS = {
    "sheet_01_power": {"USB_DP": BI, "USB_DN": BI, "PG_1V35": OUT},
    "sheet_02_config": {
        "USB_DP": BI, "USB_DN": BI,
        "QSPI_CS_N": IN, "QSPI_DQ0": BI, "QSPI_DQ1": BI, "QSPI_DQ2": BI, "QSPI_DQ3": BI,
        "FTDI_TXD": OUT, "FTDI_RXD": IN,
    },
    "sheet_04_ddr3l": {
        "PG_1V35": IN, "VTT_PG": OUT,
        **{f"DDR_A{i}": IN for i in range(15)},
        **{f"DDR_BA{i}": IN for i in range(3)},
        "DDR_RAS_N": IN, "DDR_CAS_N": IN, "DDR_WE_N": IN, "DDR_CS_N": IN,
        "DDR_CKE": IN, "DDR_ODT": IN, "DDR_RESET_N": IN,
        **_pairs(["DDR_CK"], IN),
        **{f"DDR_DQ{i}": BI for i in range(16)},
        **_pairs(["DDR_DQS0", "DDR_DQS1"], BI),
        "DDR_DM0": IN, "DDR_DM1": IN,
    },
    "sheet_05_adc": {
        **_pairs(["ADC_CLK"], IN),
        **_pairs(ADC_DATA + ["ADC_CLKOUT"], OUT),
        # CTRL1 to CTRL3 are strapped to GND on the ADC sheet (SBAS533E Table 8-8); power down goes through register 45h
        "ADC_RESET": IN, "ADC_SCLK": IN, "ADC_SDATA": IN, "ADC_SEN": IN, "ADC_SDOUT": OUT,
    },
    "sheet_06_clocking": {**_pairs(["SYSCLK", "ADC_CLK"], OUT)},
    "sheet_07_ethernet": {
        "RGMII_TXC": IN, "RGMII_TX_CTL": IN, **{f"RGMII_TXD{i}": IN for i in range(4)},
        "RGMII_RXC": OUT, "RGMII_RX_CTL": OUT, **{f"RGMII_RXD{i}": OUT for i in range(4)},
        "PHY_MDC": IN, "PHY_MDIO": BI, "PHY_INT_N": OUT, "PHY_RST_N": IN,
    },
}

_FLIP = {IN: OUT, OUT: IN, BI: BI}

# The FPGA sheet carries the other end of every FPGA facing signal
PORTS["sheet_03_fpga"] = {
    n: _FLIP[io]
    for mod in ("sheet_02_config", "sheet_04_ddr3l", "sheet_05_adc", "sheet_06_clocking", "sheet_07_ethernet")
    for n, io in PORTS[mod].items()
    if not n.startswith(("USB_", "PG_1V35", "ADC_CLK_"))
}


def ports(module):
    """(names, io) for Sheet(path, POWER_NETS, names, io)."""
    p = PORTS[module]
    return list(p), dict(p)
