extends "res://stage.gd"

var hero := 82.0
var punk := 280.0
var hp := 5
var enemy_hp := 6
var jab := -1.0
var next_hit := 1.5
var hurt := 0.0
var stun := 0.0

func setup():
    for id in ["rook_idle","rook_walk","rook_jab"]:
        actor(id,0.64)
    actors.rook_jab.stop()
    pose("rook_idle", Vector2(hero,485))

func key(code):
    if code == KEY_SPACE and jab < 0 and hurt <= 0:
        jab = 0

func tick(dt,x,_y):
    stun -= dt
    hurt -= dt
    next_hit -= dt
    if stun <= 0 and punk-hero > 80:
        punk -= 64*dt
    if jab >= 0:
        var sprite = actors.rook_jab
        var frames = sprite.sprite_frames
        pose("rook_jab",Vector2(hero,485))
        var frame_id = int(jab * frames.get_animation_speed("default"))
        if frame_id >= frames.get_frame_count("default"):
            jab = -1
        else:
            if frame_id != sprite.frame:
                sprite.frame = frame_id
                if punk-hero <= 89 and sprite.get_node("AttackFX").hit_marker():
                    enemy_hp -= 1
                    stun = 0.28
                    punk = minf(punk+42,314)
                    cue("punch")
            jab += dt
    else:
        hero = clampf(hero+x*185*dt,42,punk-65)
        pose("rook_walk" if x else "rook_idle",Vector2(hero,485))
    if next_hit <= 0:
        next_hit = 1.75
        if punk-hero <= 94 and stun <= 0:
            hp -= 1
            hurt = 0.22
            hero = maxf(42,hero-52)
            cue("hurt")
    for sprite in actors.values():
        sprite.modulate = Color("ff7979") if hurt > 0 else Color.WHITE
    if hp <= 0 or enemy_hp <= 0:
        result = "K.O." if hp else "DOWN"

func _draw():
    pic("world",Vector2(380,318),Vector2(1120,662))
    for x in [hero,punk]:
        draw_set_transform(Vector2(x,482),0,Vector2(1,0.18))
        draw_circle(Vector2.ZERO,55,Color(0,0,0,0.55))
    draw_set_transform(Vector2.ZERO)
    var warn = next_hit < 0.42
    var id = "punkhit" if stun > 0 else ("punkjab" if next_hit > 1.56 else "punk")
    pic(id,Vector2(punk,409),Vector2(121 if id=="punkjab" else 89,150),true)
    if warn:
        draw_circle(Vector2(punk,310),13,Color.ORANGE_RED)
        draw_string(ThemeDB.fallback_font,Vector2(punk-3,316),"!",0,-1,19)
    hud("VOLTAGE","ROOK   %d / 5         PUNK   %d / 6" % [hp,enemy_hp],"LEFT / RIGHT   Move      SPACE   Jab")

func verify():
    key(KEY_SPACE)
    for i in 26:
        tick(1.0/60,0,0)
    if enemy_hp != 6:
        return false
    for i in 300:
        if punk-hero < 85:
            key(KEY_SPACE)
        tick(1.0/60,1,0)
        if result:
            break
    return result == "K.O."
