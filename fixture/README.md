# EO overhead gluing fixture

The OpenSCAD source and eight STL files use millimetres. The STLs fit on a Bambu build plate with a 156 × 168 mm area available. This is a bench fixture for gluing. Keep printed parts outside the vacuum system.

![Side and top views of the fixture](EO-fixture-layout.png)
## What the dimensions come from

| Feature | Design value | Basis |
|---|---:|---|
| Carrier model | Scienta Omicron S308301-S, nominal 15° | [Scienta Omicron catalogue, printed p. 28](https://scientaomicron.com/Services-Support/SpareParts-Catalogues/Spare_Parts_Catalogue_SPM_3.3_april_2023.pdf#page=30) |
| Lens | Computar MLH-10X, Ø48 mm nominal | Markings and ruler in the photos, [Computar mechanical catalogue](https://www.computar-global.com/download-catalog/CCTV%20LENS_E_20210621_web.pdf#page=50) |
| Lens travel | Start near 165 mm from front rim to chip surface | The [lens family specifications](https://www.computar-global.com/product/macro-zoom/) list 150–450 mm |
| Lens seat | Ø48.6 mm bore, Ø42 mm clear opening, 2.25 mm-deep front lip | Designed to contact the flat outer front rim. Use the gauge to confirm |
| Cassette interface | 50 × 10 mm, under 12 mm overall | Based on the hand sketch |
| Carrier body and collar | About 12.4 × 4.4 mm, nominal pin bore 1.8 mm | Initial estimates from the photo-derived overlay. Measure the actual holder to fit |

Selected setbacks and rail positions are in fixture.scad. The photos show an existing spring clamp recessed in a metal block. The printed cassette recreates repeatable location via a sliding stop, a collar pin and front shoulder guides. Keep the existing metal tool for any separate spring clamping operation.

## Print and hardware

Print EO_gauge.stl first. Seat the outer rim against the lip without tightening or loading it. Check that the lip clears the glass, the filter thread and the turning focus ring. Measure the carrier width and collar ID with suitable gauges before selecting a pin. The 0° cassette can be used as a fit sample before printing the angled one. Iterate the source dimensions if either fit is off.

| Part | Qty | Use |
|---|---:|---|
| EO_base.stl | 1 | Bench base |
| EO_carriage.stl and EO_cap.stl | 1 each | Height slider and removable lens cap |
| EO_dock.stl | 1 | Front-loading cassette rails |
| S308301S_cassette_15deg.stl or S308301S_cassette_-15deg.stl | 1 | Select the sign that levels the chip seating face |
| 20 × 40 mm aluminium T-slot upright, 500 mm long | 1 | 40 mm face forward. Choose 20 mm slot pitch and two M5-tappable end cores, or adapt the base |
| M5 × 16 socket-head bolts | 6 | Two into tapped bottom cores and four into T-nuts on the carriage |
| M5 T-nuts and washers | 4 each | Match the extrusion slot and check usable bolt length |
| M4 × 30 bolts, washers and nuts | 2 sets | Lens cap |
| M4 × 16 bolts, washers and nuts | 4 sets | Dock |
| M3 × 10 thumbscrew and hex nut | 1 set | Dock side retention. Use a smooth or nylon tip |
| Smooth locating pin and thin shims | 1 set | Fit the measured collar. Start around Ø1.7–1.8 mm with low protrusion |
| Bench clamps or M6 fasteners, cable strain relief and camera tether | As needed | Anchor the base and secure the camera to the extrusion independently |

Print parts flat as supplied. Keep 100% scale. A 0.4 mm nozzle, 0.2 mm layers, five walls and 35–45% infill in PETG or ASA are a starting point for the structural parts. Use 0.12–0.16 mm layers around the datum on the cassette and remove elephant foot. Inspect the slicer preview and add local support around horizontal bores or clean them with a drill after printing. Check clamping and creep with the standalone bracket before attaching the optics. Keep printed dust and lubricants clear of the chip, carrier and gluing face.

## Assembly and alignment

1. Anchor the base. Seat the extrusion in the pocket and bolt it from below. Slide the carriage onto four T-nuts and tighten evenly. Test with a dummy mass before mounting the camera.
2. Install the lens with its front facing down and its outer front rim resting on the support lip. Install the cap, fit a tether to the existing camera bracket and tie the USB cable to the upright. The cap should remove play without squeezing the glass or binding the focus ring. Do not loosen the carriage without supporting the camera by hand.
3. Bolt the dock loosely to the base and slide the cassette in from the front to the rear stop. Press it against the same guide and snug the side thumbscrew. Seat the collar on the pin and let the fork face the open front. Verify both shoulder guides engage the holder without forcing or bending it. The fork extends over the relief, giving tweezers access.
4. Set the cassette tilt by comparing the **chip seating surface** to the camera plane. The 15° variants slope in opposite directions. With the fork pointing away from the post, the +15° cassette rises toward the post. Start with the variant that cancels the tilt seen on your carrier. Check with a small flat dummy coupon, focus at both ends of the chip seat, and use a thin shim if needed. The 15° catalogue description identifies the carrier and gives a starting angle. The installed angle and sign depend on which face the holder rests on.
5. Start near 165 mm from rim to chip seat. Set the lens toward Wide until the full holder is in view. Adjust the carriage height, focus on the chip seat and centre the dock. Tighten the dock and carriage after verifying full-frame coverage and tweezer access. Rotating the camera in the app corrects image orientation. It does not level the chip plane.
6. Establish and save the software target from a good dry assembly. If the tilted carrier body looks compressed below the support edge, use **U/I** to match its apparent length while keeping the chip target fixed. Test repeatability by removing and reseating the same dummy holder ten times and recording the X, Y, angle and size errors. Adjust the collar pin fit, lateral shim or end stop if results exceed your matching limits.

The print stack and photo-derived dimensions require a fit check on the actual equipment. The assembly has no measured repeatability specification.

## Regenerate

Example command for a revised bore on both halves

```bash
openscad -o EO_carriage.stl -D 'part="carriage"' -D 'lens_bore=48.9' fixture.scad
openscad -o EO_cap.stl -D 'part="cap"' -D 'lens_bore=48.9' fixture.scad
openscad -o S308301S_cassette_15deg.stl -D 'part="cassette"' -D 'chip_plane_compensation=15' fixture.scad
```
