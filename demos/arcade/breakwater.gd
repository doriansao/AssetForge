extends "res://stage.gd"

var pilot := Vector2(180,510)
var foes := [Vector2(180,115), Vector2(69,195), Vector2(290,195)]
var shots := []
var bullets := []
var score := 0
var lives := 3
var reload := 0.0
var volley := 1.5
var bank := 4
var shield := 0.0

func tick(dt,x,y):
    pilot = (pilot + Vector2(x,y).limit_length() * 215 * dt).clamp(Vector2(32,300), Vector2(328,540))
    bank = 4 + int(x * 4)
    reload -= dt
    volley -= dt
    shield -= dt
    if reload <= 0:
        shots.append(pilot - Vector2(0,30))
        reload = 0.21
        cue("shot")
    for i in range(foes.size()):
        var foe = foes[i]
        foe.y += dt * 60
        if volley <= 0:
            bullets.append(foe)
        var respawn = foe.y > 593
        if foe.distance_to(pilot) < 34:
            damage()
            respawn = true
        for j in range(shots.size()-1,-1,-1):
            if shots[j].distance_to(foe) < 20:
                shots.remove_at(j)
                score += 1
                cue("blast")
                respawn = true
                break
        if respawn:
            foe = Vector2(40 + (i * 107 + score * 47 + int(elapsed)*17) % 280,61)
        foes[i] = foe
    if volley <= 0:
        volley = 1.4
    for i in range(shots.size()-1,-1,-1):
        shots[i].y -= 420*dt
        if shots[i].y < 55:
            shots.remove_at(i)
    for i in range(bullets.size()-1,-1,-1):
        bullets[i].y += 155*dt
        if bullets[i].distance_to(pilot) < 13:
            damage()
            bullets.remove_at(i)
        elif bullets[i].y > 590:
            bullets.remove_at(i)
    if lives <= 0:
        result = "DOWN"
    elif score >= 12:
        result = "SKY CLEAR"

func damage():
    if shield <= 0:
        lives -= 1
        shield = 1.5
        cue("blast")

func jet(id,point,cell,index,size):
    var origin = Vector2(index%5, floor(index/5.0))*cell
    draw_texture_rect_region(tex(id),Rect2(point-Vector2.ONE*size/2,Vector2.ONE*size),Rect2(origin,Vector2.ONE*cell))

func _draw():
    draw_rect(Rect2(0,0,360,640),Color("074477"))
    for i in 110:
        var point = Vector2((i*157)%360, fmod(i*71+elapsed*98,640))
        draw_line(point,point+Vector2(2+i%12,0),Color("2585a1"),2)
    for foe in foes:
        jet("wasp",foe,62,4,50)
    for p in shots:
        draw_line(p,p+Vector2(0,13),ICE,4)
    for p in bullets:
        draw_circle(p,6,Color.ORANGE_RED)
        draw_circle(p,3,GOLD)
    jet("falcon",pilot,80,bank,69)
    if shield > 0:
        draw_arc(pilot,37,0,TAU,40,ICE,2)
    hud("BREAKWATER","KILLS  %02d / 12       HULL  %d" % [score,lives],"ARROWS   Fly     /     Auto fire")

func verify():
    for i in 58:
        tick(1.0/60,0,0)
    if score != 1:
        return false
    bullets = [pilot,pilot]
    tick(0,0,0)
    if lives != 2:
        return false
    score = 11
    shots = [foes[0]]
    tick(0,0,0)
    return result == "SKY CLEAR"
