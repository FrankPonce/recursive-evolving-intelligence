extends Node
## Source of the continuous EDEN world (contract 4) for the planet: either the live world server
## (`tools/eden_world_serve.py` on explore/eden-w2) or a recorded history (`tools/eden_core_record.py`).
## It holds the last two snapshots and says how far between them the view is; it never computes world state.

signal landscape_ready(landscape: Dictionary)

var mode := "live"                      ## "live" or "recorded"
var base_url := "http://127.0.0.1:8766"
var history_path := "res://data/core_history.jsonl"
var speed := 1.0                        ## recorded mode only: world ticks per second = tps * speed
var snap_count := 0                     ## REI copy: snapshots applied so far
var manual := false                     ## REI copy: true for REI's eye (snapshots only on poll_now(), no event/status polling)

var landscape: Dictionary = {}
var header: Dictionary = {}
var prev: Dictionary = {}               ## id -> body of the previous snapshot
var cur: Dictionary = {}                ## id -> body of the current snapshot
var cur_meta: Dictionary = {}           ## tick, sun, wires, beams of the current snapshot
var prev_tick := 0
var status: Dictionary = {}
var error := ""
var new_events: Array = []              ## events not yet consumed by the view

var _req_land: HTTPRequest
var _req_snap: HTTPRequest
var _req_stat: HTTPRequest
var _req_ev: HTTPRequest
var _ev_left := 0.0
var _ev_since := -1         ## live: last tick whose events were fetched from /api/events
var _ev_endpoint := true   ## false if the server has no /api/events (older server): fall back to snapshot events
var _t_recv := 0.0
var _period := 0.1
var _poll_left := 0.0
var _stat_left := 0.0

var _lines: PackedStringArray
var _line := 0
var _play_tick := 0.0
var _state_bodies: Dictionary = {}
var _state_meta: Dictionary = {}
var _tps := 20


func _ready() -> void:
	if mode == "recorded":
		_load_history()
		return
	_req_land = HTTPRequest.new()
	_req_snap = HTTPRequest.new()
	_req_stat = HTTPRequest.new()
	_req_ev = HTTPRequest.new()
	_req_ev.request_completed.connect(_on_events)
	for r in [_req_land, _req_snap, _req_stat, _req_ev]:
		add_child(r)
		r.timeout = 0.0 if OS.has_feature("web") else 3.0   # REI copy: the browser's fetch has its own limits
		r.accept_gzip = not OS.has_feature("web")   # REI copy: a browser forbids scripts to set Accept-Encoding
	_req_land.request_completed.connect(_on_land)
	_req_snap.request_completed.connect(_on_snap)
	_req_stat.request_completed.connect(_on_stat)
	_req_land.request(base_url + "/api/landscape")


func _json(body: PackedByteArray) -> Variant:
	return JSON.parse_string(body.get_string_from_utf8())


func _on_land(result: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		error = "world server unreachable at %s (request result %d, HTTP %d)" % [base_url, result, code]
		await get_tree().create_timer(1.0).timeout
		_req_land.request(base_url + "/api/landscape")
		return
	error = ""
	landscape = _json(body)
	landscape_ready.emit(landscape)
	if manual:
		poll_now()


func _on_snap(result: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		error = "world server unreachable at %s" % base_url
		return
	error = ""
	var s: Dictionary = _json(body)
	if not manual and not cur_meta.is_empty() and int(s["tick"]) == int(cur_meta["tick"]):
		return   # REI copy: her eye always applies the snapshot it asked for (a lesson can change the world within a tick)
	var now := Time.get_ticks_msec() / 1000.0
	if not cur_meta.is_empty():
		_period = clampf(now - _t_recv, 0.04, 0.4)
	_t_recv = now
	_set_snapshot(s, s["bodies"])
	snap_count += 1
	if _ev_since < 0:
		_ev_since = int(s["tick"])
	if not _ev_endpoint:
		new_events.append_array(s.get("events", []))   # older server: only the last tick's events


## Every world event since the last fetch (GET /api/events?since=T), so none is missed between polls.
func _on_events(result: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS:
		return
	if code == 404:
		_ev_endpoint = false
		return
	var evs: Variant = _json(body)
	if not evs is Array:
		return
	for e: Dictionary in evs:
		if int(e.get("tick", 0)) > _ev_since:
			new_events.append(e)
	for e: Dictionary in evs:
		_ev_since = maxi(_ev_since, int(e.get("tick", 0)))


func _on_stat(result: int, code: int, _h: PackedStringArray, body: PackedByteArray) -> void:
	if result == HTTPRequest.RESULT_SUCCESS and code == 200:
		status = _json(body)


func _set_snapshot(meta: Dictionary, bodies: Array) -> void:
	prev = cur
	prev_tick = int(cur_meta.get("tick", meta["tick"]))
	var m := {}
	for b: Dictionary in bodies:
		m[b["id"]] = b
	cur = m
	cur_meta = {"tick": int(meta["tick"]), "sun": meta["sun"], "wires": meta.get("wires", []), "beams": meta.get("beams", []),
		"day": int(meta.get("day", 24000)), "walls": meta.get("walls", []), "bridges": meta.get("bridges", []),
		"mechanisms": meta.get("mechanisms", [])}


func _process(delta: float) -> void:
	if mode == "recorded":
		_advance_recorded(delta)
		return
	if landscape.is_empty():
		return
	if manual:
		return
	_poll_left -= delta
	_stat_left -= delta
	if _poll_left <= 0.0 and _req_snap.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		_poll_left = 0.09
		_req_snap.request(base_url + "/api/snapshot")
	_ev_left -= delta
	if _ev_endpoint and _ev_since >= 0 and _ev_left <= 0.0 and _req_ev.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		_ev_left = 0.25
		_req_ev.request(base_url + "/api/events?since=%d" % _ev_since)
	if _stat_left <= 0.0 and _req_stat.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		_stat_left = 1.0
		_req_stat.request(base_url + "/api/status")


## 0..1: how far the view is from the previous snapshot towards the current one.
func blend() -> float:
	if mode == "recorded":
		var span := float(int(cur_meta.get("tick", 0)) - prev_tick)
		return 1.0 if span <= 0.0 else clampf((_play_tick - prev_tick) / span, 0.0, 1.0)
	return clampf((Time.get_ticks_msec() / 1000.0 - _t_recv) / _period, 0.0, 1.0)


# ---------------------------------------------------------------- recorded mode

func _load_history() -> void:
	var path := history_path
	if not FileAccess.file_exists(path):
		error = "no history at %s" % path
		return
	_lines = FileAccess.get_file_as_string(path).split("\n", false)
	header = JSON.parse_string(_lines[0])
	if header.get("format", "") != "eden-core-history":
		error = "not an EDEN core history: %s" % path
		return
	landscape = header["landscape"]
	var first: Dictionary = JSON.parse_string(_lines[1])
	_tps = int(first.get("tps", 20))
	for b: Dictionary in first["bodies"]:
		_state_bodies[b["id"]] = b
	_state_meta = {"tick": first["tick"], "sun": first["sun"], "wires": first.get("wires", []), "beams": first.get("beams", []),
		"day": first.get("day", 24000), "walls": first.get("walls", []), "bridges": first.get("bridges", []),
		"mechanisms": first.get("mechanisms", [])}
	_line = 2
	_play_tick = float(first["tick"])
	_set_snapshot(_state_meta, _state_bodies.values())
	prev = cur
	status = {"agent": header.get("agent", ""), "tick": first["tick"]}
	call_deferred("emit_signal", "landscape_ready", landscape)


func _advance_recorded(delta: float) -> void:
	if _lines.is_empty() or header.is_empty():
		return
	_play_tick += delta * _tps * speed
	# apply lines until the current snapshot is just ahead of the play position; the view blends from the previous one
	while _line < _lines.size() and float(cur_meta["tick"]) <= _play_tick:
		var d: Dictionary = JSON.parse_string(_lines[_line])
		for b: Dictionary in d.get("bodies", []):
			_state_bodies[b["id"]] = b
		_state_meta["tick"] = d["tick"]
		_state_meta["sun"] = d["sun"]
		if d.has("wires"): _state_meta["wires"] = d["wires"]
		for key in ["beams", "walls", "bridges", "mechanisms"]:
			if d.has(key): _state_meta[key] = d[key]
		_set_snapshot(_state_meta, _state_bodies.values())
		new_events.append_array(d.get("events", []))
		_line += 1
	status = {"agent": header.get("agent", ""), "tick": cur_meta.get("tick", 0), "speed": speed,
		"ended": _line >= _lines.size()}


## REI copy: fetch one snapshot now (REI's eye asks for exactly the tick it must draw).
func poll_now() -> void:
	if _req_snap != null and _req_snap.get_http_client_status() == HTTPClient.STATUS_DISCONNECTED:
		_req_snap.request(base_url + "/api/snapshot")
