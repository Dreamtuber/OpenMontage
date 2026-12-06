# Blender street previs kit

[Download the Blender file](street-previs-kit.blend) for street layouts, camera
blocking and vehicle clearance checks. The file includes a preview street and
eight editable collection assets. It uses meters and was verified in Blender 5.3.

| Asset | Scope |
| --- | --- |
| Sedan | 4.55 m body, 1.90 m wide |
| Box truck | 7.25 m body, 2.46 m wide |
| City bus | Approximately 8.65 m long and 2.50 m wide |
| Street lamp | 3.6 m pole with a point light |
| Straight street | 12 m segment with two lanes, sidewalks and raised curbs |
| Crosswalk | 12 m segment with painted stripes and ramp markers |
| Brick storefront | Simple shop front with a 5.4 m frontage |
| Rowhouse | Simple facade with a 4.1 m frontage |

To use an asset in another scene, choose **File → Append**, open the Blender
file, enter **Collection**, and select the named asset. The vehicles face
local −X, with their wheels at ground level. Road segments repeat along X.
Building entrances face local −Y.

For a vehicle shot, place the sidewalks and curb first. Animate a collection
instance or parent the appended vehicle's root objects to an Empty and animate
the Empty. Inspect the motion from overhead and from the planned camera.
The kit provides static geometry proxies with simple materials. Build motion
and final lighting in the shot scene.
