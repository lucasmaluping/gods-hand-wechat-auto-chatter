import Vision
import AppKit

// 上帝之手专属 OCR 桥接工具
// 用途: 读取屏幕指定区域的文本
// 使用: ./ocr_tool <image_path>

func recognizeText(imageUri: String) {
    let url = URL(fileURLWithPath: imageUri)
    guard let image = NSImage(contentsOf: url),
          let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("ERROR: 无法加载图片 \(imageUri)")
        return
    }

    let requestHandler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    let request = VNRecognizeTextRequest { (request, error) in
        guard let observations = request.results as? [VNRecognizedTextObservation] else { return }
        for observation in observations {
            guard let topCandidate = observation.topCandidates(1).first else { continue }
            print(topCandidate.string)
        }
    }
    
    // 设置为准确优先
    request.recognitionLevel = .accurate
    // 自动检测语言（支持中英文）
    request.recognitionLanguages = ["zh-Hans", "en-US"]

    do {
        try requestHandler.perform([request])
    } catch {
        print("ERROR: OCR 执行失败: \(error)")
    }
}

let args = CommandLine.arguments
if args.count > 1 {
    recognizeText(imageUri: args[1])
} else {
    print("上帝之手 OCR 工具")
    print("用法: ./ocr_tool <图片路径>")
}
