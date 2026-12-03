# -*- coding: utf-8 -*-
"""Sprecher freistellen mit der Personen-Erkennung von macOS (Vision, Qualität „accurate“). Nur Mac.
matte(bgr) -> float32 0..1 in Bildgröße. Für dunkles N-Log-Material vorher aufhellen (hell())."""
import numpy as np, cv2
import Vision, Quartz
from Foundation import NSData


def hell(bgr):
    """N-Log grob auf Anzeige-Kontrast bringen, nur damit die Erkennung die Person sieht."""
    x = bgr.astype(np.float32) / 255
    lo, hi = np.percentile(x, 1), np.percentile(x, 99.5)
    x = np.clip((x - lo) / max(hi - lo, 1e-3), 0, 1) ** 0.8
    return (x * 255).astype(np.uint8)


def matte(bgr):
    ok, buf = cv2.imencode(".png", bgr)
    data = NSData.dataWithBytes_length_(buf.tobytes(), len(buf))
    src = Quartz.CGImageSourceCreateWithData(data, None)
    img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
    req = Vision.VNGeneratePersonSegmentationRequest.alloc().initWithCompletionHandler_(None)
    req.setQualityLevel_(Vision.VNGeneratePersonSegmentationRequestQualityLevelAccurate)
    req.setOutputPixelFormat_(Quartz.kCVPixelFormatType_OneComponent8)
    h = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
    ok, err = h.performRequests_error_([req], None)
    assert ok, err
    pb = req.results()[0].pixelBuffer()
    Quartz.CVPixelBufferLockBaseAddress(pb, 0)
    w, hh, bpr = Quartz.CVPixelBufferGetWidth(pb), Quartz.CVPixelBufferGetHeight(pb), Quartz.CVPixelBufferGetBytesPerRow(pb)
    base = Quartz.CVPixelBufferGetBaseAddress(pb)
    a = np.frombuffer(base.as_buffer(bpr * hh), dtype=np.uint8).reshape(hh, bpr)[:, :w].copy()
    Quartz.CVPixelBufferUnlockBaseAddress(pb, 0)
    return cv2.resize(a, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255


def ocr(bgr, sprachen=("de-DE", "en-US")):
    """Texterkennung von macOS: Liste (text, x0, y0, x1, y1) in Pixeln, y von oben."""
    ok, buf = cv2.imencode(".png", bgr)
    data = NSData.dataWithBytes_length_(buf.tobytes(), len(buf))
    img = Quartz.CGImageSourceCreateImageAtIndex(Quartz.CGImageSourceCreateWithData(data, None), 0, None)
    req = Vision.VNRecognizeTextRequest.alloc().initWithCompletionHandler_(None)
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setRecognitionLanguages_(list(sprachen)); req.setUsesLanguageCorrection_(False)
    h = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
    ok, err = h.performRequests_error_([req], None)
    assert ok, err
    H, W = bgr.shape[:2]
    out = []
    for o in req.results():
        b = o.boundingBox()
        out.append((o.topCandidates_(1)[0].string(), b.origin.x * W, (1 - b.origin.y - b.size.height) * H,
                    (b.origin.x + b.size.width) * W, (1 - b.origin.y) * H))
    return out


def gesichter(bgr):
    """Gesichter mit macOS Vision: Liste (x, y, w, h) in Pixeln, y von oben."""
    ok, buf = cv2.imencode(".png", bgr)
    data = NSData.dataWithBytes_length_(buf.tobytes(), len(buf))
    img = Quartz.CGImageSourceCreateImageAtIndex(Quartz.CGImageSourceCreateWithData(data, None), 0, None)
    req = Vision.VNDetectFaceRectanglesRequest.alloc().initWithCompletionHandler_(None)
    h = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
    ok, err = h.performRequests_error_([req], None)
    H, W = bgr.shape[:2]
    out = []
    for o in (req.results() or []):
        b = o.boundingBox()
        out.append((int(b.origin.x * W), int((1 - b.origin.y - b.size.height) * H), int(b.size.width * W), int(b.size.height * H)))
    return out
