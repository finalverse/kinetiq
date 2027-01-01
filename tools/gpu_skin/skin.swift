// Linear blend skinning on the GPU, read back to the CPU. KINETIQ 14.
//
//   swiftc -O skin.swift -o gpu_skin -framework Metal
//   gpu_skin IN.bin OUT.bin
//
// IN.bin, little endian: u32 vertices, u32 joints, u32 influences, then
//   float32 positions [vertices*3], u32 joint index per influence [vertices*influences]
//   (0xFFFFFFFF = no joint), float32 weight per influence [vertices*influences],
//   float32 matrices [joints*12] as 3x4 rows (rotation | translation).
// OUT.bin: float32 positions [vertices*3], float32 used weight [vertices].
// The sum of the weights of the listed joints divides the result, exactly as the
// CPU reference does, so a vertex partly owned by an unlisted joint is skinned by
// the listed ones alone.
import Foundation
import Metal

let source = """
#include <metal_stdlib>
using namespace metal;
struct Header { uint vertices, joints, influences; };
kernel void skin(constant Header &h [[buffer(0)]], const device float *pos [[buffer(1)]],
                 const device uint *joint [[buffer(2)]], const device float *weight [[buffer(3)]],
                 const device float *m [[buffer(4)]], device float *out [[buffer(5)]], device float *used [[buffer(6)]],
                 uint i [[thread_position_in_grid]]) {
  if (i >= h.vertices) return;
  float3 v = float3(pos[3*i], pos[3*i+1], pos[3*i+2]);
  float3 acc = 0; float w = 0;
  for (uint k = 0; k < h.influences; k++) {
    uint j = joint[i*h.influences + k]; float wk = weight[i*h.influences + k];
    if (j == 0xFFFFFFFFu || wk == 0) continue;
    const device float *a = m + 12*j;
    float3 r = float3(a[0]*v.x + a[1]*v.y + a[2]*v.z + a[3], a[4]*v.x + a[5]*v.y + a[6]*v.z + a[7], a[8]*v.x + a[9]*v.y + a[10]*v.z + a[11]);
    acc += wk * r; w += wk;
  }
  float3 p = w > 0 ? acc / w : v;
  out[3*i] = p.x; out[3*i+1] = p.y; out[3*i+2] = p.z; used[i] = w;
}
"""
let args = CommandLine.arguments
guard args.count == 3 else { FileHandle.standardError.write("gpu_skin IN.bin OUT.bin\n".data(using: .utf8)!); exit(2) }
let data = try Data(contentsOf: URL(fileURLWithPath: args[1]))
func u32(_ at: Int) -> Int { Int(data[at]) | Int(data[at+1]) << 8 | Int(data[at+2]) << 16 | Int(data[at+3]) << 24 }
let nv = u32(0), nj = u32(4), ni = u32(8)
var off = 12
func take(_ bytes: Int) -> Data { let d = data.subdata(in: off..<off+bytes); off += bytes; return d }
let pos = take(nv*12), joints = take(nv*ni*4), weights = take(nv*ni*4), mats = take(nj*48)
guard off == data.count else { FileHandle.standardError.write("input size does not match its header\n".data(using: .utf8)!); exit(2) }
guard let device = MTLCreateSystemDefaultDevice(), let queue = device.makeCommandQueue() else { exit(3) }
let library = try device.makeLibrary(source: source, options: nil)
let pipeline = try device.makeComputePipelineState(function: library.makeFunction(name: "skin")!)
var header: [UInt32] = [UInt32(nv), UInt32(nj), UInt32(ni)]
func buffer(_ d: Data) -> MTLBuffer { d.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: max(4, d.count), options: .storageModeShared)! } }
let bPos = buffer(pos), bJ = buffer(joints), bW = buffer(weights), bM = buffer(mats)
let bOut = device.makeBuffer(length: max(4, nv*12), options: .storageModeShared)!, bUsed = device.makeBuffer(length: max(4, nv*4), options: .storageModeShared)!
let cmd = queue.makeCommandBuffer()!, enc = cmd.makeComputeCommandEncoder()!
enc.setComputePipelineState(pipeline)
enc.setBytes(&header, length: 12, index: 0)
enc.setBuffer(bPos, offset: 0, index: 1); enc.setBuffer(bJ, offset: 0, index: 2); enc.setBuffer(bW, offset: 0, index: 3)
enc.setBuffer(bM, offset: 0, index: 4); enc.setBuffer(bOut, offset: 0, index: 5); enc.setBuffer(bUsed, offset: 0, index: 6)
let width = min(pipeline.maxTotalThreadsPerThreadgroup, 256)
enc.dispatchThreads(MTLSize(width: nv, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: width, height: 1, depth: 1))
enc.endEncoding(); cmd.commit(); cmd.waitUntilCompleted()
guard cmd.status == .completed else { FileHandle.standardError.write("GPU command failed\n".data(using: .utf8)!); exit(4) }
var out = Data(bytes: bOut.contents(), count: nv*12); out.append(Data(bytes: bUsed.contents(), count: nv*4))
try out.write(to: URL(fileURLWithPath: args[2]))
print("gpu_skin \(device.name) vertices=\(nv) joints=\(nj)")
