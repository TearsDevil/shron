import AppKit
// swift tools/atlas056.swift INPUT OUTPUT
let src=URL(fileURLWithPath:CommandLine.arguments[1]), out=URL(fileURLWithPath:CommandLine.arguments[2])
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let files=["D4_ROOM_BASE.jpg","D4_WORKBENCH_ATLAS.jpg","D4_STAIRS_ATLAS.jpg","D3_INTERACTION_ATLAS.jpg","D3_STORAGE_ATLAS.jpg"]
func canvas(_ w:Int,_ h:Int)->CGContext{
 let c=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
 c.interpolationQuality = .high
 return c
}
var images=[CGImage]()
for (n,name) in files.enumerated(){
 let a=NSBitmapImageRep(data:try Data(contentsOf:src.appendingPathComponent(name)))!.cgImage!
 let w=a.width,h=a.height
 let sizes=[(756,1344),(1024,1024),(1152,864),(1024,1024),(864,1152)]
 precondition(w==sizes[n].0 && h==sizes[n].1)
 let c=canvas(w,h)
 c.draw(a,in:CGRect(x:0,y:0,width:w,height:h))
 if n != 0 {
  let p=c.data!.assumingMemoryBound(to:UInt8.self)
  for i in stride(from:0,to:w*h*4,by:4) {
   let r=Int(p[i]),g=Int(p[i+1]),b=Int(p[i+2])
   let excess=g-max(r,b)
   if excess<22 || g<80 {continue}
   let alpha=255-min(255,(excess-22)*2)
   p[i+3]=UInt8(alpha)
   p[i]=UInt8(r*alpha/255)
   p[i+1]=UInt8(min(g,max(r,b)+8)*alpha/255)
   p[i+2]=UInt8(b*alpha/255)
  }
 }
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

let scene=canvas(540,960)
scene.draw(part(0,17,39,165,264),in:CGRect(x:0,y:0,width:540,height:960))
try write(scene.makeImage()!,"vault",true)
try slice(1,180,102,174,171,202,"workbench")
let steps=canvas(238,212)
steps.translateBy(x:238,y:0)
steps.scaleBy(x:-1,y:1)
steps.draw(part(2,32,6,146,130),in:CGRect(x:0,y:0,width:238,height:212))
try write(steps.makeImage()!,"stairs")
try slice(2,32,140,124,124,165,"arch")
try slice(3,128,15,103,104,42,"marker")

try slice(4,8,39,75,73,142,"chest")
try slice(4,91,16,88,95,155,"open")
for (name,x,y,w,h) in [("arch",117,605,167,167),("stairs",129,735,228,203),("workbench",30,786,181,178)]{
 let a=NSBitmapImageRep(data:try Data(contentsOf:out.appendingPathComponent(name+".png")))!.cgImage!
 scene.draw(a,in:CGRect(x:x,y:960-y,width:w,height:h))
}
try write(scene.makeImage()!,"check",true)
