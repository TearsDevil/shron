import AppKit
// swift tools/atlas059.swift INPUT OUTPUT
let src=URL(fileURLWithPath:CommandLine.arguments[1]), out=URL(fileURLWithPath:CommandLine.arguments[2])
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let files=["D4_FORGE_ATLAS.jpg","D4_ANVIL_ATLAS.jpg","D4_LEATHERWORK_ATLAS.jpg","D5_ITEMS_02_FOOD_MEDICINE.jpg"]
func canvas(_ w:Int,_ h:Int)->CGContext{
 let c=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
 c.interpolationQuality = .high
 return c
}
var images=[CGImage]()
for (n,name) in files.enumerated(){
 let a=NSBitmapImageRep(data:try Data(contentsOf:src.appendingPathComponent(name)))!.cgImage!
 let w=a.width,h=a.height
 let sizes=Array(repeating:(1024,1024),count:4)
 precondition(w==sizes[n].0 && h==sizes[n].1)
 let c=canvas(w,h)
 c.draw(a,in:CGRect(x:0,y:0,width:w,height:h))
 if n <= 3 {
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



try slice(0,238,75,113,185,90,"forge")
try slice(1,180,76,165,217,96,"anvil")
try slice(2,13,211,165,136,128,"tanner")
try slice(3,9,192,65,68,80,"fresh_fish")
try slice(3,283,193,68,65,80,"trail_ration")
