import os
import math
import random
import viz
import vizact
import vizshape
import vizinfo

# ==========================================
# 1. KONFIGURACJA SCENY, ŚCIEŻEK I BIOPAC
# ==========================================
viz.setMultiSample(4)
viz.go()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_DIR = os.path.join(BASE_DIR, 'Modele')
AUD_DIR = os.path.join(BASE_DIR, 'Audio')
TEX_DIR = os.path.join(BASE_DIR, 'tekstury')
if not os.path.isdir(TEX_DIR) and os.path.isdir(os.path.join(BASE_DIR, 'Tekstury')):
    TEX_DIR = os.path.join(BASE_DIR, 'Tekstury')

MARKER_MODE = 'OFF'
TTL_PORT = None
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05

def marker(code, name):
    print(f'[MARKER] {code}: {name} (tryb={MARKER_MODE})')

def find_color_texture(subfolder_name):
    folder = os.path.join(TEX_DIR, subfolder_name)
    if not os.path.isdir(folder):
        return None
    exts = ('.jpg', '.jpeg', '.png')
    bad_words = ('rough', 'normal', 'nor_', 'disp', 'bump', 'ao', 'metal', 'arm', 'spec', 'height', 'mask')
    files = [f for f in os.listdir(folder) if f.lower().endswith(exts)]
    for kw in ('_color', 'color', '_diff', 'diff', 'albedo', 'basecolor'):
        for f in files:
            fl = f.lower()
            if kw in fl and not any(b in fl for b in bad_words):
                return os.path.join(folder, f)
    for f in files:
        fl = f.lower()
        if not any(b in fl for b in bad_words):
            return os.path.join(folder, f)
    return None

TEX_CACHE = {}
for key, sub in [
    ('grass', 'Grass004_1K-JPG'),
    ('wood',  'weathered_plank_siding_1k'),
    ('bark',  'Bark014_1K-JPG'),
    ('paper', 'Paper002_1K-JPG'),
]:
    p = find_color_texture(sub)
    if p:
        try:
            t = viz.addTexture(p)
            t.wrap(viz.WRAP_S, viz.REPEAT)
            t.wrap(viz.WRAP_T, viz.REPEAT)
            TEX_CACHE[key] = t
            print(f'[OK] Tekstura ({key}): {os.path.basename(p)}')
        except Exception as e:
            print(f'[BŁĄD] Tekstura ({key}): {e}')

def load_sound_by_prefix(prefix, loop=False, volume=0.5):
    if not os.path.isdir(AUD_DIR):
        return None
    for fname in os.listdir(AUD_DIR):
        if fname.startswith(prefix):
            try:
                snd = viz.addAudio(os.path.join(AUD_DIR, fname))
                snd.volume(volume)
                if loop:
                    snd.loop(viz.ON)
                    snd.play()
                print(f'[OK] Dźwięk: {fname} (vol={volume})')
                return snd
            except Exception as e:
                print(f'[BŁĄD] Dźwięk {fname}: {e}')
                return None
    return None

snd_bg    = load_sound_by_prefix('830335__', loop=True,  volume=0.30)
snd_birds = load_sound_by_prefix('393427__', loop=True,  volume=0.20)
snd_fold  = load_sound_by_prefix('68224__',  loop=False, volume=0.55)
snd_chime = load_sound_by_prefix('342185__', loop=False, volume=0.20)

# ==========================================
# 2. NIEBO, OŚWIETLENIE I MGŁA
# ==========================================
viz.clearcolor(0.70, 0.80, 0.89)
try:
    viz.MainScene.fog(viz.FOG_EXP, 0.0085)
    viz.MainScene.fogcolor(0.74, 0.82, 0.89)
except Exception:
    pass

sun = viz.addLight()
sun.setEuler(48, 32, 0)
sun.color(1.0, 0.94, 0.84)
sun.intensity(1.05)

fill = viz.addLight()
fill.setEuler(-130, 25, 0)
fill.color(0.68, 0.78, 0.92)
fill.intensity(0.38)

viz.MainView.setPosition([0, 1.95, -18.5])
viz.MainView.setEuler([0, 8, 0])

# ==========================================
# 3. WCZYTANIE SCENY Z BLENDERA + TEKSTURY
# ==========================================
garden_path = os.path.join(MOD_DIR, 'ogrod.glb')
garden = None
if os.path.exists(garden_path):
    try:
        garden = viz.addChild(garden_path)
        print('[OK] Wczytano scenę: ogrod.glb')
    except Exception as e:
        print(f'[BŁĄD] ogrod.glb: {e}')

if garden:
    try:
        terrain_node = garden.getChild('Valley_Terrain')
        if terrain_node and 'grass' in TEX_CACHE:
            terrain_node.texture(TEX_CACHE['grass'])
            terrain_node.texmat(viz.Matrix.scale(28, 28, 1))
            terrain_node.color(0.68, 0.78, 0.62)
    except Exception:
        pass

    for name in garden.getNodeNames():
        nl = name.lower()
        is_wood = 'wood' in TEX_CACHE and any(k in nl for k in ('dock', 'deck', 'rail', 'plank', 'bridge', 'boat', 'house'))
        is_bark = 'bark' in TEX_CACHE and 'cylinder' in nl
        if not (is_wood or is_bark):
            continue
        try:
            node = garden.getChild(name)
            if not node:
                continue
            if is_wood:
                node.texture(TEX_CACHE['wood'])
                node.texmat(viz.Matrix.scale(4, 4, 1))
                node.color(0.58, 0.43, 0.30)
            elif is_bark:
                node.texture(TEX_CACHE['bark'])
                node.color(0.72, 0.62, 0.54)
        except Exception:
            pass

# ==========================================
# 4. OPADAJĄCE PŁATKI SAKURY
# ==========================================
petals = []
for _ in range(90):
    p = vizshape.addBox(size=[0.08, 0.015, 0.05])
    p.color(0.98, 0.72, 0.82)
    px = random.uniform(-18, 18)
    py = random.uniform(1.2, 6.5)
    pz = random.uniform(-16, 18)
    p.setPosition([px, py, pz])
    petals.append({
        'node': p,
        'x': px,
        'y': py,
        'z': pz,
        'cx': px,
        'speed': random.uniform(0.45, 0.85),
        'phase': random.uniform(0, 6.28),
    })

# ==========================================
# 5. KARTKA Z SIATKĄ I LINIĄ ZGIĘCIA
# ==========================================
fold_station = viz.addGroup()
fold_station.setPosition([0.0, 1.30, -16.0])
fold_station.setEuler([0, -22, 0])

grid_cells = {}
cell_w, cell_h = 0.46, 0.46
for gx in (-1, 1):
    for gy in (-1, 1):
        cell = vizshape.addBox(size=[cell_w, cell_h, 0.012], parent=fold_station)
        cell.setPosition([gx * (cell_w * 0.5), gy * (cell_h * 0.5), 0.0])
        if 'paper' in TEX_CACHE:
            cell.texture(TEX_CACHE['paper'])
        grid_cells[(gx, gy)] = cell

for x_pos in (-cell_w, 0.0, cell_w):
    bar = vizshape.addBox(size=[0.008, cell_h * 2.0, 0.008], parent=fold_station)
    bar.setPosition([x_pos, 0.0, -0.008])
    bar.color(0.45, 0.38, 0.30)
for y_pos in (-cell_h, 0.0, cell_h):
    bar = vizshape.addBox(size=[cell_w * 2.0, 0.008, 0.008], parent=fold_station)
    bar.setPosition([0.0, y_pos, -0.008])
    bar.color(0.45, 0.38, 0.30)

step_specs = [
    (( 0.00,  0.46, -0.018), ( 0.00, -0.46, -0.018), 'PRZECIĄGNIJ Z GÓRY NA DÓŁ'),
    ((-0.46,  0.23, -0.018), ( 0.46,  0.23, -0.018), 'PRZECIĄGNIJ Z LEWEJ NA PRAWO'),
    (( 0.46, -0.23, -0.018), (-0.46, -0.23, -0.018), 'PRZECIĄGNIJ Z PRAWEJ NA LEWO'),
    (( 0.00, -0.46, -0.018), ( 0.00,  0.46, -0.018), 'PRZECIĄGNIJ Z DOŁU DO GÓRY'),
    ((-0.46,  0.46, -0.018), ( 0.46, -0.46, -0.018), 'PRZECIĄGNIJ PO PRZEKĄTNEJ'),
]

active_line_group = viz.addGroup(parent=fold_station)
progress_bar = vizshape.addBox(size=[0.038, 0.04, 0.024], parent=fold_station)
progress_bar.color(0.15, 0.92, 0.35)
progress_bar.emissive(0.05, 0.55, 0.15)

grab_handle = vizshape.addSphere(radius=0.065, parent=fold_station)
grab_handle.color(1.0, 0.85, 0.15)
grab_handle.emissive(0.65, 0.50, 0.05)

def apply_fold_pose_for_step(completed_steps, partial_frac=0.0):
    for cell in grid_cells.values():
        cell.setEuler([0, 0, 0])
        cell.setScale([1.0, 1.0, 1.0])

    if completed_steps >= 1:
        for gy in (-1, 1):
            grid_cells[(1, gy)].setEuler([0, -55, 0])
    if completed_steps >= 2:
        for gx in (-1, 1):
            grid_cells[(gx, 1)].setEuler([55, 0, 0])
    if completed_steps >= 3:
        for gx in (-1, 1):
            grid_cells[(gx, -1)].setEuler([-55, 0, 0])
    if completed_steps >= 4:
        for gy in (-1, 1):
            grid_cells[(-1, gy)].setEuler([0, 55, 0])
    if completed_steps >= 5:
        for cell in grid_cells.values():
            cell.setScale([0.75, 0.75, 1.4])

    if partial_frac > 0.0 and completed_steps < 5:
        nxt = completed_steps + 1
        if nxt == 1:
            for gy in (-1, 1):
                grid_cells[(1, gy)].setEuler([0, -55 * partial_frac, 0])
        elif nxt == 2:
            for gx in (-1, 1):
                grid_cells[(gx, 1)].setEuler([55 * partial_frac, 0, 0])
        elif nxt == 3:
            for gx in (-1, 1):
                grid_cells[(gx, -1)].setEuler([-55 * partial_frac, 0, 0])
        elif nxt == 4:
            for gy in (-1, 1):
                grid_cells[(-1, gy)].setEuler([0, 55 * partial_frac, 0])
        elif nxt == 5:
            sc = 1.0 - 0.25 * partial_frac
            for cell in grid_cells.values():
                cell.setScale([sc, sc, 1.0 + 0.4 * partial_frac])

def update_drag_visual(frac):
    m = state['mode']
    s = state['steps'][m]
    if s >= len(step_specs):
        return
    p1, p2, _ = step_specs[s]
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.sqrt(dx*dx + dy*dy)
    angle_z = math.degrees(math.atan2(-dx, dy))

    cur_len = max(0.03, length * frac)
    cx = p1[0] + dx * (frac * 0.5)
    cy = p1[1] + dy * (frac * 0.5)
    progress_bar.setScale([1.0, cur_len / 0.04, 1.0])
    progress_bar.setPosition([cx, cy, p1[2] - 0.004])
    progress_bar.setEuler([0, 0, angle_z])
    grab_handle.setPosition([p1[0] + dx * frac, p1[1] + dy * frac, p1[2] - 0.01])
    apply_fold_pose_for_step(s, partial_frac=frac)

def build_step_guide(step_idx):
    for child in active_line_group.getChildren():
        child.remove()
    if step_idx < 0 or step_idx >= len(step_specs):
        active_line_group.visible(viz.OFF)
        progress_bar.visible(viz.OFF)
        grab_handle.visible(viz.OFF)
        return

    p1, p2, _ = step_specs[step_idx]
    dx, dy, dz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    length = math.sqrt(dx*dx + dy*dy + dz*dz)
    angle_z = math.degrees(math.atan2(-dx, dy))

    segments = 7
    dash_len = length / (segments * 1.8)
    for i in range(segments):
        t = (i + 0.5) / segments
        dash = vizshape.addBox(size=[0.022, dash_len, 0.014], parent=active_line_group)
        dash.setPosition([p1[0] + dx*t, p1[1] + dy*t, p1[2]])
        dash.setEuler([0, 0, angle_z])
        dash.color(0.95, 0.20, 0.20)
        dash.emissive(0.65, 0.10, 0.10)

    active_line_group.visible(viz.ON)
    progress_bar.visible(viz.ON)
    grab_handle.visible(viz.ON)
    grab_handle.setPosition([p1[0], p1[1], p1[2] - 0.01])
    update_drag_visual(0.0)

# ==========================================
# 6. KOLEJNOŚĆ 4 ORIGAMI (1 -> 2 -> 3 -> 4) I ICH OBIEKTY 3D
# ==========================================
SEQUENCE_ORDER = ['boat', 'crane', 'lotus', 'koi']

origami_defs = {
    'boat':  ('1/4: Łódka (na wodzie)',       (0.94, 0.86, 0.70)),
    'crane': ('2/4: Żuraw (przy domku)',      (0.98, 0.96, 0.92)),
    'lotus': ('3/4: Lotos (przy brzegu)',     (0.98, 0.72, 0.84)),
    'koi':   ('4/4: Ryba koi (przy moście)',  (0.98, 0.50, 0.18)),
}

def make_crane_3d():
    g = viz.addGroup()
    b = vizshape.addCone(radius=0.32, height=0.75, axis=vizshape.AXIS_Z, parent=g); b.color(0.98, 0.96, 0.92)
    wl = vizshape.addBox(size=[0.95, 0.035, 0.45], parent=g); wl.setPosition([-0.50, 0.16, -0.04]); wl.setEuler([0, 0, 22]); wl.color(0.98, 0.96, 0.92)
    wr = vizshape.addBox(size=[0.95, 0.035, 0.45], parent=g); wr.setPosition([0.50, 0.16, -0.04]); wr.setEuler([0, 0, -22]); wr.color(0.98, 0.96, 0.92)
    nk = vizshape.addCone(radius=0.075, height=0.60, axis=vizshape.AXIS_Y, parent=g); nk.setPosition([0, 0.28, 0.38]); nk.setEuler([0, 25, 0]); nk.color(0.98, 0.96, 0.92)
    return g

def make_boat_3d():
    g = viz.addGroup()
    hull = vizshape.addBox(size=[0.62, 0.25, 1.15], parent=g); hull.setPosition([0, 0.12, 0]); hull.color(0.94, 0.86, 0.70)
    sail = vizshape.addPyramid(base=(0.50, 0.50), height=0.62, parent=g); sail.setPosition([0, 0.25, 0]); sail.color(0.98, 0.94, 0.84)
    return g

def make_lotus_3d():
    g = viz.addGroup()
    for i in range(6):
        piv = viz.addGroup(parent=g); piv.setEuler([i * 60.0, 0, 0])
        pet = vizshape.addBox(size=[0.28, 0.045, 0.55], parent=piv)
        pet.setPosition([0, 0.20, 0.30]); pet.setEuler([0, -28, 0]); pet.color(0.98, 0.72, 0.82)
    c = vizshape.addSphere(radius=0.16, parent=g); c.setPosition([0, 0.16, 0]); c.color(0.98, 0.84, 0.22)
    return g

def make_koi_3d():
    g = viz.addGroup()
    body = vizshape.addCone(radius=0.25, height=0.82, axis=vizshape.AXIS_Z, parent=g); body.color(0.98, 0.50, 0.18)
    tail = vizshape.addBox(size=[0.045, 0.38, 0.38], parent=g); tail.setPosition([0, 0.20, -0.46]); tail.color(0.98, 0.90, 0.80)
    return g

origami_live = {
    'boat':  make_boat_3d(),
    'crane': make_crane_3d(),
    'lotus': make_lotus_3d(),
    'koi':   make_koi_3d(),
}
origami_live['lotus'].setPosition([2.8, 0.08, -9.2])
for node in origami_live.values():
    node.visible(viz.OFF)

# ==========================================
# 7. PROSTE PRZECIĄGANIE W ON_TIMER + STRZAŁKI + SEKWENCJA
# ==========================================
state = {
    'mode': 'boat',
    'steps': {'boat': 0, 'crane': 0, 'lotus': 0, 'koi': 0},
    'max_steps': 5,
    'transformed': {'boat': False, 'crane': False, 'lotus': False, 'koi': False},
    'all_done': False,
    'was_down': False,
    'start_pos': (0.0, 0.0),
    'drag_frac': 0.0,
    't': 0.0,
}

hud = vizinfo.InfoPanel('', align=viz.ALIGN_LEFT_TOP, fontSize=15)

def update_hud():
    m = state['mode']
    s = state['steps'][m]
    done_cnt = sum(1 for v in state['transformed'].values() if v)
    if state['all_done']:
        action_txt = 'WSZYSTKIE 4 ORIGAMI ZŁOŻONE! (R = zacznij od nowa)'
    elif s >= state['max_steps']:
        action_txt = 'PRZEMIANA — za chwilę pojawi się kolejne origami...'
    else:
        pct = int(state['drag_frac'] * 100)
        action_txt = f'{step_specs[s][2]} (postęp: {pct}%)'

    hud.setText(
        f'ORIGAMI VR (1→2→3→4) | Ukończone: {done_cnt}/4\n'
        f'Aktualne: {origami_defs[m][0]} | Krok: {s}/{state["max_steps"]}\n'
        f'Zadanie: {action_txt}\n'
        f'Strzałki ↑/↓/←/→: ruch i obrót | Przytrzymaj LPM i przesuń mysz: składanie | R: reset'
    )

def set_mode(new_mode):
    state['mode'] = new_mode
    state['was_down'] = False
    state['drag_frac'] = 0.0
    col = origami_defs[new_mode][1]
    for cell in grid_cells.values():
        cell.color(col)
    s = state['steps'][new_mode]
    apply_fold_pose_for_step(s, 0.0)
    if state['transformed'][new_mode]:
        fold_station.visible(viz.OFF)
        build_step_guide(-1)
    else:
        fold_station.visible(viz.ON)
        build_step_guide(s)
    update_hud()

def reset_all():
    for k in state['steps']:
        state['steps'][k] = 0
        state['transformed'][k] = False
        origami_live[k].visible(viz.OFF)
    state['all_done'] = False
    viz.MainView.setPosition([0, 1.95, -18.5])
    viz.MainView.setEuler([0, 8, 0])
    set_mode(SEQUENCE_ORDER[0])

def advance_to_next_origami(finished_key):
    idx = SEQUENCE_ORDER.index(finished_key)
    if idx + 1 < len(SEQUENCE_ORDER):
        next_key = SEQUENCE_ORDER[idx + 1]
        set_mode(next_key)
    else:
        state['all_done'] = True
        fold_station.visible(viz.OFF)
        build_step_guide(-1)
        update_hud()

def trigger_transform(m):
    if snd_chime:
        snd_chime.play()
    state['transformed'][m] = True
    state['was_down'] = False
    state['drag_frac'] = 0.0
    origami_live[m].visible(viz.ON)
    fold_station.visible(viz.OFF)
    build_step_guide(-1)
    update_hud()
    vizact.ontimer2(1.2, 0, advance_to_next_origami, m)

def complete_current_step():
    m = state['mode']
    if state['transformed'][m] or state['steps'][m] >= state['max_steps']:
        return
    state['was_down'] = False
    state['steps'][m] += 1
    state['drag_frac'] = 0.0
    new_s = state['steps'][m]
    apply_fold_pose_for_step(new_s, 0.0)
    if new_s < state['max_steps']:
        build_step_guide(new_s)
    else:
        build_step_guide(-1)
        vizact.ontimer2(0.45, 0, trigger_transform, m)
    update_hud()

def abort_and_reset():
    marker(4, 'ABORT')
    marker(5, 'RESET')
    reset_all()

vizact.onkeydown('1', set_mode, 'boat')
vizact.onkeydown('2', set_mode, 'crane')
vizact.onkeydown('3', set_mode, 'lotus')
vizact.onkeydown('4', set_mode, 'koi')

vizact.onkeydown(viz.KEY_RETURN, lambda: marker(1, 'START'))
vizact.onkeydown('e', lambda: marker(2, 'END'))
vizact.onkeydown(' ', lambda: marker(3, 'TEST'))
vizact.onkeydown('r', abort_and_reset)

set_mode(SEQUENCE_ORDER[0])

def on_timer():
    dt = viz.elapsed()
    if dt <= 0.0 or dt > 0.25:
        dt = 0.016
    state['t'] += dt
    t = state['t']

    # Przeciąganie myszą czytane bezpośrednio w on_timer (zero kolidujących callbacków)
    m = state['mode']
    s = state['steps'][m]
    is_down = bool(viz.mouse.getButtons() & viz.MOUSEBUTTON_LEFT)
    mx, my = viz.mouse.getPosition()

    if not state['transformed'][m] and s < state['max_steps']:
        if is_down and not state['was_down']:
            state['was_down'] = True
            state['start_pos'] = (float(mx), float(my))
            state['drag_frac'] = 0.0
            if snd_fold:
                snd_fold.play()
        elif is_down and state['was_down']:
            dist = math.hypot(float(mx) - state['start_pos'][0], float(my) - state['start_pos'][1])
            # Działa zarówno dla współrzędnych 0..1 (próg ~0.10), jak i pikseli (próg ~90 px)
            frac = dist / 0.10 if dist < 2.0 else dist / 90.0
            new_frac = max(state['drag_frac'], min(1.0, frac))
            if new_frac != state['drag_frac']:
                state['drag_frac'] = new_frac
                update_drag_visual(new_frac)
                update_hud()
                if new_frac >= 1.0:
                    complete_current_step()
        elif not is_down and state['was_down']:
            state['was_down'] = False
            if state['drag_frac'] >= 0.65:
                complete_current_step()
            else:
                state['drag_frac'] = 0.0
                update_drag_visual(0.0)
                update_hud()

    # Chodzenie i obrót strzałkami (gdy nie przeciągamy kartki)
    if not state['was_down']:
        move_speed = 4.5 * dt
        turn_speed = 65.0 * dt
        pos = viz.MainView.getPosition()
        yaw, pitch, roll = viz.MainView.getEuler()
        rad = math.radians(yaw)
        fwd_x, fwd_z = math.sin(rad), math.cos(rad)

        if viz.key.isDown(viz.KEY_UP):
            pos[0] += fwd_x * move_speed
            pos[2] += fwd_z * move_speed
            viz.MainView.setPosition(pos)
        if viz.key.isDown(viz.KEY_DOWN):
            pos[0] -= fwd_x * move_speed
            pos[2] -= fwd_z * move_speed
            viz.MainView.setPosition(pos)
        if viz.key.isDown(viz.KEY_LEFT):
            viz.MainView.setEuler([yaw - turn_speed, pitch, roll])
        if viz.key.isDown(viz.KEY_RIGHT):
            viz.MainView.setEuler([yaw + turn_speed, pitch, roll])

    # Opadające płatki sakury
    for p in petals:
        p['y'] -= p['speed'] * dt
        p['x'] = p['cx'] + math.sin(t * 1.4 + p['phase']) * 0.45
        if p['y'] < 0.05:
            p['y'] = random.uniform(4.5, 7.5)
            p['cx'] = random.uniform(-18, 18)
            p['z'] = random.uniform(-16, 18)
            p['x'] = p['cx']
        p['node'].setPosition([p['x'], p['y'], p['z']])

    # Animacje po przemianie w realny obiekt 3D
    if state['transformed']['boat']:
        bx = math.sin(t * 0.25) * 4.5
        bz = -5.5 + math.cos(t * 0.25) * 2.0
        origami_live['boat'].setPosition([bx, 0.06 + math.sin(t * 1.8) * 0.03, bz])
        origami_live['boat'].setEuler([90 + math.cos(t * 0.25) * 14, 0, math.sin(t * 1.4) * 2.0])

    if state['transformed']['crane']:
        ang = t * 0.45
        origami_live['crane'].setPosition([6.5 + math.cos(ang) * 5.0, 4.2 + math.sin(t * 1.5) * 0.4, 16.5 + math.sin(ang) * 3.5])
        origami_live['crane'].setEuler([math.degrees(-ang) + 90, 0, 0])

    if state['transformed']['koi']:
        ang = t * 0.75
        origami_live['koi'].setPosition([-3.2 + math.cos(ang) * 2.0, -0.02, -9.8 + math.sin(ang) * 1.8])
        origami_live['koi'].setEuler([math.degrees(-ang) + 90, 0, 0])

vizact.ontimer(0, on_timer)