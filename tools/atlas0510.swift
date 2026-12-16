import AppKit
// swift tools/atlas0510.swift INPUT OUTPUT
let src=URL(fileURLWithPath:CommandLine.arguments[1]), out=URL(fileURLWithPath:CommandLine.arguments[2])
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let files=["SHR_051_SCREEN_08_WORLD_MAP.png","SHR_051_SCREEN_09_EXPEDITION_PREP.png"]
func canvas(_ w:Int,_ h:Int)->CGContext{
 let c=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
 c.interpolationQuality = .high
 return c
}
var images=[CGImage]()
for (n,name) in files.enumerated(){
 let a=NSBitmapImageRep(data:try Data(contentsOf:src.appendingPathComponent(name)))!.cgImage!
 let w=a.width,h=a.height
 let sizes=Array(repeating:(756,1344),count:2)
 precondition(w==sizes[n].0 && h==sizes[n].1)
 let c=canvas(w,h)
 c.draw(a,in:CGRect(x:0,y:0,width:w,height:h))
 images.append(c.makeImage()!)
}
func write(_ img:CGImage,_ name:String,_ jpg:Bool=false)throws{
 let data=NSBitmapImageRep(cgImage:img).representation(using:jpg ? .jpeg : .png,properties:[.compressionFactor:0.79])!
 try data.write(to:out.appendingPathComponent(name+(jpg ? ".jpg":".png")))
 print(name,img.width,img.height,data.count)
}
// Rectangles measured on previews 360 pixels on the long side.
func part(_ n:Int,_ x:Int,_ y:Int,_ w:Int,_ h:Int)->CGImage{
 let m=CGFloat(max(images[n].height,images[n].width))/360
 return images[n].cropping(to:CGRect(x:CGFloat(x)*m,y:CGFloat(y)*m,width:CGFloat(w)*m,height:CGFloat(h)*m))!
}
func slice(_ n:Int,_ x:Int,_ y:Int,_ w:Int,_ h:Int,_ width:Int,_ name:String,_ jpg:Bool=false)throws{
 let height=Int(round(Double(h*width)/Double(w)))
 let c=canvas(width,height)
 c.draw(part(n,x,y,w,h),in:CGRect(x:0,y:0,width:width,height:height))
 try write(c.makeImage()!,name,jpg)
}



try slice(0,26,165,50,32,150,"forest",true)
try slice(0,76,131,53,34,150,"mire",true)
try slice(0,74,68,52,35,150,"crosses",true)
try slice(0,137,119,43,30,142,"stones",true)
try slice(1,34,92,130,66,434,"parchment",true)
try slice(0,24,108,48,25,145,"village",true)
try slice(0,124,174,48,29,145,"mill",true)
try slice(0,132,69,43,29,145,"idol",true)
try slice(0,131,220,42,30,140,"rift",true)
