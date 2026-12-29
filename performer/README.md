# Stevan Mini

Open index.html in a desktop browser for the local picker. Choose an expression and move independently. Use **Lock head** to compare the nine mouth shapes. Auto uses the expression's resting mouth until narration cues are supplied. Select **PNG** for a transparent still or **WebM** for a silent six-second browser preview on the selected background. Browser capture timing depends on device speed. The production exporter renders every frame on the timeline.

## Studio

With Node.js 22+ and npm installed, run these commands from the repository root. Restart Studio and select **Stevan Mini** in the character menu. The older Stevan and Waist options stay available. The optional renderer runs locally on CPU.

```sh
npm ci --prefix performer
node performer/test.cjs
python -m unittest tests.test_mini
```

Studio renders at its project rate of 30 fps. The bridge maps scene mood and action to the rig, uses Studio speech cues and composites each frame before the caption pass. Scene dictionaries can override emotion, framing, carry, lockHead and entrance. Without Rhubarb, Studio uses its existing volume-based fallback. Prefer Rhubarb for final output.

## Transparent character renders

Copy a picker cue to a local JSON file or use example.json. The independent exporter defaults to 60 fps and supports ProRes 4444 with alpha, suitable for compositing over photographs. It needs Python, Node, FFmpeg and, for spoken animation, Rhubarb in PATH, Studio's tools/rhubarb folder or RHUBARB. Use unique local output filenames.

```sh
python performer/export.py performer/example.json local/gesture.mov
python performer/export.py performer/example.json local/talking.mov --voice recordings/Recording.m4a
```

The optional voice track determines duration. The renderer interpolates Rhubarb shapes and uses local audio energy to refine the jaw. Leave the picker on Auto for speech. A timeline array adds changes at absolute times in seconds with optional fade in seconds. Poses are front-facing and stylized. Locomotion plays in place. Gesture changes blend arm rotations but hand silhouettes and carried props switch discretely. For a phone pickup or complex object interaction, review the pose change or cut on the action. For close-ups, inspect the first second and every punchline at delivery size.

## Godot 4

Run the following to generate a SpriteFrames resource. Copy the complete stevan folder into a Godot project and select Stevan.tres on an AnimatedSprite2D. Run the command in a dedicated output directory, as numbered PNGs are regenerated. Use any space-separated move IDs, quoting names containing spaces.

```sh
node performer/atlas.cjs local/stevan wave walk run jump
```

The atlas samples two seconds per move at 30 fps. These are short previews, so cuts at the loop boundary can be visible. For video use the vector renderer at the target resolution. The drawing uses the graphite originals as visual references. The motion reel is a review layout in reel.cjs using local lip.json and 16 kHz mono signed 16-bit samples.pcm for the first 5.6 seconds.
