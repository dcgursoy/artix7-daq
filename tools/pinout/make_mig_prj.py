"""Write a MIG 7 series project file (mig.prj) that carries the board's DDR3L pinout.

MIG checks the pins against its own rules when Vivado reads the file, the same check as
the wizard's Fixed Pin Out page. Pins come only from docs/pinout/fpga_pin_plan.csv.
Run:  python tools/pinout/make_mig_prj.py <out.prj> [break]
"break" writes a control case with two rule violations (DQ8 traded with an address pin of
bank 35, and DQS1 traded with a plain pair), which MIG must refuse.
"""
import csv
import sys
from pathlib import Path

from make_xdc import mig

ROOT = Path(__file__).resolve().parents[2]
rows = {r["net"]: r for r in csv.DictReader((ROOT / "docs/pinout/fpga_pin_plan.csv").open(encoding="utf-8"))}
pins = {mig(n): r["ball"] for n, r in rows.items() if mig(n)}
if "break" in sys.argv[2:]:
    pins["ddr3_dq[8]"], pins["ddr3_addr[0]"] = pins["ddr3_addr[0]"], pins["ddr3_dq[8]"]
    for a, b in (("ddr3_dqs_p[1]", "ddr3_dq[14]"), ("ddr3_dqs_n[1]", "ddr3_dq[13]")):
        pins[a], pins[b] = pins[b], pins[a]
clk = pins.pop("sys_clk_p") + "/" + pins.pop("sys_clk_n") + "(CC_P/N)"


def pin(name, ball):
    std = "DIFF_SSTL135" if "dqs" in name or "ck_" in name else "SSTL135"
    return f'            <Pin VCCAUX_IO="" IOSTANDARD="{std}" PADName="{ball}" SLEW="" name="{name}" IN_TERM="" />'


text = f"""<?xml version='1.0' encoding='UTF-8'?>
<Project NoOfControllers="1" >
    <ModuleName>mig_7series_0</ModuleName>
    <dci_inouts_inputs>1</dci_inouts_inputs>
    <dci_inputs>1</dci_inputs>
    <Debug_En>OFF</Debug_En>
    <DataDepth_En>1024</DataDepth_En>
    <LowPower_En>ON</LowPower_En>
    <XADC_En>Enabled</XADC_En>
    <TargetFPGA>xc7a35t-ftg256/-1</TargetFPGA>
    <Version>4.2</Version>
    <SystemClock>Differential</SystemClock>
    <ReferenceClock>No Buffer</ReferenceClock>
    <SysResetPolarity>ACTIVE LOW</SysResetPolarity>
    <BankSelectionFlag>FALSE</BankSelectionFlag>
    <InternalVref>0</InternalVref>
    <dci_hr_inouts_inputs>50 Ohms</dci_hr_inouts_inputs>
    <dci_cascade>0</dci_cascade>
    <Controller number="0" >
        <MemoryDevice>DDR3_SDRAM/Components/MT41K256M16XX-107</MemoryDevice>
        <TimePeriod>3077</TimePeriod>
        <VccAuxIO>1.8V</VccAuxIO>
        <PHYRatio>4:1</PHYRatio>
        <InputClkFreq>99.997</InputClkFreq>
        <UIExtraClocks>0</UIExtraClocks>
        <MMCM_VCO>649</MMCM_VCO>
        <MMCMClkOut0> 1.000</MMCMClkOut0>
        <MMCMClkOut1>1</MMCMClkOut1>
        <MMCMClkOut2>1</MMCMClkOut2>
        <MMCMClkOut3>1</MMCMClkOut3>
        <MMCMClkOut4>1</MMCMClkOut4>
        <DataWidth>16</DataWidth>
        <DeepMemory>1</DeepMemory>
        <DataMask>1</DataMask>
        <ECC>Disabled</ECC>
        <Ordering>Normal</Ordering>
        <BankMachineCnt>4</BankMachineCnt>
        <CustomPart>FALSE</CustomPart>
        <NewPartName></NewPartName>
        <RowAddress>15</RowAddress>
        <ColAddress>10</ColAddress>
        <BankAddress>3</BankAddress>
        <MemoryVoltage>1.35V</MemoryVoltage>
        <UserMemoryAddressMap>BANK_ROW_COLUMN</UserMemoryAddressMap>
        <PinSelection>
{chr(10).join(pin(n, b) for n, b in sorted(pins.items()))}
        </PinSelection>
        <System_Clock>
            <Pin PADName="{clk}" Bank="35" name="sys_clk_p/n" />
        </System_Clock>
        <System_Control>
            <Pin PADName="No connect" Bank="Select Bank" name="sys_rst" />
            <Pin PADName="No connect" Bank="Select Bank" name="init_calib_complete" />
            <Pin PADName="No connect" Bank="Select Bank" name="tg_compare_error" />
        </System_Control>
        <TimingParameters>
            <Parameters twtr="7.5" trrd="6" trefi="7.8" tfaw="35" trtp="7.5" tcke="5" trfc="260" trp="13.91" tras="34" trcd="13.91" />
        </TimingParameters>
        <mrBurstLength name="Burst Length" >8 - Fixed</mrBurstLength>
        <mrBurstType name="Read Burst Type and Length" >Sequential</mrBurstType>
        <mrCasLatency name="CAS Latency" >6</mrCasLatency>
        <mrMode name="Mode" >Normal</mrMode>
        <mrDllReset name="DLL Reset" >No</mrDllReset>
        <mrPdMode name="DLL control for precharge PD" >Slow Exit</mrPdMode>
        <emrDllEnable name="DLL Enable" >Enable</emrDllEnable>
        <emrOutputDriveStrength name="Output Driver Impedance Control" >RZQ/6</emrOutputDriveStrength>
        <emrMirrorSelection name="Address Mirroring" >Disable</emrMirrorSelection>
        <emrCSSelection name="Controller Chip Select Pin" >Enable</emrCSSelection>
        <emrRTT name="RTT (nominal) - On Die Termination (ODT)" >RZQ/6</emrRTT>
        <emrPosted name="Additive Latency (AL)" >0</emrPosted>
        <emrOCD name="Write Leveling Enable" >Disabled</emrOCD>
        <emrDQS name="TDQS enable" >Enabled</emrDQS>
        <emrRDQS name="Qoff" >Output Buffer Enabled</emrRDQS>
        <mr2PartialArraySelfRefresh name="Partial-Array Self Refresh" >Full Array</mr2PartialArraySelfRefresh>
        <mr2CasWriteLatency name="CAS write latency" >5</mr2CasWriteLatency>
        <mr2AutoSelfRefresh name="Auto Self Refresh" >Enabled</mr2AutoSelfRefresh>
        <mr2SelfRefreshTempRange name="High Temparature Self Refresh Rate" >Normal</mr2SelfRefreshTempRange>
        <mr2RTTWR name="RTT_WR - Dynamic On Die Termination (ODT)" >Dynamic ODT off</mr2RTTWR>
        <PortInterface>NATIVE</PortInterface>
    </Controller>
</Project>
"""
Path(sys.argv[1]).write_bytes(text.encode())
print(f"{len(pins)} memory pins, clock {clk} -> {sys.argv[1]}")
