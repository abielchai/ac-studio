// Bildanalyse mit dem Vision-Framework von macOS, für das Werkzeug `ac`.
// Liest Einzelbilder als rohes RGB0 (4 Byte je Pixel) von der Standardeingabe, so wie ffmpeg sie mit
// `-pix_fmt rgb0 -f rawvideo -` ausgibt, und schreibt je Bild eine JSON-Zeile.
//
// Aufruf:  ac_vision <gesicht|alles> <Breite> <Höhe>
//   gesicht  nur Gesichter mit Augen
//   alles    Gesichter und Schrift (für `ac pruefen`)
//
// Ausgabe je Bild (Koordinaten 0..1, Ursprung oben links):
//   {"i":0,"g":[[x,y,b,h,sicher,gier,roll,lx,ly,rx,ry],...],"t":[[x,y,b,h,"Text",sicher],...]}
//   g = Gesichter; gier/roll in Grad (null, wenn Vision keinen Wert liefert); lx..ry = Pupillen (null, wenn keine)
//   t = erkannte Schriftzeilen [x,y,b,h,"Text",sicher]
import Foundation
import Vision
import CoreGraphics

let a = CommandLine.arguments
guard a.count == 4, let B = Int(a[2]), let H = Int(a[3]), B > 0, H > 0 else {
    FileHandle.standardError.write("Aufruf: ac_vision <gesicht|alles> <Breite> <Höhe>\n".data(using: .utf8)!)
    exit(2)
}
let mitSchrift = a[1] == "alles"
let groesse = B * H * 4
let farbraum = CGColorSpaceCreateDeviceRGB()
let ein = FileHandle.standardInput

func lies(_ n: Int) -> Data? {
    var d = Data(capacity: n)
    while d.count < n {
        let teil = ein.readData(ofLength: n - d.count)
        if teil.isEmpty { return nil }
        d.append(teil)
    }
    return d
}

func f(_ v: Double) -> String { String(format: "%.4f", v) }
func grad(_ n: NSNumber?) -> String { n == nil ? "null" : String(format: "%.1f", n!.doubleValue * 180 / Double.pi) }
func esc(_ s: String) -> String {
    var o = ""
    for c in s.unicodeScalars {
        switch c {
        case "\"": o += "\\\""
        case "\\": o += "\\\\"
        case "\n", "\r", "\t": o += " "
        default: o.unicodeScalars.append(c)
        }
    }
    return o
}

var i = 0
let aus = FileHandle.standardOutput
while let daten = lies(groesse) {
    guard let anbieter = CGDataProvider(data: daten as CFData),
          let bild = CGImage(width: B, height: H, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: B * 4,
                             space: farbraum,
                             bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue),
                             provider: anbieter, decode: nil, shouldInterpolate: false, intent: .defaultIntent)
    else { aus.write("{\"i\":\(i),\"g\":[],\"t\":[]}\n".data(using: .utf8)!); i += 1; continue }

    let gReq = VNDetectFaceLandmarksRequest()
    var reqs: [VNRequest] = [gReq]
    let tReq = VNRecognizeTextRequest()
    if mitSchrift {
        tReq.recognitionLevel = .fast
        tReq.recognitionLanguages = ["de-DE", "en-US"]
        tReq.usesLanguageCorrection = false
        reqs.append(tReq)
    }
    try? VNImageRequestHandler(cgImage: bild, options: [:]).perform(reqs)

    var gs: [String] = []
    for g in gReq.results ?? [] {
        let bb = g.boundingBox
        var augen = "null,null,null,null"
        if let lm = g.landmarks, let l = lm.leftPupil, let r = lm.rightPupil,
           let lp = l.normalizedPoints.first, let rp = r.normalizedPoints.first {
            // Punkte relativ zum Gesichtsrahmen -> Bild, Ursprung oben links. Vision: „left“ = linkes Auge der Person.
            let lx = bb.minX + Double(lp.x) * bb.width, ly = 1 - (bb.minY + Double(lp.y) * bb.height)
            let rx = bb.minX + Double(rp.x) * bb.width, ry = 1 - (bb.minY + Double(rp.y) * bb.height)
            augen = "\(f(lx)),\(f(ly)),\(f(rx)),\(f(ry))"
        }
        gs.append("[\(f(bb.minX)),\(f(1 - bb.maxY)),\(f(bb.width)),\(f(bb.height)),\(String(format: "%.3f", g.confidence)),\(grad(g.yaw)),\(grad(g.roll)),\(augen)]")
    }
    var ts: [String] = []
    if mitSchrift {
        for t in tReq.results ?? [] {
            guard let kand = t.topCandidates(1).first else { continue }
            let bb = t.boundingBox
            ts.append("[\(f(bb.minX)),\(f(1 - bb.maxY)),\(f(bb.width)),\(f(bb.height)),\"\(esc(kand.string))\",\(String(format: "%.2f", kand.confidence))]")
        }
    }
    aus.write("{\"i\":\(i),\"g\":[\(gs.joined(separator: ","))],\"t\":[\(ts.joined(separator: ","))]}\n".data(using: .utf8)!)
    i += 1
}
