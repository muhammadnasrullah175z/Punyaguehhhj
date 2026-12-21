"""Helper animasi yang kompatibel dengan action berlapis (Blender 5.x)."""
def fcurves(obj):
    ad = obj.animation_data
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags: out += list(cb.fcurves)
    return out

def set_interp(obj, data_path, interp='CONSTANT'):
    for fc in fcurves(obj):
        if fc.data_path == data_path:
            for kp in fc.keyframe_points: kp.interpolation = interp
