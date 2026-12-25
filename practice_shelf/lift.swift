// Uses the Mac's own Vision framework. For each photo it saves two masks:
//   <name>.subject.png  everything Vision thinks is "the subject" (each separate thing has its own number)
//   <name>.person.png   the parts that are a person, such as a hand
// The graphics chip stays free: this works on the ordinary processor, or else on the neural engine.
import Foundation
import Vision
import CoreImage
import CoreML
import AppKit
let a = CommandLine.arguments, out = URL(fileURLWithPath: a[1]), ctx = CIContext(options: [.useSoftwareRenderer: true])
func offTheGraphicsChip(_ r: VNRequest) throws {
  for (stage, devices) in try r.supportedComputeStageDevices {
    let free = devices.filter { if case .gpu = $0 { return false } else { return true } }
    r.setComputeDevice(free.first { if case .cpu = $0 { return true } else { return false } } ?? free[0], for: stage)
  }
}
func save(_ b: CVPixelBuffer, _ u: URL, scale: Bool) {
  var ci = CIImage(cvPixelBuffer: b)
  if scale { ci = ci.applyingFilter("CIColorMatrix", parameters: [:]) }
  if let cg = ctx.createCGImage(ci, from: ci.extent, format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!) {
    try? NSBitmapImageRep(cgImage: cg).representation(using: .png, properties: [:])?.write(to: u)
  }
}
DispatchQueue.concurrentPerform(iterations: a.count - 2) { i in
  autoreleasepool {
    let u = URL(fileURLWithPath: a[i + 2]), n = u.deletingPathExtension().lastPathComponent
    let h = VNImageRequestHandler(url: u)
    let fg = VNGenerateForegroundInstanceMaskRequest(), ps = VNGeneratePersonSegmentationRequest()
    ps.qualityLevel = .accurate; ps.outputPixelFormat = kCVPixelFormatType_OneComponent8
    do { try offTheGraphicsChip(fg); try offTheGraphicsChip(ps); try h.perform([fg, ps]) } catch { print(n, "failed", error); return }
    var k = 0
    if let r = fg.results?.first {
      k = r.allInstances.count
      for j in r.allInstances { if let m = try? r.generateScaledMaskForImage(forInstances: IndexSet(integer: j), from: h) {
        save(m, out.appendingPathComponent("\(n).subject\(j).png"), scale: false) } }
    }
    if let p = ps.results?.first { save(p.pixelBuffer, out.appendingPathComponent("\(n).person.png"), scale: false) }
    print(n, "things found:", k)
  }
}
