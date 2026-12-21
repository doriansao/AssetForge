## Sample a periodic contact track in unscaled atlas pixels.
## Returns Vector3(frame index, horizontal offset, vertical offset).
extends RefCounted

static func sample(curve: Dictionary, travel: float) -> Vector3:
    var centers: Array = curve.distance
    var stride: float = curve.stride
    assert(stride > 0 and not centers.is_empty())
    var start: float = (centers[0] + centers[-1] - stride) * 0.5
    var position := start + fposmod(travel - start, stride)
    var i := 0
    while i + 1 < centers.size() and position >= (centers[i] + centers[i + 1]) * 0.5:
        i += 1
    var x: float = curve.x[i]
    if curve.planted[i]:
        x += centers[i] - position
    return Vector3(i, x, curve.y[i])
