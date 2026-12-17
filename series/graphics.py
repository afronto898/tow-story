import moderngl as gl, numpy as np, trimesh, json
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache

from . import joints, kinematics as ik

W, H = 720, 1280
g = gl.create_standalone_context(backend="egl")
f = g.simple_framebuffer((W, H))
f.use()
g.enable(gl.DEPTH_TEST)
p = g.program(
    vertex_shader="""#version 330
uniform mat4 cam,m; uniform float jointSlope, distalSlope, distalY;
in vec3 pos,n; in vec2 uv; out vec2 u; out vec3 N,P;
void main(){u=uv;vec3 point=pos;if(abs(pos.y)<0.00001)point.y+=jointSlope*pos.z;if(abs(pos.y+distalY)<0.00001)point.y+=distalSlope*pos.z;P=(m*vec4(point,1)).xyz;N=transpose(inverse(mat3(m)))*n;gl_Position=cam*vec4(P,1);}""",
    fragment_shader="""#version 330
uniform float actionLight,surface,alarm;uniform vec3 eyePoint,prize,steps[4];uniform vec2 heroPos,deadPos;
uniform float exposure,haze,clock,cinema;uniform sampler2D tex;uniform vec3 col;in vec3 N,P;in vec2 u;out vec4 outc;
void main(){vec3 a=normalize(N);vec4 tx=texture(tex,u);vec3 c=mix(col,tx.rgb,tx.a);
float d=dot(a,normalize(vec3(-.55,.85,.5)));
c*=.79+.14*a.y+.26*max(d,0.)+.08*max(0.,a.z);
c+=vec3(.05,.06,.09)*(1.-max(0.,a.z));
vec2 v=gl_FragCoord.xy/vec2(720,1280)-.5;
if(actionLight>0.5){
 vec3 nrm=normalize(N);
 vec3 albedo=mix(col,tx.rgb,tx.a);
 float edge=pow(1.-abs(dot(nrm,normalize(eyePoint-P))),3.);
 float lit=max(dot(nrm,normalize(vec3(-.5,1.,.45))),0.);
 float strip=pow(.5+.5*cos(P.x*.7854),3.);
 vec3 base=vec3(.32,.41,.61)+lit*vec3(.42,.52,.59);
 base+=vec3(.46,.18,.05)*max(0.,nrm.x+.24);
 base+=vec3(.16,.20,.21)*max(0.,nrm.y);
 if(surface<.5){
   base*=.59+.25*strip;
   base+=vec3(.54,.19,.035)*exp(-.25*abs(P.x+3.5)-.12*abs(P.y-6.))*alarm;
   base+=vec3(.05,.16,.21)*smoothstep(4.,9.,P.y);
 }else{
   base+=vec3(.23,.12,.1);
 }
 c=albedo*base;
 c+=vec3(.09,.18,.22)*edge*(.34+.7*max(0.,-nrm.x));
 if(surface>1.5)c=albedo*1.23;
 if(P.y<.025&&nrm.y>.92){
   vec2 uv=P.xz;
   float grid=abs(fract(uv.x*.4+.5)-.5);
   float gap=min(grid,abs(fract(uv.y*.4+.5)-.5));
   float pattern=.5+.5*cos(uv.y*55.+.7*sin(uv.x*14.));
   c=vec3(.068,.116,.207)+vec3(.13,.26,.29)*strip*(.85+.15*pattern);
   c+=vec3(.52,.093,.016)*exp(-.76*abs(uv.x+3.5))*alarm*(.84+.16*pattern);
   c*=.52+.48*smoothstep(.0,.012,gap);
   c*=1.-.7*exp(-dot(uv-heroPos,uv-heroPos)*.43);
   c*=1.-.74*exp(-dot(uv-deadPos,uv-deadPos)*.48);
   for(int j=0;j<4;j++){vec2 rel=uv-steps[j].xz;c*=1.-.83*exp(-dot(rel,rel)*3.5-steps[j].y*2.);}
 }
 if(surface<.5) c=mix(c,vec3(.094,.193,.31),.68*smoothstep(10.,34.,length(P-eyePoint)));
 c+=vec3(.44,.24,.023)*exp(-3.0*length(P-prize))*max(.2,1.+.2*sin(clock*13.));
 c*=1.035-.69*dot(v,v);
 outc=vec4(c*exposure,1);return;
}
c*=vec3(.61,.74,.86)+.34*max(0.,-a.x)*vec3(1.,.81,.46);
c+=vec3(.24,.08,.025)*max(0.,a.x)*smoothstep(-4.,3.,P.x);
c=mix(c,vec3(.37,.52,.61),smoothstep(5.,30.,-P.z)*.9);
c=mix(c,vec3(.54,.65,.72),haze*smoothstep(0.,16.,-P.z));
if(cinema>0.5){
 float beam=exp(-.27*abs(P.x+2.*sin(clock*.85)+.26*P.y));
 c*=vec3(.84,.94,1.08);
 c+=vec3(.16,.095,.025)*beam*max(0.,a.y+.5);
 c+=vec3(.08,.17,.22)*pow(1.-abs(a.z),4.);
 c+=vec3(.06,.12,.15)*beam*smoothstep(1.,17.,-P.z);
 if(P.y<.04 && a.y>.92){
   float dx=abs(P.x+.08*sin(42.*P.z+clock));
   c*=.59;
   c+=vec3(.18,.34,.47)*exp(-1.2*dx);
   c+=vec3(.67,.22,.04)*exp(-2.*abs(dx-3.3))*(.7+.3*sin(P.z*62.));
 }
}
outc=vec4(exposure*c*(1.07-dot(v,v)*.94),1);}""",
)


def mesh(v, faces, uv=None):
    v = np.array(v)
    i = np.array(faces)
    a = v[i]
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    n /= np.maximum(1e-9, np.linalg.norm(n, axis=1)[:, None])
    buf = np.concatenate(
        (
            a,
            np.repeat(n[:, None], 3, 1),
            np.array(uv)[i] if uv is not None else np.zeros((*i.shape, 2)),
        ),
        2,
    )
    return g.vertex_array(
        p, [(g.buffer(buf.astype("f4").tobytes()), "3f 3f 2f", "pos", "n", "uv")]
    )


cube, ball = [
    mesh(a.vertices, a.faces)
    for a in (
        trimesh.creation.box(),
        trimesh.creation.icosphere(subdivisions=2, radius=0.5),
    )
]


@lru_cache(None)
def tex(path):
    if isinstance(path, tuple):
        face, mouth, blink, eyes = path

        def face_image(n):
            return Image.open("assets/generated/faces/" + n + ".png").convert("RGBA")

        im = face_image(face)
        w, h = im.size
        if eyes and not blink:
            # Shift the eye region within the face atlas.
            rect = (int(0.1 * w), int(0.31 * h), int(0.9 * w), int(0.608 * h))
            region = im.crop(rect)
            im.paste((0, 0, 0, 0), rect)
            im.paste(region, (rect[0] + round(eyes * w * 0.023), rect[1]))
        if blink:
            rect = (0, int(0.3 * h), w, int(0.59 * h))
            im.paste(
                Image.blend(
                    im.crop(rect), face_image("sleep").crop(rect), float(blink)
                ),
                rect,
            )
        if mouth is not None:
            rect = (int(0.27 * w), int(0.61 * h), int(0.73 * w), int(0.95 * h))
            patch = face_image(
                ["neutral", "talk", "shock", "talk", "talk"][mouth]
            ).crop(rect)
            if mouth >= 3:
                pw, ph = patch.size
                im.paste((0, 0, 0, 0), rect)
                patch = patch.resize(
                    (
                        int(pw * (0.69 if mouth == 3 else 1.25)),
                        int(ph * (1.22 if mouth == 3 else 0.65)),
                    )
                )
                im.paste(
                    patch,
                    ((w - patch.width) // 2, round(0.73 * h - patch.height * 0.36)),
                )
            else:
                im.paste(patch, rect)
    else:
        im = Image.open(path).convert("RGBA") if path else Image.new("RGBA", (1, 1))
    t = g.texture(im.size, 4, im.tobytes())
    t.build_mipmaps()
    return t


def T(x=0, y=0, z=0):
    a = np.eye(4)
    a[:3, 3] = x, y, z
    return a


def R(k, a):
    i, j = (k + 1) % 3, (k + 2) % 3
    r = np.eye(4)
    r[i, i] = r[j, j] = cos(a)
    r[i, j] = -sin(a)
    r[j, i] = sin(a)
    return r


def S(x, y, z):
    return np.diag([x, y, z, 1])


@lru_cache(None)
def rgb(c):
    return tuple(i / 255 for i in bytes.fromhex(c))


def draw(obj, m, c, path=None):
    p["m"].write(m.T.astype("f4").tobytes())
    p["col"].value = rgb(c) if isinstance(c, str) else tuple(c)
    (path if isinstance(path, gl.Texture) else tex(path)).use()
    obj.render()


def box(m, x, y, z, w, h, d, c, ang=0, o=cube):
    draw(o, m @ T(x, y, z) @ R(2, ang) @ S(w, h, d), c)


def orb(m, *a):
    box(m, *a, o=ball)


I = T()


def hall():
    box(I, 0, -0.13, 0, 72, 0.25, 50, "e2edf3")
    for i in range(-6, 7):
        box(I, i * 3, 0, 0, 0.026, 0.01, 40, "98b5ce")
        box(I, 0, 0, i * 3, 40, 0.01, 0.025, "98b5ce")
    box(I, 0, 6, -6, 72, 12, 0.5, "fff2c6")
    box(I, 0, 10, 0, 72, 0.3, 45, "dee7f5")
    for i in range(-12, 13):
        x = i * 2
        box(I, x, 8.4, -5.6, 1.87, 1.8, 0.1, "91e0ff")
        if abs(i) < 2:
            continue
        c = ["2484b7", "219ebc", "19b5bb", "478dcc"][i % 4]
        box(I, x, 3.47, -5, 1.98, 6.94, 1.2, "16446a")
        box(I, x, 3.52, -4.36, 1.88, 6.63, 0.16, c)
        for j in range(3):
            box(I, x, 6.2 - j * 0.22, -4.26, 1, 0.09, 0.07, "124375")
        box(I, x + 0.61, 3.4, -4.2, 0.17, 0.73, 0.17, "ffe592")
    for i in range(-3, 4):
        box(I, i * 5, 9.75, 0, 2, 0.12, 16, "fffef2")
    box(I, 0, 3.65, -5, 6, 7.3, 1, "443257")
    box(I, 0, 3.5, -4.48, 5.5, 7, 0.23, "ec8051")
    box(I, 0, 5, -4.31, 3.7, 2.6, 0.15, "813f38")
    box(I, 0, 5, -4.22, 3.4, 2.28, 0.08, "9fe8ff")
    box(I, 2, 3, -4.13, 0.34, 1, 0.2, "744035")
    orb(I, 2, 3, -3.92, 0.53, 0.53, 0.53, "ffda4c")


@lru_cache(None)
def actor(name):
    path = "assets/avatars_classic/" + name + "/"
    with open(path + "avatar.json", encoding="utf8") as stream:
        a = json.load(stream)
    for b in list(a["parts"].values()) + a["accessories"]:
        b["geo"] = mesh(b["verts"], b["faces"], b["uvs"])
    for key, part in a["parts"].items():
        if key.endswith(("Arm", "Leg")):
            part["segments"] = [mesh(*segment) for segment in joints.segments(part)]
    return path, a


def shadow(x, z, w):
    orb(I, x, 0.026, z, w, 0.045, w * 0.56, "293644")


def kid(
    name,
    x,
    face="happy",
    mode="",
    yaw=0,
    z=0,
    y=0,
    scale=1,
    mouth=None,
    blink=False,
    head=0,
    eyes=0,
    breath=0,
    speed=1,
    lean=0,
    fall=0,
    flex=None,
    progress=0.5,
    distance=0.0,
    grip=None,
    waist=0.0,
):
    path, a = actor(name)
    blink = round(float(blink) * 4) / 4
    q = sin(t * 14)
    b = sin(t * 6 + x)
    laugh = face in ("joy", "grin")
    run = mode == "run"
    pelvis, legs, phase, weight = ik.legs(distance / scale, progress, breath)
    weight = weight if run else 0.0
    if run:
        q = sin(phase - pi / 2) * weight
    pitch = 0.17 * weight
    shadow(x, z, 3.65 * scale)
    hips = T(x, y + (1 + pelvis) * scale, z) @ R(1, pi + yaw) @ S(scale, scale, scale)
    # Pivot at the belt so torso motion doesn't carry the legs.
    twist = 0 if grip else waist + 0.1 * q * weight + 0.035 * b
    if "waist" in (flex or {}):
        twist = flex["waist"] * pi / 180
    root = (
        hips
        @ T(0, -1, 0)
        @ R(1, twist)
        @ R(0, -pitch - lean - breath * (0.14 + 0.055 * b))
        @ R(2, 0.025 * b + (0.12 * q if laugh else 0))
        @ T(0, 1, 0)
    )
    planted = not fall and mode not in ("dead", "sleep")
    if grip is not None:
        root = hips
        side, target = grip
        local = np.linalg.solve(root, np.array([*target, 1.0]))[:3]
        swivel, reach = ik.arm(local - np.array([1.5 * side, ik.SHOULDER, 0]))
    if fall:
        root = (
            T(x, 0.66 + (3 * scale - 0.66) * cos(fall), z)
            @ R(1, pi + yaw)
            @ R(0, fall)
            @ S(scale, scale, scale)
        )
    if mode == "sleep":
        root = T(0, 2.15, 0) @ R(0, 1.57) @ R(2, -1.57)
    if mode == "dead":
        root = T(x, y + 2.7, z) @ R(1, pi + yaw) @ R(0, 0.37) @ R(2, 0.17 * b)
    for k, h in a["parts"].items():
        s = 1 if "Right" in k else -1
        v = np.array(h["pivot"])
        rx = rz = 0
        if "Arm" in k:
            rx = s * q * 1.1 if run else 0.12 + b * 0.1
            rz = s * 0.12
            if mode == "up" or mode == "wave" and s == 1:
                rz = s * (2.22 + 0.3 * q)
            if mode == "torch" and s == -1:
                rx = 0.01
            if mode == "point" and s == -1:
                rz = 1.42
            if laugh and mode != "up":
                rx = 1.14 + 0.2 * q
            if mode == "beckon":
                rz = s * 1.1
                rx = 1.2 + 0.6 * sin(t * 8)
            if mode == "shield":
                rx = 2.5
                rz = -s * 0.45
            if mode == "cell" and s == 1:
                rz = 0.14
                rx = 0.73
            if mode == "dead" or mode == "reach":
                rx = 1.5 + 0.12 * b
                rz = 0.04 * s
        if mode in ("wave", "beckon", "shield", "up", "point") and "Arm" in k:
            blend = ik.transition(progress)
            rx = 0.12 + (rx - 0.12) * blend
            rz = s * 0.12 + (rz - s * 0.12) * blend
        if "Leg" in k:
            rx = -s * q if run else 0.38 * sin(t * 6) * s if mode == "dead" else 0
        if k == "Head":
            rx = 0.11 * b + (0.19 * q if laugh else 0)
            rz = 0.1 * sin(t * 4)
        bend = 0
        if "segments" in h:
            bend = joints.angles(
                k,
                mode,
                phase if run else t * 6,
                weight if run else speed,
                breath,
                (flex or {}).get(k),
            )
            if "Leg" in k:
                rx -= bend * 0.54
            elif run:
                rx = 0.78 * rx - 0.38 * bend + (1 - weight) * 0.12
            elif mode in ("shield", "reach", "beckon", "dead"):
                rx -= bend * 0.61
        m = (
            root
            @ T(*v)
            @ R(1, head if k == "Head" else 0)
            @ R(2, rz)
            @ R(0, rx)
            @ T(*(np.array(h["center"]) - v))
        )
        distal = 0.0
        if planted and "Leg" in k and k not in (flex or {}):
            chain = legs[s]
            bend = chain.hinge
            distal = chain.tip
            m = hips @ T(0.5 * s, -1, 0) @ R(0, chain.base) @ T(0, -1, 0)
        if "Arm" in k:
            if grip is not None and s == side and k not in (flex or {}):
                bend = reach.hinge
                m = (
                    root
                    @ T(1.5 * s, ik.SHOULDER, 0)
                    @ R(1, swivel)
                    @ R(0, reach.base)
                    @ T(0, -ik.SHOULDER, 0)
                )
            elif mode == "wave" and s == 1:
                distal = 0.38 * sin(11 * t) * ik.transition(progress)
            elif mode == "torch" and s == -1:
                distal = 0.08 * sin(4 * t)
            elif run:
                distal = -0.18 * weight
        if "segments" in h:
            key = ("wrist" if "Arm" in k else "ankle") + ("_r" if s == 1 else "_l")
            if key in (flex or {}) and not (grip and "Arm" in k and s == side):
                distal = flex[key] * pi / 180
        color = "78af75" if mode == "dead" else h.get("color", "ffffff")
        texture = (face, mouth, blink, eyes) if k == "Head" else path + h["texture"]
        if bend or distal:
            upper, lower, tip = h["segments"]
            p["distalY"].value = ik.DISTAL
            try:
                p["jointSlope"].value = -joints.seam(bend)
                draw(upper, m, color, texture)
                m = m @ R(0, bend)
                p["jointSlope"].value = joints.seam(bend)
                p["distalSlope"].value = -joints.seam(distal)
                draw(lower, m, color, texture)
                m = m @ T(0, -ik.DISTAL, 0) @ R(0, distal) @ T(0, ik.DISTAL, 0)
                p["distalSlope"].value = joints.seam(distal)
                draw(tip, m, color, texture)
            finally:
                p["jointSlope"].value = 0
                p["distalSlope"].value = 0
        else:
            draw(h["geo"], m, color, texture)
        if mode == "torch" and k == "Left Arm":
            from .world import flashlight

            flashlight(m @ T(0, -0.84, -0.52) @ R(0, -1.13) @ R(1, pi))
        if mode == "cell" and k == "Right Arm":
            phone = m @ T(-0.38, -1.22, 0) @ R(0, -rx - bend)
            box(phone, 0, 0, 0, 0.65, 1.26, 0.16, "101823")
            box(phone, 0, 0, -0.09, 0.54, 1.09, 0.05, "40cbe8")
        if mode == "dead" and k == "Head":
            for sign in [-1, 1]:
                orb(m, 0.29 * sign, 0, -0.62, 0.23, 0.16, 0.1, "ff382c")
        for l in a["accessories"]:
            if l["part"] == k:
                draw(
                    l["geo"],
                    m,
                    l["tint"],
                    path + l["texture"] if l["texture"] else None,
                )


@lru_cache(None)
def label(txt, size, col):
    while True:
        ft = ImageFont.truetype(
            (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
                if txt[0].isdigit()
                else "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf"
            ),
            size,
        )
        if ft.getlength(txt) < 660:
            break
        size -= 2
    im = Image.new("RGBA", (720, 150))
    d = ImageDraw.Draw(im)
    for off, c in [(6, "#13142d"), (0, col)]:
        d.text(
            (360, 75 + off),
            txt,
            font=ft,
            anchor="mm",
            fill=c,
            stroke_width=6,
            stroke_fill="#141635",
        )
    return im


def clamp(a):
    return min(1, max(0, a))


def home(angle=0, bed=False):
    box(I, 0, -0.14, 0, 52, 0.26, 36, "886552")
    for j in range(-5, 9):
        box(I, 0, 0, j, 52, 0.018, 0.025, "4d3432")
    for s in [-1, 1]:
        box(I, 14 * s, 5, -5, 23, 11, 0.35, "396374")
        box(I, 14 * s, 1.5, -4.7, 23, 3, 0.36, "24404f")
        for y in [0.28, 3, 9]:
            box(I, s * 14, y, -4.45, 23, 0.23, 0.18, "deb78c")
        box(I, s * 5.7, 5.8, -4.6, 4.65, 4.7, 0.28, "edc58b")
        box(I, s * 5.7, 5.8, -4.41, 4.33, 4.35, 0.2, "abdaef")
        box(I, s * 5.7, 5.8, -4.25, 0.16, 4.35, 0.19, "274055")
        box(I, s * 5.7, 5.9, -4.25, 4.4, 0.13, 0.19, "274055")
        for i in [-1, 1]:
            box(I, s * 5.7 + i * 2.18, 5.7, -4.08, 0.65, 5.3, 0.3, "a43e3a")
        box(I, s * 2.57, 4, -4.6, 0.32, 8, 0.65, "e8c498")
    box(I, 0, 8.1, -4.6, 5.45, 0.4, 0.65, "e8c498")
    box(I, 0, 9.4, -5, 5.2, 2.55, 0.35, "396374")
    box(I, 0, 3, -14, 32, 18, 0.31, "b6e1e4")
    box(I, 0, 1, -11, 28, 2, 0.3, "557461")
    door = T(-2.45, 0, -4.69) @ R(1, -angle)
    box(door, 2.45, 3.96, 0, 4.9, 7.92, 0.28, "924535")
    for x in [1.29, 3.61]:
        for y in [2, 5.95]:
            box(door, x, y, 0.16, 1.98, 3.25, 0.14, "5d2a24")
            box(door, x, y, 0.24, 1.72, 3.01, 0.14, "ac5940")
    orb(door, 2.45, 5, 0.25, 0.27, 0.27, 0.2, "edc576")
    box(door, 4.43, 3.39, 0.25, 0.58, 1.46, 0.22, "492e2c")
    orb(door, 4.43, 3.51, 0.49, 0.55, 0.55, 0.58, "ffbf45")
    box(I, 0, 0.018, -1, 6, 0.03, 4, "972e32")
    box(I, 0, 0.038, -1, 5.7, 0.02, 3.7, "c99059")
    box(I, 0, 0.06, -1, 5.51, 0.02, 3.51, "8e3734")
    if bed:
        box(I, -1, 0.7, 0, 8, 1.38, 4.8, "432e3a")
        box(I, -1, 1.38, 0, 8, 0.5, 4.8, "d9e6e2")
        box(I, 1.46, 1.7, 0, 1.9, 0.29, 3.7, "fef1d0")
        box(I, -2.8, 2.04, 0, 4.6, 1.22, 4.72, "2c829b")
        for j in range(4):
            box(I, -3 + j * 0.6, 2.66, 0, 0.22, 0.03, 4.7, "63d7dd")


def road(car_door=0):
    box(I, 0, -0.1, 0, 84, 0.19, 80, "525b63")
    for j in range(-5, 6):
        box(I, 0, 0.011, j * 5, 0.24, 0.03, 2.9, "ffd882")
    for s in [-1, 1]:
        box(I, s * 16, 0.24, 0, 8, 0.48, 62, "97969f")
        for j in range(6):
            z = 4 - j * 6
            box(
                I,
                s * 22,
                6,
                z,
                6,
                12 + j % 3 * 3,
                5.9,
                ["ad6f51", "b5a688", "7793aa"][j % 3],
            )
            for k in range(4):
                box(
                    I,
                    s * 18.94,
                    2 + 3 * k,
                    z,
                    0.2,
                    2,
                    4,
                    "344961" if k % 2 else "f3bb72",
                )
        for j in range(3):
            m = T(s * 6, 0, -1 - j * 10) @ R(1, 0.4 * sin(j + s))
            box(m, 0, 1.33, 0, 4.6, 1.68, 8, ["d04638", "e4ba51", "7792ab"][j])
            box(m, 0, 2.51, -0.16, 4.14, 1.69, 4.81, "263947")
            box(m, 0, 3.37, -0.16, 4.33, 0.23, 4.92, "d0dbe3")
            door = m @ T(-s * 2.29, 0, 1.94) @ R(1, s * car_door)
            box(door, 0, 1.42, -1, 0.13, 1.55, 2.15, ["d04638", "e4ba51", "7792ab"][j])
            box(door, 0, 2.67, -1, 0.11, 1.12, 2.15, "243947")
            box(door, -s * 0.09, 1.99, -1.6, 0.1, 0.11, 0.52, "c2cbd4")
            for a in [-1, 1]:
                box(m, a * 1.48, 1.57, 4, 0.96, 0.55, 0.23, "fff0aa")
                for b in [-1, 1]:
                    orb(m, a * 2.21, 0.81, b * 2.5, 0.86, 1.77, 1.77, "171828")
    for i in range(14):
        u = (i * 0.41 + t * 0.4) % 1
        orb(I, -6 + 2 * u, 3 + u * 12, -10, 1 + u * 3, 2 + u * 2, 2, "4d535e")
    box(I, 0, 5, -29, 52, 22, 1, "93b6c5")


def cam(x, h, d, a=0, z=0, tilt=0, shake=0):
    d *= 1 + 0.022 * sin(t * 3)
    mat = (
        np.array(
            [[3.14, 0, 0, 0], [0, 1.766, 0, 0], [0, 0, -1.004, -0.201], [0, 0, -1, 0]]
        )
        @ T(0, 0, -d)
        @ R(2, shake * sin(t * 36))
        @ R(0, tilt)
        @ R(1, -a)
        @ T(-x, -h, -z)
    )
    p["cam"].write(mat.T.astype("f4").tobytes())
