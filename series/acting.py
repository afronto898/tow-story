"""Frame-level speech envelope and reaction poses."""


def lips(audio, rate, fps):
    import numpy as np

    boundaries = np.arange(0, len(audio), rate / fps).astype(int)
    if not len(boundaries):
        return []
    rms = np.sqrt(
        np.add.reduceat(np.square(audio.astype(float)), boundaries)
        / np.diff(np.r_[boundaries, len(audio)])
    )
    reference = max(0.025, np.percentile(rms, 90))
    return np.digitize(rms / reference, [0.095, 0.69]).tolist()


def reaction(text):
    for needles, pose in [
        (("วิ่ง", "หนี"), "run"),
        (("โทร", "สาย", "มือถือ"), "cell"),
        (("ช่วย", "กลัว"), "shield"),
        (("มานี่", "ตามมา"), "beckon"),
        (("เปิด", "หยิบ", "จับ", "ปิด"), "reach"),
        (("ดู", "ชี้"), "point"),
    ]:
        if any(word in text for word in needles):
            return pose
    return ""


def emotion(text):
    for word, face in [
        ("กลัว", "terror"),
        ("ช่วย", "cry"),
        ("หนี", "scream"),
        ("ดีใจ", "happy"),
        ("!", "shock"),
        ("?", "sus"),
    ]:
        if word in text:
            return face
    return "worried"
