# Parametric AR Guitar Neck Generator for Autodesk Fusion (Stiffened 13mm + Mortise/Pin Ready)
# Run in Autodesk Fusion: Utilities -> ADD-INS -> Scripts and Add-Ins -> My Scripts -> Run

import adsk.core, adsk.fusion, traceback, math

SCALE_CM = 64.77          # 25.5" Fender scale in cm
NECK_W_CM = 4.60          # 46 mm neck width
BASE_H_CM = 1.30          # 13 mm stiffened beam thickness (4.29x stiffer via I = b*h^3/12!)
POCKET_DEPTH_CM = 0.09    # 0.9 mm recessed flat pocket for 38x38 mm ArUco fiducial squares
POCKET_SIDE_CM = 3.84     # 38.4 mm square pocket
MARKER_CENTERS_CM = [-5.65, 15.50, 27.30, 36.60, 51.90]

def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        root = design.rootComponent
        sketches = root.sketches
        extrudes = root.features.extrudeFeatures
        xyPlane = root.xYConstructionPlane

        # 1. Extrude Stiffened 13 mm Main Neck Blank (-8.2 cm to +56.5 cm)
        skBase = sketches.add(xyPlane)
        skBase.name = 'Neck_13mm_Beam_Profile'
        skBase.sketchCurves.sketchLines.addTwoPointRectangle(
            adsk.core.Point3D.create(-8.2, -NECK_W_CM / 2, 0),
            adsk.core.Point3D.create(56.5, NECK_W_CM / 2, 0)
        )
        baseExt = extrudes.addSimple(
            skBase.profiles.item(0),
            adsk.core.ValueInput.createByReal(BASE_H_CM),
            adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        )
        baseExt.bodies.item(0).name = 'ARGuitar_13mm_EqualTemperament_Neck'

        # 2. Cut 5 Recessed Flat ArUco Marker Pockets on Top Face
        topPlaneInput = root.constructionPlanes.createInput()
        topPlaneInput.setByOffset(xyPlane, adsk.core.ValueInput.createByReal(BASE_H_CM))
        topPlane = root.constructionPlanes.add(topPlaneInput)

        skPockets = sketches.add(topPlane)
        skPockets.name = 'ArUco_Fiducial_Pockets'
        hp = POCKET_SIDE_CM / 2
        for cx in MARKER_CENTERS_CM:
            skPockets.sketchCurves.sketchLines.addTwoPointRectangle(
                adsk.core.Point3D.create(cx - hp, -hp, 0),
                adsk.core.Point3D.create(cx + hp, hp, 0)
            )
        pocketProfiles = adsk.core.ObjectCollection.create()
        for i in range(skPockets.profiles.count):
            pocketProfiles.add(skPockets.profiles.item(i))
        extrudes.addSimple(
            pocketProfiles,
            adsk.core.ValueInput.createByReal(-POCKET_DEPTH_CM),
            adsk.fusion.FeatureOperations.CutFeatureOperation
        )

        # 3. Extrude Tactile Nut & 22 Equal-Temperament Frets: D_n = L * (1 - 2^(-n/12))
        skFrets = sketches.add(topPlane)
        skFrets.name = 'Equal_Temperament_Frets'
        skFrets.sketchCurves.sketchLines.addTwoPointRectangle(
            adsk.core.Point3D.create(-0.22, -NECK_W_CM / 2 + 0.12, 0),
            adsk.core.Point3D.create(0.0, NECK_W_CM / 2 - 0.12, 0)
        )
        for n in range(1, 23):
            dn = SCALE_CM * (1.0 - math.pow(2.0, -n / 12.0))
            if not any(abs(dn - mc) < (hp + 0.08) for mc in MARKER_CENTERS_CM):
                skFrets.sketchCurves.sketchLines.addTwoPointRectangle(
                    adsk.core.Point3D.create(dn - 0.075, -NECK_W_CM / 2 + 0.12, 0),
                    adsk.core.Point3D.create(dn + 0.075, NECK_W_CM / 2 - 0.12, 0)
                )
        fretProfiles = adsk.core.ObjectCollection.create()
        for i in range(skFrets.profiles.count):
            fretProfiles.add(skFrets.profiles.item(i))
        extrudes.addSimple(
            fretProfiles,
            adsk.core.ValueInput.createByReal(0.085),
            adsk.fusion.FeatureOperations.JoinFeatureOperation
        )

        # 4. Extrude End Strap Rings (8.5 mm thick with Ø 7.0 mm string holes at both ends)
        skRings = sketches.add(xyPlane)
        skRings.name = 'End_Strap_Rings'
        for (cx_outer, cx_hole) in [(-8.65, -8.70), (56.95, 57.00)]:
            skRings.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx_outer, 0, 0), 0.80)
            skRings.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx_hole, 0, 0), 0.35)
        ringProfiles = adsk.core.ObjectCollection.create()
        for i in range(skRings.profiles.count):
            prof = skRings.profiles.item(i)
            area = prof.areaProperties().area
            if area > 0.5:  # Outer ring annulus (~1.6 cm^2), skip inner 0.38 cm^2 hole!
                ringProfiles.add(prof)
        extrudes.addSimple(
            ringProfiles,
            adsk.core.ValueInput.createByReal(0.85),
            adsk.fusion.FeatureOperations.JoinFeatureOperation
        )

        ui.messageBox('AR Guitar 13mm Neck + End Strap Rings generated successfully!')
    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
