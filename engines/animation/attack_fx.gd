## AssetForge attack effects. Generated scenes attach this to an AnimatedSprite2D.
## All stored positions are in world space. Only a confirmed hit creates sparks.
extends Node2D

@export var blade: Dictionary = {}
@export var trail_color := Color("48f5ff")
@export_range(0.01, 0.3) var lifetime := 5.0 / 60.0
@export_range(0.01, 1.0) var blade_fraction := 0.282
@export_range(1.0, 512.0) var radius := 72.0

var _clock := 0.0
var _history: Array[Dictionary] = []
var _hits: Array[Dictionary] = []
var _last_frame := -1
var _last_flip_v := false
var _last_orientation := 1.0

func _ready() -> void:
    var sprite := get_parent() as AnimatedSprite2D
    if sprite:
        sprite.animation_looped.connect(reset_trail)
        sprite.animation_changed.connect(reset_trail)

func reset_trail() -> void:
    _history.clear()
    _last_frame = -1
    queue_redraw()

## Convert top-left packed cell coordinates into world coordinates.
static func cell_transform(sprite: AnimatedSprite2D) -> Transform2D:
    var texture := sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
    var size := texture.get_size()
    var origin := sprite.offset - (size * 0.5 if sprite.centered else Vector2.ZERO)
    var axes := Vector2(-1 if sprite.flip_h else 1, -1 if sprite.flip_v else 1)
    origin += size * (Vector2.ONE - axes) * 0.5
    return sprite.global_transform * Transform2D(Vector2.RIGHT * axes.x, Vector2.DOWN * axes.y, origin)

## Call once per confirmed contact, even if the actor subsequently moves.
func hit(world_point: Vector2, heavy := false, color := Color("ffe24c")) -> void:
    _hits.append({"point": world_point, "heavy": heavy, "color": color, "time": _clock})
    queue_redraw()

func hit_marker(heavy := false, color := Color("ffe24c")) -> bool:
    var sprite := get_parent() as AnimatedSprite2D
    if not sprite or sprite.animation != &"default":
        return false
    for event in sprite.get_meta("motion", {}).get("events", []):
        if event.kind == "impact" and event.frame <= sprite.frame and sprite.frame <= event.end:
            hit(cell_transform(sprite) * Vector2(event.x, event.y), heavy, color)
            return true
    return false

func _process(delta: float) -> void:
    _clock += delta
    var redraw := not _hits.is_empty() or not _history.is_empty()
    while not _hits.is_empty() and _clock - _hits[0].time >= 0.38:
        _hits.pop_front()
    var sprite := get_parent() as AnimatedSprite2D
    if not blade.is_empty() and sprite:
        if sprite.animation != &"default" or not sprite.is_visible_in_tree() or not sprite.is_playing():
            if not _history.is_empty():
                reset_trail()
        else:
            # Flipping both axes preserves the determinant.
            if sprite.flip_v != _last_flip_v:
                reset_trail()
            _last_flip_v = sprite.flip_v
            sample_blade(sprite.frame, cell_transform(sprite), _clock)
    if redraw:
        queue_redraw()

## For custom renderers, sample once per simulation tick, then draw in _draw().
func sample_blade(index: int, cell_to_world: Transform2D, now: float) -> void:
    if not blade.has(str(index)):
        if not _history.is_empty():
            reset_trail()
        return
    var orientation := signf(cell_to_world.determinant())
    if orientation != _last_orientation or index < _last_frame or (not _history.is_empty() and now < _history[-1].time):
        reset_trail()
    _last_orientation = orientation
    # A skipped unmarked pose separates two swings.
    for skipped in range(_last_frame + 1, index):
        if _last_frame >= 0 and not blade.has(str(skipped)):
            reset_trail()
            break
    _last_frame = index
    var points: Array = blade[str(index)]
    var tip := cell_to_world * Vector2(points[0], points[1])
    var base := cell_to_world * Vector2(points[2], points[3])
    if not _history.is_empty() and now == _history[-1].time:
        _history.pop_back()
    _history.append({"time": now, "tip": tip, "base": base})
    while _history.size() > 1 and now - _history[0].time > lifetime + 0.000001:
        _history.pop_front()

func draw_trail(canvas: CanvasItem, world_to_canvas: Transform2D, now: float, fade := 1.0) -> void:
    for j in range(1, _history.size()):
        var a := _history[j - 1]
        var b := _history[j]
        var strength := clampf(1.0 - (now - b.time) / lifetime, 0.0, 1.0)
        if strength <= 0 or a.tip.distance_to(b.tip) < 0.5:
            continue
        var start: Vector2 = a.tip - a.base
        var finish: Vector2 = b.tip - b.base
        var previous := maxf(0, 1.0 - (now - a.time) / lifetime)
        for band in 7:
            var path := PackedVector2Array()
            for k in 9:
                var u := k / 8.0
                var hand: Vector2 = a.base.lerp(b.base, u)
                var angle := lerp_angle(start.angle(), finish.angle(), u)
                var length := lerpf(start.length(), finish.length(), u)
                var inset := blade_fraction * band / 6.0 * lerpf(previous, strength, u)
                path.append(world_to_canvas * (hand + Vector2.from_angle(angle) * length * (1.0 - inset)))
            var tint := Color.WHITE if band == 0 else trail_color
            tint.a *= fade * strength * (0.92 if band == 0 else 0.79 - 0.109 * band)
            canvas.draw_polyline(path, tint, 1.6 if band == 0 else 4.0, true)

static func draw_impact(canvas: CanvasItem, point: Vector2, age: float, color: Color, size: float, heavy := false) -> void:
    var t := age / 0.375
    if t < 0 or t >= 1 or size <= 0:
        return
    var white := Color.WHITE
    if t < 0.65:
        for j in 7:
            canvas.draw_circle(point, size * 0.72 * (1-t) * (1-j*0.14), Color(color, 0.09))
        canvas.draw_arc(point, size*0.64*sqrt(t)+2, 0, TAU, 48, Color(color, 1-t/0.65), 3, true)
    for j in 16:
        var direction := Vector2.from_angle(2.4*j)
        var p := point + direction*size*sqrt(t)*(0.55+0.15*(j%5)) + Vector2.DOWN*size*0.35*t*t
        canvas.draw_line(p, p+direction*size*0.22*(1-t), Color(white if j%3==0 else color, 1-t), 2+j%4)
    var r := size*0.69*(1-t/0.32)
    if r >= 0.75:
        var star := PackedVector2Array()
        for j in 8:
            var ray := Vector2.from_angle(j*PI/4) * (0.28 if j%2 else 1.0)
            star.append(point + ray*Vector2(0.73, 1)*r)
        canvas.draw_colored_polygon(star, white)
    if heavy and age < 0.11:
        for j in 5:
            var v := Vector2.from_angle(TAU*j/5+0.2)
            var tip := point + v*size*(0.26+age*2.95)
            var mid := point + size*(v*(0.13+age*1.59)+v.orthogonal()*sin(j*31+age*48)*0.17)
            canvas.draw_polyline(PackedVector2Array([point,mid,tip]), Color("48f5ff",1-age/0.11),3)

func _draw() -> void:
    if is_zero_approx(global_transform.determinant()):
        return
    # Undo the actor transform while retaining the camera's canvas transform.
    draw_set_transform_matrix(global_transform.affine_inverse())
    draw_trail(self, Transform2D.IDENTITY, _clock)
    for effect in _hits:
        draw_impact(self, effect.point, _clock-effect.time, effect.color, radius*(1.5 if effect.heavy else 1.0), effect.heavy)
    draw_set_transform_matrix(Transform2D.IDENTITY)
