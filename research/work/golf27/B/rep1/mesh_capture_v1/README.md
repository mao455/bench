# Whole-hand geometry prototype

Not an executable controller. No candidate manifest and no simulation admission.

`mesh_contact.py` separates explicit sphere/BVH collision from nearest surface
points. It checks nonadjacent intra-hand meshes separately from the existing M
criterion, which deliberately excludes them. This does not change M or J.

The original offline cavity search treated nonnegative FCL distance as no
collision. All 23 proposed low-friction supporting plans failed the independent
inner-sphere intersection check; those plans must not be used for execution.
`mesh_grasp_v2_probe` reruns the finite search with explicit collisions. Original
probe outputs are retained locally. Future planning must additionally check
swept closure, arm reachability, observational uncertainty and measured holding.
