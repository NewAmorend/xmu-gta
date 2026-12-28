import * as T from 'three'
import { texture, loader, world } from './engine'
import { classmate, loadCast, type StudentPose } from './cast'
import { loadTransport, cycle, scooter } from './transport'
import { createFallRecovery } from '../character/fallRecovery'
import { level, obstacle, clearLine } from './site'
import { sportsMounted } from './sportsSite'
import { axleOffsets, bumpHeight } from './surface_physics'
import {
  advanceRiders,
  type BusBox,
  commuter,
  dribbleHeight,
  footprint,
  gapAhead,
  lanes,
  track,
  type Path,
  type RoadUser,
  type TrafficCar,
} from './studentRoutes'

type Actor = ReturnType<typeof classmate>
type Item = 'Headphones' | 'Textbooks' | 'Phone' | 'Basketball' | 'Helmet' | 'Cap'
const fabric = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.63 })
function accessory(source: T.Group, name: Item) {
  // Keep the meshopt dequantisation transform below an unscaled pivot.
  const anchor = new T.Group(),
    part = source.getObjectByName(name)!.clone() as T.Mesh
  part.material = fabric
  part.castShadow = part.receiveShadow = true
  anchor.add(part)
  return anchor
}
const grip = new T.Vector3(),
  inverse = new T.Matrix4()
function kit(actor: Actor, source: T.Group, kind: number) {
  const { root, head } = actor
  const music = kind === 3,
    book = kind === 1,
    phone = kind === 2
  const hand = book || phone ? accessory(source, book ? 'Textbooks' : 'Phone') : null
  if (music) head.add(accessory(source, 'Headphones'))
  if (hand) root.add(hand)
  if (kind === 4) head.add(accessory(source, 'Cap'))
  const umbrella = new T.Group()
  umbrella.visible = false
  root.add(umbrella)
  function dress(rain: boolean, pose: StudentPose) {
    umbrella.visible = rain
    // Lean paired umbrellas back so the front edges clear each other.
    umbrella.rotation.x = pose.paired ? -0.32 : 0
    if (hand) hand.visible = !rain
    pose.carry = rain ? 'umbrella' : phone ? 'phone' : book ? 'book' : undefined
  }
  function attach(rain: boolean) {
    const held = rain ? umbrella : hand
    if (!held) return
    root.updateWorldMatrix(true, false)
    actor.grip.getWorldPosition(grip).applyMatrix4(inverse.copy(root.matrixWorld).invert())
    held.position.copy(grip)
    if (!rain) {
      held.rotation.x = phone ? 0.58 : -0.09
      if (book) held.position.x -= 0.062
      if (phone) {
        held.position.x -= 0.014
        held.position.z -= 0.016
        held.position.y += 0.016
      }
    }
  }
  return { dress, attach, umbrella }
}
const messages = [
  '刚下课，一起去竞丰吃饭吗？',
  '我去还书，晚点图书馆见！',
  '在等室友，刚给他发了定位。',
  '这首歌的节奏正好配得上步速。',
  '沿敬贤路走到环岛，别错过路口。',
  '听说今天田径场有接力训练。',
]
function pedestrian(
  source: T.Group,
  i: number,
  path: Path | null,
  start: number,
  pace: number,
  spot?: [number, number, number],
  practice = false,
) {
  const athlete = practice || pace > 2,
    kind = (i + Math.floor(i / 6) * 5) % 6
  const actor = classmate(i, source, athlete)
  const { root } = actor
  const dress = athlete ? null : kit(actor, source, kind)
  const [x, z, yaw] = spot ?? [0, 0, 0]
  const ball = practice ? accessory(source, 'Basketball') : null
  if (ball) root.add(ball)
  if (athlete && !practice && i % 3 === 2) actor.head.add(accessory(source, 'Cap'))
  const pose: StudentPose = { turn: 0, air: 0, vertical: 0, gaze: 0 }
  const person = {
    path,
    root,
    actor,
    athlete,
    pace,
    dress,
    pose,
    spot,
    ball,
    progress: start,
    speed: pace,
    nextPose: 0,
    aside: 0,
    replyUntil: -1,
    phase: Math.floor((i - 91) / 2) * 2.27 + (i % 2 ? 0 : Math.PI),
    partner: 0,
    facing: 0,
    fall: createFallRecovery(),
    bumpX: 0,
    bumpZ: 0,
    position: path ? path.at(start) : { x, z, yaw, curve: 0 },
    message: practice
      ? '先热热身，要一起打半场吗？'
      : athlete
        ? '内圈计时，慢跑的话跟我走外圈吧。'
        : messages[kind],
  }
  pose.ground = (u, v) => {
    const { x, y, z } = root.position,
      c = Math.cos(root.rotation.y),
      s = Math.sin(root.rotation.y)
    return level(x + u * c + v * s, z + v * c - u * s) - y
  }
  return person
}
type Pedestrian = ReturnType<typeof pedestrian>

// Couples stand clear of the gate aperture, bicycle rack, welcome desk and tactile path.
const meetups: [number, number, number][] = [
  [12.64, 21.15, 2.86],
  [13.26, 19.94, -0.48],
  [9.45, 23.8, 2.9],
  [9.47, 22.38, -0.26],
  [12.21, -23, 2.83],
  [12.35, -24.27, -0.25],
  [-12.6, -48, 2.78],
  [-12.76, -49.39, 0.24],
  [12.36, -91, 2.9],
  [12.53, -92.4, -0.56],
  [-12.46, -134, -2.58],
  [-12.69, -135.42, 0.52],
  [12.32, -188, 2.8],
  [12.6, -189.3, -0.43],
  [-12.32, -270, 2.74],
  [-12.17, -271.5, -0.36],
]
function movingGroup(source: T.Group, path: Path, count: number, base: number, speed: number) {
  return Array.from({ length: count }, (_, i) => {
    const gap = path.length / count
    // A mix of close friends and longer gaps between lectures, with no spawning seam.
    const offset = i % 4 === 1 ? -0.78 : i % 4 === 2 ? -0.2 : 0
    return pedestrian(source, base + i, path, (i + 0.22 + offset) * gap, speed)
  })
}
function rider(source: T.Group, i: number, count: number) {
  const state = commuter(i, count)
  const vehicle = state.bike ? cycle() : scooter(i)
  const actor = classmate(i + 7, source)
  const root = new T.Group()
  root.name = state.bike ? 'Campus cyclist' : 'Electric scooter'
  root.add(vehicle.g, actor.root)
  actor.head.add(accessory(source, 'Helmet'))
  const pose = {
    turn: 0,
    air: 0,
    vertical: 0,
    gaze: 0,
    corner: 0,
    pedal: 0,
    seat: vehicle.seat.position,
    grips: [new T.Vector3(), new T.Vector3()],
    rests: [new T.Vector3(), new T.Vector3()],
  }
  return { state, vehicle, actor, root, pose, nextPose: 0 }
}
type Rider = ReturnType<typeof rider>
function show(root: T.Group, x: number, z: number, range: number) {
  const distance = (root.position.x - x) ** 2 + (root.position.z - z) ** 2
  if (distance > range * range) {
    root.removeFromParent()
    return Infinity
  }
  if (!root.parent) world.add(root)
  return distance
}
const delay = (distance: number) =>
  distance < 15 ** 2 ? 0 : distance < 42 ** 2 ? 1 / 24 : distance < 80 ** 2 ? 1 / 12 : 1 / 7
function ride(r: Rider, t: number, mode: number, px: number, pz: number) {
  const { state, vehicle, actor, root, pose } = r
  const { x, z, yaw, curve } = state.position
  root.position.set(x, 0, z)
  const distance = show(root, px, pz, 130)
  if (!isFinite(distance)) return
  const dx = Math.sin(yaw),
    dz = Math.cos(yaw)
  const height = (q: number) => {
    const u = x + dx * q,
      v = z + dz * q
    return level(u, v) + bumpHeight(u, v, vehicle.radius, Math.PI - yaw)
  }
  const hubs = axleOffsets(vehicle.wheelbase / 2, vehicle.radius, height)
  const f = height(hubs.front),
    b = height(hubs.rear)
  root.position.y = (f + b) * 0.5 + hubs.drop
  root.rotation.set(
    -Math.asin(T.MathUtils.clamp((f - b) / vehicle.wheelbase, -1, 1)),
    yaw,
    0,
    'YXZ',
  )
  vehicle.update({
    distance: state.rolled,
    crank: state.rolled * 1.14,
    steer: Math.atan(curve * vehicle.wheelbase),
    brake: state.braking,
    night: mode === 2,
    signal: curve ? 1 : 0,
    mounted: true,
  })
  if (t < r.nextPose) return
  r.nextPose = t + delay(distance)
  root.updateWorldMatrix(true, false)
  inverse.copy(root.matrixWorld).invert()
  for (let i = 0; i < 2; i++) {
    vehicle.grips[i].getWorldPosition(pose.grips[i]).applyMatrix4(inverse)
    vehicle.pedals[i].getWorldPosition(pose.rests[i]).applyMatrix4(inverse)
    if (state.bike) pose.rests[i].y += 0.015
  }
  pose.corner = Math.min(1, curve * state.speed * state.speed * 0.22)
  pose.pedal = state.bike ? Math.cos(state.rolled * 1.14) : 0
  actor.pose(t, state.speed, false, false, undefined, undefined, pose)
}
function walk(
  p: Pedestrian,
  t: number,
  dt: number,
  mode: number,
  px: number,
  pz: number,
  users: RoadUser[],
  leader: Pedestrian,
  playerSpeed: number,
  onBump: (msg: string) => void,
) {
  const { root, actor, path, pose, athlete } = p
  if (athlete && !sportsMounted.value) {
    root.removeFromParent()
    return
  }
  const fallState = p.fall.step(dt)
  const oldAside = p.aside
  if (fallState.active) {
    // Slide along the knockback vector while stopping forward gait & checking walls.
    const nx = root.position.x + fallState.dx
    const nz = root.position.z + fallState.dz
    if (!obstacle(nx, root.position.z, 0.36)) p.bumpX += fallState.dx
    if (!obstacle(root.position.x, nz, 0.36)) p.bumpZ += fallState.dz
    p.speed = 0
  } else if (path) {
    let limit = p.pace * (mode === 1 ? 0.91 : 1)
    const gap = gapAhead(path, p.progress, leader.progress)
    if (gap < 2.5) limit = Math.min(limit, Math.max(0, (gap - 1.35) * 1.9))
    const { x, z, yaw } = p.position,
      c = Math.cos(yaw),
      s = Math.sin(yaw)
    let aside = 0,
      closest = Infinity
    for (const { position: q } of users) {
      const u = (q.x - x) * c - (q.z - z) * s,
        v = (q.z - z) * c + (q.x - x) * s
      if (v < -1 || v > 3.3 || Math.abs(u) > 1.02) continue
      const side = u >= 0 ? -1 : 1
      const offset = side * Math.min(0.81, 1.05 - Math.abs(u))
      if (Math.abs(v) < closest && !obstacle(x + c * offset + s, z - s * offset + c, 0.41)) {
        aside = offset
        closest = Math.abs(v)
      }
      if (v > 0 && v < 1.42 && Math.abs(u - p.aside) < 0.74) limit = 0
    }
    p.aside += T.MathUtils.clamp(aside - p.aside, -dt * 1.65, dt * 1.65)
    p.speed += T.MathUtils.clamp(limit - p.speed, -dt * 4.8, dt * 1.85)
    p.progress = (p.progress + dt * p.speed) % path.length
    p.position = path.at(p.progress)
  } else {
    // Ease stationary/meetup students gently back after getting up from a bump.
    p.bumpX *= Math.exp(-3.2 * dt)
    p.bumpZ *= Math.exp(-3.2 * dt)
  }
  const { x, z, yaw } = p.position
  root.position.set(x + Math.cos(yaw) * p.aside + p.bumpX, 0, z - Math.sin(yaw) * p.aside + p.bumpZ)
  const distance = show(root, px, pz, athlete ? 160 : 130)
  if (!isFinite(distance)) return
  root.position.y = level(root.position.x, root.position.z)

  // Trigger a full 4-phase fall & get-up when a running/cycling player bumps into this student.
  if (!fallState.active && !fallState.recovering && playerSpeed >= 2.2) {
    const bx = root.position.x - px
    const bz = root.position.z - pz
    const bd = Math.hypot(bx, bz)
    if (bd > 0.01 && bd < 1.08) {
      const nx = bx / bd, nz = bz / bd
      // Face away along knockback direction so the prone fall matches impact momentum!
      if (p.fall.trigger(nx, nz, Math.min(3.2, 1.9 + playerSpeed * 0.25))) {
        p.speed = 0
        p.nextPose = 0
        root.rotation.y = Math.atan2(nx, nz)
        onBump(p.athlete ? '哎哟！跑步当心撞到呀！' : '哎呀，被撞摔倒了，慢点跑嘛！')
      }
    }
  }

  // Turn into a side-step rather than sliding sideways with the chest fixed.
  if (!p.fall.active) {
    const crossing = Math.atan2((p.aside - oldAside) / dt, Math.max(0.9, p.speed))
    p.facing += (crossing * 0.62 - p.facing) * (1 - Math.exp(-8 * dt))
    root.rotation.y = yaw + p.facing
  }
  // Never wait for a distant pose tick to swap a prop or step an active fall!
  if (!p.fall.active && t < p.nextPose && (!p.dress || p.dress.umbrella.visible === (mode === 1))) return
  p.nextPose = p.fall.active ? 0 : t + delay(distance)
  pose.fall = p.fall.active ? p.fall.progress : undefined
  // Face the other student. They take turns talking, with a quiet pause
  // between the emphatic gesture and the listener's answering nod.
  const beat = t * 0.93 + p.phase
  const chatting = p.spot && !p.ball
  const dx = px - root.position.x,
    dz = pz - root.position.z
  const azimuth = Math.atan2(dx, dz) - root.rotation.y
  const reply =
    T.MathUtils.smoothstep(p.replyUntil - t, 0, 0.38) *
    (1 - T.MathUtils.smoothstep(p.replyUntil - t, 1.52, 1.86))
  const notice = Math.max(
    reply,
    (1 - T.MathUtils.smoothstep(distance, 3, 20)) *
      T.MathUtils.smoothstep(Math.cos(azimuth), 0.1, 0.82) *
      (athlete ? 0 : 0.45),
  )
  pose.paired = !!chatting
  pose.reply = reply
  pose.speaking = chatting ? T.MathUtils.smoothstep(Math.sin(beat), 0.19, 0.89) * (1 - reply) : 0
  pose.listening = chatting
    ? T.MathUtils.smoothstep(-Math.sin(beat - 0.4), 0.54, 0.98) * (1 - reply)
    : 0
  const gaze = chatting ? p.partner + 0.072 * Math.sin(beat * 0.6) : 0.095 * Math.sin(beat * 0.44)
  pose.gaze = T.MathUtils.lerp(gaze, Math.sin(azimuth) * 0.85, notice)
  pose.turn = p.position.curve * p.speed

  if (p.ball) {
    const height = dribbleHeight(t + Math.abs(z) * 0.83, 0.77 + 0.018 * (Math.abs(x) % 4))
    p.ball.position.set(0.34, height, 0.26)
    p.ball.rotation.x = t * 2
    pose.ball = height
  }
  p.dress?.dress(mode === 1 && !p.fall.active, pose)
  actor.pose(t, p.fall.active ? 0 : p.speed, false, false, undefined, undefined, pose)
  if (!p.fall.active) p.dress?.attach(mode === 1)
}

// One shared contact pass under the feet, including when the direct light
// is obscured by the gate. Keep the directional cast shadows on the meshes.
function contacts(capacity: number) {
  const map = texture(64, 64, (c) => {
    const g = c.createRadialGradient(32, 32, 0, 32, 32, 32)
    g.addColorStop(0, 'rgba(24,13,15,.55)')
    g.addColorStop(0.45, 'rgba(32,23,27,.25)')
    g.addColorStop(1, 'rgba(32,23,27,0)')
    c.fillStyle = g
    c.fillRect(0, 0, 64, 64)
  })
  const batch = new T.InstancedMesh(
    new T.PlaneGeometry(0.96, 0.77).rotateX(-Math.PI / 2),
    new T.MeshBasicMaterial({ map, transparent: true, depthWrite: false }),
    capacity,
  )
  batch.name = 'Student contact shadows'
  const pose = new T.Object3D()
  batch.instanceMatrix.setUsage(T.DynamicDrawUsage)
  world.add(batch)
  return (actors: T.Object3D[], px: number, pz: number) => {
    batch.count = 0
    for (const root of actors) {
      if (!root.parent) continue
      const { x, y, z } = root.position
      if ((x - px) ** 2 + (z - pz) ** 2 > 46 ** 2) continue
      pose.position.set(x, y + 0.013, z)
      pose.rotation.y = root.rotation.y
      pose.updateMatrix()
      batch.setMatrixAt(batch.count++, pose.matrix)
    }
    batch.instanceMatrix.needsUpdate = true
    batch.computeBoundingSphere()
  }
}

// The same packed mesh serves all four canopy colours. Keep the child
// transform from meshopt, and update one instance buffer for the rain.
function rainBatch(source: T.Group, people: Pedestrian[]) {
  const src = source.getObjectByName('Umbrella') as T.Mesh
  src.updateMatrix()
  const colors = [0xffffff, 0xffb88a, 0xbad2ff, 0xffcacb].map((color) => new T.Color(color))
  const batch = new T.InstancedMesh(src.geometry, fabric, people.length)
  batch.name = 'Campus umbrellas'
  batch.castShadow = batch.receiveShadow = true
  batch.instanceMatrix.setUsage(T.DynamicDrawUsage)
  const matrix = new T.Matrix4()
  world.add(batch)
  return (wet: boolean) => {
    batch.visible = wet
    if (!wet) return
    batch.count = 0
    for (const [i, p] of people.entries()) {
      const umbrella = p.dress?.umbrella
      if (!p.root.parent || !umbrella?.visible) continue
      umbrella.updateWorldMatrix(true, false)
      batch.setMatrixAt(batch.count, matrix.multiplyMatrices(umbrella.matrixWorld, src.matrix))
      batch.setColorAt(batch.count++, colors[i % colors.length])
    }
    batch.instanceMatrix.needsUpdate = true
    if (batch.instanceColor) batch.instanceColor.needsUpdate = true
    batch.computeBoundingSphere()
  }
}

// Two shooting partners on each of the four courts along the south fence.
function practice(source: T.Group) {
  return [227.5, 249.5, 271.5, 293.5].flatMap((w, i) =>
    [-1, 1].map((side, j) =>
      pedestrian(
        source,
        130 + i * 2 + j,
        null,
        0,
        0,
        [44 + side * 4.6, -w + side * 1.2, (side * Math.PI) / 2],
        true,
      ),
    ),
  )
}

export async function students() {
  const [{ scene }] = await Promise.all([
    loader.loadAsync('/npc/Students.glb'),
    loadTransport(),
    loadCast(),
  ])
  const groups = [
    movingGroup(scene, lanes[0], 36, 0, 1.29),
    movingGroup(scene, lanes[1], 34, 37, 1.44),
    ...[0, 2, 4, 6].map((lane, i) => {
      const path = track(lane)
      return Array.from({ length: 6 }, (_, j) =>
        pedestrian(
          scene,
          72 + i * 7 + j,
          path,
          (22 + i * 2 + (j * path.length) / 6 + (j % 2) * i * 4) % path.length,
          3.12 - 0.22 * i,
        ),
      )
    }),
    practice(scene),
    meetups.map((spot, i) => pedestrian(scene, i + 91, null, 0, 0, spot)),
  ]
  const pairs = groups[groups.length - 1]
  pairs.forEach((p, i) => {
    const a = p.position,
      b = pairs[i ^ 1].position
    const angle = Math.atan2(b.x - a.x, b.z - a.z) - a.yaw
    p.partner = Math.atan2(Math.sin(angle), Math.cos(angle))
    // Keep both torsos slightly open to passers-by.
    a.yaw += p.partner * 0.76 + (i % 2 ? 0.22 : -0.22)
    p.partner = p.partner * 0.24 - (i % 2 ? 0.22 : -0.22)
  })
  const people = groups.flat()
  const riders = Array.from({ length: 12 }, (_, i) => rider(scene, i, 12))
  const traffic = riders.map((r) => r.state)
  const shadows = contacts(people.length)
  const rain = rainBatch(scene, people)
  const roots = people.map((p) => p.root)
  let pendingToast = ''
  function update(
    t: number,
    dt: number,
    mode: number,
    x: number,
    z: number,
    users: RoadUser[],
    cars: TrafficCar[],
    playerSpeed = 0,
    buses: BusBox[] = [],
  ) {
    pendingToast = ''
    advanceRiders(traffic, dt, users, cars, mode === 1, buses)
    for (const r of riders) ride(r, t, mode, x, z)
    for (const group of groups)
      group.forEach((p, i) =>
        walk(p, t, dt, mode, x, z, users, group[(i + 1) % group.length], playerSpeed, (msg) => {
          pendingToast = msg
        }),
      )
    rain(mode === 1)
    shadows(roots, x, z)
  }
  function talk(x: number, z: number, now?: number) {
    let speaker: Pedestrian | undefined
    let nearest = 2.3,
      reply = ''
    for (const person of people) {
      const { root, message } = person
      if (!root.parent) continue
      const q = root.position,
        d = Math.hypot(q.x - x, q.z - z)
      if (d < nearest && clearLine(x, z, q.x, q.z, 0.1)) {
        nearest = d
        reply = message
        speaker = person
      }
    }
    if (speaker && now !== undefined) speaker.replyUntil = now + 1.86
    return reply
  }
  function blocks(x: number, z: number, fromX: number, fromZ: number) {
    return (
      traffic.some(
        (v) => footprint({ x, z }, v) < Math.min(0.79, footprint({ x: fromX, z: fromZ }, v)),
      ) ||
      people.some(
        ({ root, fall }) =>
          root.parent &&
          !fall.active &&
          (x - root.position.x) ** 2 + (z - root.position.z) ** 2 <
            Math.min(0.61 ** 2, (fromX - root.position.x) ** 2 + (fromZ - root.position.z) ** 2),
      )
    )
  }
  // Fixed groups cannot step away to clear the handover path.
  function standingAt(x: number, z: number, radius: number) {
    return pairs.some(({ position: p }) => (p.x - x) ** 2 + (p.z - z) ** 2 < (radius + 0.33) ** 2)
  }
  function occupied(x: number, z: number) {
    return (
      traffic.some((v) => footprint({ x, z }, v) < 0.79) ||
      people.some(
        ({ root }) =>
          root.parent && (x - root.position.x) ** 2 + (z - root.position.z) ** 2 < 0.61 ** 2,
      )
    )
  }
  // Standing or walking students within range of a point, for a camera that
  // must not come to rest inside them.
  function bodies(x: number, z: number, range: number, visit: (x: number, y: number, z: number) => void) {
    for (const { root, fall } of people) {
      if (!root.parent || fall.active) continue
      const q = root.position
      if ((q.x - x) ** 2 + (q.z - z) ** 2 < range ** 2) visit(q.x, q.y, q.z)
    }
  }
  return {
    update,
    talk,
    blocks,
    occupied,
    bodies,
    standingAt,
    traffic,
    template: scene,
    get bumpToast() {
      return pendingToast
    },
  }
}
