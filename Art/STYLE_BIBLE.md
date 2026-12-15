# Comeback art: style bible and rules (MYSTIC FANTASY)
- Look: dark aged stone, warm gold trim, glowing gems and runes. Chunky, readable silhouettes; seen small in a card. Never grim or scary; warm, magical, encouraging.
- Each asset is one Blender script in `Art/src/<name>.py` using `Art/lib/mystic.py` (read it first). Run:
  `/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --background --python Art/src/<name>.py`
  (always --factory-startup so no user add-ons load).
- Output: `Art/out/<name>.usdz` (made by `M.finish(name, target_z=..., dist=...)`) and previews `Art/previews/<name>_0.png`, `_1.png`. LOOK at the previews (Read tool) after every run and iterate: silhouette, proportions, colour, floating bits, missing parts, too plain.
- Origin at the base centre, base on z=0, +Z up in Blender (exporter converts). About 1.0 m tall. Under 40,000 triangles. Use only materials from mystic.py (or `M.mat(...)`) so they export as UsdPreviewSurface (colour, metallic, roughness, emission, alpha). No image textures, no node trickery, no particles/lights/cameras in the export.
- TIERS: the asset has a root group named after the asset, with child groups `tier1` ... `tier5`. The app shows tiers <= current level. tier1 alone must already look complete and attractive. Each later tier adds clearly visible grandeur (more parts, bigger, brighter), never removes anything. Put ONLY the pieces added at that tier inside that tier group. Do not scale or move earlier tiers.
- Accent colour: the world's colour via M.gem(world) / M.glow(world). Keep emissive strength modest (gem 1.1, glow 1.5 defaults); the app adds its own bloom.
- Do not edit `Art/lib/mystic.py` or other assets' scripts. If you need a helper, write it inside your own script. bpy tips for background mode: link every object to `bpy.context.scene.collection`; modifiers via ops need the object active+selected; set polygons smooth for organic shapes, flat for gems.
- Budget your effort: aim for 3 to 5 render-review iterations, then stop. Final answer (under 120 words): what you made per tier, triangle count, and any known flaw.
