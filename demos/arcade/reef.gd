extends "res://stage.gd"

const ORIGIN := Vector2(30,193)
const SIDE := 6
var cells := []
var selected := -1
var score := 0
var moves := 16
var rng := RandomNumberGenerator.new()

func setup():
    rng.seed = 431
    shuffle()

func shuffle():
    cells.clear()
    for y in SIDE:
        for x in SIDE:
            var v = rng.randi_range(0,5)
            while (x>=2 and v==cells[-1] and v==cells[-2]) or (y>=2 and v==cells[-SIDE] and v==cells[-2*SIDE]):
                v = (v+1)%6
            cells.append(v)
    if not has_move():
        shuffle()

func matches():
    var found = {}
    for i in cells.size():
        for step in [1,SIDE]:
            if (step==1 and i%SIDE>=SIDE-2) or i+2*step>=cells.size():
                continue
            if cells[i]==cells[i+step] and cells[i]==cells[i+step*2]:
                for j in 3:
                    found[i+j*step] = true
    return found

func swap(a,b):
    var v = cells[a]
    cells[a] = cells[b]
    cells[b] = v

func has_move():
    for i in cells.size():
        for step in [1,SIDE]:
            if (step==1 and i%SIDE==SIDE-1) or i+step>=cells.size():
                continue
            swap(i,i+step)
            var possible = not matches().is_empty()
            swap(i,i+step)
            if possible:
                return true
    return false

func click(point):
    var pos = ((point-ORIGIN)/50).floor()
    if not Rect2(0,0,SIDE,SIDE).has_point(pos):
        return
    var index = int(pos.y*SIDE+pos.x)
    if selected < 0 or abs(index-selected) not in [1,SIDE] or (abs(index-selected)==1 and maxi(index,selected)%SIDE==0):
        selected = index
        cue("select")
        return
    swap(selected,index)
    var found = matches()
    if found.is_empty():
        swap(selected,index)
        cue("swap")
    else:
        moves -= 1
        cue("pop")
        while not found.is_empty():
            score += found.size()
            for x in SIDE:
                var write = x+SIDE*(SIDE-1)
                for i in range(write,-1,-SIDE):
                    if i not in found:
                        cells[write] = cells[i]
                        write -= SIDE
                while write >= 0:
                    cells[write] = rng.randi_range(0,5)
                    write -= SIDE
            found = matches()
        if score >= 60 or moves == 0:
            result = "TREASURE" if score >= 60 else "OUT OF MOVES"
        elif not has_move():
            shuffle()
    selected = -1

func center(i):
    return ORIGIN+Vector2(i%SIDE,floor(i/float(SIDE)))*50+Vector2(25,25)

func _draw():
    pic("world",Vector2(180,320),Vector2(1080,640))
    pic("mascot",Vector2(180,134),Vector2(94,94))
    draw_rect(Rect2(23,186,314,314),INK)
    for i in cells.size():
        var p = center(i)
        draw_rect(Rect2(p-Vector2(24,24),Vector2(48,48)),GOLD if selected==i else Color("155071"))
        pic("g%d"%cells[i],p,Vector2(41,41))
    hud("REEF","PEARLS   %d / 60      MOVES   %d" % [score,moves],"CLICK   Swap neighbors to match three")

func verify():
    if matches() or not has_move():
        return false
    for turn in 16:
        var before = moves
        for i in cells.size():
            for step in [1,SIDE]:
                selected = -1
                click(center(i))
                click(center(i+step))
                if moves < before:
                    break
            if moves < before:
                break
        if matches() or moves != before-1:
            return false
        if result:
            break
    return score >= 3 and not result.is_empty()
