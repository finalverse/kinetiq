"""Private procedural sportswear over a display copy of the synthetic body."""
import struct
import zlib

import numpy as np
from scipy.ndimage import distance_transform_edt

from .world import outfit, zones

COLORS = {"ember": (206, 65, 36), "jade": (17, 111, 101), "cobalt": (45, 83, 196)}


def surface(clip, garment):
    vertices = clip.engine.body(identity=clip.identity)
    rest = clip.engine.rest
    result = outfit(vertices, rest)
    if garment == "studio":
        # A slightly boxier longer top with a raised neckband.
        x, y, z = rest.T
        weight = np.clip((y-.93)/.035, 0, 1)*np.clip((1.45-y)/.12, 0, 1)
        weight *= np.clip((.24-abs(x))/.064, 0, 1)
        result[:, 0] *= 1+.065*weight
        result[:, 2] += (result[:, 2]-.025)*.07*weight
    # Give the interior cheek lining clearance when the smile is at its peak.
    # Fade toward the back of the mouth and leave the lip contour untouched.
    lining = clip.engine.body.vertex_group_indices("mouth_sock")
    front = np.clip((rest[lining, 2]-.11)/.02, 0., 1.)
    result[lining, 2] -= .0045*front
    result[lining, 0] *= 1.-.065*front
    return result


def packed_uv(body):
    """Keep skin on the left and stack the six eye and oral UDIMs at right."""
    uv = body.triangle_uvs_udim.copy()
    tile = np.floor(uv[..., 0])
    uv[...,0] = np.where(tile == 0, uv[...,0]*.835, .835+(uv[...,0]-tile)*.165)
    uv[...,1] = np.where(tile == 0, uv[...,1], (tile-1+uv[...,1])/6)
    uv[...,1] = 1-uv[...,1]
    return uv


def atlas(engine, size=2048):
    """Rasterize bind coordinates once. Respect UV seams and dilate edge colors."""
    uv = packed_uv(engine.body)
    uv = uv*size-.5
    pixels = np.zeros((size, size, 4), "f4")
    valid = np.zeros((size, size), bool)
    coords = np.column_stack([engine.rest, zones(engine)])
    for start in range(0, len(uv), 1500):
        tri = uv[start:start+1500]
        lo = np.ceil(tri.min(1)).astype(int)
        dim = np.maximum(np.floor(tri.max(1)).astype(int)-lo+1, 0)
        count = dim.prod(1)
        idx = np.repeat(np.arange(len(tri)), count)
        local = np.arange(len(idx)) - np.repeat(count.cumsum()-count, count)
        x = lo[idx, 0]+local%dim[idx, 0]
        y = lo[idx, 1]+local//dim[idx, 0]
        a,b,c = tri[idx].transpose(1, 2, 0)
        bx,by = b-a
        cx,cy = c-a
        dx,dy = x-a[0],y-a[1]
        with np.errstate(invalid="ignore", divide="ignore"):
            det = bx*cy-by*cx
            u,v = (dx*cy-dy*cx)/det,(dy*bx-dx*by)/det
        keep = (u>=0)&(v>=0)&(u+v<=1)
        u,v,x,y = u[keep],v[keep],x[keep],y[keep]
        values = coords[engine.body.triangles[start+idx[keep]]]
        pixels[y,x] = np.einsum("ij,ijk->ik",np.stack([1-u-v,u,v],axis=1),values)
        valid[y,x] = True
    nearest = distance_transform_edt(~valid, return_indices=True, return_distances=False)
    return pixels[tuple(nearest)]


def paint(fields, palette, garment):
    x,y,z,part = fields.T
    u = abs(x)
    navy, slate, gold = (25,38,56), (45,64,78), (238,165,64)
    cloth = COLORS[palette]
    cream, skin, hair = (227,222,203), (198,142,109), (43,30,27)
    rgb = np.empty((*y.shape,3), np.uint8)
    rgb[:] = navy
    arm = (u>.246)&(y>.875)
    top = (y>.99)&(y<1.412)&~arm
    rgb[(u>.17)&(y>.50)&(y<.97)&~arm] = slate
    rgb[y<.029] = cream
    rgb[(y>.112)&(y<.143)] = cloth
    rgb[top] = cloth
    rgb[arm] = slate
    if garment == "race":
        band = y-.5*u
        rgb[top&(band>1.18)&(band<1.29)] = navy
        rgb[top&(abs(band-1.18)<.012)] = cream
        rgb[arm&(u<.37)] = cloth
    else:
        rgb[top&(y>1.31-.20*u)] = navy
        rgb[top&(y>1.279-.20*u)&(y<1.300-.20*u)] = cream
        rgb[arm&(u<.32)] = navy
        rgb[top&(y<1.027)] = navy
        rgb[top&(z>.08)&(y<1.15)&(abs(u+.56*(y-1.06)-.125)<.004)] = navy
    rgb[arm&(abs(u-.23*y-.215)<.007)] = gold
    rgb[top&(u<.003)&(z>.08)] = gold
    rgb[top&(z>.045)&(np.hypot(x-.092,y-1.336)<.013)] = gold
    rgb[(y>1.448)|((part>.5)&(part<2.5))] = skin
    line = 1.653-.18*u-2*u*u-.86*np.maximum(.10-z,0)+.004*np.sin(x*44)
    rgb[(y>1.45)&(y>line)&(part<12.5)] = hair
    brow = 1.625-7*(u-.031)**2
    rgb[(z>.095)&(abs(y-brow)<.0028)&(u>.012)&(u<.057)] = hair
    rgb[(part>5.5)&(part<7.5)] = (159,76,65)
    rgb[(part>7.5)&(part<8.5)] = cream
    rgb[(part>8.5)&(part<11.5)] = (72,24,28)
    eye = (part>11.5)&(part<12.5)
    r = np.hypot(u-.0309,y-1.6042)
    rgb[eye] = (220,221,213)
    rgb[eye&(r<.006)] = (32,73,62)
    rgb[eye&(r<.003)] = (14,19,23)
    rgb[eye&(np.hypot(x-np.sign(x)*.031+.0015,y-1.606)<.001)] = (240,249,248)
    # A quiet two-direction textile weave, zipper teeth and split enamel pin.
    cloth_area = (y<1.42)&(y>.025)&(part<.25)
    cloth_rgb = rgb[cloth_area].astype("f4")
    knit = (np.cos(x[cloth_area]*810+z[cloth_area]*500)*np.cos(y[cloth_area]*970))
    rgb[cloth_area] = np.clip(cloth_rgb*(1+.046*knit[:,None]),0,255)
    rgb[top&(z>.082)&(u<.0045)&(np.sin(y*465)>.1)] = (248,205,114)
    pin = top&(z>.045)&(np.hypot(x-.092,y-1.336)<.013)
    rgb[pin&(np.hypot(x-.092,y-1.336)<.0095)] = navy
    rgb[pin&(abs(x-.092+abs(y-1.336)-.003)<.002)] = gold
    strand = (y>1.45)&(y>line)&(part<12.5)
    rgb[strand] = np.clip(rgb[strand].astype("f4")+
                          (3*np.sin(x[strand]*880+y[strand]*510))[:,None],0,255)
    return np.ascontiguousarray(rgb.transpose(1,0,2))


def png(rgb):
    def chunk(name, data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
    h,w,_ = rgb.shape
    raw = b"".join(b"\0"+row.tobytes() for row in rgb)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
            +chunk(b"IDAT",zlib.compress(raw,3))+chunk(b"IEND",b""))
