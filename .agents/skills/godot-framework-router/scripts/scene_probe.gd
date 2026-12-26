extends SceneTree

# Test harness only: run outside production scenes via Godot's --script.
func _initialize() -> void:
	probe.call_deferred()

func probe() -> void:
	var args := OS.get_cmdline_user_args()
	var path := args[0] if not args.is_empty() else ""
	if path.is_empty():
		path = ProjectSettings.get_setting("application/run/main_scene", "")
	if path.is_empty() or change_scene_to_file(path) != OK:
		push_error("Cannot enter target scene: " + path)
		quit(1)
		return
	await scene_changed
	for frame in range(5):
		await process_frame
	await physics_frame
	if not is_instance_valid(current_scene) or not current_scene.is_inside_tree():
		push_error("No live scene after startup")
		quit(1)
		return
	print("Scene: ", path, " -> ", current_scene.scene_file_path)
	print("FRAMEWORK_SCENE_OK")
	quit(0)
