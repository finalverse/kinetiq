// KINETIQ • River Voices. Offline guest rehearsal. No production authority.
import AppKit
import Foundation
import Metal
import SceneKit

let startTime = ProcessInfo.processInfo.systemUptime
func now() -> Double { ProcessInfo.processInfo.systemUptime - startTime }
let forms = ["carrier", "echo", "rooted", "porter"]
let actions = ["Carry lamp", "Inspect lane", "Witness landing", "Test coupler"]
let limits = [
  "Two hands · 0.44 m reach · 8 kg", "Flight · 12 m sight · no grip",
  "Fixed · 4 m witness radius · no grip", "Rolling · rated socket only · 15 kg",
]
enum Fault: Error { case unsupported, unavailable }
func hex(_ s: String) -> Bool {
  s.utf8.count == 7 && s.first == "#"
    && s.utf8.dropFirst().allSatisfy {
      (48...57).contains($0) || (65...70).contains($0) || (97...102).contains($0)
    }
}
struct Look: Codable, Equatable {
  var schema = "finalverse.avatar/1", family = "human"
  var seed: UInt32 = 0, height_cm = 174, build_pct = 100
  var color = "#225379", edge = "#55abff", greeting = "pulse", gait = "calm", style = "linen",
    hat = "none"
  var valid: Bool {
    schema == "finalverse.avatar/1" && ["human", "echo", "rooted"].contains(family)
      && (135...210).contains(height_cm) && (70...140).contains(build_pct)
      && hex(color) && hex(edge) && ["wave", "bow", "pulse"].contains(greeting)
      && ["calm", "brisk", "glide", "sway"].contains(gait)
      && ["linen", "moss", "ember"].contains(style) && ["none", "cap", "hood"].contains(hat)
  }
}
struct Binding: Codable {
  let schema, edition, stable_key, kind, edge, greeting: String
  let revision: UInt32
}
struct Form: Codable, Equatable {
  var id = 0, look = Look()
  var valid: Bool { forms.indices.contains(id) && look.valid }
  // No principal, revision or capability flows from either preview format.
  static func read(_ data: Data) throws -> Form {
    guard data.count < 4096,
      let fields = try JSONSerialization.jsonObject(with: data) as? [String: Any]
    else { throw Fault.unsupported }
    let dec = JSONDecoder()
    if fields["schema"] as? String == "kinetiq.binding/1" {
      let b = try dec.decode(Binding.self, from: data)
      guard fields.count == 7 || (fields.count == 8 && fields["last"] is String),
        !b.edition.isEmpty, !b.stable_key.isEmpty, b.revision > 0,
        let i = forms.firstIndex(of: b.kind), hex(b.edge), b.greeting == "two pulses"
      else { throw Fault.unsupported }
      return Form(id: i, look: Look(edge: b.edge))
    }
    let l = try dec.decode(Look.self, from: data)
    guard fields.count == 11, l.valid else { throw Fault.unsupported }
    return Form(id: ["human", "echo", "rooted"].firstIndex(of: l.family)!, look: l)
  }
}
struct Visit: Codable {
  var active = Form(), last: Form?
  var revision: UInt32 = 1
  var station = 0, surveyed = false, witnessed = false
  var valid: Bool {
    active.valid && (last?.valid ?? true) && (0...1).contains(station) && revision > 0
      && revision < UInt32.max
  }
}
final class Crossing {
  let projection: OpaquePointer
  var state = Visit()
  var preview: Form?
  var progress = 0.0
  var carrying = false
  var moving = false
  var pulse = 0.0
  var minute: UInt64 = 0
  var note = "Try another form, or take the lamp to the east landing."
  var shown: Form { preview ?? state.active }
  var lampX: Double { -1.9 + 3.8 * progress }
  var promise: String { state.station == 1 ? "Delivered" : "You promised to deliver" }
  var support: String { carrying ? "your hands" : state.station == 0 ? "west stand" : "east stand" }
  var status: String {
    let record = [state.surveyed ? "Lane seen" : "", state.witnessed ? "Landing witnessed" : ""]
      .filter { !$0.isEmpty }.joined(separator: " · ")
    return
      "\(promise)   /   Lamp on \(support)   /   \(forms[state.active.id].capitalized) · v\(state.revision)   \(record)"
  }
  init() throws {
    guard let h = kq_open("kinetiq.river.guest", "river.visitor") else { throw Fault.unavailable }
    projection = h
  }
  deinit { kq_close(projection) }
  func observe() -> Bool {
    guard kq_observe(projection, 60 * (minute + 1), state.revision, forms[state.active.id]) == 1
    else { return false }
    minute += 1
    return true
  }
  func tryForm(_ f: Form) {
    guard f.valid else { return }
    preview = f
    note =
      carrying
      ? "Preview only. Your hands still hold the lamp. Set it down before changing."
      : "What changes    \(limits[state.active.id])   →   \(limits[f.id]). Your promise stays."
  }
  func accept() {
    guard let f = preview, f.valid, !carrying, !moving, state.revision < UInt32.max - 1,
      kq_role(forms[f.id]) != 0
    else { return }
    if state.active != f {
      state.last = state.active
      state.active = f
      state.revision += 1
    }
    preview = nil
    pulse = 1.2
    note = "Now \(forms[f.id]). \(limits[f.id])."
  }
  func act() {
    guard preview == nil, !carrying else { return }
    let role = kq_role(forms[state.active.id])
    if role & UInt32(KQ_CARRY) != 0 {
      guard state.station == 0 else {
        note = "Already delivered. The lamp is safe."
        return
      }
      guard kq_permits("carrier", UInt32(KQ_CARRY), 0.4, 2, 1) == 1 else { return }
      carrying = true
      moving = true
      note = "Crossing. Both grips are occupied. Release only at the east stand."
    } else if role & UInt32(KQ_SURVEY) != 0 {
      // Fixed empty river span has an unobstructed line of sight in this fixture.
      state.surveyed = kq_permits("echo", UInt32(KQ_SURVEY), abs(1.9 - lampX), 0, 1) == 1
      pulse = 1.2
      note = "You can see the clear east lane. You need a carrier to lift the lamp."
    } else if role & UInt32(KQ_WITNESS) != 0 {
      state.witnessed =
        state.station == 1 && kq_permits("rooted", UInt32(KQ_WITNESS), abs(1.9 - lampX), 0, 1) == 1
      pulse = 1.2
      note =
        state.witnessed
        ? "The lamp is on the stand. You witnessed the landing."
        : "Your roots stay here. No landing in sight yet."
    } else {
      note = "The lamp has no tow socket. Use a carrier with hands."
    }
  }
  func update(_ dt: Double) {
    pulse = max(0, pulse - dt)
    if moving {
      progress = min(1, progress + dt / 5)
      if progress >= 1 {
        moving = false
        note = "At the east stand. Set down to finish."
      }
    }
  }
  func release() {
    guard carrying, !moving, progress == 1 else { return }
    state.station = 1
    carrying = false
    note =
      preview == nil
      ? "Delivered. Become rooted to witness the landing." : "Safe to change. \(limits[shown.id])"
  }
  func save(_ file: URL) throws {
    guard !carrying, preview == nil, state.valid else { throw Fault.unavailable }
    try JSONEncoder().encode(state).write(to: file, options: .atomic)
  }
  func resume(_ file: URL) throws {
    guard minute == 0, !carrying else { throw Fault.unavailable }
    let restored = try JSONDecoder().decode(Visit.self, from: Data(contentsOf: file))
    guard restored.valid else { throw Fault.unsupported }
    state = restored
    progress = Double(state.station)
    preview = nil
    note = "Welcome back. \(limits[state.active.id])."
  }
}

func rgb(_ value: String) -> NSColor {
  let n = Int(value.dropFirst(), radix: 16)!
  return NSColor(
    srgbRed: Double(n >> 16) / 255, green: Double((n >> 8) & 255) / 255,
    blue: Double(n & 255) / 255, alpha: 1)
}
// World (east, north, up) in metres. SceneKit (right, up, back).
func xyz(_ x: Double, _ y: Double, _ z: Double) -> SCNVector3 { SCNVector3(x, z, -y) }
func group(_ p: SCNNode, _ x: Double = 0, _ y: Double = 0, _ z: Double = 0) -> SCNNode {
  let n = SCNNode()
  n.position = xyz(x, y, z)
  p.addChildNode(n)
  return n
}
@discardableResult func object(
  _ p: SCNNode, _ geo: SCNGeometry, _ x: Double, _ y: Double, _ z: Double, _ c: String,
  _ lit: Bool = false
) -> SCNNode {
  let n = group(p, x, y, z)
  n.geometry = geo
  let m = SCNMaterial()
  m.diffuse.contents = rgb(c)
  if lit { m.lightingModel = .constant }
  geo.materials = [m]
  return n
}
@discardableResult func box(
  _ p: SCNNode, _ x: Double, _ y: Double, _ z: Double, _ w: Double, _ d: Double, _ h: Double,
  _ c: String, _ lit: Bool = false
) -> SCNNode {
  object(
    p, SCNBox(width: w, height: h, length: d, chamferRadius: min(w, h, d) * 0.13), x, y, z, c, lit)
}
@discardableResult func bead(
  _ p: SCNNode, _ x: Double, _ y: Double, _ z: Double, _ r: Double, _ c: String, _ lit: Bool = false
) -> SCNNode {
  let g = SCNSphere(radius: r)
  g.segmentCount = 18
  return object(p, g, x, y, z, c, lit)
}
@discardableResult func cone(
  _ p: SCNNode, _ x: Double, _ y: Double, _ z: Double, _ r: Double, _ h: Double, _ c: String,
  _ top: Double = 0
) -> SCNNode {
  let g = SCNCone(topRadius: top, bottomRadius: r, height: h)
  g.radialSegmentCount = 10
  return object(p, g, x, y, z, c)
}
func light(
  _ p: SCNNode, _ type: SCNLight.LightType, _ x: Double, _ y: Double, _ z: Double, _ color: String,
  _ power: Double
) {
  let n = group(p, x, y, z)
  let l = SCNLight()
  n.light = l
  l.type = type
  l.color = rgb(color)
  l.intensity = power
  if type == .omni {
    l.attenuationStartDistance = 0.15
    l.attenuationEndDistance = 2.2
  }
  if type == .directional { n.look(at: SCNVector3Zero) }
}
final class Figure {
  let body: SCNNode, form: Form, signal: SCNNode
  var joints = [SCNNode]()
  init(_ parent: SCNNode, _ f: Form) {
    form = f
    body = group(parent)
    let l = f.look
    let e = l.edge
    let trim = ["linen": "#ffdcad", "moss": "#75d9a0", "ember": "#ff9950"][l.style]!
    let c = l.color
    let y = Double(l.height_cm) / 174
    let w = Double(l.build_pct) / 100
    body.scale = SCNVector3(w, y, w)
    let a = body
    switch f.id {
    case 0:
      let skin = ["#b87857", "#edba86", "#884e3d", "#dc9774"][Int(l.seed % 4)]
      for j in [-1.0, 1.0] {
        let leg = group(a, j * 0.12, 0, 0.67)
        joints.append(leg)
        box(leg, 0, 0, -0.32, 0.18, 0.21, 0.62, "#283754")
        box(leg, 0, -0.06, -0.59, 0.2, 0.31, 0.16, "#623733")
        let arm = group(a, j * 0.275, 0, 1.15)
        joints.append(arm)
        box(arm, 0, 0, -0.195, 0.16, 0.19, 0.4, c)
        bead(arm, 0, -0.04, -0.465, 0.09, skin)
      }
      cone(a, 0, 0, 0.90, 0.34, 0.70, c, 0.24)
      cone(a, 0, 0, 0.58, 0.35, 0.06, e, 0.34)
      box(a, 0, -0.29, 0.9, 0.03, 0.03, 0.56, e, true)
      cone(a, 0, 0, 1.23, 0.28, 0.13, trim, 0.22)
      bead(a, 0, 0, 1.48, 0.24, skin)
      bead(a, 0, 0.085, 1.57, 0.225, "#281e30")
      if l.hat != "none" {
        cone(a, 0, 0, 1.67, 0.28, l.hat == "cap" ? 0.16 : 0.33, c, 0.14)
        cone(a, 0, 0, 1.61, 0.29, 0.045, trim, 0.29)
      }
      for j in [-1.0, 1.0] { bead(a, j * 0.086, -0.217, 1.49, 0.025, "#241e30") }
    case 1:
      bead(a, 0, 0, 0, 0.18, c)
      for j in [-1.0, 1.0] {
        let wing = group(a, j * 0.12)
        joints.append(wing)
        let leaf = bead(wing, j * 0.28, 0, 0.08, 0.34, e, true)
        leaf.scale = SCNVector3(1, 0.43, 0.25)
        leaf.eulerAngles.z = j * 0.52
        bead(wing, j * 0.48, 0, 0.21, 0.048, trim, true)
        bead(a, j * 0.065, -0.16, 0.018, 0.033, "#ffffef", true)
      }
      for k in 0..<4 {
        bead(a, 0, Double(k) * 0.15, -0.23 - Double(k) * 0.06, 0.05 - Double(k) * 0.008, e, true)
      }
    case 2:
      cone(a, 0, 0, 0.5, 0.18, 1, "#435d46", 0.06)
      for k in 0..<8 {
        let j = Double(k) * Double.pi / 4
        let leaf = bead(a, sin(j) * 0.26, 0, 1.06 + cos(j) * 0.26, 0.24, k % 2 == 0 ? c : e)
        leaf.scale = SCNVector3(0.56, 1, 0.56)
        leaf.eulerAngles.z = -j
        let root = bead(a, cos(j) * 0.15, sin(j) * 0.15, 0.06, 0.16, c)
        root.scale.y = 0.41
      }
      bead(a, 0, -0.11, 1.06, 0.18, trim, true)
    default:
      box(a, 0, 0, 0.39, 0.94, 0.67, 0.42, c)
      box(a, 0, -0.346, 0.43, 0.68, 0.05, 0.065, e, true)
      for j in [-1.0, 1.0] {
        bead(a, j * 0.3, -0.22, 0.18, 0.19, "#212638")
        bead(a, j * 0.3, -0.39, 0.18, 0.065, trim)
      }
      box(a, 0.55, 0, 0.35, 0.23, 0.12, 0.1, trim)
    }
    signal = object(
      a, SCNTorus(ringRadius: 0.29, pipeRadius: 0.022), 0, 0, f.id == 1 ? 0.55 : 2, e, true)
    signal.eulerAngles.x = 1.15
  }
  func animate(_ time: Double, _ walk: Bool, _ holding: Bool, _ pulse: Double) {
    let beat = time * (form.look.gait == "brisk" ? 12 : 8)
    signal.isHidden = pulse <= 0
    let f = 1 + sin(pulse * Double.pi / 0.6) * 0.32
    signal.scale = SCNVector3(f, f, f)
    let gesture = pulse > 0 ? sin(pulse * Double.pi / 1.2) : 0
    body.eulerAngles.x = form.look.greeting == "bow" && !holding ? gesture * 0.2 : 0
    if form.id == 0 {
      for (i, n) in joints.enumerated() {
        let t = (i < 2 ? 1.0 : -1.0) * (walk ? sin(beat) * 0.42 : 0)
        n.eulerAngles.x =
          i % 2 == 0
          ? t : holding ? -1.26 : i == 1 && form.look.greeting == "wave" ? -gesture * 2.4 : -t
      }
    } else if form.id == 1 {
      for (i, n) in joints.enumerated() {
        n.eulerAngles.z = sin(beat * 1.6) * (i == 0 ? 0.48 : -0.48)
      }
    }
  }
}

final class Stage {
  let scene = SCNScene(), camera = SCNNode(), lamp = SCNNode()
  var hero: Figure!, ghost: Figure?, guide: Figure!, watch: Figure!
  var reduced = false
  init() {
    let a = scene.rootNode
    scene.background.contents = rgb("#152342")
    scene.fogStartDistance = 8
    scene.fogEndDistance = 32
    scene.fogColor = rgb("#364d70")
    camera.camera = SCNCamera()
    camera.camera!.fieldOfView = 34
    camera.position = xyz(1.45, -7, 2.7)
    camera.look(at: xyz(0, 0.55, 0.82))
    a.addChildNode(camera)
    light(a, .ambient, 0, 0, 0, "#afcaff", 440)
    light(a, .directional, 2, -5, 8, "#ffdfa6", 800)
    light(a, .directional, -3, 6, 3, "#8acfff", 700)
    var seed: UInt32 = 11
    func u() -> Double {
      seed = seed &* 1_664_525 &+ 1_013_904_223
      return Double(seed) / Double(UInt32.max)
    }
    box(a, 0, 3, -0.77, 60, 42, 0.12, "#195571")
    for i in 0..<190 {
      let x = u() * 17 - 8
      let y = u() * 12 - 4
      box(a, x, y, -0.70, u() * 0.63 + 0.08, 0.04, 0.012, i % 5 == 0 ? "#5487a1" : "#255675", true)
    }
    bead(a, -5, 14, 1.58, 1.22, "#ffdeb0", true)
    for i in 0..<95 {
      let x = u() * 28 - 14
      let y = u() * 6 + 6
      let z = u() * 3 + 1.0
      if abs(x - (1.45 - (y + 7) * 6.45 / 21)) < 1.9 { continue }
      cone(a, x, y, 0.22, 0.18, 2, "#30233a", 0.09)
      for k in 0..<3 {
        cone(
          a, x, y, 0.38 + Double(k) * z * 0.27, z * 0.28 - Double(k) * 0.1, z * 0.74,
          i % 3 == 0 ? "#153343" : "#183f4b")
      }
    }
    for _ in 0..<96 {
      bead(
        a, u() * 15 - 7.5, 1 + u() * 5, 0.25 + u() * 5, 0.008 + u() * 0.016,
        u() < 0.5 ? "#ffe2a7" : "#6ae7df", true)
    }
    for k in -18...18 {
      let x = Double(k) * 0.34
      box(a, x, 0, -0.095, 0.33, 2.65, 0.19, k % 2 == 0 ? "#7b5144" : "#815a45")
      for j in [-1.0, 1.0] { bead(a, x, j * 1.15, 0.005, 0.027, "#54413a") }
    }
    for j in [-1.0, 1.0] {
      box(a, 0, j * 1.13, -0.25, 12.4, 0.22, 0.3, "#493341")
      for k in [-4, -2, 2, 4] {
        box(a, Double(k), j * 1.2, -0.4, 0.21, 0.2, 1.5, "#45323b")
      }
      let x = j * 1.9
      cone(a, x, -0.55, 0.23, 0.21, 0.46, "#43333c", 0.15)
      cone(a, x, -0.55, 0.48, 0.245, 0.06, "#c68f53", 0.245)
      for k in 0..<2 {
        let pole = group(a, j * (3.45 + Double(k) * 1.6), 0.95)
        cone(pole, 0, 0, 1.1, 0.09, 2.2, "#473641", 0.06)
        box(pole, 0, 0, 2.13, 0.67, 0.13, 0.09, "#543d43")
        let h = group(pole, -j * 0.28, 0, 1.77)
        box(h, 0, 0, 0.22, 0.03, 0.03, 0.29, "#3b3441")
        bead(h, 0, 0, 0, 0.15, "#ffba62", true)
        cone(h, 0, 0, 0.13, 0.19, 0.14, "#3b3441")
        light(h, .omni, 0, 0, -0.2, "#ffab5a", 340)
      }
    }
    a.addChildNode(lamp)
    box(lamp, 0, 0, 0, 0.25, 0.23, 0.29, "#ffcc6c", true)
    cone(lamp, 0, 0, 0.19, 0.24, 0.15, "#ac5a34", 0.065)
    cone(lamp, 0, 0, -0.16, 0.18, 0.05, "#925232", 0.18)
    box(lamp, 0, 0, 0.12, 0.83, 0.052, 0.055, "#da944a")
    for j in [-1.0, 1.0] { box(lamp, j * 0.118, -0.121, 0, 0.022, 0.023, 0.28, "#7d4931") }
    light(lamp, .omni, 0, 0, 0.04, "#ff9644", 570)
    guide = Figure(a, Form(id: 1, look: Look(color: "#34427b", edge: "#ffbe65")))
    watch = Figure(a, Form(id: 2, look: Look(color: "#329577", edge: "#79dcb9")))
    watch.body.position = xyz(2.8, 0.74, 0)
    watch.signal.isHidden = true
  }
  func refresh(_ c: Crossing, _ time: Double) {
    let t = reduced ? 0 : time
    if hero?.form != c.state.active {
      hero?.body.removeFromParentNode()
      hero = Figure(scene.rootNode, c.state.active)
    }
    if ghost?.form != c.preview {
      ghost?.body.removeFromParentNode()
      ghost = c.preview.map { Figure(scene.rootNode, $0) }
    }
    let look = hero.form.look
    hero.body.position = xyz(c.lampX, 0, hero.form.id == 1 ? 1.48 + sin(2 * t) * 0.09 : 0)
    hero.animate(t, c.moving && !reduced, c.carrying, c.pulse)
    ghost?.body.position = xyz(0, 0.42, c.preview?.id == 1 ? 1.45 + sin(t * 2) * 0.12 : 0)
    ghost?.animate(t, false, false, c.pulse)
    guide.body.position = xyz(0.9 + sin(t) * 0.3, 1.16, 1.91 + cos(t * 1.7) * 0.14)
    guide.animate(t, false, false, 0)
    lamp.position = xyz(
      c.lampX, c.carrying ? -0.455 * Double(look.build_pct) / 100 : -0.55,
      c.carrying ? 1.046 * Double(look.height_cm) / 174 - 0.12 : 0.695)
  }
}

func check(_ out: URL) throws {
  func file(_ s: String) -> URL { out.appendingPathComponent(s) }
  func stats(_ values: [Double]) -> [Double] {
    let sorted = values.sorted()
    return [0.50, 0.95, 0.99].map { sorted[Int(ceil(Double(values.count) * $0)) - 1] }
  }
  let c = try Crossing()
  guard let device = MTLCreateSystemDefaultDevice() else { throw Fault.unavailable }
  let renderer = SCNRenderer(device: device, options: nil)
  let stage = Stage()
  renderer.scene = stage.scene
  renderer.pointOfView = stage.camera
  precondition(renderer.renderingAPI == .metal)
  func render(_ t: Double) -> NSImage {
    renderer.snapshot(
      atTime: t, with: CGSize(width: 1280, height: 720), antialiasingMode: .multisampling2X)
  }
  func snap(_ name: String, _ t: Double) throws {
    stage.refresh(c, t)
    let image = render(t)
    guard let data = image.tiffRepresentation, let bitmap = NSBitmapImageRep(data: data),
      let png = bitmap.representation(using: .png, properties: [:])
    else { throw Fault.unavailable }
    try png.write(to: file(name + ".png"))
  }
  try snap("01-river", 0)
  let cold = now()
  precondition(c.observe())
  precondition(kq_observe(c.projection, 120, 1, "echo") == 0)
  precondition(kq_observe(c.projection, 120, 2, "unknown") == 0)
  precondition(kq_observe(c.projection, 121, 2, "carrier") == 0)
  precondition(kq_observe(c.projection, 60, 2, "carrier") == 0)
  precondition(kq_permits("carrier", UInt32(KQ_CARRY), 0.44, 8, 1) == 1)
  precondition(kq_permits("carrier", UInt32(KQ_CARRY), 0.45, 8, 1) == 0)
  precondition(kq_permits("echo", UInt32(KQ_CARRY), 0, 0, 1) == 0)
  precondition(kq_permits("echo", UInt32(KQ_SURVEY), 1, 0, 0) == 0)
  precondition(kq_permits("porter", UInt32(KQ_TOW), 0.32, 15, 1) == 1)
  precondition(kq_permits("porter", UInt32(KQ_TOW), 0.32, 15.01, 1) == 0)
  let world = xyz(2, 3, 4)
  precondition(world.x == 2 && world.y == 4 && world.z == -3)
  let local = stage.hero.body.convertPosition(world, from: nil)
  let back = stage.hero.body.convertPosition(local, to: nil)
  precondition(abs(back.x - 2) < 1e-5 && abs(back.y - 4) < 1e-5 && abs(back.z + 3) < 1e-5)
  for bad in [
    Look(schema: "finalverse.avatar/2"), Look(height_cm: 1), Look(edge: "NaN"), Look(hat: "alien"),
  ] {
    precondition((try? Form.read(JSONEncoder().encode(bad))) == nil)
  }
  let sample = Look(family: "echo", seed: 7, color: "#328371", hat: "hood")
  let echo = try Form.read(JSONEncoder().encode(sample))
  precondition(echo.id == 1)
  let fixture = Binding(
    schema: "kinetiq.binding/1", edition: "example", stable_key: "other", kind: "rooted",
    edge: "#55abff", greeting: "two pulses", revision: 71)
  let tree = try Form.read(JSONEncoder().encode(fixture))
  c.tryForm(echo)
  try snap("02-preview", 1)
  c.accept()
  c.act()
  precondition(c.state.surveyed && !c.carrying && c.observe())
  try snap("03-echo", 2)
  c.tryForm(tree)
  c.accept()
  c.act()
  precondition(!c.state.witnessed && c.state.revision == 3 && c.observe())
  c.tryForm(Form(id: 3))
  c.accept()
  c.act()
  precondition(!c.carrying)
  try snap("04-porter", 3)
  c.tryForm(Form())
  c.accept()
  c.act()
  c.update(2.5)
  c.tryForm(echo)
  c.accept()
  c.release()
  precondition(c.carrying && c.moving && c.state.active.id == 0 && c.observe())
  c.preview = nil
  try snap("05-carry", 4)
  c.update(2.5)
  c.release()
  c.tryForm(tree)
  c.accept()
  c.act()
  precondition(c.state.witnessed && c.state.station == 1 && c.observe())
  precondition(kq_round_trip(c.projection, "kinetiq.river.guest", "river.visitor") == 1)
  try snap("06-rooted", 5)
  try c.save(file("rehearsal.json"))
  let fresh = try Crossing()
  try fresh.resume(file("rehearsal.json"))
  precondition(
    fresh.state.witnessed && fresh.state.station == 1 && fresh.state.active == tree
      && fresh.observe())
  let bench = try Crossing()
  bench.act()
  var updates = [Double]()
  var frames = [Double]()
  for i in 0..<300 {
    autoreleasepool {
      let t = 6 + Double(i) / 60
      let a = now()
      bench.update(1 / 60)
      stage.refresh(bench, t)
      SCNTransaction.flush()
      let b = now()
      updates.append((b - a) * 1000)
      if i % 10 == 0 {
        _ = render(t)
        frames.append((now() - b) * 1000)
      }
    }
  }
  print("Device", device.name, "Metal, offscreen 1280 × 720, 2× MSAA requested")
  print("Elapsed to first PNG from Swift entry in s", cold)
  print(
    "Three forms on stage, one carrier moving, two background figures. Zero autonomous planners.")
  print("p50 p95 p99 in ms, guest update and graph flush n=300", stats(updates))
  print("p50 p95 p99 in ms, synchronous snapshot n=30", stats(frames))
  print(
    "Passed four roles, two schema previews, rejected occupied switch, delivery, guest restoration, Core v1 roundtrip"
  )
}

final class Player: NSObject, NSApplicationDelegate {
  let c: Crossing, stage = Stage(), saveURL: URL
  let window = NSWindow(
    contentRect: NSRect(x: 0, y: 0, width: 1120, height: 770),
    styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
  let info = NSTextField(labelWithString: ""), hint = NSTextField(labelWithString: "")
  var buttons = [NSButton](), timer: Timer?
  var clock = 0.0, tick = 0.0, previous = 0.0
  init(_ crossing: Crossing, _ path: URL) {
    c = crossing
    saveURL = path
    super.init()
  }
  func applicationDidFinishLaunching(_ n: Notification) {
    window.title = "River Voices   •   The Promise at the Crossing   /   Private guest rehearsal"
    window.appearance = NSAppearance(named: .darkAqua)
    window.backgroundColor = rgb("#121d30")
    window.minSize = CGSize(width: 1080, height: 660)
    let v = SCNView(
      frame: .zero,
      options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
    v.scene = stage.scene
    v.pointOfView = stage.camera
    v.antialiasingMode = .multisampling2X
    v.isPlaying = true
    v.preferredFramesPerSecond = 60
    let row = NSStackView()
    let content = window.contentView!
    row.spacing = 8
    row.orientation = .horizontal
    for (i, title) in [
      "Try another form", "Confirm", "Cancel", "Carry lamp", "Set down", "Greet", "Restore",
      "Open look", "Save", "Reduce motion",
    ].enumerated() {
      let b = NSButton(title: title, target: self, action: #selector(press(_:)))
      b.bezelStyle = .rounded
      b.tag = i
      b.keyEquivalent = ["t", "c", "x", "a", "d", "g", "r", "o", "s", "m"][i]
      b.keyEquivalentModifierMask = []
      b.toolTip = "Press " + b.keyEquivalent.uppercased()
      buttons.append(b)
      row.addArrangedSubview(b)
    }
    info.font = .systemFont(ofSize: 16, weight: .medium)
    info.textColor = rgb("#ffdcaa")
    hint.font = .systemFont(ofSize: 15)
    hint.textColor = rgb("#e2ecff")
    for item in [v, info, hint, row] as [NSView] {
      content.addSubview(item)
      item.translatesAutoresizingMaskIntoConstraints = false
    }
    NSLayoutConstraint.activate([
      v.topAnchor.constraint(equalTo: content.topAnchor),
      v.leadingAnchor.constraint(equalTo: content.leadingAnchor),
      v.trailingAnchor.constraint(equalTo: content.trailingAnchor),
      v.bottomAnchor.constraint(equalTo: info.topAnchor, constant: -18),
      info.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 24),
      hint.leadingAnchor.constraint(equalTo: info.leadingAnchor),
      info.bottomAnchor.constraint(equalTo: hint.topAnchor, constant: -7),
      hint.bottomAnchor.constraint(equalTo: row.topAnchor, constant: -14),
      row.centerXAnchor.constraint(equalTo: content.centerXAnchor),
      row.bottomAnchor.constraint(equalTo: content.bottomAnchor, constant: -17),
    ])
    let menu = NSMenu()
    let item = NSMenuItem()
    let sub = NSMenu()
    sub.addItem(
      withTitle: "Quit River", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
    item.submenu = sub
    menu.addItem(item)
    NSApp.mainMenu = menu
    stage.reduced = NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
    window.center()
    window.makeKeyAndOrderFront(nil)
    NSApp.activate(ignoringOtherApps: true)
    previous = now()
    timer = Timer.scheduledTimer(withTimeInterval: 1 / 60, repeats: true) { [weak self] _ in
      self?.frame()
    }
    frame()
  }
  func frame() {
    let t = now()
    let dt = min(0.1, t - previous)
    previous = t
    clock += dt
    tick += dt
    if tick >= 60 {
      guard c.observe() else {
        timer?.invalidate()
        hint.stringValue = "Projection stopped. Reopen the last safe save."
        buttons.forEach { $0.isEnabled = false }
        return
      }
      tick -= 60
    }
    c.update(dt)
    stage.refresh(c, clock)
    info.stringValue =
      c.status + (c.preview == nil ? "" : "   /   Preview · " + forms[c.shown.id].capitalized)
    hint.stringValue = c.note
    let trying = c.preview != nil
    buttons[1].isEnabled = trying && !c.carrying
    buttons[2].isEnabled = trying
    buttons[3].title = actions[c.state.active.id]
    buttons[3].isEnabled = !trying && !c.carrying
    buttons[4].isEnabled = c.carrying && !c.moving
    buttons[6].isEnabled = c.state.last != nil
    buttons[8].isEnabled = !trying && !c.carrying
    buttons[9].title = stage.reduced ? "Full motion" : "Reduce motion"
  }
  @objc func press(_ sender: NSButton) {
    switch sender.tag {
    case 0:
      var f = c.shown
      f.id = (f.id + 1) % forms.count
      c.tryForm(f)
    case 1: c.accept()
    case 2:
      c.preview = nil
      c.note = "No changes made."
    case 3: c.act()
    case 4: c.release()
    case 5: c.pulse = 1.2
    case 6: if let last = c.state.last { c.tryForm(last) }
    case 7:
      let panel = NSOpenPanel()
      panel.allowedContentTypes = [.json]
      panel.canChooseDirectories = false
      guard panel.runModal() == .OK, let file = panel.url else { return }
      do {
        let input = try FileHandle(forReadingFrom: file)
        defer { try? input.close() }
        c.tryForm(try Form.read(input.read(upToCount: 4096) ?? Data()))
      } catch {
        c.preview = nil
        c.note = "Unsupported look. Your active form is unchanged."
      }
    case 8:
      do {
        try c.save(saveURL)
        c.note = "Saved to this guest rehearsal. Reopen River to resume."
      } catch { c.note = "Could not save. Your current session is still active." }
    default: stage.reduced.toggle()
    }
    frame()
  }
  func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
let args = CommandLine.arguments
if args.count == 3 && args[1] == "--check" {
  try check(URL(fileURLWithPath: args[2]))
} else if args.count == 3 && args[1] == "--verify-look" {
  let look = try Form.read(Data(contentsOf: URL(fileURLWithPath: args[2])))
  print("Preview", forms[look.id], look.look.edge)
} else if args.count == 3 && args[1] == "--verify-resume" {
  let c = try Crossing()
  try c.resume(URL(fileURLWithPath: args[2]))
  precondition(c.state.witnessed && c.state.station == 1 && c.state.active.id == 2 && c.observe())
  print("Restart passed", c.status)
} else if args.count == 1 {
  let app = NSApplication.shared
  let save = URL(fileURLWithPath: args[0]).deletingLastPathComponent().appendingPathComponent(
    "guest-save.json")
  let crossing = try Crossing()
  if FileManager.default.fileExists(atPath: save.path) {
    do { try crossing.resume(save) } catch {
      crossing.note = "Saved guest session unreadable. A fresh rehearsal is open."
    }
  }
  let player = Player(crossing, save)
  app.setActivationPolicy(.regular)
  app.delegate = player
  withExtendedLifetime(player) { app.run() }
} else {
  exit(64)
}
