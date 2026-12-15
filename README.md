# Cantilever Align · S308301-S

Linux desktop prototype for setting a fixed top-view target, checking the chip chamfers and reviewing four adhesive sites. Use it as visual guidance. The drawing is photo-derived and the initial thresholds are trial values. No calibration or physical repeatability is implied.

## Install on Ubuntu or Debian

Run this command in a terminal as your normal desktop user. It needs curl and internet access.

```bash
curl -fsSL https://raw.githubusercontent.com/maxlpld/Cantilever-Align/main/install.sh | bash
```

The installer requests sudo for missing system packages only. It downloads main, creates an isolated environment, runs the offline tests and installs a desktop entry. Open **Cantilever Align** from the applications menu. Right-click the icon for a demonstration or use Options → Open demonstration. If no camera is detected the Options menu remains available. Select Reconnect camera after connecting the device. Reconnecting starts a fresh session.

![Two confirmed glue sites in the simulated camera view](CantileverAlign-Demo.png)

The dark Qt header contains New chip, Dry reference, View, Capture and Options. OpenCV handles image processing without adding its stock toolbar.

## Update and configuration

Choose **Options → Check for updates**. The app checks the public GitHub releases, skips previews, and asks before installing a newer stable version. After its tests pass, choose whether to restart. Save calibration first. Updating requires internet access. Camera frames, captures and inventory stay local. A failed build leaves the previous executable active.

- Settings live in `~/.config/cantilever-align/config.yaml`. Use Options → Open configuration and reconnect after changes.
- Inventory defaults to `~/.local/share/cantilever-align/inventory`. Use Options → Open inventory. The first desktop installation leaves any earlier portable copy and its inventory untouched. To reuse old records, set inventory to their absolute folder in the new config. Copy config.live.yaml into the settings folder to reuse prior tuning for the same optics.
- Versions live in `~/.local/share/cantilever-align/versions`. A previous symlink retains the last installation. The launcher is `~/.local/bin/cantilever-align`.
- For a downloaded ZIP, extract it and run `bash install.sh` from the project folder. For other Linux desktops provide Python 3.10+, venv, Qt runtime libraries and V4L2. For development use a fresh venv, install requirements.txt and run `python main.py --demo`.
- To publish a new release, increment VERSION with three numeric components on main. The release workflow runs the tests and creates a matching v-prefixed GitHub release. Existing installations only offer published releases.

## Try the workflow first

1. The simulated bare holder starts centred. Wait for green. The white support under the chip disappears in the placement view.
2. Press **1** to place a dry simulated chip. Wait for both cyan outlines to turn green. The front cuts and end edge are checked. The beam is a visual guide.
3. Press **B** once with all four sites dry and motionless. Wait for **Apply glue**.
4. Press **2**, **3**, **4**, **5** in turn, pausing between keys. Each adds a simulated glue spot. The fourth confirmed spot freezes the raw frame. Enter the cantilever name and operator, then select Save. The Qt dialog supports Unicode. Escape cancels. Press **C** to retry or **R** to start a new assembly. Auto capture is one-shot until R.
5. Inspect inventory-demo/records and inventory-demo/images. Demo and replay captures are kept out of live inventory. Tests write only to temporary directories.


## Edmund Optics EO camera on Linux

The EO-labelled industrial body uses the IDS uEye path when the vendor driver detects it. The lens is manual and its focus, zoom and aperture rings stay on the camera. uEye delivers its active image size, without requesting the webcam MJPG mode. Most users can leave camera.backend on auto. Choose **Options → Use EO camera** to require that backend and expose its diagnostic if detection fails.

1. Install or update Cantilever Align normally. The Python uEye bindings and USB diagnostic utilities are installed with the app.
2. Install the **EO USB and GigE Linux V4.96.1 native driver** from [IDS’s Edmund Optics download page](https://www.ids-imaging.com/go/edmund/). The vendor archive is a separate download. From the extracted app folder, `bash eo-setup.sh --download` fetches the official archive to the current directory. Select your CPU/OS package and follow the vendor README, including its USB permission setup. Use the vendor's uEye Cockpit to confirm discovery and a live image, then close it before opening Cantilever Align.
3. Plug the camera directly into a USB data port and run `~/.local/bin/cantilever-align --camera-check`. It prints the detected camera IDs, models and serials and grabs one frame with the active backend. For USB enumeration and library checks use `bash eo-setup.sh`. If the EO camera appears in `lsusb` and fails to show in Cockpit, check the installed native runtime, camera permissions and vendor compatibility for that Ubuntu version. An EO device can be absent from `/dev/video*`.
4. In the app, choose **Options → Rotate camera 90°** until the fork is at the top. Save calibration to retain the orientation. Use camera.eo.serial if more than one uEye camera is connected. A uEye Cockpit parameter file can be supplied under camera.eo.parameters. Set camera.eo.exposure_ms only when you want an explicit exposure override. The V4L2 exposure field is separate.

The fixture is in **fixture/** with the editable SCAD, STLs, assembly guide and hardware list. Start with the fit gauge. Test the bare holder, then a dry dummy chip and finally real glue under your lab lighting. The EO camera SKU and driver compatibility on the target PC require an actual connection. The test suite covers acquisition data layout, camera-independent processing and GUI workflow.


## Standard USB camera setup

```bash
v4l2-ctl --list-devices
ls -l /dev/v4l/by-id/
v4l2-ctl -d /dev/video0 --list-formats-ext
v4l2-ctl -d /dev/video0 --list-ctrls-menus
~/.local/bin/cantilever-align
```

Set camera.device in config.yaml to an integer or stable video capture device path. Close competing camera applications. If access is denied, check the device group and your session permissions. For a video-group device use `sudo usermod -aG video "$USER"` if appropriate and log out and in. No sudo is needed to run the application. Choose an advertised combination of resolution, FPS and codec. Use null for fourcc if needed. Inspect the terminal readback and the actual size in the HUD. The saved image uses the full negotiated stream resolution, without scaling or annotations.

Mount perpendicular to a flat holder. Focus first, use diffuse stable light, then lock focus, exposure and white balance where supported. Null controls retain driver settings. Exposure units and auto mode values vary by camera. Prefer changing hardware settings via v4l2-ctl when OpenCV rejects them.

## Calibration on a dry reference

- Start with **Z** to see the entire image. Keep the split collar below the chip. Move the physical holder close to the template. The matching search is local, about 15 px translation and 4 degrees for the holder. Large offsets can give misleading numerical fits. Use the full view for coarse alignment.
- Set magnification using a known good holder and an independent scale standard. The overlay starts at 120 design px/mm times min(frame width / 1152, frame height / 2048) times target.scale. For a measured chip width of W pixels, set target.scale to W divided by (192 times that minimum ratio). The chip should measure 1.6 by 3.4 mm. Check the whole field for distortion. No automatic lens correction is applied.
- During setup use **W A S D** to move the target, **+/-** for size and **J/L** for angle. Press **P** to persist adjustments to config.live.yaml next to config.yaml. Demo and video have separate overrides. Use `~/.local/bin/cantilever-align --defaults` to ignore those files. Keep the target fixed during actual work. The fitting algorithm estimates relative in-plane pose and apparent scale. It cannot measure absolute camera height or tilt.
- Position errors are in raw camera pixels, positive right and down. Positive angle is clockwise and positive scale means larger. The holder is compared with the fixed target using stable outer edges and the collar. The chip is compared with the observed holder. The HUD edge percentage is the fraction of sampled points near camera edges. Green requires coverage and position, scale and angle limits for consecutive frames. The two front chamfers and end each need coverage. The nominal front cuts start flush with the support edge. Confirm this on a known good part before relying on the signal.
- **[ / ]** adjust the lower Canny threshold. The upper threshold is double. Verify deliberately misplaced chips and an empty support fail. Check shift, rotation and focus sensitivity and test with the actual gluing fixture. Adjust vision limits in YAML against recorded trials. Moving the target or changing Canny resets the dry reference.
- **B** records a new median baseline only when aligned. Use it only while dry. Apply glue after the recording finishes. Each disk is compared with its own baseline after subtracting the surrounding median colour change. **Comma / period** adjust the pixel-change threshold and **7 / 8** the required changed fraction. Green means persistent local change. Reflections, a tool, a displaced chip or shadows can mimic glue. Inspect visually. This cannot verify adhesive type, quantity, cure or bond strength.
- If the surrounding area changes too much, all confirmations pause. If alignment is lost, the completed baseline is retained, counts clear and the original pose must be restored. Never teach a wet reference. If recovery is impossible use **C** for a manual record and inspect it. Always press **R** between parts. **Q** or Escape quits outside the naming prompt.
- **C** captures manually at any stage, including incomplete results. Set auto_capture to false for manual-only operation. **Z** switches between the full frame and the two magnified views. Enlarging the preview adds no sensor detail.

## Assets, tests and deployment

Assembly/ contains the supplied v2 PNGs, SVG and drawing generator. Edit a copy of the folder and point assets to it. Keep each PNG RGBA on the same canvas and update geometry.json with chip vertices in the original order and glue centres. carrier.png is for bare display and carrier_visible.png excludes hidden support strokes. The holder fitting mask excludes the mounting area. If changing the carrier type, adapt that selection in vision.py too. To regenerate the original design install Inkscape and Pillow separately and run Assembly/draw.py on a copy. A gluing photo can be used for visual comparison. For replay use `~/.local/bin/cantilever-align --video /path/to/top-view.avi` with a fixed overhead recording and sufficient dry frames to press B. Playback runs at processing speed.

- main.py handles input, tuning, prompts and capture. camera.py opens V4L2. vision.py maps the PNG masks and fits edges. process.py handles stability, glue and stage transitions. display.py draws the preview. storage.py writes raw images and records.
- Set inventory to a writable absolute path such as /srv/cantilever-inventory or a mounted share. Relative paths resolve beside the selected config. A live capture produces images/UUID.png and records/UUID.json with UTC timestamp at frame acquisition, relative image path, both names, individual booleans, measurements, thresholds and trigger. Each file is written via temporary file and rename, image first. Sync both directories and use records as the index. A crash between writes can leave an unindexed image. If writing fails, inspect recovery/LIVE beside the config. Verify a share is mounted before launching.
- A server with the camera attached needs a graphical session such as a remote Linux desktop for the same interactive program. There is no network service. For a display-free installation check use `python test_workflow.py` inside the project environment. Tests use synthetic frames, offscreen Qt interaction, a temporary MJPEG video and temporary inventories. A physical camera and real dry/wet samples still require validation.
