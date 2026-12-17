"""Small set dressing in world coordinates. Keep the central acting lane free."""


def panorama(g, scene, progress):
    street = scene == "street"
    distance = 36 if street else 27
    g.cam((2 * progress - 1) * (9 if street else 5), 4, distance)
    return distance


def decorate(g, scene):
    B, O, I = g.box, g.orb, g.I
    ink, cream, wood = "223447", "fff3d5", "ac6844"
    colors = ("f1ad49", "55bdad", "db5759", "85b4e5")

    def plant(x, z):
        B(I, x, 0.68, z, 1.4, 1.36, 1.4, "b95844")
        B(I, x, 1.33, z, 1.6, 0.22, 1.6, "f5a86c")
        for k in (-1, 0, 1):
            O(
                I,
                x + 0.43 * k,
                2.05 + 0.32 * (k == 0),
                z,
                0.65,
                1.94,
                0.76,
                "489873" if k else "82bc61",
                -0.54 * k,
            )

    if scene == "street":
        for s in (-1, 1):
            for z in (2, -10, -22):
                x = 14 * s
                B(I, x, 4.48, z, 0.24, 8, 0.24, ink)
                B(I, x, 1, z, 0.65, 1.04, 0.65, ink)
                B(I, x, 8.48, z, 1.4, 0.28, 1.4, ink)
                B(I, x, 7.99, z, 1, 0.7, 1, "ffe497")
                B(I, 16 * s, 2.48, z - 5, 0.64, 4, 0.64, wood)
                O(I, 16 * s, 5.48, z - 5, 4.2, 4.8, 4.2, "387459")
                O(I, 15 * s, 6.8, z - 5, 2.9, 3, 3, "689e55")
        return
    if scene == "market":
        for s in (-1, 1):
            x = s * 9
            B(I, x, 1, -3, 3, 2, 2, "24736e")
            B(I, x, 2.08, -3, 3.2, 0.16, 2.2, cream)
            for i, c in enumerate(colors):
                for z in (-3.5, -2.6):
                    a = x + i * 0.68 - 1.02
                    B(I, a, 2.69, z, 0.56, 1.06, 0.56, c)
                    B(I, a, 3.31, z, 0.32, 0.18, 0.32, ink)
                    B(I, a, 2.72, z + 0.29, 0.44, 0.34, 0.04, cream)
            for i in range(4):
                B(I, x, 0.48 + i * 0.31, 1, 2, 0.96, 1.5, "cf4941")
                B(I, x, 0.95 + i * 0.31, 1, 2.13, 0.12, 1.62, "ffd863")
        return
    if scene == "warehouse":
        for s in (-1, 1):
            x = s * 11
            for k in (-1, 0, 1):
                B(I, x + 1.6 * k, 0.22, -1, 0.42, 0.44, 3, wood)
            for j in range(5):
                B(I, x, 0.54, -2.2 + j * 0.6, 4, 0.2, 0.48, "dda76b")
            for dx, y in ((-1, 1.54), (1, 1.54), (0, 3.34)):
                B(I, x + dx, y, -1, 1.94, 1.8, 2, "c28c52")
                B(I, x + dx, y, -1, 0.34, 1.82, 2.03, cream)
        return
    if scene == "school":
        plant(-7, -2)
        B(I, 8, 4.4, -4, 4.8, 3.3, 0.2, wood)
        for i, c in enumerate(colors):
            x = 6.38 + i * 1.08
            B(I, x, 4.55, -3.86, 0.88, 1.42, 0.06, c, 0.07 * (-1) ** i)
            O(I, x, 5.1, -3.79, 0.15, 0.15, 0.12, ink)
            for y in (4.6, 4.3):
                B(I, x, y, -3.81, 0.58, 0.06, 0.03, cream)
        return

    plant(-7, -2)
    x, z = 7.8, -2
    B(I, x, 1.1, z, 3.2, 2.2, 2, wood)
    B(I, x, 2.3, z, 3.4, 0.2, 2.2, cream)
    if scene == "bedroom":
        fur = "c38755"
        O(I, x, 3.04, z, 1.44, 1.38, 1.1, fur)
        O(I, x, 4, z, 1.64, 1.46, 1.24, fur)
        for s in (-1, 1):
            O(I, x + s * 0.62, 4.56, z, 0.6, 0.6, 0.43, fur)
            O(I, x + s * 0.62, 4.56, z + 0.17, 0.36, 0.36, 0.18, "f6bb99")
            O(I, x + s * 0.32, 4.1, z + 0.56, 0.16, 0.2, 0.13, ink)
            O(I, x + s * 0.57, 2.75, z + 0.37, 0.7, 0.7, 0.74, fur)
        O(I, x, 3.8, z + 0.57, 0.8, 0.5, 0.32, cream)
        O(I, x, 3.92, z + 0.74, 0.24, 0.17, 0.1, ink)
    elif scene == "kitchen":
        O(I, x, 2.6, z, 2.36, 0.48, 1.75, "59b2bd")
        for i, c in enumerate(("ed5542", "98c84d", "ffa237")):
            a = x + 0.67 * (i - 1)
            O(I, a, 3, z, 0.7, 0.72, 0.72, c)
            B(I, a, 3.4, z, 0.08, 0.22, 0.08, wood, 0.24)
    elif scene == "bathroom":
        for i, c in enumerate(colors):
            B(I, x, 2.56 + i * 0.32, z, 2.3, 0.32, 1.56, c)
            B(I, x + 0.72, 2.56 + i * 0.32, z + 0.79, 0.14, 0.32, 0.04, cream)
    else:
        for i, c in enumerate(colors):
            B(I, x, 2.54 + i * 0.28, z, 1.92, 0.28, 1.28, c)
            B(I, x, 2.54 + i * 0.28, z + 0.64, 1.76, 0.16, 0.03, cream)
