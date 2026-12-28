"""East Outer zone: Sha Mei Road pedestrian overpass, bus stops, curbs, trees & opposite-side buildings.
Blender 5, metres. Run via tools/slot:
  python3 tools/slot --budget 1940,940,220 blender --factory-startup -b -t 3 --disable-autoexec --python-exit-code 1 -P art/source/east_outer.py -- [--render]

Design coordinates (matching fabricate.py / gate.py / campus.py):
  1 unit = 1 m, +X = North, +Y = West, -Y = East (outside East Gate), +Z = Up.
  glTF Y-up export maps: x_gl = x_bl, y_gl = z_bl, z_gl = -y_bl.

Alignment (aligned to src/scene/streets.ts flat Sha Mei Road corridor):
  - Sha Mei Rd west carriageway (clear):  Y in [-38.0, -29.0]  (z_gl = 29..38)
  - Sha Mei Rd central median strip:      Y in [-40.0, -38.0]  (z_gl = 38..40)
  - Sha Mei Rd east carriageway (clear):  Y in [-49.0, -40.0]  (z_gl = 40..49)
  - Unstriped apron covered at Z=+0.14:   Y in [-76.0, -49.5]  (z_gl = 49.5..76)
  - East Gate / Sha Mei Mid Rd axis open: X in [-10.5, +10.5]
  - Pedestrian overpass deck center:      X = +74.0, Y in [-65.8, -25.0], soffit Z = 5.20 m
  - Bus stop (west, sheltered, OSM yes):  X = +120.0, Y = -27.2
  - Bus stop (east, pole+totem, OSM no):  X = +85.5, Y = -51.2
  - Opposite buildings: OSM footprints shifted/aligned past Y < -69 (plinths sunk to Z = -0.08).
    Heights, roof treatments, shopfront bands and window layouts are architectural estimates.
"""
import os
import sys
from math import cos, sin, pi, atan2, hypot, sqrt
from pathlib import Path
from random import Random

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from fabricate import *  # noqa: F403,F401

ROOT = Path(__file__).resolve().parents[2]
PREVIEW_DIR = ROOT / 'docs/previews/east-outer'
BRAIN_DIR_ENV = os.environ.get('EAST_OUTER_BRAIN_DIR', '')

# Reuse src/scene/engine.ts normalSurfaces names so PBR normal maps & night glow activate automatically.
MATS = dict(
    # engine.ts recognized names (harmonized with gate.py)
    PearlGranite=('cfc8bd', 0.72, 0.0),
    RoseAshlar=('a6887d', 0.78, 0.0),
    Limestone=('c2bcb0', 0.76, 0.0),
    Plaster=('c8c1b6', 0.80, 0.0),
    SmokedTrim=('716b63', 0.56, 0.08),
    ChiselStone=('8c8376', 0.80, 0.0),
    SillStone=('a89e8f', 0.76, 0.0),
    SeaBasalt=('4b5253', 0.74, 0.05),
    G603=('96928c', 0.80, 0.0),
    WarmTile=('96442f', 0.68, 0.0),
    CoastalGlass=('243546', 0.16, 0.45),
    SpotGlass=('ffe4a3', 0.24, 0.08),
    Brass=('cfa044', 0.34, 0.62),
    # EastOuter-specific clean solid PBR materials
    BridgeSteel=('4a5866', 0.42, 0.38),
    BridgeSteelDark=('2c353e', 0.46, 0.40),
    HandrailSteel=('aab2b8', 0.26, 0.78),
    TransitBlue=('184f88', 0.40, 0.20),
    TactileYellow=('cb912d', 0.82, 0.0),
    AsphaltExt=('363a3f', 0.90, 0.0),
    RoadPaint=('ded8ca', 0.85, 0.0),
    Bark=('4d3b2d', 0.93, 0.0),
    FoliageDeep=('264221', 0.90, 0.0),
    Foliage=('33562b', 0.88, 0.0),
    FoliageLight=('476f38', 0.86, 0.0),
    HedgeGreen=('284522', 0.90, 0.0),
    Soil=('3a2e25', 0.95, 0.0),
    BenchWood=('7a5236', 0.70, 0.0),
    ShopAwningA=('244e5c', 0.68, 0.05),
    ShopAwningB=('7f392c', 0.68, 0.05),
    ShopAwningC=('3b4961', 0.68, 0.05),
    ShopSignLight=('cfc7b4', 0.62, 0.0),
    RoofSlate=('55595e', 0.82, 0.05),
    ACUnit=('b5b1a9', 0.56, 0.30),
    ConcreteDeck=('7f7c76', 0.84, 0.0),
    BinGreen=('25573c', 0.50, 0.14),
    BinBlue=('1d4c7c', 0.50, 0.14),
    WarmWindowLit=('e6c990', 0.28, 0.10),
)

RNG = Random(202602)

# Collection names
C_GROUND = '01 · EastOuter · Ground & Curbs'
C_BRIDGE = '02 · EastOuter · Pedestrian Overpass'
C_BUS = '03 · EastOuter · Bus Stops'
C_BLDG_N = '04 · EastOuter · Community Buildings (North)'
C_BLDG_S = '05 · EastOuter · Residential Towers (South)'
C_PROPS = '06 · EastOuter · Trees, Lamps & Furniture'


def make_mesh(batch, name):
    """Build a reusable Mesh datablock (not linked to scene objects yet) for instancing."""
    if not len(batch.v):
        return None
    import numpy as np
    mesh = B.data.meshes.new(name)
    mesh.from_pydata(batch.v, [], batch.f)
    mesh.update()
    for n in batch.slots:
        mat = B.data.materials.get(n)
        if not mat:
            raise ValueError('unregistered material: ' + n)
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', np.asarray(batch.mi, dtype=np.int32))
    if batch.sm:
        vals = np.zeros(len(mesh.polygons), dtype=bool)
        vals[batch.sm] = True
        mesh.polygons.foreach_set('use_smooth', vals)
    layer = mesh.uv_layers.new(name='Metres')
    pos = np.array(batch.v, dtype='f')
    norm = np.empty(3 * len(mesh.polygons), dtype='f')
    mesh.polygons.foreach_get('normal', norm)
    norm = norm.reshape((-1, 3))
    idx = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get('vertex_index', idx)
    count = np.array([len(f) for f in batch.f])
    side = np.repeat(np.abs(norm).argmax(axis=1), count)
    uvout = np.stack(
        [np.where(side == 0, pos[idx, 1], pos[idx, 0]), np.where(side == 2, pos[idx, 1], pos[idx, 2])],
        axis=1,
    )
    off = count.cumsum() - count
    for j, vs in batch.UV.items():
        uvout[off[j]:off[j] + count[j]] = vs
    layer.data.foreach_set('uv', uvout.reshape(-1))
    if any(a != 1 for a in batch.c):
        vcol = mesh.color_attributes.new(name='Tone', type='BYTE_COLOR', domain='POINT')
        vals = np.asarray([(*((v, v, v) if isinstance(v, (float, int)) else v), 1) for v in batch.c], dtype='f')
        vcol.data.foreach_set('color', vals.reshape(-1))
        mesh.color_attributes.active_color = vcol
    return mesh


def place(name, mesh, collection, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), par=None):
    obj = B.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    coll(collection).objects.link(obj)
    if par is not None:
        obj.parent = par
    return obj


def slab(b, m, x0, x1, y0, y1, z0, z1, color=None):
    b.box(m, (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5, x1 - x0, y1 - y0, z1 - z0, color=color)


def curb_block(b, x0, x1, y0, y1, z_top=0.14, z_bot=-0.08, pad_m='G603', curb_m='ChiselStone'):
    """Raised sidewalk slab with granite curb skirt extending below -0.024 horizon lawn."""
    slab(b, pad_m, x0, x1, y0, y1, z_bot, z_top, color=0.98)
    # Subtle bevel-like coping edge cap on main faces
    b.box(curb_m, (x0 + x1) * 0.5, y1 + 0.04, (z_bot + z_top + 0.008) * 0.5, x1 - x0, 0.24, z_top + 0.008 - z_bot, color=0.92)


def build_ground():
    b = Batch()
    # 1. West sidewalk curb apron outside streets.ts Approach (Approach covers |x|<=64 up to z_gl=29).
    #    Keep gate driveway opening X in [-9.2, +9.2] completely open.
    for x0, x1 in [(-148.0, -9.2), (9.2, 148.0)]:
        # Seal step from Approach (y=+0.117 at z_gl=29) down to tarmac Z=0
        slab(b, 'ChiselStone', x0, x1, -28.85, -28.42, -0.08, 0.14, color=0.93)
    # Full west sidewalk beyond |x|=64
    slab(b, 'G603', 64.0, 148.0, -28.42, -20.0, -0.08, 0.14, color=0.98)
    slab(b, 'G603', -148.0, -64.0, -28.42, -20.0, -0.08, 0.14, color=0.98)
    # Overpass west stair apron pad (4 mm proud of Approach +0.14 to prevent z-fighting, skirt below -0.024)
    slab(b, 'PearlGranite', 49.0, 99.0, -28.85, -21.0, -0.08, 0.144, color=0.96)
    slab(b, 'TactileYellow', 54.4, 93.6, -28.55, -28.20, 0.144, 0.156)
    # Bus stop west boarding tactile edge
    slab(b, 'TactileYellow', 113.0, 127.0, -28.60, -28.25, 0.138, 0.152)

    # 2. Central median curb island along Sha Mei Rd (strictly inside Y in [-39.9, -38.1]).
    #    Split at East Gate / Sha Mei Mid Rd axis (X in [-11.5, +11.5]) and overpass central pier (X in [71.2, 76.8]).
    for x0, x1 in [(-146.0, -11.5), (11.5, 71.2), (76.8, 146.0)]:
        slab(b, 'ChiselStone', x0, x1, -39.90, -38.10, -0.08, 0.17, color=0.90)
        # Inner sunken soil bed for median hedges
        if x1 - x0 > 6.0:
            slab(b, 'Soil', x0 + 0.35, x1 - 0.35, -39.62, -38.38, 0.14, 0.19, color=0.88)
        # Rounded/chamfered end nose caps
        for xn in (x0, x1):
            b.box('PearlGranite', xn, -39.0, 0.09, 0.36, 1.56, 0.34, color=0.94)
    # Overpass median pier footing island (wider cap inside median width <= 1.88 m)
    slab(b, 'ChiselStone', 71.2, 76.8, -39.92, -38.08, -0.08, 0.24, color=0.88)
    slab(b, 'PearlGranite', 71.35, 76.65, -39.84, -38.16, 0.22, 0.28, color=0.96)

    # 3. East sidewalk plaza covering streets.ts unstriped [49..69] tarmac and framing opposite buildings.
    #    Split at Sha Mei Mid Rd (X in [-10.5, +10.5]).
    slab(b, 'G603', 10.5, 148.0, -225.0, -49.55, -0.08, 0.14, color=0.97)
    slab(b, 'G603', -165.0, -10.5, -225.0, -49.55, -0.08, 0.14, color=0.97)
    # Curb stones along east side of Sha Mei Rd (facing +Y)
    slab(b, 'ChiselStone', 10.5, 148.0, -49.90, -49.50, -0.08, 0.15, color=0.91)
    slab(b, 'ChiselStone', -165.0, -10.5, -49.90, -49.50, -0.08, 0.15, color=0.91)
    # Curb stones flanking Sha Mei Mid Rd (X = +10.5 and -10.5)
    slab(b, 'ChiselStone', 10.45, 10.85, -225.0, -49.50, -0.08, 0.15, color=0.91)
    slab(b, 'ChiselStone', -10.85, -10.45, -225.0, -49.50, -0.08, 0.15, color=0.91)
    # East curb tactile line near overpass & bus stop
    slab(b, 'TactileYellow', 54.4, 93.6, -50.35, -50.00, 0.138, 0.152)
    slab(b, 'TactileYellow', 10.9, 14.5, -50.35, -50.00, 0.138, 0.152)
    slab(b, 'TactileYellow', -14.5, -10.9, -50.35, -50.00, 0.138, 0.152)

    # Paved community plaza accent strips in front of Bldg N3 and South complex entry
    slab(b, 'PearlGranite', 14.0, 25.0, -152.0, -72.0, 0.13, 0.155, color=0.95)
    slab(b, 'PearlGranite', 25.0, 69.0, -96.6, -72.0, 0.13, 0.155, color=0.95)
    slab(b, 'PearlGranite', -57.2, -14.0, -126.0, -72.0, 0.13, 0.155, color=0.94)
    # Subtle inner landscaping lawns between opposite-side towers
    slab(b, 'HedgeGreen', 58.0, 68.0, -206.0, -146.0, 0.12, 0.165, color=0.88)
    slab(b, 'HedgeGreen', 91.0, 109.0, -196.0, -146.0, 0.12, 0.165, color=0.90)
    slab(b, 'HedgeGreen', 25.0, 56.0, -161.0, -151.0, 0.12, 0.165, color=0.86)
    slab(b, 'HedgeGreen', -118.0, -82.0, -196.0, -82.0, 0.12, 0.165, color=0.90)
    slab(b, 'HedgeGreen', -54.0, -18.0, -196.0, -130.0, 0.12, 0.165, color=0.88)

    # 4. Sha Mei Mid Rd extension (Y = -225 to -69.0; Y = -69..-49 is already streets.ts city tarmac at Z=0!)
    slab(b, 'AsphaltExt', -10.5, 10.5, -226.0, -69.0, -0.08, 0.008, color=0.98)
    # Crosswalk stripes across Sha Mei Mid Rd mouth (Y = -52.2, sitting cleanly over streets.ts Z=0 tarmac)
    for k in range(-9, 10):
        xc = k * 0.96
        slab(b, 'RoadPaint', xc - 0.24, xc + 0.24, -54.2, -50.8, 0.006, 0.016, color=0.95)
    # Crosswalk stripes across Sha Mei Rd lanes at X = 0? No, pedestrian overpass is at X=74.
    # Add dashed centerline & edge markings along Sha Mei Mid Rd extension (Y = -220..-69)
    for y_dash in range(-220, -68, 7):
        slab(b, 'RoadPaint', -0.09, 0.09, y_dash, y_dash + 3.2, 0.008, 0.016, color=0.92)
    for sx in (-10.05, 10.05):
        slab(b, 'RoadPaint', sx - 0.08, sx + 0.08, -224.0, -69.0, 0.008, 0.015, color=0.86)
    # Stop bar at mouth of Sha Mei Mid Rd
    slab(b, 'RoadPaint', 0.4, 9.6, -55.4, -55.0, 0.008, 0.016, color=0.92)
    # Cross street apron at far end of Sha Mei Mid Rd (Y = -232..-225)
    slab(b, 'AsphaltExt', -60.0, 60.0, -234.0, -225.0, -0.08, 0.008, color=0.95)
    slab(b, 'G603', -68.0, 68.0, -248.0, -234.0, -0.08, 0.14, color=0.96)
    slab(b, 'ChiselStone', -68.0, 68.0, -234.35, -233.95, -0.08, 0.15, color=0.90)

    b.finish('EastOuter_GroundAndCurbs', C_GROUND)


def build_overpass():
    """Pedestrian overpass at X = +74.0 spanning Y = -65.8 .. -25.0 (40.8 m).
    Deck top Z = 5.88 m, girder soffit Z = 5.20 m (clears maxheight=4.5 by 0.70 m).
    Piers strictly off traffic lanes: Y = -27.2 (west sidewalk), -39.0 (central median), -51.5 (east curb), -64.4 (east landing).
    """
    cx = 74.0
    y_east = -65.8
    y_west = -25.0
    length = y_west - y_east  # 40.8 m
    deck_w = 4.20
    deck_z = 5.88
    soffit_z = 5.20
    girder_h = deck_z - soffit_z  # 0.68 m

    # --- Main static deck & structural box girder (clear span between landings: Y=-62.8..-28.0, ZERO coplanar overlap!) ---
    b = Batch()
    y_span0, y_span1 = -62.8, -28.0
    span_len = y_span1 - y_span0  # 34.8 m
    y_mid = (y_span0 + y_span1) * 0.5
    # Continuous steel box girder sitting cleanly ON TOP of bottom flange plate (5.26..5.82, ZERO coplanar overlap!)
    b.box('BridgeSteel', cx, y_mid, soffit_z + 0.06 + (girder_h - 0.12) * 0.5, 3.04, span_len, girder_h - 0.12, color=0.96)
    # Bottom flange plate (5.20..5.26) + longitudinal fascia channels
    b.box('BridgeSteelDark', cx, y_mid, soffit_z + 0.03, 3.30, span_len, 0.06, color=0.92)
    for sx in (-1, 1):
        b.box('BridgeSteel', cx + sx * 1.98, y_mid, deck_z - 0.24, 0.26, span_len, 0.48, color=1.0)
        b.box('HandrailSteel', cx + sx * 2.10, y_mid, deck_z - 0.04, 0.08, span_len, 0.12, color=0.98)
        b.box('TransitBlue', cx + sx * 2.125, y_mid, deck_z - 0.25, 0.03, span_len, 0.16, color=0.95)
        # Side deck kerbs
        b.box('SillStone', cx + sx * 1.88, y_mid, deck_z + 0.09, 0.36, span_len, 0.18, color=0.97)
    # Walking deck surface (stone/concrete non-slip)
    b.box('ConcreteDeck', cx, y_mid, deck_z - 0.03, 3.56, span_len, 0.06, color=0.96)
    # Transverse under-deck stiffener ribs every ~3.48 m
    for i in range(11):
        yy = y_span0 + i * (span_len / 10.0)
        b.box('BridgeSteelDark', cx, yy, soffit_z + 0.12, 3.88, 0.14, 0.24, color=0.92)
        for sx in (-1, 1):
            b.bar('BridgeSteel', (cx + sx * 1.48, yy, soffit_z + 0.08), (cx + sx * 2.02, yy, deck_z - 0.08), 0.10, 0.12, color=0.96)

    # Upper landing decks projecting nicely on both ends to meet stair wings (flush at Y=-28.0 and Y=-62.8, ZERO coplanar bottom!)
    for y_land, y_len in [(-26.4, 3.2), (-64.4, 3.2)]:
        b.box('BridgeSteel', cx, y_land, soffit_z + 0.06 + (girder_h - 0.12) * 0.5, 4.70, y_len, girder_h - 0.12, color=0.96)
        b.box('BridgeSteelDark', cx, y_land, soffit_z + 0.03, 4.78, y_len, 0.06, color=0.92)
        b.box('ConcreteDeck', cx, y_land, deck_z - 0.03, 4.62, y_len, 0.06, color=0.98)
        b.box('HandrailSteel', cx, y_land + (y_len * 0.5 if y_land > -40 else -y_len * 0.5), deck_z - 0.04, 4.74, 0.10, 0.14)
        # End guardrail wall closing the outer side of the landing
        y_outer = y_land + (y_len * 0.5 - 0.10 if y_land > -40 else -y_len * 0.5 + 0.10)
        b.box('HandrailSteel', cx, y_outer, deck_z + 1.18, 4.42, 0.08, 0.07)
        b.box('HandrailSteel', cx, y_outer, deck_z + 0.18, 4.42, 0.07, 0.06)
        b.box('CoastalGlass', cx, y_outer, deck_z + 0.68, 4.24, 0.03, 0.92)
        for dx in (-2.12, -1.06, 0.0, 1.06, 2.12):
            b.box('BridgeSteelDark', cx + dx, y_outer, deck_z + 0.62, 0.08, 0.08, 1.18)

    # Subtle Xiamen bridge fascia nameplate bands on West & East carriageway sides
    for y_sign in (-28.95, -49.05):
        b.box('BridgeSteelDark', cx, y_sign, deck_z - 0.25, 3.6, 0.06, 0.52)

    # --- Structural piers (grounded cleanly below Z=0) ---
    # 1. Central median hammerhead pier at Y = -39.0 (strictly <= 1.12 m wide in Y!)
    ym = -39.0
    b.box('SeaBasalt', cx, ym, 0.45, 2.25, 1.12, 1.06, color=0.92)  # sinks to Z=-0.08
    b.box('PearlGranite', cx, ym, 1.08, 2.08, 1.02, 0.22, color=0.98)
    b.lathe('PearlGranite', cx, ym, [
        (1.18, 0.52), (1.35, 0.48), (4.15, 0.46), (4.52, 0.54), (4.72, 0.60)
    ], n=24, color=0.96, smooth=True)
    # Hammerhead cross-beam cap (narrow along Y so median clearance stays huge)
    b.box('PearlGranite', cx, ym, 4.86, 3.45, 1.06, 0.36, color=0.96)
    b.box('BridgeSteelDark', cx, ym, 5.10, 3.20, 0.90, 0.14)
    # Elastomeric bearing pads
    for sx in (-1.05, 1.05):
        b.box('SeaBasalt', cx + sx, ym, 5.18, 0.46, 0.52, 0.08)

    # 2. Twin pier bents on West sidewalk (-27.2), East sidewalk curb (-51.5), and East landing (-64.4)
    for yp in (-27.2, -51.5, -64.4):
        for sx in (-1.32, 1.32):
            xp = cx + sx
            # Grounded stepped pedestal plinth (-0.08 to +0.85)
            b.box('SeaBasalt', xp, yp, 0.38, 0.96, 0.96, 0.92, color=0.92)
            b.box('PearlGranite', xp, yp, 0.92, 0.84, 0.84, 0.18, color=0.98)
            # Steel base collar flange
            b.box('BridgeSteelDark', xp, yp, 1.05, 0.68, 0.68, 0.08)
            # Tapered steel/composite column shaft
            b.lathe('BridgeSteel', xp, yp, [
                (1.09, 0.27), (1.25, 0.24), (4.42, 0.23), (4.65, 0.29)
            ], n=16, color=0.98, smooth=True)
            # Bearing head
            b.box('BridgeSteelDark', xp, yp, 5.06, 0.56, 0.62, 0.20)
        # Cross-beam tying the twin piers together
        b.box('BridgeSteel', cx, yp, 4.78, 3.56, 0.66, 0.44, color=0.96)
        # Decorative web gusset bar
        b.box('TransitBlue', cx, yp, 4.78, 3.60, 0.70, 0.10, color=0.95)

    b.finish('Overpass_Structure', C_BRIDGE)

    # --- Reusable Canopy Bay Prototype (10 linked bays spanning clear deck between landings: Y=-62.8..-28.0) ---
    cb = Batch()
    y_c0, y_c1 = -62.8, -28.0
    n_cbays = 10
    bay_len = (y_c1 - y_c0) / n_cbays  # 3.48 m
    n_arc = 14
    half_w = 2.02
    base_z = deck_z + 0.18
    arch_h = 2.95  # apex Z = 5.88 + 0.18 + 2.95 = 9.01 m

    def arch_pt(t, dy, dr=0.0):
        ang = pi * (1.0 - t)  # t=0 -> -X, t=1 -> +X
        rx = half_w + 0.34 * sin(ang) + dr
        rz = arch_h * (sin(ang) ** 0.78) + dr * 0.85
        return (rx * cos(ang), dy, base_z + rz)

    # Curved steel portal rib at bay boundary (-bay_len/2)
    rib_pts = [arch_pt(i / n_arc, -bay_len * 0.5) for i in range(n_arc + 1)]
    cb.sweep('BridgeSteel', rib_pts, 0.085, n=8, color=0.98)
    # Inner steel chord truss arc offset inward by 0.18 m
    chord_pts = [arch_pt(i / n_arc, -bay_len * 0.5, -0.18) for i in range(1, n_arc)]
    cb.sweep('BridgeSteelDark', chord_pts, 0.042, n=6, color=0.92)
    # Side vertical wind-posts connecting deck kerb to arch springer
    for sx in (-1, 1):
        cb.box('BridgeSteel', sx * half_w, -bay_len * 0.5, deck_z + 1.05, 0.12, 0.12, 1.92)
        # Longitudinal top eaves gutter & middle purlin
        cb.box('BridgeSteelDark', sx * (half_w + 0.06), 0.0, base_z + 0.04, 0.16, bay_len + 0.02, 0.12)
        # Waist-high glass wind guard & stainless handrails
        cb.box('HandrailSteel', sx * 1.94, 0.0, deck_z + 1.24, 0.07, bay_len + 0.02, 0.06)
        cb.box('HandrailSteel', sx * 1.94, 0.0, deck_z + 0.28, 0.05, bay_len + 0.02, 0.05)
        cb.box('CoastalGlass', sx * 1.94, 0.0, deck_z + 0.76, 0.026, bay_len - 0.14, 0.88)
        # Intermediate pickets
        for ky in (-bay_len * 0.25, 0.0, bay_len * 0.25):
            cb.box('HandrailSteel', sx * 1.94, ky, deck_z + 0.74, 0.036, 0.036, 1.02)

    # Curved glazed canopy panels across the bay + opaque aluminum spine shading strip
    for i in range(n_arc):
        t0, t1 = i / n_arc, (i + 1) / n_arc
        # Leave small skylight ventilation band high on each side while enclosing center crown
        if i in (0, n_arc - 1):
            continue
        p00 = arch_pt(t0, -bay_len * 0.5, 0.06)
        p01 = arch_pt(t0, bay_len * 0.5, 0.06)
        p11 = arch_pt(t1, bay_len * 0.5, 0.06)
        p10 = arch_pt(t1, -bay_len * 0.5, 0.06)
        mat = 'PearlGranite' if (5 <= i <= 8) else 'CoastalGlass'
        cb.panel(mat, [p00, p10, p11, p01], color=0.98)
        # Under-face of opaque center shading strip so looking up from deck is solid
        if mat == 'PearlGranite':
            u00 = arch_pt(t0, -bay_len * 0.5, -0.02)
            u01 = arch_pt(t0, bay_len * 0.5, -0.02)
            u11 = arch_pt(t1, bay_len * 0.5, -0.02)
            u10 = arch_pt(t1, -bay_len * 0.5, -0.02)
            cb.panel('PearlGranite', [u00, u01, u11, u10], color=0.90)

    # Longitudinal ridge purlins + glowing warm LED strip under canopy crown (activates at night!)
    for t_p in (0.28, 0.50, 0.72):
        px, _, pz = arch_pt(t_p, 0.0, -0.04)
        cb.box('BridgeSteelDark', px, 0.0, pz, 0.09, bay_len + 0.02, 0.07)
    _, _, lz = arch_pt(0.50, 0.0, -0.10)
    cb.box('SpotGlass', 0.0, 0.0, lz, 0.16, bay_len * 0.72, 0.05)

    canopy_mesh = make_mesh(cb, 'Proto_OverpassCanopyBay')
    for i in range(n_cbays):
        yy = y_c0 + (i + 0.5) * bay_len
        place(f'Overpass_CanopyBay_{i:02d}', canopy_mesh, C_BRIDGE, (cx, yy, 0.0))

    # Closing end rib at west end of clear canopy span (Y = y_c1)
    end_b = Batch()
    end_pts = [arch_pt(i / n_arc, 0.0) for i in range(n_arc + 1)]
    end_b.sweep('BridgeSteel', end_pts, 0.095, n=8, color=0.98)
    end_b.finish('Overpass_CanopyEndRib', C_BRIDGE)
    B.data.objects['Overpass_CanopyEndRib'].location = (cx, y_c1, 0.0)

    # --- Reusable Stair Wing Prototype (4 linked wings: SW, NW, SE, NE) ---
    # Local origin: inner top edge at X=0, Y=0, ground level at Z=0.14 (footing descends to Z=-0.08).
    # Descends along +X from (0, Z=5.88) down to (17.0, Z=0.14) — we rotate by pi around Z for South wings!
    sb = Batch()
    stair_w = 2.40
    half_sw = stair_w * 0.5
    rise_total = deck_z - 0.14  # 5.74 m
    flights = 3
    steps_per = 14
    tread_d = 0.30
    flight_run = steps_per * tread_d  # 4.20 m
    land_len = 2.20
    step_h = rise_total / (flights * steps_per)  # 0.1367 m

    cur_x = 0.0
    cur_z = deck_z
    for fl in range(flights):
        fx0 = cur_x
        fz0 = cur_z
        for st in range(steps_per):
            tx = cur_x + (st + 0.5) * tread_d
            tz_top = cur_z - (st + 1) * step_h
            # Solid step tread + riser block (solid underside down to stringer depth 0.24 m)
            sb.box('ConcreteDeck', tx, 0.0, tz_top - 0.12, tread_d + 0.02, stair_w - 0.16, 0.24, color=0.95)
            # Crisp brass/yellow anti-slip nosing strip on leading edge
            sb.box('Brass', tx + tread_d * 0.44, 0.0, tz_top + 0.006, 0.048, stair_w - 0.24, 0.014, color=0.98)
        fx1 = cur_x + flight_run
        fz1 = cur_z - steps_per * step_h
        # Twin angled steel stringer box beams flanking the flight
        for sy in (-1, 1):
            yy = sy * (half_sw - 0.06)
            sb.bar('BridgeSteel', (fx0, yy, fz0 - 0.18), (fx1, yy, fz1 - 0.18), 0.14, 0.40, color=0.96)
            sb.bar('BridgeSteelDark', (fx0, yy + sy * 0.05, fz0 - 0.04), (fx1, yy + sy * 0.05, fz1 - 0.04), 0.04, 0.08)
            # Continuous dual tubular handrails (upper 0.96 m + lower 0.68 m)
            sb.tube('HandrailSteel', (fx0, yy, fz0 + 0.96), (fx1, yy, fz1 + 0.96), 0.028, n=8)
            sb.tube('HandrailSteel', (fx0, yy, fz0 + 0.66), (fx1, yy, fz1 + 0.66), 0.018, n=8)
            sb.tube('HandrailSteel', (fx0, yy, fz0 + 0.36), (fx1, yy, fz1 + 0.36), 0.014, n=6)
            # Balusters every ~1.05 m
            for bp in range(5):
                t = bp / 4.0
                bx = fx0 + (fx1 - fx0) * t
                bz = fz0 + (fz1 - fz0) * t
                sb.box('BridgeSteelDark', bx, yy, bz + 0.48, 0.048, 0.048, 0.96)
        cur_x = fx1
        cur_z = fz1
        # Mid-landing deck & support columns (after flight 0 and flight 1)
        if fl < flights - 1:
            lx0, lx1 = cur_x, cur_x + land_len
            lcx = (lx0 + lx1) * 0.5
            sb.box('BridgeSteel', lcx, 0.0, cur_z - 0.22, land_len + 0.08, stair_w + 0.08, 0.36, color=0.95)
            sb.box('ConcreteDeck', lcx, 0.0, cur_z - 0.02, land_len, stair_w - 0.08, 0.06, color=0.98)
            for sy in (-1, 1):
                yy = sy * (half_sw - 0.06)
                sb.tube('HandrailSteel', (lx0, yy, cur_z + 0.96), (lx1, yy, cur_z + 0.96), 0.028, n=8)
                sb.tube('HandrailSteel', (lx0, yy, cur_z + 0.66), (lx1, yy, cur_z + 0.66), 0.018, n=8)
                sb.tube('HandrailSteel', (lx0, yy, cur_z + 0.36), (lx1, yy, cur_z + 0.36), 0.014, n=6)
                for bx in (lx0 + 0.15, lcx, lx1 - 0.15):
                    sb.box('BridgeSteelDark', bx, yy, cur_z + 0.48, 0.048, 0.048, 0.96)
            # Grounded twin steel columns under mid-landing extending down to Z = -0.08
            for sy in (-1, 1):
                cy_col = sy * (half_sw - 0.24)
                sb.box('SeaBasalt', lcx, cy_col, 0.16, 0.48, 0.48, 0.48, color=0.92)  # -0.08 to +0.40
                sb.box('PearlGranite', lcx, cy_col, 0.44, 0.42, 0.42, 0.10)
                col_h = (cur_z - 0.36) - 0.48
                sb.lathe('BridgeSteel', lcx, cy_col, [(0.48, 0.11), (0.48 + col_h, 0.11)], n=12, color=0.98)
            # Cross-bracing strut between the two columns
            sb.box('BridgeSteelDark', lcx, 0.0, cur_z * 0.48, 0.09, stair_w - 0.48, 0.10)
            cur_x = lx1
        else:
            # Grounded bottom apron landing & tactile strip flush with west/east aprons (Z = 0.145)
            sb.box('PearlGranite', cur_x + 0.85, 0.0, 0.0325, 1.72, stair_w + 0.22, 0.225, color=0.96)  # -0.08 to +0.145
            sb.box('TactileYellow', cur_x + 0.55, 0.0, 0.151, 0.48, stair_w - 0.16, 0.012)
            # Newel posts terminating handrails cleanly
            for sy in (-1, 1):
                yy = sy * (half_sw - 0.06)
                sb.box('BridgeSteelDark', cur_x + 0.08, yy, cur_z + 0.50, 0.07, 0.07, 1.00)
                sb.box('HandrailSteel', cur_x + 0.08, yy, cur_z + 0.99, 0.09, 0.09, 0.04)

    stair_mesh = make_mesh(sb, 'Proto_OverpassStairWing')
    # Place 4 wings symmetrically at West (Y=-26.4) and East (Y=-64.4)
    # Upper landing spans X in [71.7, 76.3] -> attach North wings at X=76.3 (rot 0), South wings at X=71.7 (rot pi)
    place('Overpass_Stair_NW', stair_mesh, C_BRIDGE, (cx + 2.30, -26.4, 0.0), (0, 0, 0))
    place('Overpass_Stair_SW', stair_mesh, C_BRIDGE, (cx - 2.30, -26.4, 0.0), (0, 0, pi))
    place('Overpass_Stair_NE', stair_mesh, C_BRIDGE, (cx + 2.30, -64.4, 0.0), (0, 0, 0))
    place('Overpass_Stair_SE', stair_mesh, C_BRIDGE, (cx - 2.30, -64.4, 0.0), (0, 0, pi))

    # Subtle steel side canopy hoods protecting both upper landings
    hb = Batch()
    for yl in (-26.4, -64.4):
        hb.box('BridgeSteel', cx, yl, deck_z + 2.85, 4.90, 3.45, 0.14)
        hb.box('TransitBlue', cx, yl + (1.74 if yl > -40 else -1.74), deck_z + 2.85, 4.92, 0.03, 0.12)
        hb.box('CoastalGlass', cx, yl, deck_z + 2.94, 4.72, 3.24, 0.05)
        hb.box('SpotGlass', cx, yl, deck_z + 2.75, 3.20, 0.18, 0.05)
        for sx in (-2.28, 2.28):
            for dy in (-1.52, 1.52):
                hb.box('BridgeSteelDark', cx + sx, yl + dy, deck_z + 1.44, 0.10, 0.10, 2.86)
    hb.finish('Overpass_LandingHoods', C_BRIDGE)


def build_bus_stops():
    """Bus stops aligned to OSM positions projected onto streets.ts curbs:
    - West curb (gate side): X=+120.0, Y=-27.2 — shelter=yes, bench=yes, bin=yes, lit=yes.
    - East curb (opposite):  X=+85.5, Y=-51.2  — shelter=no, bench=no, lit=yes (pole + lit totem).
    """
    b = Batch()
    bx, by, gz = 120.0, -27.2, 0.14  # gz = sidewalk surface
    sh_len = 8.2
    # Concrete base pad (sunk to Z=-0.08)
    b.box('PearlGranite', bx, by, 0.035, sh_len + 1.4, 2.55, 0.23, color=0.96)
    # 3 rear vertical H-section/square posts + bolted baseplates (facing East -Y)
    y_post = by + 0.86
    for dx in (-3.6, 0.0, 3.6):
        b.box('BridgeSteelDark', bx + dx, y_post, gz + 0.03, 0.28, 0.28, 0.06)
        b.box('BridgeSteel', bx + dx, y_post, gz + 1.48, 0.14, 0.16, 2.92)
        # Curved cantilevered roof arm reaching toward curb (-Y)
        b.bar('BridgeSteel', (bx + dx, y_post, gz + 2.84), (bx + dx, by - 1.02, gz + 2.66), 0.11, 0.14)
        b.bar('BridgeSteelDark', (bx + dx, y_post - 0.05, gz + 2.40), (bx + dx, by - 0.22, gz + 2.75), 0.07, 0.07)

    # Curved canopy roof segments (arched gently forward & upward)
    for k in range(6):
        t0, t1 = k / 6.0, (k + 1) / 6.0
        y0 = y_post + 0.28 - t0 * 2.24
        y1 = y_post + 0.28 - t1 * 2.24
        z0 = gz + 2.88 + 0.16 * sin(pi * t0) - 0.18 * t0
        z1 = gz + 2.88 + 0.16 * sin(pi * t1) - 0.18 * t1
        b.panel('BridgeSteelDark', [
            (bx - sh_len * 0.5, y0, z0),
            (bx + sh_len * 0.5, y0, z0),
            (bx + sh_len * 0.5, y1, z1),
            (bx - sh_len * 0.5, y1, z1),
        ])
        b.panel('CoastalGlass', [
            (bx - sh_len * 0.5 + 0.18, y0, z0 + 0.05),
            (bx + sh_len * 0.5 - 0.18, y0, z0 + 0.05),
            (bx + sh_len * 0.5 - 0.18, y1, z1 + 0.05),
            (bx - sh_len * 0.5 + 0.18, y1, z1 + 0.05),
        ])
    # Canopy front fascia + municipal blue accent strip + ceiling night LED
    b.box('BridgeSteel', bx, by - 1.08, gz + 2.68, sh_len + 0.12, 0.14, 0.16)
    b.box('TransitBlue', bx, by - 1.155, gz + 2.68, sh_len, 0.02, 0.10)
    b.box('SpotGlass', bx, by - 0.18, gz + 2.74, sh_len - 1.2, 0.20, 0.04)

    # Rear glass windscreen panels + framed transit route/schedule lightbox (original solid color bars)
    for dx in (-1.8, 1.8):
        b.box('CoastalGlass', bx + dx, y_post - 0.02, gz + 1.32, 3.36, 0.03, 1.98)
        b.box('BridgeSteelDark', bx + dx, y_post - 0.02, gz + 0.31, 3.44, 0.06, 0.06)
        b.box('BridgeSteelDark', bx + dx, y_post - 0.02, gz + 2.33, 3.44, 0.06, 0.06)

    # Lit route display board in right bay (procedural clean bars, zero third-party photos)
    rx = bx + 1.8
    b.box('BridgeSteelDark', rx, y_post - 0.12, gz + 1.38, 1.48, 0.14, 1.82)
    b.box('ShopSignLight', rx, y_post - 0.20, gz + 1.38, 1.34, 0.02, 1.66)
    b.box('TransitBlue', rx, y_post - 0.215, gz + 2.02, 1.26, 0.012, 0.28)
    for row in range(5):
        col = 'TransitBlue' if row % 2 == 0 else 'WarmTile'
        b.box(col, rx, y_post - 0.215, gz + 1.64 - row * 0.24, 1.12, 0.012, 0.08)
    b.box('SpotGlass', rx, y_post - 0.21, gz + 2.24, 1.18, 0.02, 0.05)

    # Timber-slat passenger bench (left bay)
    bench_x = bx - 1.8
    for sx in (-1.05, 0.0, 1.05):
        b.box('BridgeSteelDark', bench_x + sx, by + 0.22, gz + 0.22, 0.08, 0.42, 0.44)
    for sy in range(4):
        b.box('BenchWood', bench_x, by + 0.06 + sy * 0.11, gz + 0.45, 2.52, 0.085, 0.045)
    for sz in (0.66, 0.80):
        b.box('BenchWood', bench_x, by + 0.44, gz + sz, 2.52, 0.04, 0.09)

    # Dual-compartment municipal trash bin beside shelter
    tx, ty = bx - 4.75, by - 0.15
    b.box('SeaBasalt', tx, ty, gz + 0.04, 0.84, 0.48, 0.08)
    b.box('BinGreen', tx - 0.19, ty, gz + 0.46, 0.34, 0.38, 0.78)
    b.box('BinBlue', tx + 0.19, ty, gz + 0.46, 0.34, 0.38, 0.78)
    b.box('BridgeSteelDark', tx, ty, gz + 0.89, 0.78, 0.42, 0.08)

    # Gate-side bus stop pole + route totem disc
    px, py = bx - 5.45, by - 0.92
    b.box('SeaBasalt', px, py, gz + 0.03, 0.30, 0.30, 0.06)
    b.lathe('HandrailSteel', px, py, [(gz + 0.06, 0.042), (gz + 3.15, 0.042)], n=12)
    b.box('TransitBlue', px, py, gz + 2.86, 0.62, 0.08, 0.62)
    b.box('ShopSignLight', px, py - 0.048, gz + 2.86, 0.48, 0.02, 0.48)
    b.box('TransitBlue', px, py, gz + 1.98, 0.56, 0.10, 0.92)
    b.box('ShopSignLight', px, py - 0.056, gz + 1.98, 0.46, 0.02, 0.78)

    # --- Opposite-side bus stop (East curb, OSM X=+85.5, Y=-51.2, shelter=no, bench=no, lit=yes) ---
    ox, oy = 85.5, -51.2
    b.box('PearlGranite', ox, oy, 0.035, 3.2, 1.5, 0.23, color=0.95)
    b.box('SeaBasalt', ox, oy + 0.15, gz + 0.04, 0.36, 0.36, 0.08)
    b.lathe('HandrailSteel', ox, oy + 0.15, [(gz + 0.08, 0.048), (gz + 3.35, 0.048)], n=12)
    # Lit double-sided route sign totem facing Sha Mei Rd (+Y)
    b.box('BridgeSteelDark', ox, oy + 0.15, gz + 1.98, 0.72, 0.16, 1.32)
    for sy in (-1, 1):
        b.box('ShopSignLight', ox, oy + 0.15 + sy * 0.086, gz + 1.98, 0.60, 0.02, 1.14)
        b.box('TransitBlue', ox, oy + 0.15 + sy * 0.098, gz + 2.38, 0.54, 0.012, 0.22)
        for row in range(3):
            b.box('TransitBlue' if row != 1 else 'WarmTile', ox, oy + 0.15 + sy * 0.098, gz + 2.06 - row * 0.22, 0.48, 0.012, 0.07)
    b.box('TransitBlue', ox, oy + 0.15, gz + 3.04, 0.68, 0.10, 0.68)
    b.box('SpotGlass', ox, oy + 0.15, gz + 3.42, 0.46, 0.18, 0.08)
    # Two sidewalk bollards protecting passengers at curb edge
    for dx in (-1.15, 1.15):
        b.lathe('SeaBasalt', ox + dx, oy + 0.58, [(gz, 0.08), (gz + 0.72, 0.072), (gz + 0.76, 0.05)], n=12)
        b.lathe('HandrailSteel', ox + dx, oy + 0.58, [(gz + 0.58, 0.078), (gz + 0.64, 0.078)], n=12)

    b.finish('EastOuter_BusStops', C_BUS)


def build_shared_building_protos():
    """Reusable window, balcony, and AC condenser meshes instanced across all opposite-side buildings.
    Local origin sits flush on the building's OUTER wall plane (Y=0); all visible trim & glazing project +Y outward!
    """
    # 1. Commercial / Community projecting-surround window bay (glazing at +0.06, reveals/frame +0.12..+0.26)
    wb = Batch()
    ww, wh = 2.18, 1.82
    wb.box('SillStone', 0.0, 0.14, 0.04, ww + 0.36, 0.30, 0.12)          # deep projecting sill
    wb.box('PearlGranite', 0.0, 0.11, wh + 0.08, ww + 0.30, 0.24, 0.14)  # projecting lintel
    for sx in (-1, 1):
        wb.box('PearlGranite', sx * (ww * 0.5 + 0.07), 0.09, wh * 0.5 + 0.06, 0.14, 0.20, wh + 0.04)  # jamb reveals
    wb.box('CoastalGlass', 0.0, 0.05, wh * 0.5 + 0.06, ww, 0.04, wh - 0.04)
    for sx in (-1, 0, 1):
        wb.box('SmokedTrim', sx * (ww * 0.48), 0.10, wh * 0.5 + 0.06, 0.08, 0.09, wh)
    wb.box('SmokedTrim', 0.0, 0.10, wh * 0.72, ww, 0.09, 0.08)
    wb.box('SmokedTrim', 0.0, 0.10, 0.11, ww, 0.09, 0.08)
    win_comm = make_mesh(wb, 'Proto_WindowComm')

    # 2. Warm evening-lit window variant with slight recessed inner blind strip (distinct geometry -> 0 duplicates!)
    wbl = Batch()
    wbl.box('SillStone', 0.0, 0.14, 0.04, ww + 0.36, 0.30, 0.12)
    wbl.box('PearlGranite', 0.0, 0.11, wh + 0.08, ww + 0.30, 0.24, 0.14)
    for sx in (-1, 1):
        wbl.box('PearlGranite', sx * (ww * 0.5 + 0.07), 0.09, wh * 0.5 + 0.06, 0.14, 0.20, wh + 0.04)
    wbl.box('SpotGlass', 0.0, 0.05, wh * 0.5 + 0.06, ww, 0.04, wh - 0.04)
    # Interior horizontal valance/blind bar makes mesh signature distinct & adds architectural life
    wbl.box('SmokedTrim', 0.0, 0.085, wh * 0.86, ww - 0.08, 0.03, 0.18)
    for sx in (-1, 0, 1):
        wbl.box('SmokedTrim', sx * (ww * 0.48), 0.10, wh * 0.5 + 0.06, 0.08, 0.09, wh)
    wbl.box('SmokedTrim', 0.0, 0.10, wh * 0.72, ww, 0.09, 0.08)
    wbl.box('SmokedTrim', 0.0, 0.10, 0.11, ww, 0.09, 0.08)
    win_lit = make_mesh(wbl, 'Proto_WindowLit')

    # 3. Residential projecting balcony unit (width 3.2 m, projects +Y 1.25 m, height 2.9 m)
    bb = Batch()
    bw, bd = 3.20, 1.25
    bb.box('PearlGranite', 0.0, bd * 0.5, 0.09, bw, bd, 0.18)
    bb.box('Plaster', 0.0, bd * 0.5, 2.86, bw, bd, 0.14)
    for sx in (-1, 1):
        bb.box('Limestone', sx * (bw * 0.5 - 0.09), bd * 0.5, 1.48, 0.18, bd, 2.74)
    bb.box('CoastalGlass', 0.0, bd - 0.08, 0.68, bw - 0.32, 0.04, 1.02)
    bb.box('BridgeSteelDark', 0.0, bd - 0.08, 1.22, bw - 0.24, 0.09, 0.07)
    bb.box('CoastalGlass', 0.0, 0.06, 1.24, bw - 0.76, 0.04, 2.18)
    for sx in (-0.75, 0.0, 0.75):
        bb.box('SmokedTrim', sx, 0.10, 1.24, 0.08, 0.09, 2.22)
    balc_mesh = make_mesh(bb, 'Proto_BalconyRes')

    # 4. AC condenser unit in louvered bracket cage
    ab = Batch()
    ab.box('ACUnit', 0.0, 0.28, 0.34, 0.86, 0.38, 0.60)
    ab.box('BridgeSteelDark', 0.0, 0.475, 0.34, 0.52, 0.02, 0.46)
    ab.box('SeaBasalt', 0.0, 0.28, 0.03, 0.94, 0.48, 0.06)
    ac_mesh = make_mesh(ab, 'Proto_ACUnit')

    return win_comm, win_lit, balc_mesh, ac_mesh


def build_building(name, coll_name, x0, x1, y0, y1, floors, floor_h, ground_h, style, protos, rng):
    """Build a 360-degree enclosed community or residential building strictly inside its OSM footprint.
    Plinth sinks to Z=-0.08. Windows, balconies, and AC units are linked mesh instances!
    """
    win_comm, win_lit, balc_mesh, ac_mesh = protos
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    w = x1 - x0
    d = y1 - y0
    top_z = ground_h + (floors - 1) * floor_h

    wall_mat = 'Plaster' if style == 'comm' else 'Limestone'
    band_mat = 'RoseAshlar' if style == 'comm' else 'SmokedTrim'
    podium_mat = 'RoseAshlar' if style == 'comm' else 'PearlGranite'
    awnings = ['ShopAwningA', 'ShopAwningB', 'ShopAwningC']

    b = Batch()
    # Ground podium core (sunk to Z=-0.08)
    b.box(podium_mat, cx, cy, (ground_h - 0.08) * 0.5, w, d, ground_h + 0.08, color=0.95)
    # Main upper shaft (full 360° solid masonry body)
    b.box(wall_mat, cx, cy, ground_h + (top_z - ground_h) * 0.5, w - 0.16, d - 0.16, top_z - ground_h, color=0.98)

    # Podium belt course + projecting horizontal floor-band string courses + top cornice
    b.box('PearlGranite', cx, cy, ground_h + 0.08, w + 0.42, d + 0.42, 0.28, color=0.98)
    for f in range(1, floors):
        fz = ground_h + f * floor_h
        proj = 0.24 if f == floors - 1 else 0.12
        b.box(band_mat if f % 2 == 0 else 'SillStone', cx, cy, fz, w + proj, d + proj, 0.20, color=0.94)

    # Rooftop parapet enclosure (solid perimeter walls around recessed roof slab)
    par_h = 1.25
    b.box('RoofSlate', cx, cy, top_z + 0.08, w - 0.6, d - 0.6, 0.20, color=0.88)
    for sy in (-1, 1):
        b.box('PearlGranite', cx, cy + sy * (d * 0.5 - 0.22), top_z + par_h * 0.5, w + 0.26, 0.44, par_h)
    for sx in (-1, 1):
        b.box('PearlGranite', cx + sx * (w * 0.5 - 0.22), cy, top_z + par_h * 0.5, 0.44, d + 0.26, par_h)
    # Coastal terracotta eaves/crown trim inspired by Jiageng local style
    b.box('WarmTile', cx, cy, top_z + par_h + 0.12, w + 0.68, d + 0.68, 0.26, color=0.96)
    b.box('PearlGranite', cx, cy, top_z + par_h + 0.30, w + 0.32, d + 0.32, 0.14, color=0.98)

    # Rooftop stair/elevator penthouse bulkhead + water tank cylinder
    ph_w = min(8.5, w * 0.34)
    ph_d = min(10.5, d * 0.26)
    ph_x = cx + rng.uniform(-0.15, 0.15) * w
    ph_y = cy + rng.uniform(-0.12, 0.12) * d
    b.box(wall_mat, ph_x, ph_y, top_z + 1.55, ph_w, ph_d, 3.10, color=0.95)
    b.box('WarmTile', ph_x, ph_y, top_z + 3.22, ph_w + 0.90, ph_d + 0.90, 0.30, color=0.96)
    b.box('PearlGranite', ph_x, ph_y, top_z + 3.44, ph_w + 0.44, ph_d + 0.44, 0.16)
    b.lathe('HandrailSteel', cx - w * 0.22, cy - d * 0.20, [(top_z + 0.18, 0.85), (top_z + 2.05, 0.85), (top_z + 2.28, 0.15)], n=14)

    # Ground-floor shopfront arcade bays on West (+Y, facing Sha Mei Rd) & street-facing ends
    # Recessed dark shopfront glazing with masonry piers & muted solid fascia bands
    def shopfront_run(face_axis, fixed_coord, sign, lo, hi):
        span = hi - lo
        n_bays = max(2, int(span // 4.8))
        bay_w = span / n_bays
        for i in range(n_bays):
            c = lo + (i + 0.5) * bay_w
            awn = awnings[(i + sum(ord(ch) for ch in name)) % len(awnings)]
            if face_axis == 'y':
                # Along X, outward normal = (0, sign, 0)
                b.box('CoastalGlass', c, fixed_coord + sign * 0.04, ground_h * 0.42, bay_w - 0.88, 0.06, ground_h * 0.72)
                b.box('SpotGlass' if i % 3 == 0 else 'ShopSignLight', c, fixed_coord + sign * 0.06, ground_h * 0.74, bay_w - 0.96, 0.04, 0.28)
                b.box(awn, c, fixed_coord + sign * 0.28, ground_h * 0.88, bay_w - 0.34, 0.48, 0.56)
                b.box('PearlGranite', lo + i * bay_w, fixed_coord + sign * 0.18, ground_h * 0.5, 0.62, 0.44, ground_h)
            else:
                # Along Y, outward normal = (sign, 0, 0)
                b.box('CoastalGlass', fixed_coord + sign * 0.04, c, ground_h * 0.42, 0.06, bay_w - 0.88, ground_h * 0.72)
                b.box('SpotGlass' if i % 3 == 0 else 'ShopSignLight', fixed_coord + sign * 0.06, c, ground_h * 0.74, 0.04, bay_w - 0.96, 0.28)
                b.box(awn, fixed_coord + sign * 0.28, c, ground_h * 0.88, 0.48, bay_w - 0.34, 0.56)
                b.box('PearlGranite', fixed_coord + sign * 0.18, lo + i * bay_w, ground_h * 0.5, 0.44, 0.62, ground_h)

    if style == 'comm':
        shopfront_run('y', y1, 1, x0 + 0.6, x1 - 0.6)   # West face toward Sha Mei Rd
        shopfront_run('y', y0, -1, x0 + 0.6, x1 - 0.6)  # East rear face (360° finished!)
        shopfront_run('x', x0, -1, y0 + 0.6, y1 - 0.6)  # South face toward Sha Mei Mid Rd
    else:
        # Residential lobby entry canopies facing West (+Y) and East (-Y)
        for fy, sy in ((y1, 1), (y0, -1)):
            b.box('CoastalGlass', cx, fy + sy * 0.08, ground_h * 0.45, 5.2, 0.10, ground_h * 0.80)
            b.box('BridgeSteelDark', cx, fy + sy * 1.15, ground_h * 0.88, 6.2, 2.30, 0.22)
            b.box('SpotGlass', cx, fy + sy * 1.10, ground_h * 0.74, 4.4, 0.18, 0.05)

    # Corner vertical pilasters for strong architectural rhythm (all 4 corners)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(band_mat, cx + sx * (w * 0.5 - 0.25), cy + sy * (d * 0.5 - 0.25),
                  ground_h + (top_z - ground_h) * 0.5, 0.78, 0.78, top_z - ground_h + 0.2)

    b.finish(name, coll_name)

    # --- Place linked windows, balconies & AC units flush on OUTER wall plane (w-0.16, d-0.16 -> inset 0.08 m) ---
    win_spacing = 3.85 if style == 'comm' else 4.10
    faces = [
        ('y', y1 - 0.08, 1, x0 + 2.2, x1 - 2.2, 0.0),       # West (+Y)
        ('y', y0 + 0.08, -1, x0 + 2.2, x1 - 2.2, pi),       # East (-Y)
        ('x', x1 - 0.08, 1, y0 + 2.2, y1 - 2.2, -pi * 0.5), # North (+X)
        ('x', x0 + 0.08, -1, y0 + 2.2, y1 - 2.2, pi * 0.5), # South (-X)
    ]
    idx = 0
    for axis, fixed, sign, lo, hi, rot_z in faces:
        span = hi - lo
        n_cols = max(2, int(span // win_spacing))
        step = span / n_cols
        for f in range(1, floors):
            fz = ground_h + (f - 1) * floor_h + 0.65
            for c_i in range(n_cols):
                pos = lo + (c_i + 0.5) * step
                loc = (pos, fixed, fz) if axis == 'y' else (fixed, pos, fz)
                # Mix projecting balconies on residential broad sides & select upper bays
                is_balc = (style == 'res' and axis == 'y' and c_i in (1, n_cols - 2)) or (
                    style == 'comm' and axis == 'x' and n_cols >= 4 and c_i in (1, n_cols - 2) and f >= 2
                )
                if is_balc:
                    b_loc = (pos, fixed, ground_h + (f - 1) * floor_h) if axis == 'y' else (fixed, pos, ground_h + (f - 1) * floor_h)
                    place(f'{name}_Balc_{idx:03d}', balc_mesh, coll_name, b_loc, (0, 0, rot_z))
                else:
                    mesh_use = win_lit if rng.random() < 0.19 else win_comm
                    place(f'{name}_Win_{idx:03d}', mesh_use, coll_name, loc, (0, 0, rot_z))
                    if style == 'res' and c_i % 3 == 0 and f % 2 == 1:
                        ac_off = pos + 1.35
                        if ac_off < hi - 0.5:
                            ac_loc = (ac_off, fixed, fz + 0.05) if axis == 'y' else (fixed, ac_off, fz + 0.05)
                            place(f'{name}_AC_{idx:03d}', ac_mesh, coll_name, ac_loc, (0, 0, rot_z))
                idx += 1
    # Rooftop AC condenser cluster beside penthouse
    for k in range(3):
        place(f'{name}_RoofAC_{k}', ac_mesh, coll_name, (cx + w * 0.20 + k * 1.15, cy + d * 0.18, top_z + 0.18), (0, 0, 0))


def build_opposite_buildings(protos):
    """Strict OSM footprints from researcher spec #6 (aligned past Sha Mei Rd Y < -69)."""
    # North of Sha Mei Mid Rd (community commercial-residential, 6F)
    build_building('Bldg_N3', C_BLDG_N, 25.0, 56.2, -149.0, -96.6, 6, 3.25, 4.6, 'comm', protos, RNG)
    build_building('Bldg_N4', C_BLDG_N, 25.0, 43.0, -203.1, -162.4, 6, 3.20, 4.5, 'comm', protos, RNG)
    build_building('Bldg_N5', C_BLDG_N, 69.0, 88.4, -205.9, -145.8, 6, 3.20, 4.5, 'comm', protos, RNG)
    build_building('Bldg_N6', C_BLDG_N, 111.5, 129.7, -186.7, -144.5, 6, 3.20, 4.5, 'comm', protos, RNG)
    # South of Sha Mei Mid Rd (Tefang Furong Courtyard apartments, 9-10F)
    build_building('Bldg_S1', C_BLDG_S, -77.6, -57.2, -124.4, -87.8, 9, 3.00, 3.9, 'res', protos, RNG)
    build_building('Bldg_S2', C_BLDG_S, -79.5, -54.8, -195.5, -161.0, 10, 3.00, 3.9, 'res', protos, RNG)
    build_building('Bldg_S3', C_BLDG_S, -144.3, -121.1, -112.7, -81.6, 9, 3.00, 3.9, 'res', protos, RNG)
    build_building('Bldg_S4', C_BLDG_S, -149.3, -124.7, -192.1, -157.7, 10, 3.00, 3.9, 'res', protos, RNG)
    # Distant vista-closing low rowhouses behind Sha Mei Mid Rd cross-street (Y = -246..-235)
    # Leaves X=[-10.5..+10.5] avenue open to Y=-225, terminating naturally at distance!
    build_building('Bldg_FarN', C_BLDG_N, 10.0, 56.0, -248.0, -236.0, 4, 3.10, 4.2, 'comm', protos, RNG)
    build_building('Bldg_FarS', C_BLDG_N, -56.0, -10.0, -248.0, -236.0, 4, 3.10, 4.2, 'comm', protos, RNG)
    build_building('Bldg_FarMid', C_BLDG_N, -9.0, 9.0, -264.0, -250.0, 3, 3.10, 4.0, 'comm', protos, RNG)


def build_tree_proto(name, seed, height=8.4, spread=3.7):
    """Lush subtropical camphor/banyan shade tree: root flare, forked boughs & dense overlapping smooth foliage crown."""
    r = Random(seed)
    b = Batch()

    def leaf_clump(mat_m, cx, cy, cz, rx, ry, rz, n=10, k=6, rot=(0, 0, 0), tone=1.0):
        """Softly ruffled smooth-shaded foliage lobe (dense umbrella canopy, no bare-stick sphere gaps)."""
        M = R(rot)
        pts = []
        faces = []
        for j in range(k + 1):
            beta = (j / k - 0.5) * pi
            for i in range(n):
                alpha = i * 2 * pi / n
                jitter = (1.0 + 0.10 * sin(alpha * 3.0 + beta * 2.0) + r.uniform(-0.08, 0.09)) if 0 < j < k else 1.0
                v = (rx * jitter * cos(beta) * cos(alpha), ry * jitter * cos(beta) * sin(alpha), rz * jitter * sin(beta))
                v = M @ Vector(v)
                pts.append((cx + v[0], cy + v[1], cz + v[2]))
            if j:
                for f in shell(n):
                    faces.append(tuple((j - 1) * n + i for i in (f[1:] if j == 1 else f[:3] if j == k else f)))
        b.add(mat_m, pts, faces, tone, smooth=True)

    trunk_h = height * 0.36
    pts = [
        (0.0, 0.0, -0.08),
        (0.04, -0.03, 0.85),
        (-0.04, 0.03, trunk_h * 0.62),
        (0.01, -0.02, trunk_h),
    ]
    b.sweep('Bark', pts, [0.36, 0.25, 0.21, 0.18], n=10, color=0.90)

    # Shaded interior under-crown massing so branches flow organically into a cohesive canopy
    leaf_clump('FoliageDeep', 0.0, 0.0, height * 0.56, spread * 0.66, spread * 0.62, height * 0.17, n=12, k=6, tone=0.86)
    leaf_clump('Foliage', 0.08, -0.06, height * 0.68, spread * 0.72, spread * 0.68, height * 0.19, n=12, k=6, tone=0.94)
    leaf_clump('FoliageLight', -0.06, 0.05, height * 0.81, spread * 0.56, spread * 0.52, height * 0.16, n=12, k=6, tone=1.04)

    # 6 primary spreading limbs with tightly overlapping multi-tier outer lobes
    n_limbs = 6
    for i in range(n_limbs):
        ang = i * (2 * pi / n_limbs) + r.uniform(-0.20, 0.20)
        reach = spread * r.uniform(0.54, 0.74)
        lz = trunk_h + height * r.uniform(0.16, 0.26)
        mid = (cos(ang) * reach * 0.48, sin(ang) * reach * 0.48, trunk_h + (lz - trunk_h) * 0.54)
        end = (cos(ang) * reach, sin(ang) * reach, lz)
        b.sweep('Bark', [pts[-1], mid, end], [0.14, 0.09, 0.055], n=6, color=0.88)
        # Underside deep shade lobe
        leaf_clump(
            'FoliageDeep',
            end[0] * 0.92, end[1] * 0.92, end[2] + 0.15,
            spread * r.uniform(0.36, 0.46), spread * r.uniform(0.34, 0.44), height * r.uniform(0.12, 0.16),
            n=10, k=5, rot=(r.uniform(-0.22, 0.22), r.uniform(-0.22, 0.22), ang), tone=r.uniform(0.82, 0.94),
        )
        # Mid & sunlit outer billowing lobes
        for sub in range(2):
            sa = ang + (-0.38 if sub == 0 else 0.38) + r.uniform(-0.14, 0.14)
            dist = spread * r.uniform(0.46, 0.72)
            pz = height * r.uniform(0.60, 0.78)
            mat_l = 'FoliageLight' if pz > height * 0.69 else 'Foliage'
            leaf_clump(
                mat_l,
                cos(sa) * dist, sin(sa) * dist, pz,
                spread * r.uniform(0.32, 0.44), spread * r.uniform(0.30, 0.42), height * r.uniform(0.11, 0.16),
                n=10, k=5, rot=(r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), sa), tone=r.uniform(0.90, 1.08),
            )
    # Soft sunlit upper crown tufts
    for j in range(3):
        ta = j * (2 * pi / 3.0) + r.uniform(-0.3, 0.3)
        leaf_clump(
            'FoliageLight',
            cos(ta) * spread * 0.28, sin(ta) * spread * 0.28, height * r.uniform(0.82, 0.89),
            spread * r.uniform(0.34, 0.42), spread * r.uniform(0.32, 0.40), height * r.uniform(0.11, 0.14),
            n=10, k=5, tone=r.uniform(0.98, 1.10),
        )
    return make_mesh(b, name)


def build_props():
    """Trees, median hedges, dual-arm municipal streetlamps, pedestrian lamps & bollards (all instanced)."""
    tree_a = build_tree_proto('Proto_TreeShadeA', 401, height=8.6, spread=3.5)
    tree_b = build_tree_proto('Proto_TreeShadeB', 402, height=7.4, spread=3.0)

    # Median trimmed boxwood hedge unit (2.9 m long, chamfered multi-tier foliage strip)
    hb = Batch()
    hb.box('HedgeGreen', 0.0, 0.0, 0.44, 2.86, 0.96, 0.56, color=0.90)
    hb.box('Foliage', 0.0, 0.0, 0.74, 2.74, 0.80, 0.18, color=0.96)
    for dx in (-0.95, 0.0, 0.95):
        hb.box('FoliageLight', dx, 0.0, 0.84, 0.74, 0.58, 0.10, color=0.94)
    hedge_mesh = make_mesh(hb, 'Proto_MedianHedge')

    # Dual-arm municipal streetlamp prototype (8.6 m tall, concrete plinth sunk to Z=-0.08)
    lb = Batch()
    lb.box('SeaBasalt', 0.0, 0.0, 0.14, 0.46, 0.46, 0.44)
    lb.lathe('BridgeSteelDark', 0.0, 0.0, [(0.36, 0.15), (0.65, 0.11), (8.35, 0.075)], n=12)
    for sy in (-1, 1):
        lb.sweep('BridgeSteel', [(0.0, 0.0, 7.75), (0.0, sy * 0.65, 8.28), (0.0, sy * 1.48, 8.42)], 0.042, n=8)
        lb.box('BridgeSteelDark', 0.0, sy * 1.62, 8.42, 0.28, 0.58, 0.10)
        lb.box('SpotGlass', 0.0, sy * 1.62, 8.36, 0.22, 0.46, 0.03)
    lamp_dual = make_mesh(lb, 'Proto_StreetLampDual')

    # Single-arm pedestrian lamp (4.4 m tall)
    pb = Batch()
    pb.box('SeaBasalt', 0.0, 0.0, 0.10, 0.30, 0.30, 0.36)
    pb.lathe('BridgeSteelDark', 0.0, 0.0, [(0.28, 0.09), (4.20, 0.055)], n=10)
    pb.sweep('BridgeSteel', [(0.0, 0.0, 3.85), (0.0, 0.35, 4.18), (0.0, 0.72, 4.24)], 0.03, n=6)
    pb.box('BridgeSteelDark', 0.0, 0.80, 4.24, 0.22, 0.36, 0.09)
    pb.box('SpotGlass', 0.0, 0.80, 4.19, 0.17, 0.28, 0.03)
    lamp_ped = make_mesh(pb, 'Proto_StreetLampPed')

    # Sidewalk granite bollard prototype
    bl = Batch()
    bl.lathe('PearlGranite', 0.0, 0.0, [(0.0, 0.13), (0.14, 0.13), (0.17, 0.11), (0.68, 0.105), (0.74, 0.08), (0.76, 0.02)], n=12)
    bl.lathe('Brass', 0.0, 0.0, [(0.56, 0.11), (0.60, 0.11)], n=12)
    bollard = make_mesh(bl, 'Proto_Bollard')

    # Granite sidewalk tree-pit curb with dark soil & slatted metal grate strips (1.48x1.48 m, flush above Z=0.14)
    tp = Batch()
    pw, ph, rim = 1.48, 0.08, 0.12
    for s in (-1, 1):
        tp.box('ChiselStone', 0.0, s * (pw * 0.5 - rim * 0.5), 0.14 + ph * 0.5, pw, rim, ph, color=0.90)
        tp.box('ChiselStone', s * (pw * 0.5 - rim * 0.5), 0.0, 0.14 + ph * 0.5, rim, pw - rim * 2.0, ph, color=0.92)
    tp.box('Soil', 0.0, 0.0, 0.14 + 0.02, pw - rim * 2.0, pw - rim * 2.0, 0.04, color=0.88)
    for gx in (-0.44, 0.44):
        tp.box('BridgeSteelDark', gx, 0.0, 0.14 + 0.045, 0.28, pw - rim * 2.0 - 0.06, 0.016, color=0.92)
    for gy in (-0.44, 0.44):
        tp.box('BridgeSteelDark', 0.0, gy, 0.14 + 0.045, pw - rim * 2.0 - 0.06, 0.28, 0.016, color=0.92)
    tree_pit_mesh = make_mesh(tp, 'Proto_TreePit')

    # Place street trees + granite tree pits along West sidewalk (clear of East Gate [-26..+26], overpass stairs [51..97], bus shelter [112..129])
    west_xs = [-140, -124, -108, -92, -76, -60, -44, -30, 32, 46, 102, 134, 144]
    for i, x in enumerate(west_xs):
        mesh = tree_a if i % 2 == 0 else tree_b
        s = RNG.uniform(0.92, 1.08)
        place(f'Tree_West_{i:02d}', mesh, C_PROPS, (x, -26.8, 0.14), (0, 0, RNG.uniform(0, 2 * pi)), (s, s, s))
        place(f'TreePit_West_{i:02d}', tree_pit_mesh, C_PROPS, (x, -26.8, 0.0))

    # Place street trees + granite tree pits along East sidewalk (clear of Sha Mei Mid Rd [-15..+15], overpass pier [68..80], east bus stop [82..90])
    east_xs = [-142, -126, -110, -94, -78, -62, -46, -30, -18, 18, 34, 50, 62, 98, 114, 130, 144]
    for i, x in enumerate(east_xs):
        mesh = tree_b if i % 2 == 0 else tree_a
        s = RNG.uniform(0.92, 1.12)
        place(f'Tree_East_{i:02d}', mesh, C_PROPS, (x, -51.9, 0.14), (0, 0, RNG.uniform(0, 2 * pi)), (s, s, s))
        place(f'TreePit_East_{i:02d}', tree_pit_mesh, C_PROPS, (x, -51.9, 0.0))

    # Trees + granite tree pits framing Sha Mei Mid Rd sidewalks (straight East from gate arch)
    for i, y in enumerate(range(-78, -220, -20)):
        for sx, lbl in ((-13.4, 'S'), (13.4, 'N')):
            mesh = tree_a if (i + (1 if sx > 0 else 0)) % 2 == 0 else tree_b
            s = RNG.uniform(0.88, 1.06)
            place(f'Tree_Mid{lbl}_{i:02d}', mesh, C_PROPS, (sx, y, 0.14), (0, 0, RNG.uniform(0, 2 * pi)), (s, s, s))
            place(f'TreePit_Mid{lbl}_{i:02d}', tree_pit_mesh, C_PROPS, (sx, y, 0.0))

    # Dual-arm municipal streetlamps along Sha Mei Rd central median (clear of East Gate opening & overpass)
    lamp_xs = [-128, -98, -68, -38, 22, 50, 98, 128]
    for i, x in enumerate(lamp_xs):
        place(f'StreetLamp_Dual_{i:02d}', lamp_dual, C_PROPS, (x, -39.0, 0.0))

    # Median hedges split cleanly around EVERY lamp plinth (±1.25 m clear service apron) with continuous flush runs (no barcode gaps!)
    hi = 0
    base_hedges = [(-144.8, -12.8), (12.8, 70.0), (78.0, 144.8)]
    lamp_clear = 1.25
    unit_w = 2.86
    for r0, r1 in base_hedges:
        cuts = sorted([lx for lx in lamp_xs if r0 + 0.5 < lx < r1 - 0.5])
        segs = []
        cur = r0
        for lx in cuts:
            if lx - lamp_clear > cur + 1.4:
                segs.append((cur, lx - lamp_clear))
            cur = max(cur, lx + lamp_clear)
        if r1 > cur + 1.4:
            segs.append((cur, r1))
        for s0, s1 in segs:
            slen = s1 - s0
            n_u = max(1, round(slen / 2.82))
            step = slen / n_u
            sx_fit = (step + 0.04) / unit_w  # slight 4 cm overlap ensures zero vertical light slits
            for k in range(n_u):
                hx = s0 + (k + 0.5) * step
                place(f'MedianHedge_{hi:02d}', hedge_mesh, C_PROPS, (hx, -39.0, 0.0), (0, 0, 0.0 if hi % 2 else pi), (sx_fit, 1.0, 1.0))
                hi += 1

    # Single-arm pedestrian lamps along East curb & Sha Mei Mid Rd
    ped_pts = [
        (54.0, -50.8, 0.0), (83.0, -50.8, 0.0), (96.0, -50.8, 0.0),
        (11.6, -70.0, -pi * 0.5), (11.6, -104.0, -pi * 0.5), (11.6, -140.0, -pi * 0.5),
        (-11.6, -70.0, pi * 0.5), (-11.6, -104.0, pi * 0.5), (-11.6, -140.0, pi * 0.5),
    ]
    for i, (px, py, rot_z) in enumerate(ped_pts):
        place(f'StreetLamp_Ped_{i:02d}', lamp_ped, C_PROPS, (px, py, 0.14), (0, 0, rot_z))

    # Community plaza planters & benches framing Bldg_N3 front (reduces open stark plaza)
    plb = Batch()
    plb.box('ChiselStone', 0.0, 0.0, 0.24, 4.4, 1.6, 0.48, color=0.92)
    plb.box('Soil', 0.0, 0.0, 0.47, 4.0, 1.2, 0.06)
    plb.box('HedgeGreen', 0.0, 0.0, 0.66, 3.8, 1.0, 0.36, color=0.94)
    plb.box('FoliageLight', 0.0, 0.0, 0.86, 3.4, 0.76, 0.14, color=0.98)
    for sx in (-1.35, 1.35):
        plb.box('BenchWood', sx, -0.92, 0.42, 1.35, 0.38, 0.08)
        plb.box('BridgeSteelDark', sx, -0.92, 0.24, 1.10, 0.26, 0.32)
    plaza_planter = make_mesh(plb, 'Proto_PlazaPlanter')
    for px, py in [
        (24.0, -78.0), (36.0, -78.0), (48.0, -78.0), (19.0, -104.0), (19.0, -124.0),
        (64.0, -76.0), (82.0, -76.0), (100.0, -76.0), (116.0, -76.0),
        (72.0, -88.0), (102.0, -88.0),
    ]:
        place(f'PlazaPlanter_{int(px)}_{int(-py)}', plaza_planter, C_PROPS, (px, py, 0.14))

    # Corner granite bollards guarding Sha Mei Mid Rd mouth & flanking overpass stair exits (clear of 2.4m walk path & aprons!)
    b_pts = [
        (11.2, -50.1), (13.0, -50.1), (-11.2, -50.1), (-13.0, -50.1),
        (52.2, -27.9), (52.2, -24.9), (95.8, -27.9), (95.8, -24.9),
        (52.2, -65.9), (52.2, -62.9), (95.8, -65.9), (95.8, -62.9),
    ]
    for i, (bx, by) in enumerate(b_pts):
        place(f'Bollard_{i:02d}', bollard, C_PROPS, (bx, by, 0.14))


def render_previews():
    """Render 4 Cycles proof frames at 960x600 with temporary Sha Mei Rd tarmac preview floor.
    Temporary floor is NOT saved in EastOuter.blend and NOT exported to EastOuter.glb.
    PNG metadata stripping and <=400KB optimization are done outside Blender via Pillow.
    """
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    scene = B.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.render.resolution_x = 960
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    # Privacy: strip Blender stamp metadata completely!
    scene.render.use_stamp = False
    scene.render.use_stamp_filename = False
    scene.render.use_stamp_date = False
    scene.render.use_stamp_time = False
    scene.render.use_stamp_note = False
    scene.render.use_stamp_camera = False
    scene.render.use_stamp_scene = False
    scene.render.use_stamp_hostname = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -1.25

    # Clean bright coastal daylight world
    world = B.data.worlds.new('EastOuterPreviewWorld')
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = 0.54
    sky.sun_rotation = 2.35
    sky.air_density = 1.15
    bg.inputs['Strength'].default_value = 0.30
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Temporary Sha Mei Rd preview road & lawn (matching streets.ts Z=0 tarmac & Z=-0.024 horizon)
    tb = Batch()
    tb.box('AsphaltExt', 0.0, -49.0, -0.02, 300.0, 40.0, 0.04, color=0.95)
    for y_div in (-31.78, -34.92, -43.08, -46.18):
        for i in range(-25, 25):
            x = i * 6.0
            tb.box('RoadPaint', x + 1.45, y_div, 0.008, 2.9, 0.11, 0.012, color=0.92)
    tb.box('HedgeGreen', 0.0, -110.0, -0.05, 680.0, 560.0, 0.05, color=0.72)
    temp_floor = tb.finish('_TempPreviewFloor', C_GROUND)

    # Camera definitions (pos, target, lens_mm)
    shots = [
        # Looking outward East/NE from just outside East Gate arch
        ('blender-front.png', (3.0, -12.0, 2.7), (34.0, -86.0, 6.2), 18.0),
        # Close-up of overpass west stairs, treads, brass nosings, pier base, handrail & Z=0/+0.14 contact
        ('blender-detail.png', (59.5, -18.5, 2.15), (71.5, -28.0, 2.55), 34.0),
        # 45° elevated overview showing crossing, overpass, west & east bus stops, median & opposite buildings
        ('blender-oblique.png', (12.0, 26.0, 28.0), (66.0, -78.0, 5.5), 22.0),
        # Reverse view from across Sha Mei Rd looking back West toward overpass rear & East Gate direction
        ('blender-rear.png', (38.0, -88.0, 12.5), (68.0, -30.0, 4.8), 22.0),
    ]

    cam_data = B.data.cameras.new('PreviewCam')
    cam_obj = B.data.objects.new('PreviewCam', cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    for fname, pos, tgt, lens in shots:
        cam_data.lens = lens
        cam_data.clip_start = 0.2
        cam_data.clip_end = 900.0
        cam_obj.location = pos
        direction = Vector(tgt) - Vector(pos)
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        out_path = PREVIEW_DIR / fname
        scene.render.filepath = str(out_path)
        B.ops.render.render(write_still=True)
        print(f'RENDERED {out_path.name}: {out_path.stat().st_size} bytes')

    # Remove temporary preview objects cleanly
    B.data.objects.remove(temp_floor, do_unlink=True)
    B.data.objects.remove(cam_obj, do_unlink=True)


def build():
    clean()
    register(MATS)
    build_ground()
    build_overpass()
    build_bus_stops()
    protos = build_shared_building_protos()
    build_opposite_buildings(protos)
    build_props()

    save('EastOuter')
    export('EastOuter')

    if '--render' in sys.argv:
        render_previews()


if __name__ == '__main__':
    build()
