Orthographic alignment template, 1152 x 2048. Pixel origin at upper left.
120 pixels/mm is the design scale. Calibrate against the camera separately.
The carrier is a symmetric approximation based on the photos. Verify the
carrier contours, beam width and four glue positions against a dry setup.
Use the alpha channel of each PNG as its mask. Register carrier.png first,
then apply the same transform to all remaining layers and glue coordinates.
Use the raw camera frame for detection. The overlay is for display only.
To rebuild, install Inkscape and Pillow and run python3 draw.py.

For insertion depth, use placement.png before displaying the glue targets.
The two front chamfers start at the inner tips of the holder in this model.
The front and rear cuts are photo estimates. Set front and rear in draw.py
to measured setbacks in mm and regenerate before precision use.
chip_corners_px contains the eight perimeter vertices clockwise from top left.

The holder includes the central chip support. Its curved rear recess and
straight front edge are estimated from the bare holder photograph.
support_edges.png isolates the newly added lines. Exclude hidden support
edges from holder matching once the chip covers them. The cubic curve is
stored as start, two control points and end in support_rear_curve_px.

Use carrier.png alone for the bare holder. For placement or glue guidance
switch to carrier_visible.png before adding chip, beam and optional targets.
The premade placement.png and overlay.png already apply this clipping.
Do not stack them on top of the full carrier.png.
