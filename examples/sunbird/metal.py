import bpy as b

p = b.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"
p.refresh_devices()
for d in p.devices:
    print(d.name, d.type)
    d.use = d.type == "METAL"
s = b.context.scene
s.cycles.device = "GPU"
