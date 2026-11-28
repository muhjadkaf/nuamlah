extends Node3D
## LOKAL Scent Theater — viewer native Android (Godot 4).
## Menampilkan teater 3D dan mengikuti bus kontrol yang sama dengan versi web.
## Tidak ada pembayaran, auto-DM, atau integrasi TikTok API.

@export var base_url: String = "https://scent.lokal.or.id"
@export var channel: String = "live"
@export var poll_interval: float = 0.35
@export var auto_interval: float = 9.0

const SEQUENCE := ["boot", "scan", "mix", "analyze", "result"]

var CAMERA_GOALS := {
	"boot": {"pos": Vector3(0, 2.2, 6.2), "target": Vector3(0, 1.4, 0), "fov": 38.0},
	"scan": {"pos": Vector3(0, 2.0, 5.2), "target": Vector3(0, 1.1, 0.6), "fov": 40.0},
	"mix": {"pos": Vector3(0, 2.6, 4.4), "target": Vector3(0, 1.7, 0), "fov": 36.0},
	"analyze": {"pos": Vector3(-1.4, 2.2, 4.6), "target": Vector3(0, 1.4, 0), "fov": 38.0},
	"result": {"pos": Vector3(1.2, 2.1, 4.6), "target": Vector3(0.6, 1.5, 0), "fov": 38.0},
	"premium": {"pos": Vector3(2.2, 2.6, 4.0), "target": Vector3(0.4, 1.7, 0), "fov": 34.0},
}

var COIN_TIERS := [
	{"coins": 1, "title": "BOTOL SPRAY", "detail": "1 botol parfum spray · merk @username", "scene": "boot"},
	{"coins": 2, "title": "LOGO DALAM BOTOL", "detail": "Foto @username jadi logo di dalam botol", "scene": "scan"},
	{"coins": 5, "title": "PILIH BENTUK BOTOL", "detail": "Dilayani pilih bentuk · puluhan varian", "scene": "scan"},
	{"coins": 10, "title": "KOSTUM CUSTOM", "detail": "100 tipe botol · logo + nama custom", "scene": "premium"},
	{"coins": 20, "title": "AROMA KHUSUS", "detail": "Konsultasi & racikan dari katalog + robot", "scene": "analyze"},
]

var cursor: int = 0
var polling: bool = false
var recommending: bool = false
var scene_name: String = "boot"
var scene_time: float = 0.0
var status_text: String = "idle"
var auto: bool = true
var auto_index: int = 0
var poll_timer: float = 0.0
var publish_timer: float = 0.0
var auto_timer: float = 0.0
var premium_pulse: float = 0.0

var camera: Camera3D
var look_target: Vector3 = Vector3.ZERO
var goal_pos: Vector3 = Vector3.ZERO
var goal_target: Vector3 = Vector3.ZERO
var goal_fov: float = 38.0

var hero: Node3D
var bottle_body: MeshInstance3D
var liquid: MeshInstance3D
var aroma: Node3D
var coin_board: Node3D
var coin_label: Label3D
var candidates: Node3D
var mixer: Node3D
var mixer_ring: MeshInstance3D
var monitor: Node3D
var monitor_label: Label3D
var quote_panel: Node3D
var quote_label: Label3D
var drop_data: Array = []

var poll_http: HTTPRequest
var rec_http: HTTPRequest
var pub_http: HTTPRequest


func _ready() -> void:
	randomize()
	_build_world()
	_build_http()
	_set_scene("boot")


func _material(color: Color, metallic: float, roughness: float, alpha: float = 1.0, emission: Color = Color.BLACK) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color.r, color.g, color.b, alpha)
	mat.metallic = metallic
	mat.roughness = roughness
	mat.emission = emission
	mat.emission_energy = 1.0
	if alpha < 1.0:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return mat


func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	item.mesh = mesh
	item.material_override = mat
	item.position = pos
	item.cast_shadow = true
	item.receive_shadow = true
	parent.add_child(item)
	return item


func _cylinder(parent: Node3D, top: float, bottom: float, height: float, pos: Vector3, mat: Material) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = height
	mesh.radial_segments = 32
	item.mesh = mesh
	item.material_override = mat
	item.position = pos
	item.cast_shadow = true
	parent.add_child(item)
	return item


func _sphere(parent: Node3D, radius: float, pos: Vector3, mat: Material) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.radial_segments = 8
	mesh.rings = 6
	item.mesh = mesh
	item.material_override = mat
	item.position = pos
	parent.add_child(item)
	return item


func _plane(parent: Node3D, size: Vector2, pos: Vector3, mat: Material) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	var mesh := PlaneMesh.new()
	mesh.size = size
	item.mesh = mesh
	item.material_override = mat
	item.position = pos
	item.receive_shadow = true
	parent.add_child(item)
	return item


func _label(parent: Node3D, text: String, pos: Vector3, size: int, color: Color, pixel_size: float = 0.0022) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.position = pos
	label.font_size = size
	label.pixel_size = pixel_size
	label.modulate = color
	label.outline_size = 4
	label.outline_modulate = Color(0, 0, 0, 0.85)
	label.billboard = BaseMaterial3D.BILLBOARD_DISABLED
	parent.add_child(label)
	return label


func _build_world() -> void:
	var world_env := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.027, 0.047, 0.063)
	env.ambient_light_color = Color(0.38, 0.48, 0.52)
	env.ambient_light_energy = 0.6
	env.fog_enabled = true
	env.fog_color = Color(0.027, 0.047, 0.063)
	env.fog_density = 0.03
	world_env.environment = env
	add_child(world_env)

	camera = Camera3D.new()
	camera.fov = 38.0
	camera.current = true
	add_child(camera)

	var ambient := DirectionalLight3D.new()
	ambient.light_color = Color(0.62, 0.78, 0.85)
	ambient.light_energy = 0.7
	ambient.rotation_degrees = Vector3(-35, 25, 0)
	ambient.shadow_enabled = true
	add_child(ambient)

	var key := SpotLight3D.new()
	key.light_color = Color(1.0, 0.84, 0.64)
	key.light_energy = 14.0
	key.spot_range = 16.0
	key.spot_angle = 0.58
	key.spot_attenuation = 0.85
	key.shadow_enabled = true
	key.position = Vector3(2.6, 5.2, 3.4)
	add_child(key)
	key.look_at(Vector3(0, 1.3, 0))

	var fill := OmniLight3D.new()
	fill.light_color = Color(0.31, 0.66, 0.78)
	fill.light_energy = 4.0
	fill.omni_range = 12.0
	fill.position = Vector3(-3.2, 2.4, 2.2)
	add_child(fill)

	var brass := _material(Color(0.486, 0.376, 0.208), 0.92, 0.28)
	var dark := _material(Color(0.055, 0.085, 0.105), 0.2, 0.8)
	var floor_mat := _material(Color(0.22, 0.26, 0.27), 0.05, 0.95)

	var floor := _plane(self, Vector2(18, 18), Vector3(0, 0, 0), floor_mat)
	floor.rotation.x = -PI / 2.0
	_plane(self, Vector2(18, 7), Vector3(0, 3, -4.2), _material(Color(0.05, 0.09, 0.11), 0.05, 0.92))

	var plinth := _cylinder(self, 0.88, 0.98, 0.9, Vector3(0, 0.45, 0), dark)
	plinth.receive_shadow = true
	_cylinder(self, 1.08, 1.04, 0.16, Vector3(0, 0.98, 0), _material(Color(0.15, 0.2, 0.23), 0.75, 0.28))
	var ring_mesh := TorusMesh.new()
	ring_mesh.inner_radius = 1.0
	ring_mesh.outer_radius = 1.02
	ring_mesh.rings = 8
	ring_mesh.segments = 64
	var ring := MeshInstance3D.new()
	ring.mesh = ring_mesh
	ring.material_override = _material(Color(0.85, 0.66, 0.37), 0.6, 0.25, 1.0, Color(0.2, 0.12, 0.03))
	ring.rotation.x = PI / 2.0
	ring.position = Vector3(0, 1.065, 0)
	add_child(ring)

	# Plakat identitas.
	var plaque := _box(self, Vector3(3.5, 0.875, 0.04), Vector3(0, 2.85, -4.08), dark)
	_label(plaque, "LOKAL\nATELIER AROMA", Vector3(0, 0, 0.03), 44, Color(0.91, 0.79, 0.54))

	# Papan paket koin (fisik, mengikuti adegan boot/scan).
	coin_board = Node3D.new()
	coin_board.position = Vector3(-3.15, 1.95, 0.6)
	coin_board.rotation.y = 0.42
	add_child(coin_board)
	_box(coin_board, Vector3(2.35, 1.8, 0.07), Vector3.ZERO, brass)
	_plane(coin_board, Vector2(2.23, 1.68), Vector3(0, 0, 0.041), _material(Color(0.04, 0.07, 0.09), 0.1, 0.9))
	var rows := "PAKET KOIN LOKAL\n\n"
	for tier in COIN_TIERS:
		rows += "%d KOIN  ·  %s\n        %s\n" % [tier["coins"], tier["title"], tier["detail"]]
	rows += "\nSimulasi LIVE · bukan pembayaran · harga via DM"
	coin_label = _label(coin_board, rows, Vector3(0, 0, 0.05), 30, Color(0.91, 0.95, 0.95), 0.0019)

	# Botol hero.
	hero = Node3D.new()
	hero.position = Vector3(0, 1.06, 0)
	add_child(hero)
	var glass := _material(Color(0.62, 0.84, 0.89), 0.18, 0.16, 0.72, Color(0.02, 0.04, 0.05))
	bottle_body = _box(hero, Vector3(0.62, 0.95, 0.34), Vector3.ZERO, glass)
	var liquid_mat := _material(Color(0.08, 0.34, 0.42), 0.08, 0.22, 0.94, Color(0.02, 0.12, 0.16))
	liquid = _box(hero, Vector3(0.54, 0.68, 0.26), Vector3(0, -0.24, 0), liquid_mat)
	_cylinder(hero, 0.09, 0.115, 0.17, Vector3(0, 0.56, 0), glass)
	_cylinder(hero, 0.125, 0.125, 0.055, Vector3(0, 0.66, 0), brass)
	_cylinder(hero, 0.155, 0.155, 0.22, Vector3(0, 0.8, 0), _material(Color(0.1, 0.13, 0.15), 0.9, 0.22))

	# Aroma (partikel sederhana, aman di GPU HP).
	aroma = Node3D.new()
	add_child(aroma)
	var aroma_mat := _material(Color(0.54, 0.87, 0.93), 0.0, 1.0, 0.55, Color(0.12, 0.3, 0.35))
	for i in 24:
		var angle := randf() * PI * 2.0
		var radius := 0.65 + randf() * 0.85
		_sphere(aroma, 0.018, Vector3(cos(angle) * radius, 1.1 + randf() * 2.1, sin(angle) * radius), aroma_mat)

	# Tiga kandidat botol untuk babak scan.
	candidates = Node3D.new()
	candidates.visible = false
	add_child(candidates)
	for i in 3:
		var x := -1.85 + i * 1.85
		_cylinder(candidates, 0.42, 0.46, 0.16, Vector3(x, 0.42, 1.35), _material(Color(0.1, 0.15, 0.17), 0.7, 0.35))
		var mini := Node3D.new()
		mini.position = Vector3(x, 0.62, 1.35)
		mini.scale = Vector3.ONE * 0.62
		candidates.add_child(mini)
		_box(mini, Vector3(0.62, 0.95, 0.34), Vector3.ZERO, glass)
		_box(mini, Vector3(0.54, 0.5, 0.26), Vector3(0, -0.2, 0), liquid_mat)
		_cylinder(mini, 0.155, 0.155, 0.2, Vector3(0, 0.59, 0), dark)
		_label(candidates, str(i + 1), Vector3(x, 0.51, 1.66), 48, Color(0.95, 0.89, 0.77), 0.002)

	# Rig pencampur.
	mixer = Node3D.new()
	mixer.visible = false
	add_child(mixer)
	var mixer_mesh := TorusMesh.new()
	mixer_mesh.inner_radius = 0.7
	mixer_mesh.outer_radius = 0.72
	mixer_mesh.rings = 8
	mixer_mesh.segments = 64
	mixer_ring = MeshInstance3D.new()
	mixer_ring.mesh = mixer_mesh
	mixer_ring.material_override = _material(Color(0.89, 0.71, 0.42), 0.5, 0.3)
	mixer_ring.rotation.x = PI / 2.0
	mixer_ring.position = Vector3(0, 2.35, 0)
	mixer.add_child(mixer_ring)
	var drop_mat := _material(Color(0.95, 0.83, 0.6), 0.0, 0.4, 0.85, Color(0.25, 0.18, 0.05))
	for i in 12:
		var drop := _sphere(mixer, 0.016, Vector3.ZERO, drop_mat)
		drop_data.append({
			"node": drop,
			"x": (randf() - 0.5) * 0.7,
			"z": (randf() - 0.5) * 0.4,
			"speed": 0.6 + randf() * 1.2,
			"phase": randf(),
		})

	# Monitor QC dan panel quotation.
	monitor = Node3D.new()
	monitor.position = Vector3(-2.75, 1.65, -1.6)
	monitor.rotation.y = 0.5
	monitor.visible = false
	add_child(monitor)
	_box(monitor, Vector3(1.86, 1.06, 0.08), Vector3.ZERO, brass)
	_plane(monitor, Vector2(1.72, 0.92), Vector3(0, 0, 0.046), _material(Color(0.03, 0.06, 0.08), 0.0, 1.0))
	monitor_label = _label(monitor, "", Vector3(0, 0, 0.05), 26, Color(0.62, 0.85, 0.89), 0.0016)

	quote_panel = Node3D.new()
	quote_panel.position = Vector3(2.65, 1.72, -0.15)
	quote_panel.rotation.y = -0.42
	quote_panel.visible = false
	add_child(quote_panel)
	_box(quote_panel, Vector3(2.06, 1.4, 0.07), Vector3.ZERO, brass)
	_plane(quote_panel, Vector2(1.94, 1.28), Vector3(0, 0, 0.041), _material(Color(0.03, 0.06, 0.08), 0.0, 1.0))
	quote_label = _label(quote_panel, "LOKAL\nDM KATA KUNCI QUOTE", Vector3(0, 0, 0.05), 28, Color(0.91, 0.79, 0.54), 0.0018)

	# Meja QC dan rak (properti statis, tanpa model berat).
	var table_mat := _material(Color(0.22, 0.28, 0.3), 0.7, 0.35)
	_box(self, Vector3(2.0, 0.08, 0.9), Vector3(3.1, 0.94, -2.5), table_mat)
	_box(self, Vector3(2.8, 0.08, 0.62), Vector3(-3.0, 1.15, -2.8), table_mat)
	for dx in [-0.85, 0.85]:
		for dz in [-0.35, 0.35]:
			_cylinder(self, 0.035, 0.035, 0.9, Vector3(3.1 + dx, 0.45, -2.5 + dz), brass)


func _build_http() -> void:
	poll_http = HTTPRequest.new()
	rec_http = HTTPRequest.new()
	pub_http = HTTPRequest.new()
	add_child(poll_http)
	add_child(rec_http)
	add_child(pub_http)
	poll_http.request_completed.connect(_on_poll)
	rec_http.request_completed.connect(_on_recommendations)


func _process(delta: float) -> void:
	scene_time += delta
	poll_timer += delta
	publish_timer += delta
	if poll_timer >= poll_interval:
		poll_timer = 0.0
		_poll()
	if publish_timer >= 2.5:
		publish_timer = 0.0
		_publish_state()
	if auto:
		auto_timer += delta
		if auto_timer >= auto_interval:
			auto_timer = 0.0
			_set_scene(SEQUENCE[auto_index % SEQUENCE.size()])
			auto_index += 1

	var ease := 1.0 - exp(-3.2 * delta)
	camera.position = camera.position.lerp(goal_pos, ease)
	look_target = look_target.lerp(goal_target, ease)
	camera.look_at(look_target)
	camera.fov = lerp(camera.fov, goal_fov, ease)

	hero.rotation.y += delta * (0.55 if scene_name == "mix" else 0.2)
	hero.position.y = 1.06 + sin(scene_time * 1.1) * 0.012
	aroma.rotation.y += delta * 0.06
	mixer_ring.rotation.z += delta * 1.1
	if mixer.visible:
		for data in drop_data:
			var t := fmod(scene_time * float(data["speed"]) + float(data["phase"]), 1.0)
			var drop: MeshInstance3D = data["node"]
			drop.position = Vector3(float(data["x"]), 2.2 - t * 0.85, float(data["z"]))
	premium_pulse = max(0.0, premium_pulse - delta * 0.35)
	if scene_name == "premium" and scene_time > 3.5:
		_set_scene("result")


func _set_scene(name: String) -> void:
	if not CAMERA_GOALS.has(name):
		name = "boot"
	scene_name = name
	scene_time = 0.0
	var goal: Dictionary = CAMERA_GOALS[name]
	goal_pos = goal["pos"]
	goal_target = goal["target"]
	goal_fov = float(goal["fov"])
	candidates.visible = name == "scan"
	mixer.visible = name == "mix" or name == "premium"
	coin_board.visible = name == "boot" or name == "scan"
	monitor.visible = name in ["scan", "analyze", "result", "premium"]
	quote_panel.visible = name == "result" or name == "premium"


func _poll() -> void:
	if polling:
		return
	polling = true
	var url := "%s/control?channel=%s&since=%d" % [base_url, channel.uri_encode(), cursor]
	if poll_http.request(url) != OK:
		polling = false


func _on_poll(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	polling = false
	if result != HTTPRequest.RESULT_SUCCESS or response_code != 200:
		return
	var data: Variant = JSON.parse_string(body.get_string_from_utf8())
	if typeof(data) != TYPE_DICTIONARY:
		return
	var payload: Dictionary = data
	cursor = int(payload.get("cursor", cursor))
	for cmd in payload.get("commands", []):
		if typeof(cmd) == TYPE_DICTIONARY:
			_handle_command(cmd)


func _handle_command(cmd: Dictionary) -> void:
	var name := str(cmd.get("command", ""))
	var payload: Variant = cmd.get("payload", {})
	if typeof(payload) != TYPE_DICTIONARY:
		payload = {}
	match name:
		"keyword", "play":
			_apply_keyword(str(payload.get("keyword", "")))
		"scene":
			_set_scene(str(payload.get("scene", "boot")))
		"gift":
			_gift(str(payload.get("tier", "")))
		"chat":
			_show_chat(str(payload.get("username", "viewer")), str(payload.get("comment", "")))
		"reset":
			_reset()
		"choice":
			auto = false
			status_text = "mixing"
			_set_scene("mix")
		"variant":
			quote_label.text = "VARIAN\n%s\nDM KATA KUNCI QUOTE" % str(payload.get("variant", "EDP"))


func _apply_keyword(keyword: String) -> void:
	if keyword.is_empty():
		return
	if recommending:
		return
	recommending = true
	var url := "%s/api/recommendations?keyword=%s" % [base_url, keyword.uri_encode()]
	if rec_http.request(url) != OK:
		recommending = false


func _on_recommendations(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	recommending = false
	if result != HTTPRequest.RESULT_SUCCESS or response_code != 200:
		return
	var data: Variant = JSON.parse_string(body.get_string_from_utf8())
	if typeof(data) != TYPE_DICTIONARY:
		return
	var payload: Dictionary = data
	var products: Variant = payload.get("products", [])
	if typeof(products) == TYPE_ARRAY and not products.is_empty():
		var first: Dictionary = products[0]
		var color: Variant = first.get("color", "#14566a")
		if typeof(color) == TYPE_STRING:
			var parsed := Color.html(str(color))
			var liquid_mat := liquid.material_override as StandardMaterial3D
			if liquid_mat:
				liquid_mat.albedo_color = parsed
				liquid_mat.emission = parsed * 0.25
		var theme: Variant = payload.get("theme", null)
		if typeof(theme) == TYPE_DICTIONARY:
			status_text = str(theme.get("name", first.get("family", "aroma")))
		else:
			status_text = str(first.get("name", "aroma"))
	auto = false
	_set_scene("scan")


func _gift(tier: String) -> void:
	match tier:
		"1":
			premium_pulse = 0.2
			status_text = "koin-1"
			_set_scene("boot")
		"2":
			premium_pulse = 0.5
			status_text = "koin-2"
			_set_scene("scan")
		"5":
			status_text = "koin-5"
			_set_scene("scan")
		"10":
			premium_pulse = 1.0
			status_text = "koin-10"
			_set_scene("premium")
		"20":
			status_text = "koin-20"
			_set_scene("analyze")
		"premium":
			premium_pulse = 1.0
			status_text = "gift-premium"
			_set_scene("premium")
		"sparkle":
			premium_pulse = 0.5
			status_text = "gift-sparkle"
		"mix":
			status_text = "gift-mix"
			_set_scene("mix")


func _show_chat(username: String, comment: String) -> void:
	var line := "@%s: %s" % [username, comment]
	var current := monitor_label.text
	var lines := current.split("\n")
	lines.append(line)
	while lines.size() > 7:
		lines.remove_at(0)
	monitor_label.text = "\n".join(lines)


func _reset() -> void:
	auto = true
	auto_index = 0
	auto_timer = 0.0
	status_text = "idle"
	premium_pulse = 0.0
	monitor_label.text = ""
	quote_label.text = "LOKAL\nDM KATA KUNCI QUOTE"
	_set_scene("boot")


func _publish_state() -> void:
	var state := {
		"scene": scene_name,
		"status": status_text,
		"auto": auto,
		"channel": channel,
		"quality": "godot-native",
		"client": "android",
	}
	var body := JSON.stringify({"channel": channel, "state": state})
	pub_http.request(base_url + "/control/state", HTTPClient.METHOD_POST, ["Content-Type: application/json"], body)
