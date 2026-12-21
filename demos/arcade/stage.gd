extends Node2D

const INK := Color("09102a")
const GOLD := Color("ffda68")
const ICE := Color("65fce7")
var elapsed := 0.0
var result := ""
var started := false
var music := AudioStreamPlayer.new()
var sound := AudioStreamPlayer.new()
var actors := {}
var textures := {}

func _ready():
    add_child(music)
    add_child(sound)
    music.stream = load("res://audio/theme.wav")
    music.volume_db = -10
    music.finished.connect(music.play)
    sound.max_polyphony = 4
    sound.volume_db = -6
    setup()
    if "--test" in OS.get_cmdline_user_args():
        started = true
        var passed = verify()
        started = false
        await get_tree().process_frame
        if passed:
            print("ARCADE PASS")
            get_tree().quit()
        else:
            get_tree().quit(1)
    elif "--preview" in OS.get_cmdline_user_args():
        await RenderingServer.frame_post_draw
        if get_viewport().get_texture().get_image().save_png("res://preview.png") == OK:
            print("ARCADE PASS")
        get_tree().quit()

func _unhandled_input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_R:
            get_tree().reload_current_scene()
        elif event.keycode == KEY_SPACE and not started:
            begin()
        elif started and not result:
            key(event.keycode)
    if event is InputEventMouseButton and event.pressed and not result:
        if not started:
            begin()
        click(event.position)

func begin():
    started = true
    music.play()

func _physics_process(dt):
    if started and not result:
        elapsed += dt
        tick(dt, Input.get_axis("ui_left", "ui_right"), Input.get_axis("ui_up", "ui_down"))
        queue_redraw()

func cue(id):
    sound.stream = load("res://audio/" + id + ".wav")
    if "--test" not in OS.get_cmdline_user_args():
        sound.play()

func actor(id, size):
    var sprite = load("res://assetforge/" + id + "/sprite.tscn").instantiate()
    add_child(sprite)
    sprite.scale = Vector2.ONE * size
    sprite.visible = false
    actors[id] = sprite

func pose(id, point, left=false):
    for name in actors:
        var sprite = actors[name]
        sprite.visible = name == id
        if sprite.visible:
            sprite.position = point
            sprite.scale.x = abs(sprite.scale.x) * (-1 if left else 1)

func tex(id):
    if not textures.has(id):
        textures[id] = load("res://" + id + ".png")
    return textures[id]

func pic(id, center, size, flip=false):
    var rect = Rect2(center - size * 0.5, size)
    if flip:
        rect.size.x *= -1
    draw_texture_rect(tex(id), rect, false)

func text_at(msg, y, size=15, color=Color.WHITE):
    draw_string(ThemeDB.fallback_font, Vector2(0,y), msg, HORIZONTAL_ALIGNMENT_CENTER,360,size,color)

func hud(title, status, help):
    draw_rect(Rect2(0,0,360,75), INK)
    draw_rect(Rect2(0,74,360,2),ICE)
    text_at(title,31,22,ICE)
    text_at(status,59,15,GOLD)
    draw_rect(Rect2(0,580,360,60), INK)
    text_at(help,604,14)
    text_at(result + "   /   R TO RETRY" if result else ("R   RESTART" if started else "SPACE   START"),627,13,GOLD)

func setup(): pass
func key(_code): pass
func click(_point): pass
func tick(_dt,_x,_y): pass
func verify(): return false
