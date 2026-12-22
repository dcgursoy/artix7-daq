# Artix-7 DAQ Rev A, release files

This folder holds everything JLCPCB needs to make and assemble the board. `MANIFEST.sha256` lists a checksum for each file. Nothing has been ordered.

| File | Content | Number |
|---|---|---|
| `Artix7_DAQ_RevA_Gerber_Drill.zip` | 13 Gerber files, 3 drill files, the drill report and the fabrication notes | ADQ-FAB-A |
| `Artix7_DAQ_RevA_ODB.zip` | The same board as ODB++ | |
| `FAB_NOTES_ADQ-FAB-A.md` | Stack, impedance, holes, vias | ADQ-FAB-A |
| `Artix7_DAQ_RevA_BOM_JLCPCB.csv` | 414 fitted parts in 97 lines, in the columns JLCPCB reads | ADQ-BOM-A |
| `Artix7_DAQ_RevA_CPL_JLCPCB.csv` | Place, side and rotation of the same 414 parts | |
| `Artix7_DAQ_RevA_BOM_full.csv` | All 429 parts with stock figures and their dates | ADQ-BOM-A |
| `Artix7_DAQ_RevA_Assembly.pdf` | Both sides with every designator, A2 | ADQ-ASY-A |
| `Artix7_DAQ_RevA_Schematics.pdf` | 8 sheets | ADQ-SCH-A |
| `Artix7_DAQ_RevA_Board.step` | The bare board without parts | |

## Before ordering

1. **Get the ADS4245IRGCR early.** JLCPCB had 3 of them on December 21, 2026, and each board needs one. The FT2232HL is the next scarce part. JLCPCB showed 239 and let 77 be bought.
2. **Check pin 1 of a real J301.** The maker BOOMELE numbers no pins. The board puts pin 1 at the triangle mark, in the row beside the keyed wall. Hold a real header and its cable against the square pad and the dot on the board. If the key turns out to sit at the other row, odd and even pins trade places and a plugged accessory gets 3.3 V on the wrong pin. This is still open and needs the part in hand.
3. **Ask JLCPCB three things.** What do the stack 3313F and its thickness tolerance cost, because the public page does not say. Do they place the connectors at three board edges, J101, J501, J502 and J701. Do they solder the two bottom legs of J501 and J502, or is that left to you.
4. **Decide about D101.** The TVS2200DRVR was out of stock. The board works without it, but the USB input then has no surge clamp. Remove its line from both CSV files if it is still missing.

## Ordering at JLCPCB

1. Upload `Artix7_DAQ_RevA_Gerber_Drill.zip` and wait for the file check. Choose 6 layers, 1.6 mm, stack JLC06161H-3313F, impedance control, 1 oz outside, 0.5 oz inside, ENIG, and filled and capped vias. `FAB_NOTES_ADQ-FAB-A.md` gives the reasons.
2. Choose Standard assembly on both sides, then upload the JLCPCB parts list and the placement file. 13 capacitors sit on the bottom.
3. Go through the placement preview part by part. The file carries Altium's rotations, and JLCPCB's library may count from another position. Compare pin 1 of every IC with the red dots on the assembly drawing.
4. Look at D201 and D301 to D304 with extra care. Their footprint has the cathode on pad 1, while the maker KENTO numbers the cathode pin 2. The cathode mark must point to the dot.
5. C419 and R607 stay empty. The 13 test points are bare pads.

## Making the files again

The project must be open in Altium and saved.

1. Paste `tools/pcb/checks/dump_board.pas` and `tools/release/dump_parts.pas`. They write the board and the parts into text files that the checks read.
2. Compile the project. Delete `Project Outputs for Artix7_DAQ/Schematic Prints.PDF`, because Altium otherwise waits for an answer about overwriting it.
3. Run the container Fabrication in `Artix7_DAQ_Fab.OutJob`, then AssemblyData and Documentation in `Artix7_DAQ_Assembly.OutJob`.
4. Run `uv run --no-project --with numpy --with shapely python tools/release/check_fab.py`.
5. Run `python tools/release/make_bom.py`.
6. Run `uv run --no-project --with matplotlib python tools/release/assembly_drawing.py`.
7. Run `python tools/release/package.py`. It stops when a file is missing or older than the design.
