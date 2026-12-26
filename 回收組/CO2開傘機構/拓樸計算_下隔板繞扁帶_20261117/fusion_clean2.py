import adsk.core, adsk.fusion, math
NAME = '21_隔板_繞扁帶_6061_7與3mm_槽邊R3_79g'
R, RI, RL, TH, PH, TC = 7.5, 6.9, 4.6, math.radians(35), math.radians(40), math.radians(12)      # cm
PADL, PADW, RS = 3.9, 1.8, 5.2
SLL, SLW = 2.7, 0.6
FRC, FRV, FRP, FRS = 0.8, 0.25, 0.2, 0.3
Z0, T, TT = 1.31, 0.7, 0.3
BOSS = [(-3.9, 4.9), (3.9, -4.9)]
V = adsk.core.ValueInput.createByReal


def P3(x, y, z=0):
    return adsk.core.Point3D.create(x, y, z)


def run(_context: str):
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    assert app.activeDocument.name.startswith('釋放機構_下隔板繞扁帶_20261117'), app.activeDocument.name
    root = des.rootComponent
    for o in list(root.occurrences):
        if o.component.name.startswith('21_隔板_繞扁帶'):
            print('delete', o.name)
            o.deleteMe()
    comp = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()).component
    comp.name = NAME
    feats = comp.features

    def plane(z, name):
        pi = comp.constructionPlanes.createInput()
        pi.setByOffset(comp.xYConstructionPlane, V(z))
        p = comp.constructionPlanes.add(pi)
        p.name = name
        p.isLightBulbOn = False
        return p

    def sk_on(pl, name):
        s = comp.sketches.add(pl)
        s.name = name
        return s

    def M(s, x, y, z):
        return s.modelToSketchSpace(P3(x, y, z))

    def stadium(s, cx, cy, tx, ty, L, W, z):
        e = (L - W) / 2
        nx, ny = ty, -tx
        a = (cx + tx * e, cy + ty * e)
        b = (cx - tx * e, cy - ty * e)
        L1 = s.sketchCurves.sketchLines.addByTwoPoints(M(s, a[0] + nx * W / 2, a[1] + ny * W / 2, z), M(s, b[0] + nx * W / 2, b[1] + ny * W / 2, z))
        L2 = s.sketchCurves.sketchLines.addByTwoPoints(M(s, a[0] - nx * W / 2, a[1] - ny * W / 2, z), M(s, b[0] - nx * W / 2, b[1] - ny * W / 2, z))
        s.sketchCurves.sketchArcs.addByThreePoints(L1.startSketchPoint, M(s, a[0] + tx * W / 2, a[1] + ty * W / 2, z), L2.startSketchPoint)
        s.sketchCurves.sketchArcs.addByThreePoints(L1.endSketchPoint, M(s, b[0] - tx * W / 2, b[1] - ty * W / 2, z), L2.endSketchPoint)

    def lobe_dirs():
        for a0 in (math.radians(45), math.radians(225)):
            yield a0, (RS * math.cos(a0), RS * math.sin(a0)), (-math.sin(a0), math.cos(a0))

    def polar(r, a):
        return r * math.cos(a), r * math.sin(a)

    pb = plane(Z0, '隔板底面 z13.1')
    ptop = plane(Z0 + T, '隔板頂面 z20.1')
    # 1. disk
    s0 = sk_on(pb, '外圓 R75')
    s0.sketchCurves.sketchCircles.addByCenterRadius(M(s0, 0, 0, Z0), R)
    ext = feats.extrudeFeatures.addSimple(s0.profiles.item(0), V(T), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    body = ext.bodies.item(0)
    body.name = '隔板'
    # 2. central opening
    s1 = sk_on(pb, '中央開口')
    s1.isComputeDeferred = True
    s1.sketchCurves.sketchCircles.addByCenterRadius(M(s1, 0, 0, Z0), RI)
    for a0, c, tg in lobe_dirs():
        for sg in (-1, 1):
            ang = a0 + sg * TH
            s1.sketchCurves.sketchLines.addByTwoPoints(M(s1, *polar(RL, ang), Z0), M(s1, *polar(RI + 0.05, ang), Z0))
        s1.sketchCurves.sketchArcs.addByThreePoints(M(s1, *polar(RL, a0 - TH), Z0), M(s1, *polar(RL, a0), Z0), M(s1, *polar(RL, a0 + TH), Z0))
        stadium(s1, c[0], c[1], tg[0], tg[1], PADL, PADW, Z0)
    for x, y in BOSS:
        s1.sketchCurves.sketchCircles.addByCenterRadius(M(s1, x, y, Z0), 0.7)
    s1.isComputeDeferred = False
    best = max(s1.profiles, key=lambda p: p.areaProperties().area)
    print('opening profile area mm2', round(best.areaProperties().area * 100))
    ei = feats.extrudeFeatures.createInput(best, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, V(T))
    ei.participantBodies = [body]
    feats.extrudeFeatures.add(ei)

    # vertical-edge classification: concave (material > half around) vs convex
    def classify(zlo, zhi, rmax):
        conc, conv = [], []
        for e in body.edges:
            g = e.geometry
            if not isinstance(g, adsk.core.Line3D):
                continue
            sp, ep = g.startPoint, g.endPoint
            if abs(sp.x - ep.x) > 1e-5 or abs(sp.y - ep.y) > 1e-5:
                continue
            if min(sp.z, ep.z) > zlo + 1e-4 or max(sp.z, ep.z) < zhi - 1e-4:
                continue
            if math.hypot(sp.x, sp.y) > rmax:
                continue
            mz = (sp.z + ep.z) / 2
            m = P3(sp.x, sp.y, mz)
            ok1, n1 = e.faces.item(0).evaluator.getNormalAtPoint(m)
            ok2, n2 = e.faces.item(1).evaluator.getNormalAtPoint(m)
            if abs(n1.x * n2.x + n1.y * n2.y + n1.z * n2.z) > 0.999:
                continue
            inside = 0
            for k in range(16):
                a = 2 * math.pi * (k + 0.5) / 16
                pc = body.pointContainment(P3(sp.x + 0.02 * math.cos(a), sp.y + 0.02 * math.sin(a), mz))
                if pc == adsk.fusion.PointContainment.PointInsidePointContainment:
                    inside += 1
            (conc if inside > 8 else conv).append(e)
        return conc, conv

    def fillet(edges, r, tangent=False):
        if not edges:
            return
        col = adsk.core.ObjectCollection.create()
        for e in edges:
            col.add(e)
        fi = feats.filletFeatures.createInput()
        fi.isRollingBallCorner = True
        fi.edgeSetInputs.addConstantRadiusEdgeSet(col, V(r), tangent)
        feats.filletFeatures.add(fi)

    conc, conv = classify(Z0, Z0 + T, RI + 0.06)
    print('opening corners concave', len(conc), 'convex', len(conv))
    fillet(conc, FRC)
    conc, conv = classify(Z0, Z0 + T, RI + 0.06)
    fillet(conv, FRV)
    # 4. slots and wire holes (through)
    s2 = sk_on(pb, '扁帶槽與線孔')
    s2.isComputeDeferred = True
    for a0, c, tg in lobe_dirs():
        stadium(s2, c[0], c[1], tg[0], tg[1], SLL, SLW, Z0)
    for x, y in BOSS:
        s2.sketchCurves.sketchCircles.addByCenterRadius(M(s2, x, y, Z0), 0.4)
    s2.isComputeDeferred = False
    col = adsk.core.ObjectCollection.create()
    for p in s2.profiles:
        col.add(p)
    ei = feats.extrudeFeatures.createInput(col, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, V(T))
    ei.participantBodies = [body]
    feats.extrudeFeatures.add(ei)
    # 5. 3 mm pocket from the top, keeping pads and the +-40 deg rim segments at 7 mm
    zt = Z0 + T
    s3 = sk_on(ptop, '口袋_剩3mm_深4mm')
    s3.isComputeDeferred = True
    s3.sketchCurves.sketchCircles.addByCenterRadius(M(s3, 0, 0, zt), R + 0.05)
    for a0, c, tg in lobe_dirs():
        for sg in (-1, 1):
            ang = a0 + sg * PH
            s3.sketchCurves.sketchLines.addByTwoPoints(M(s3, *polar(RI, ang), zt), M(s3, *polar(R + 0.05, ang), zt))
        s3.sketchCurves.sketchArcs.addByThreePoints(M(s3, *polar(RI, a0 - PH), zt), M(s3, *polar(RI, a0), zt), M(s3, *polar(RI, a0 + PH), zt))
        stadium(s3, c[0], c[1], tg[0], tg[1], PADL, PADW, zt)
        for sg in (-1, 1):                     # radial 7 mm connector pad -> rim (+-12 deg)
            ang = a0 + sg * TC
            s3.sketchCurves.sketchLines.addByTwoPoints(M(s3, *polar(RS, ang), zt), M(s3, *polar(RI, ang), zt))
    s3.isComputeDeferred = False
    profs = sorted(s3.profiles, key=lambda p: -p.areaProperties().area)
    col = adsk.core.ObjectCollection.create()
    col.add(profs[0])                        # the pocket is the single large region: disk minus all 7 mm zones
    print('pocket profile mm2', round(profs[0].areaProperties().area * 100), 'kept 7 mm pieces mm2', [round(p.areaProperties().area * 100) for p in profs[1:]])
    ei = feats.extrudeFeatures.createInput(col, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, V(-(T - TT)))
    ei.participantBodies = [body]
    feats.extrudeFeatures.add(ei)
    # pocket wall corners R2 (vertical edges spanning only the 4 mm step)
    conc, conv = classify(Z0 + TT, Z0 + T, R + 0.1)
    step = [e for e in conc + conv if min(e.geometry.startPoint.z, e.geometry.endPoint.z) >= Z0 + TT - 1e-4]
    print('pocket wall corners', len(step))
    fillet(step, FRP)
    # 6. R3 round on the bottom edge loop of each slot
    edges = []
    for e in body.edges:
        bb = e.boundingBox
        if abs(bb.minPoint.z - Z0) < 1e-4 and abs(bb.maxPoint.z - Z0) < 1e-4:
            mx, my = (bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2
            for a0, c, tg in lobe_dirs():
                if math.hypot(mx - c[0], my - c[1]) < 1.45 and abs(math.hypot(mx, my) - RS) < 0.45:
                    edges.append(e)
    print('slot bottom edges', len(edges))
    fillet(edges, FRS, True)
    mat = None
    for li in range(app.materialLibraries.count):
        lib = app.materialLibraries.item(li)
        for i in range(lib.materials.count):
            if '6061' in lib.materials.item(i).name:
                mat = lib.materials.item(i)
                break
        if mat:
            break
    body.material = mat
    pp = comp.getPhysicalProperties(adsk.fusion.CalculationAccuracy.HighCalculationAccuracy)
    print('mass g', round(pp.mass * 1000, 2), 'faces', body.faces.count, 'edges', body.edges.count)
