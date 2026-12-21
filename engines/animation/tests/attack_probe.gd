extends SceneTree

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var sword = load("res://assetforge/blade/sprite.tscn").instantiate()
    var fist = load("res://assetforge/impact/sprite.tscn").instantiate()
    root.add_child(sword)
    root.add_child(fist)
    var trail = sword.get_node("AttackFX")
    var sparks = fist.get_node("AttackFX")
    fist.frame = 9
    assert(not sparks.hit_marker())
    fist.frame = 11
    assert(sparks._hits.is_empty())
    assert(sparks.hit_marker(true))
    fist.position.x = 100
    assert(sparks._hits[0].point == Vector2(37, -3))
    sword.frame = 9
    trail._process(0.016)
    sword.frame = 11
    trail._process(0.016)
    assert(trail._history.size() == 2)
    assert(trail._history[-1].tip == Vector2(37, -3))
    sword.flip_h = true
    trail._process(0.016)
    assert(trail._history.size() == 1)
    assert(trail._history[0].tip == Vector2(-37, -3))
    sword.frame = 9
    trail._process(0.016)
    assert(trail._history.size() == 1)
    sword.frame = 13
    trail._process(0.016)
    assert(trail._history.is_empty())
    sword.frame = 9
    trail._process(0.016)
    sword.pause()
    trail._process(0.016)
    assert(trail._history.is_empty())
    # A custom replay calls sample_blade directly, without the sprite callback.
    trail.sample_blade(9, Transform2D.IDENTITY, 0.0)
    trail.sample_blade(10, Transform2D.FLIP_X, 0.016)
    assert(trail._history.size() == 1)
    assert(trail._history[0].tip == Vector2(-36, 8))
    trail.sample_blade(11, Transform2D.FLIP_X.translated(Vector2(5, 0)), 0.032)
    assert(trail._history.size() == 2)
    assert(trail._history[-1].tip == Vector2(-80, 81))
    trail.reset_trail()
    sparks._process(0.5)
    assert(sparks._hits.is_empty() and sparks._history.is_empty())
    print("Attack checks passed")
    quit()
