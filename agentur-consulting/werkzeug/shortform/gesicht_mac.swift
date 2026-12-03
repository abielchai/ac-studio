// Gesichtssuche mit dem Vision-Framework von macOS (Ersatz für gesicht.py, das die Haar-Kaskade von OpenCV 4 braucht).
// Aufruf: gesicht_mac <Ordner mit 000001.jpg ...> <Mittelwerte.txt> <aus.json>   -> je Bild [x, y, Breite, Helligkeit] wie gesicht.py
import Foundation
import Vision
import CoreGraphics
import ImageIO

let a = CommandLine.arguments
let ordner = a[1]
let hell = (try! String(contentsOfFile: a[2], encoding: .utf8)).split(separator: "\n").map { Double($0) ?? 0 }
let dateien = (try! FileManager.default.contentsOfDirectory(atPath: ordner)).filter { $0.hasSuffix(".jpg") }.sorted()
var zeilen: [String] = []
var ohne = 0
for (i, d) in dateien.enumerated() {
    let url = URL(fileURLWithPath: ordner + "/" + d) as CFURL
    guard let src = CGImageSourceCreateWithURL(url, nil), let bild = CGImageSourceCreateImageAtIndex(src, 0, nil) else { zeilen.append("[null, null, null, 0]"); continue }
    let req = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: bild, options: [:]).perform([req])
    let h = i < hell.count ? hell[i] : 0
    if let f = (req.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width }) {
        let b = f.boundingBox
        zeilen.append(String(format: "[%.4f, %.4f, %.4f, %.2f]", b.midX, 1 - b.midY, b.width, h))
    } else { zeilen.append(String(format: "[null, null, null, %.2f]", h)); ohne += 1 }
}
try! ("[" + zeilen.joined(separator: ", ") + "]").write(toFile: a[3], atomically: true, encoding: .utf8)
print(a[3], dateien.count, ohne, "ohne Gesicht")
