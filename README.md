# printed-rack-nas

A 3D-printed 19" 4U case for a home server or NAS. It holds a micro-ATX board, two standing dual-slot GPUs, a standard ATX power supply and two 3.5" hard drives. It hangs in the rack on printed rails – no rack shelf needed – and slides out to the front like a drawer.

Every part fits on a 256 × 256 mm bed (Bambu Lab A1) and is printed in PETG.

![Rendering of the closed case with both rails](images/render_front.png)

*Rendering of the closed case with the two side rails. Photos of the printed case will follow.*

![Rendering with the lid removed and the hardware shown as placeholder blocks](images/render_open.png)

*Lid removed. Green: mainboard keep-out volume, grey/black: GPUs, PSU, fans, silver: hard drives, orange: risers (placeholders, not printed).*

The case is fully parametric: a Python script (`cad/nas_case_gen.py`) builds the geometry and writes an OpenSCAD file. To fit your own hardware, you change numbers in the script and export the parts again.

## Who is this for?

People who want their own server in a 19" rack and have a 3D printer, but no rack case that fits their hardware (for example a mATX board plus full-size GPUs in 4U). You should be comfortable with heat-set inserts, a lot of M3 screws and, if your hardware differs, with editing a few parameters in a Python file.

## Features

**What fits in (as configured)**

| Component | Space in the model |
|---|---|
| Mainboard | micro-ATX, 244 × 244 mm, I/O to the front, on 9.5 mm standoffs with M3 heat-set inserts. The hole pattern is set to the measured Minisforum BD795M (see [Known limits](#known-limits-and-open-points)). |
| GPUs | 2 dual-slot cards standing on the right side (modelled length 267 mm); slot brackets face the front and are clamped by a height-adjustable ledge (±10 mm). Connected through a PCIe x16 → 2 × x8 splitter on the board and two 30 cm riser cables whose sockets are screwed to the floor (sideways slots, ±15 mm lengthwise). |
| Power supply | standard ATX (modelled 150 × 86 × 160 mm), at the rear left, upside down with the fan pointing up (so a device directly below in the rack does not starve it of air). Held by a printed frame and a strap, no screws needed. |
| Hard drives | 2 × 3.5" in a cage at the rear right, loaded from the top: each drive gets two printed side rails and is lowered into the cage. |
| Fans | 2 × 120 mm at the rear (exhaust) and 1 × 92 mm at the front (intake), all low-profile with 15 mm depth. |
| Front | I/O opening, power button hole (16 mm) and LED hole (5 mm), one opening for the 4 GPU slot brackets, 92 mm fan, two handles. |

**Case and rack mounting**

- Case body: 434 mm wide, 500 mm deep, 176 mm high (fits 4U = 177.8 mm). Width over the rack ears: 482.6 mm (19").
- No rack shelf: on each side a printed rail runs from the front rack ear (4 × M6) to a rear aluminium T-slot profile (2 × M5 with slot nuts). Each rail is printed in 4 pieces that plug together with a tenon and a dovetail key and are screwed diagonally from above and below.
- The case hangs on two oval dovetail tongues per rail over its full length. It slides in from the front and is secured from the front only (4 × M3 into inserts in the rack ears).
- The rails are 4 mm lower than the case, so the screw heads do not touch devices above or below.
- Floor and lid are made of quarters, the side walls are separate parts, the front has 2 and the rear 3 pieces. All seams have puzzle dovetails plus screwed seam bars; cross pieces and a centre column connect floor and lid.
- Large flat areas have a hexagon pattern (20 mm across flats, 4 mm ribs). It saves material, improves airflow and reduces warping.

## Repository layout

```
cad/       nas_case_gen.py (generator, all parameters), nas_case.scad (generated OpenSCAD model), parts.txt
stl/       print-ready STL files, one part per file, already in print orientation
images/    renderings
tools/     build_meshes.py (STL export without OpenSCAD), export_stl.sh (STL export with OpenSCAD), check_mesh.py
```

## Bill of materials

### Printed parts

All files are in `stl/`. The quantity is the number of times you print the file.

| File | Qty | Part | Print orientation (as in the STL) |
|---|---|---|---|
| `tub_fl`, `tub_fr`, `tub_rl`, `tub_rr` | 1 each | floor quarters (front/rear, left/right) with the joint lip to the side wall | flat, floor on the bed |
| `wall_fl`, `wall_fr`, `wall_rl`, `wall_rr` | 1 each | side walls with the dovetail grooves | lying, outer face on the bed |
| `front_l`, `front_r` | 1 each | front panel halves | outer face on the bed |
| `rear_l`, `rear_m`, `rear_r` | 1 each | rear panel thirds | outer face on the bed |
| `lid_fl`, `lid_fr`, `lid_rl`, `lid_rr` | 1 each | lid quarters | flat |
| `rail_l_1` … `rail_l_4`, `rail_r_1` … `rail_r_4` | 1 each | left/right rail: 1 = with rack ear, 4 = rear mount | 1 standing on the rack ear, 4 standing on its rear end, 2/3 flat |
| `handle_l`, `handle_r` | 1 each | front handles | on its side |
| `hdd_cage` | 1 | hard drive cage | upright |
| `hdd_rail` | 4 | drive side rails (2 per drive, left/right identical) | on its side |
| `hdd_clamp` | 1 | hold-down bar for the drives | flat |
| `gpu_ledge`, `gpu_clamp` | 1 each | ledge and clamp for the GPU slot brackets | as exported |
| `riser_spacer` | 2 | 6 mm spacers under the riser sockets | flat |
| `psu_strap` | 1 | strap over the PSU fan | flat |
| `bar_f_x1`, `bar_f_x2`, `bar_f_y1`, `bar_f_y2` | 1 each | floor seam bars | flat |
| `bar_l_x1`, `bar_l_x2`, `bar_l_y1`, `bar_l_y2` | 1 each | lid seam bars | flat |
| `cross_floor`, `cross_lid` | 1 each | cross pieces where the seams meet | flat |
| `column` | 1 | centre column floor ↔ lid | upright |
| `wall_plate` | 2 | side wall seam plates | flat |
| `panel_bar_in`, `panel_bar_out` | 5 each | seam straps for front and rear panel (inside / outside) | flat |

### Fasteners and hardware

Counted from the model. Add a few spares of every M3 size.

| Item | Qty | Used for |
|---|---|---|
| M3 heat-set insert, short (5.7 mm long, 4.0 mm hole) | 57 | mainboard 4, floor ↔ wall joint 10, front/rear wall tabs 8, floor tabs 4, lid tabs 8, centre column 8, rack ears 4, GPU ledge 4, HDD cage 6, PSU strap 1 |
| M3 × 8 countersunk (ISO 10642) | 20 | floor ↔ wall joint 10 (from outside, flush under the rail), lid 8, HDD hold-down 2 |
| M3 × 10 countersunk | 4 | HDD cage, from below through the floor |
| M3 × 12 countersunk | 127 | seam bars floor 42 + lid 44, cross pieces 28, wall plates 8, column top 4, PSU strap 1 |
| M3 × 14 countersunk | 4 | column bottom |
| M3 × 6 pan/socket head | 4 | mainboard |
| M3 × 10 pan/socket head | 16 | rear panel → wall tabs 4, front/rear → floor tabs 4, front tabs → rack ears 4, GPU ledge 2, GPU clamp 2 |
| M3 × 14 pan/socket head | 4 | riser sockets through the spacers (nut in the channel under the floor) |
| M3 × 25 socket head (ISO 4762) | 4 | handles (through handle and front panel into the wall tab) |
| M3 × 30 | 12 | rail joints, diagonal (cut their own thread in the 2.6 mm pilot hole) |
| M3 nut (ISO 4032) | 126 | seam bars, cross pieces, wall plates 122 + riser sockets 4 |
| M4 × 16 + M4 nut | 10 + 10 | front/rear seam straps (nut pressed into the hex pocket) |
| M5 × 12 + M5 slot nut | 4 + 4 | rear rail mount on the T-slot profile (check the slot size of your profile) |
| M6 rack screws (+ cage nuts if your rack needs them) | 8 | rack ears |
| #6-32 UNC × 1/4" (standard HDD/PSU screws) | 8 (+4) | hard drives in the rails; 4 more only if you also screw the PSU to the rear panel (optional) |
| Fan screws | 12 | 2 × 120 mm + 1 × 92 mm |
| Rubber or foam strip, 1 mm | 1 | between PSU and strap |

### Other parts

| Item | Notes |
|---|---|
| micro-ATX mainboard | built and tested with a Minisforum BD795M |
| PCIe x16 → 2 × x8 splitter, 90° | built with a KALEA-INFORMATIQUE PCIe 4.0 x16 riser duplicator |
| 2 × PCIe x16 riser cable, 30 cm | built with EZDIY-FAB PCIe 4.0 risers (right angle) |
| 2 × 120 mm and 1 × 92 mm fan, 15 mm deep | low-profile fans |
| ATX power supply | modelled as 150 × 86 × 160 mm (`psu_w`, `psu_h`, `psu_d`) |
| Power button | 16 mm momentary push button with cable for the front panel header |

## Print settings

| Setting | Value |
|---|---|
| Material | PETG |
| Nozzle | 0.4 mm |
| Layer height | 0.2 mm |
| Walls | 4; rails, floor and wall parts: 6 (they carry the weight) |
| Infill | 15–20 % gyroid; rails, floor and wall parts: 40 % |
| Supports | none – every part is designed to print without them |
| Orientation | as in the STL files (see the table above) |
| Bed | about 70–75 °C; a textured or "SuperTack"-type plate, or glue stick on a smooth PEI plate |
| Part cooling | low (10–20 %), first layer 0 %, first layer slow (about 30 mm/s) |

**Warping.** The large parts (floor quarters, lid quarters, standing rail parts) are prone to lifting at the corners, especially in a cold room:

- Add **mouse ears** (brim ears) in the slicer at the corners and ends that lift first. They are not part of the model.
- The floor quarters are up to 254 mm long, so a brim only fits on their short sides.
- Print the large parts in a **warm room without drafts**. A cardboard box or a simple enclosure over an open printer helps a lot.
- Let the part cool down before you take it off the bed.
- Start with one floor quarter and its side wall: if they stick, the rest will too.

**Fit test.** Printers differ. Before printing everything, print one seam (two floor quarters) and one rail joint and check the fit. The clearances are parameters in `cad/nas_case_gen.py` (see [Customizing](#customizing)).

## Assembly

Press all heat-set inserts in first (about 210–220 °C for PETG).

1. **Floor and side walls.** Put each side wall onto its floor quarter: the shear pins on the wall go into the holes of the floor lip. Screw from the outside with M3 × 8 countersunk into the inserts in the lip. Then press the floor quarters together from above (puzzle dovetails). Put `cross_floor` and the floor seam bars on and screw them from below (countersunk M3, nuts on top). Connect the walls at the cross seam with the two `wall_plate`.
2. **Front and rear panel.** Join the halves/thirds with `panel_bar_in` (inside, M4 nut pressed into the hex pocket) and `panel_bar_out` (outside), M4 × 16 from the outside. Then screw the panels from the outside with M3 into the inserts in the wall and floor tabs. The upper and lower front screws on each side also hold the handles (M3 × 25, head recessed in the handle foot).
3. **Mainboard.** Put the board on the four standoffs, M3 × 6.
4. **Power supply.** Lower it from above into the rear left corner between frame, side guides and rear panel, fan up. Put the rubber strip on top, lay `psu_strap` on both posts, push it to the left until its triangular peg sits in the hexagon of the side wall, and screw the right end with one M3 × 12.
5. **Hard drive cage.** Fix `hdd_cage` with 4 × M3 × 10 countersunk from below through the floor. Screw two `hdd_rail` to each drive (2 × #6-32 per rail, the counterbore faces outward). Lower the drive into the cage, connectors towards the middle of the case: the first drive sits on the cage floor, the second one on the rails of the first. With only one drive, put the two empty rails on top as spacers. Fix `hdd_clamp` across the top with 2 × M3 × 8.
6. **GPUs.** Lay both `riser_spacer` over the middle slot rows in the floor and screw the riser sockets through them (M3 × 14, nut in the channel under the floor). Screw `gpu_ledge` through the slots in the front panel, insert the cards and clamp the slot brackets with `gpu_clamp`.
7. **Lid.** Screw the centre column onto the floor cross piece (4 × M3 from below). Press the lid quarters together, put `cross_lid` and the lid seam bars on from below and screw them from above. Put the lid on and screw it into the column and the lid tabs of the walls.
8. **Rails and rack.** Plug the four pieces of each rail together sideways and screw each joint diagonally from above and below (M3 × 30). Screw the rack ears to the front rack posts (4 × M6 per side) and the rear end to the T-slot profile (2 × M5 + slot nuts per side, ±8 mm slots). Slide the case in from the front over the tongues and secure it with 4 × M3 through the front tabs into the rack ears.

## Customizing

The source of truth is the parameter block `P = dict(...)` at the top of `cad/nas_case_gen.py` (comments in German). After a change:

```bash
cd cad && python3 nas_case_gen.py            # writes nas_case.scad and parts.txt
python3 nas_case_gen.py --check              # optional: voxel checks (bed size, collisions) + preview PNGs
cd .. && python3 tools/build_meshes.py       # writes stl/ (needs: pip install manifold3d numpy)
python3 tools/check_mesh.py stl/*.stl        # mesh check
```

With OpenSCAD installed, `tools/export_stl.sh` renders the same parts from `cad/nas_case.scad`. To look at the model, open `cad/nas_case.scad` in OpenSCAD, open *Window → Customizer* and choose `part = assembly` or a single part; `show_lid`, `show_front`, `show_ears` and `show_components` switch parts of the view on and off.

| What you want to change | Parameters | Notes |
|---|---|---|
| Rack width | `rack_w`, `rack_open`, `rack_hole_pitch`, `W` | set for a standard 19" rack (482.6 mm over the ears, 450 mm opening, 465.1 mm hole pitch) |
| Case depth | `D`, `split_y` | every part must stay ≤ 256 mm (`bed`); the generator checks this |
| Rear rail mount | `rear_slot_y` | distance from the front rack rail face to the centre of the rear T-slot – **measure your rack** |
| Height | `H`, `U4` | **only 4U is tested.** Rack hole heights (`rack_hole_z`), tongue heights (`dt_z`) and many component positions are set for 4U |
| Board format and position | `mb_w`, `mb_d`, `mb_holes`, `mb_gap_left`, `mb_gap_front` | `mb_holes` is set to the measured BD795M; for a standard mATX/ITX hole pattern use x = 6.35 / 163.83 instead of 8.10 / 165.58 |
| GPU height | `gpu_slot_top_z`, `tab_above_slot` | height of the riser slot above the floor and of the bracket tab above the slot – measure your parts |
| PSU size and place | `psu_w`, `psu_h`, `psu_d`, `psu_x0` | |
| Hard drives | `hdd_cx`, `hdd_hole_span`, `hdd_rail_*` | |
| Fit of the joints | `dt_clear` (rail tongues), `PZ['clear']` (puzzle dovetails), `joint_clear` (rail joints), `tub_pin_clear` (floor ↔ wall pins) | increase if too tight |
| Hexagon pattern | `hex_af`, `hex_rib`, `hex_floor`, `hex_walls`, `hex_lid`, `hex_panels`, `hex_rails` | set to `False` to turn it off for an area |

## Known limits and open points

- **Tested in one build only**, with the hardware listed above. Changed parameters are checked for bed size and collisions by the generator's voxel check, but not printed.
- **Rear rail mount is rack-specific.** It screws to an aluminium T-slot profile whose slot faces sideways and lies on the line of the front rack hole centres, 700 mm behind the front rails. Racks without such a profile need a different rear end for `rail_*_4`.
- **Mainboard holes:** on the BD795M the mounting holes are 1.75 mm further from the left board edge than in the mATX standard; the model uses the measured values.
- **GPU height** depends on the splitter and risers. The ledge can be moved ±10 mm; measure `gpu_slot_top_z` and `tab_above_slot` for your parts.
- **Only 4U** is tested, see [Customizing](#customizing).
- **STL export:** the STL files in `stl/` were made with `tools/build_meshes.py` (manifold kernel, the same one OpenSCAD uses). All of them are closed, single-body meshes. `wall_rl` contains one pair of vertices 0.01 mm apart at the groove entry; the mesh is still valid.
- **No mouse ears in the model** – add them in the slicer.
- The inner left PSU strap post has an insert hole that is not used (the strap hooks into the wall there).
- The code comments in `cad/nas_case_gen.py` are in German.

## License

- CAD model, generator, STL files and images: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) – see `LICENSE`.
- Helper scripts in `tools/`: MIT – see `tools/LICENSE`.
