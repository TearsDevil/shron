import AppKit
// swift tools/atlas055.swift INPUT OUTPUT
let src=URL(fileURLWithPath:CommandLine.arguments[1]), out=URL(fileURLWithPath:CommandLine.arguments[2])
try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let files=["D2_LOAD_BG_SKY_FOREST.jpg","D2_LOAD_BG_CABIN.jpg","D2_LOAD_FG_TREES.jpg","D2_LOAD_UI_EMBLEM_BAR.jpg","D2_LOAD_VFX_ATLAS.jpg","D1_1_BUTTONS_ATLAS.png","D1_2_SLOTS_ATLAS.png","D1_3_HUD_BARS_ATLAS.png","D2_1_CORE_ITEMS_ATLAS.jpg","D1_6_PANELS_ATLAS.png"]
func canvas(_ w:Int,_ h:Int)->CGContext{
 let c=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
 c.interpolationQuality = .high
 return c
}
var images=[CGImage]()
for (n,name) in files.enumerated(){
 let a=NSBitmapImageRep(data:try Data(contentsOf:src.appendingPathComponent(name)))!.cgImage!
 let w=a.width,h=a.height
 precondition(n<5 ? (w==756 && h==1344) : n==8 ? w*4==h*3 : w==1024 && h==1024)
 let c=canvas(w,h)
 c.draw(a,in:CGRect(x:0,y:0,width:w,height:h))
 if n != 0 && n != 4 {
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
 let m=CGFloat(images[n].height)/360
 return images[n].cropping(to:CGRect(x:CGFloat(x)*m,y:CGFloat(y)*m,width:CGFloat(w)*m,height:CGFloat(h)*m))!
}
func slice(_ n:Int,_ x:Int,_ y:Int,_ w:Int,_ h:Int,_ width:Int,_ name:String,_ jpg:Bool=false)throws{
 let height=Int(round(Double(h*width)/Double(w)))
 let c=canvas(width,height)
 c.draw(part(n,x,y,w,h),in:CGRect(x:0,y:0,width:width,height:height))
 try write(c.makeImage()!,name,jpg)
}
let scene=canvas(640,1280)
scene.draw(images[0],in:CGRect(x:-40,y:0,width:720,height:1280))
scene.draw(images[1],in:CGRect(x:2,y:-115,width:636,height:1131))
scene.setFillColor(red:0.03,green:0.07,blue:0.14,alpha:0.28)
scene.fill(CGRect(x:0,y:0,width:640,height:1280))
scene.draw(images[2],in:CGRect(x:-55,y:-75,width:750,height:1430))
scene.setFillColor(red:0.01,green:0.01,blue:0.03,alpha:0.24)
scene.fill(CGRect(x:0,y:0,width:640,height:1280))
scene.setBlendMode(.screen)
scene.draw(part(4,22,59,32,59),in:CGRect(x:448,y:340,width:22,height:42))
try write(scene.makeImage()!,"forest",true)
try slice(4,102,16,98,159,110,"smoke",true)
try slice(4,0,209,100,120,150,"mist",true)
try slice(3,55,36,92,111,104,"crest")
try slice(3,11,173,180,53,350,"loading")
try slice(3,32,271,138,13,212,"ember",true)
try slice(5,93,16,44,34,124,"button")
try slice(6,9,30,79,80,90,"slot")
try slice(7,11,92,167,37,264,"meter")
try slice(7,194,106,140,9,128,"health",true)
try slice(7,195,144,140,7,128,"energy",true)
try slice(9,10,11,108,84,282,"panel")
for (name,x,y) in [("knotted_cudgel",4,80),("wolf_fang",69,80),("rusty_nails",138,80),("bog_amber",204,80),("dry_branch",4,147),("starosta_key",69,147),("bast",138,147),("marsh_bone",69,215)] {
 try slice(8,x,y,64,64,80,name)
}
