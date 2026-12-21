# Run through capture.py. Only raw viewport pixels travel over local loopback.
extends SceneTree

var socket := StreamPeerTCP.new()
var remaining: int
var expected: Vector2i

func _initialize():
    var args := OS.get_cmdline_user_args()
    remaining = int(args[2])
    expected = Vector2i(int(args[3]), int(args[4]))
    if socket.connect_to_host("127.0.0.1", int(args[1])) != OK:
        quit(1)
        return
    var scene = load(ProjectSettings.get_setting("application/run/main_scene"))
    if scene == null:
        quit(4)
        return
    var instance = scene.instantiate()
    root.add_child(instance)
    current_scene = instance
    RenderingServer.frame_post_draw.connect(send_frame)

func send_frame():
    if remaining <= 0:
        return
    socket.poll()
    if socket.get_status() != StreamPeerTCP.STATUS_CONNECTED:
        quit(2)
        return
    var image := root.get_texture().get_image()
    if image.get_size() != expected:
        push_error("Expected viewport %s, received %s" % [expected, image.get_size()])
        RenderingServer.frame_post_draw.disconnect(send_frame)
        quit(5)
        return
    image.convert(Image.FORMAT_RGB8)
    if socket.put_data(image.get_data()) != OK:
        quit(3)
        return
    remaining -= 1
    if remaining == 0:
        RenderingServer.frame_post_draw.disconnect(send_frame)
        quit()
