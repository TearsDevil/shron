import AppKit
// swift tools/shadows.swift <source directory> <output directory>
let root = URL(fileURLWithPath:CommandLine.arguments[1])
let out = URL(fileURLWithPath:CommandLine.arguments[2])
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let sources = ["day":"bg_izba_day.jpg","night":"bg_izba_night.jpg","burning":"stove_burning_chromakey.jpg","dying":"stove_dying_chromakey.jpg","cold":"stove_cold_chromakey.jpg","prepared":"stove_prepared_chromakey.jpg","damaged":"stove_damaged_chromakey.jpg","bed":"cot_bed_free_chromakey.jpg","open":"chest_open_chromakey.jpg","chest":"chest_closed_chromakey.jpg","hatch":"hatch_open_chromakey.jpg","door":"door_closed_chromakey.jpg"]
for (name,file) in sources {
    let input = NSBitmapImageRep(data:try Data(contentsOf:root.appendingPathComponent(file)))!.cgImage!
    let bg = ["day","night"].contains(name)
    let w = bg ? 540 : (["chest","open"].contains(name) ? 164 : name=="door" ? 150 : 224)
    let h = Int(round(Double(w*input.height)/Double(input.width)))
    let ctx = CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.interpolationQuality = .high
    ctx.draw(input,in:CGRect(x:0,y:0,width:w,height:h))
    let p = ctx.data!.assumingMemoryBound(to:UInt8.self)
    if !bg {
        for i in stride(from:0,to:w*h*4,by:4) {
            let r = Int(p[i]), g = Int(p[i+1]), b = Int(p[i+2])
            let spill = max(0,min(r,b)-g-12)
            let a = max(0,255-spill*5/4)
            p[i+3] = UInt8(a)
            for (j,c) in [r,g,b].enumerated() {
                let clean = j==1 ? c : max(0,c-spill)
                p[i+j] = UInt8((clean/5*5)*a/255)
            }
        }
    }
    let data = NSBitmapImageRep(cgImage:ctx.makeImage()!).representation(using:bg ? .jpeg : .png,properties:[.compressionFactor:0.78])!
    print(name,w,h,data.count)
    try data.write(to:out.appendingPathComponent(name+(bg ? ".jpg" : ".png")))
}
