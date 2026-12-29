# Studio production
## Stevan Mini

For new 2D character work, use the editable [Stevan Mini rig](performer/README.md). Preview with the offline picker. Keep the facial reference, tied hair, hoodie and RUNE bag consistent. The legacy pose guidance below applies only to the older graphite renderer. Use the Mini speech track with the user's recording. Lock the head when checking lips. Confirm style with the user before converting an existing episode. Keep narration and exports local.

Use only the unchanged crossbody and waist WebPs in assets/characters/graphite as the character references. The paired grayscale PNGs define transparency. Stevan defaults to crossbody. Waist uses the pocket pose. Earlier artwork and the Midnight and Ochre rigs are legacy only. This direction supersedes earlier visual guidance.

Start with Stevan's actual story. Get script and shot approval before production. Use his recorded voice, preserve pauses and match gestures, captions and cuts to the recording. Never invent personal history. Keep RUNE incidental. Use cleared real photographs via Studio background upload. Auto uses neutral paper until a photo is assigned. Check each location before releasing.

Reuse pipeline/animation/graphite.py. Available cues are idle, explain, think, nod, double take, skeptical, frustration and laugh. These are standing cutout reactions. Do not imply they perform object interactions or walking. Get approval for new drawings. A scene can set entrance false to maintain continuity. Check captions and transitions at playback speed.

Use local timing and cached pieces. Retake the affected scene and check continuity with its neighbor. Keep recordings, photos and exports out of Git. Avoid parallel agents and full renders during asset checks. Run python -m unittest tests.test_graphite and python -m tests.test_graphite for a silent two-second caption check. Use the existing local Studio for episodes.
