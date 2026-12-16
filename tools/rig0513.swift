import AppKit
// swift rig0513.swift <directory with original D6 sheets> <output directory>
let src=URL(fileURLWithPath:CommandLine.arguments[1])
let out=URL(fileURLWithPath:CommandLine.arguments[2])
func context(_ w:Int,_ h:Int)->CGContext {
    CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
}
let sheet=context(192,192)
for (row,sex) in ["MALE","FEMALE"].enumerated(){
    let data=try Data(contentsOf:src.appendingPathComponent("D6_\(sex)_RIG_CLOTHING_ATLAS.png"))
    let image=NSBitmapImageRep(data:data)!.cgImage!
    precondition(image.width==1152 && image.height==864)
    let c=context(1152,864)
    c.draw(image,in:CGRect(x:0,y:0,width:1152,height:864))
    let p=c.data!.assumingMemoryBound(to:UInt8.self)
    for i in stride(from:0,to:1152*864*4,by:4){
        let r=Int(p[i]),g=Int(p[i+1]),b=Int(p[i+2])
        let excess=g-max(r,b)
        if excess<15 || g<68 {continue}
        let a=255-min(255,(excess-15)*3)
        p[i+3]=UInt8(a)
        p[i]=UInt8(r*a/255)
        p[i+1]=UInt8(min(g,max(r,b)+4)*a/255)
        p[i+2]=UInt8(b*a/255)
    }
    let clean=c.makeImage()!
    // Crop guides at one third resolution. Use actual alpha bounds after despill.
    let boxes=[[216,100,48,88],[24,195,48,90],row==0 ? [307,201,66,75]:[306,217,63,51]]
    for (col,box) in boxes.enumerated(){
        var x0=1152,y0=864,x1=0,y1=0
        for y in box[1]*3..<(box[1]+box[3])*3 {
            for x in box[0]*3..<(box[0]+box[2])*3 where p[(y*1152+x)*4+3]>110 {
                x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y)
            }
        }
        precondition(x0<x1 && y0<y1)
        print(sex,col,x0,y0,x1,y1)
        let part=clean.cropping(to:CGRect(x:x0-2,y:y0-2,width:x1-x0+5,height:y1-y0+5))!
        sheet.interpolationQuality = .high
        sheet.draw(part,in:CGRect(x:col*64+4,y:96-row*96+4,width:56,height:88))
    }
}
try NSBitmapImageRep(cgImage:sheet.makeImage()!).representation(using:.png,properties:[:])!.write(to:out.appendingPathComponent("stride.png"))
