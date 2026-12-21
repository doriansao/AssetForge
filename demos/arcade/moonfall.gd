extends "res://stage.gd"

const LEDGES := [Rect2(0,535,360,50),Rect2(178,427,175,35),Rect2(7,321,152,30),Rect2(177,215,183,37)]
var foot := Vector2(66,535)
var speed := 0.0
var grounded := true
var unlocked := false
var left := false

func setup():
    actor("fox_run",0.28)

func key(code):
    if grounded and code in [KEY_UP,KEY_SPACE]:
        grounded = false
        speed = -515
        cue("jump")

func tick(dt,x,_y):
    if x:
        left = x < 0
    foot.x = clampf(foot.x+x*189*dt,20,340)
    var prev = foot.y
    speed += 960*dt
    foot.y += speed*dt
    grounded = false
    for floor_rect in LEDGES:
        if prev <= floor_rect.position.y and foot.y >= floor_rect.position.y and foot.x >= floor_rect.position.x and foot.x <= floor_rect.end.x:
            foot.y = floor_rect.position.y
            speed = 0
            grounded = true
            break
    if not unlocked and (foot-Vector2(0,31)).distance_to(Vector2(80,284)) < 34:
        unlocked = true
        cue("gem")
    if unlocked and foot.distance_to(Vector2(280,215)) < 28 and grounded:
        result = "GATE OPEN"
        cue("unlock")
    pose("fox_run" if grounded and x else "",foot,left)

func _draw():
    pic("world",Vector2(180,320),Vector2(1080,640))
    for row in 8:
        for col in 5:
            var x = 192 + col*40 - (row%2)*14
            draw_rect(Rect2(x,71+row*18,40,19),INK)
            draw_rect(Rect2(x+2,73+row*18,37,15),Color("173453") if (col+row)%3 else Color("1c4060"))
            draw_line(Vector2(x+2,73+row*18),Vector2(x+38,73+row*18),Color("316081"),2)
    pic("gate",Vector2(280,144),Vector2(112,143))
    if not unlocked:
        pic("lock",Vector2(280,160),Vector2(36,36))
        pic("key",Vector2(80,284+sin(elapsed*4)*4),Vector2(36,36))
    for rect in LEDGES:
        draw_texture_rect(tex("rock"),rect,false)
    if not actors.fox_run.visible:
        pic("hero" if grounded else "leap",foot-Vector2(0,31),Vector2(55,63),left)
    hud("MOONFALL","REACH THE GATE" if unlocked else "FIND THE GOLDEN KEY","LEFT / RIGHT   Run      SPACE   Jump")

func verify():
    for direction in [1,-1,1]:
        key(KEY_SPACE)
        var goal = [245,80,280][[535,427,321].find(int(foot.y))]
        for i in 55:
            tick(1.0/60,direction if abs(foot.x-goal)>2 else 0,0)
            if grounded:
                break
    for i in 16:
        tick(1.0/60,1,0)
    return unlocked and result == "GATE OPEN"
