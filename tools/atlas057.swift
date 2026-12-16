import AppKit
// swift tools/atlas057.swift INPUT OUTPUT
let src=URL(fileURLWithPath:CommandLine.arguments[1]), out=URL(fileURLWithPath:CommandLine.arguments[2])
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let files=["D5_BACKPACK_BASE.jpg","D5_CHEST_BASE.jpg","D5_ITEMS_01_MATERIALS.jpg"]
func canvas(_ w:Int,_ h:Int)->CGContext{
 let c=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
 c.interpolationQuality = .high
 return c
}
var images=[CGImage]()
for (n,name) in files.enumerated(){
 let a=NSBitmapImageRep(data:try Data(contentsOf:src.appendingPathComponent(name)))!.cgImage!
 let w=a.width,h=a.height
 let sizes=[(864,1152),(1152,864),(1024,1024)]
 precondition(w==sizes[n].0 && h==sizes[n].1)
 let c=canvas(w,h)
 c.draw(a,in:CGRect(x:0,y:0,width:w,height:h))
 if n <= 2 {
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


// Measured centers on the 360 px contact sheet. The margins are not uniform.
let columns=[45,112,180,247,315], rows=[55,139,221,303]
try slice(0,13,14,245,334,270,"pack")
try slice(1,60,16,241,242,212,"coffer")
for (key,col,row) in [("raw_firewood",0,0),("marsh_ore",4,2),("rawhide_strap",2,1)]{
 try slice(2,columns[col]-32,rows[row]-32,64,64,80,key)
}
