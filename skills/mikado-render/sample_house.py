#!/usr/bin/env python3
"""Write a small invented house on a slope as IFC4. It is for trying the skill and for the tests."""
import sys

import ifcopenshell
import ifcopenshell.guid


def build(path):
    f = ifcopenshell.file(schema="IFC4")
    new = lambda: ifcopenshell.guid.new()
    origin = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    ctx = f.createIfcGeometricRepresentationContext(None, "Model", 3, 1e-5, origin)
    units = f.createIfcUnitAssignment([f.createIfcSIUnit(None, "LENGTHUNIT", None, "METRE")])
    project = f.createIfcProject(new(), None, "Sample house", RepresentationContexts=[ctx], UnitsInContext=units)
    place = f.createIfcLocalPlacement(None, origin)

    def style(name, rgb, transparency=0.0):
        r = f.createIfcSurfaceStyleRendering(f.createIfcColourRgb(None, *rgb), transparency, ReflectanceMethod="NOTDEFINED")
        return f.createIfcSurfaceStyle(name, "BOTH", [r])

    white, wood = style("Stucco - White", (.95, .95, .95)), style("Wood - Pine", (.55, .45, .35))
    tile, glass = style("Roof Tiles - Red", (.6, .3, .25)), style("Glass - Clear", (.7, .8, .8), .8)
    grass, stone = style("Grass", (.3, .5, .2)), style("Concrete", (.5, .5, .5))

    def body(points, faces, st):
        pts = f.createIfcCartesianPointList3D([tuple(map(float, q)) for q in points])
        fs = f.createIfcPolygonalFaceSet(pts, None, [f.createIfcIndexedPolygonalFace([i + 1 for i in q]) for q in faces])
        f.createIfcStyledItem(fs, [st], None)
        return fs

    def box(a, b, st):
        (x0, y0, z0), (x1, y1, z1) = a, b
        return body([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                    [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], st)

    def add(kind, name, *items):
        shape = f.createIfcProductDefinitionShape(None, None, [f.createIfcShapeRepresentation(ctx, "Body", "Tessellation", list(items))])
        return f.create_entity(kind, GlobalId=new(), Name=name, ObjectPlacement=place, Representation=shape)

    height = lambda x, y: -.4 - .02 * x + .05 * min(y, 0)
    n, step = 13, 5
    pts = [(-20 + i * step, -28 + j * step, height(-20 + i * step, -28 + j * step)) for j in range(n) for i in range(n)]
    site = add("IfcSite", "Terrain", body(pts, [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(n - 1) for i in range(n - 1)], grass))
    W, D, H, t = 10, 7, 3, .3
    e = [add("IfcSlab", "Plinth", box((-.1, -.1, -2), (W + .1, D + .1, 0), stone))]
    # South wall in pieces round a door and two windows
    south = [((0, 0, 0), (1.5, t, H)), ((1.5, 0, 0), (3, t, .9)), ((1.5, 0, 2.3), (3, t, H)), ((3, 0, 0), (4.6, t, H)), ((4.6, 0, 2.3), (5.6, t, H)),
             ((5.6, 0, 0), (7, t, H)), ((7, 0, 0), (8.5, t, .9)), ((7, 0, 2.3), (8.5, t, H)), ((8.5, 0, 0), (W, t, H))]
    e.append(add("IfcWall", "South", *[box(a, b, white) for a, b in south]))
    e += [add("IfcWall", "North", box((0, D - t, 0), (W, D, H), white)), add("IfcWall", "West", box((0, t, 0), (t, D - t, H), white)),
          add("IfcWall", "East", box((W - t, t, 0), (W, D - t, H), white)), add("IfcWall", "Fence", box((-6, -9, -2), (16, -8.9, .1), wood))]
    for x in (1.5, 7):
        frame = [box((x, .08, .9), (x + .07, .16, 2.3), wood), box((x + 1.43, .08, .9), (x + 1.5, .16, 2.3), wood),
                 box((x, .08, .9), (x + 1.5, .16, .97), wood), box((x, .08, 2.23), (x + 1.5, .16, 2.3), wood), box((x + .71, .08, .9), (x + .79, .16, 2.3), wood)]
        e.append(add("IfcWindow", "Window", *frame, box((x, .11, .9), (x + 1.5, .13, 2.3), glass)))
    e.append(add("IfcDoor", "Door", box((4.6, .08, 0), (5.6, .14, 2.3), wood)))
    o, r, k = .6, D / 2, .18
    zr, ze = H + 3.0, H - .5
    for name, y0 in (("Roof south", -o), ("Roof north", D + o)):
        q = [(-o, y0, ze), (W + o, y0, ze), (W + o, r, zr), (-o, r, zr)]
        q += [(x, y, z + k) for x, y, z in q]
        e.append(add("IfcRoof", name, body(q, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tile)))
    for x in (0, W - t):
        g = [(x, 0, H), (x + t, 0, H), (x + t, D, H), (x, D, H), (x, r, zr - .1), (x + t, r, zr - .1)]
        e.append(add("IfcWall", "Gable", body(g, [(0, 3, 2, 1), (0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4), (1, 2, 5)], wood)))
    f.createIfcRelAggregates(new(), None, None, None, project, [site])
    f.createIfcRelContainedInSpatialStructure(new(), None, None, None, e, site)
    f.write(path)
    return f


if __name__ == "__main__":
    build(sys.argv[1])
    print("Written:", sys.argv[1], "(walls 7, windows 2, doors 1)")
