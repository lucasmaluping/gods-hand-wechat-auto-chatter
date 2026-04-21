import AppKit
import Foundation

// 微信未读红点的典型颜色特征 (R: ~250, G: ~81, B: ~81)
// 我们寻找接近此颜色的像素
func isRedBadge(r: CGFloat, g: CGFloat, b: CGFloat) -> Bool {
    return r > 0.9 && g < 0.4 && b < 0.4
}

guard CommandLine.arguments.count > 1 else {
    print("Usage: unread_detector <image_path>")
    exit(1)
}

let imagePath = CommandLine.arguments[1]
guard let image = NSImage(contentsOfFile: imagePath),
      let tiffData = image.tiffRepresentation,
      let bitmap = NSBitmapImageRep(data: tiffData) else {
    print("Error: Could not load image")
    exit(1)
}

let width = bitmap.pixelsWide
let height = bitmap.pixelsHigh
var clusters: [(Int, Int)] = []

// 步进扫描，平衡速度与精度 (每 2 像素采点一次)
for y in stride(from: 0, to: Int(height), by: 2) {
    for x in stride(from: 0, to: Int(width), by: 2) {
        let color = bitmap.colorAt(x: x, y: y)
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        color?.getRed(&r, green: &g, blue: &b, alpha: &a)
        
        let ir = Int(r * 255)
        let ig = Int(g * 255)
        let ib = Int(b * 255)
        
        // 发现红点像素 (针对微信红点色值优化)
        if ir > 180 && ir > ig + 40 && ir > ib + 40 {
            clusters.append((x, y))
        }
    }
}

if clusters.isEmpty {
    print("NO_UNREAD")
} else {
    var rawCenters: [(Int, Int, Int)] = [] // (x_sum, y_sum, count)
    for point in clusters {
        // 寻找附近的聚类中心
        if let idx = rawCenters.firstIndex(where: { 
            let cx = $0.0 / $0.2
            let cy = $0.1 / $0.2
            return abs(cx - point.0) < 40 && abs(cy - point.1) < 40 
        }) {
            let old = rawCenters[idx]
            rawCenters[idx] = (old.0 + point.0, old.1 + point.1, old.2 + 1)
        } else {
            rawCenters.append((point.0, point.1, 1))
        }
    }
    
    // 过滤掉太小的噪点并映射到圆心
    let centers = rawCenters.filter { $0.2 > 5 }.map { ($0.0 / $0.2, $0.1 / $0.2) }
    
    // 按 Y 坐标排序，确保从上往下处理
    let sortedCenters = centers.sorted { $0.1 < $1.1 }
    let output = sortedCenters.map { "\($0.0),\($0.1)" }.joined(separator: ";")
    
    if output.isEmpty {
        print("NO_UNREAD")
    } else {
        print(output)
    }
}
