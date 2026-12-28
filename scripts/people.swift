import Foundation
import Vision
import ImageIO
// people DIR step start mode(body|face) -> frame,x,y,w,h,conf,cut  (pixels, top-left; cut=1: the tile edge sliced this person; negative conf: head-and-shoulders only). Runs on this Mac only, nothing is uploaded.
let a=CommandLine.arguments; let dir=a[1], step=Int(a[2])!, s0=Int(a[3])!, face=a[4]=="face"
let files=try! FileManager.default.contentsOfDirectory(atPath:dir).filter{$0.hasSuffix(".jpg")}.sorted()
var i=s0
while i<files.count { autoreleasepool {
  let u=URL(fileURLWithPath:dir+"/"+files[i])
  if let src=CGImageSourceCreateWithURL(u as CFURL,nil), let im=CGImageSourceCreateImageAtIndex(src,0,nil) {
    let W=im.width,H=im.height,tw=W*28/100,th=H*42/100,sx=W*145/1000,sy=H*195/1000
    var y=0; while y<H { var x=0; while x<W {
      let r=CGRect(x:min(x,W-tw),y:min(y,H-th),width:tw,height:th)
      if let c=im.cropping(to:r) { let h=VNImageRequestHandler(cgImage:c,options:[:]); var B:[(CGRect,Float)]=[]
        if face { let q=VNDetectFaceRectanglesRequest(); try? h.perform([q]); B=(q.results ?? []).map{($0.boundingBox,$0.confidence)} }
        else { let q=VNDetectHumanRectanglesRequest(); q.upperBodyOnly=false; let p=VNDetectHumanRectanglesRequest(); p.upperBodyOnly=true; try? h.perform([q,p]); B=(q.results ?? []).map{($0.boundingBox,$0.confidence)}+(p.results ?? []).map{($0.boundingBox,-$0.confidence)} }
        for (b,k) in B { let cut=((b.maxY>0.985 && r.minY>1) || (b.minX<0.015 && r.minX>1) || (b.maxX>0.985 && Int(r.maxX)<W-1)) ? 1 : 0; print("\(i),\(Int(r.minX+b.minX*r.width)),\(Int(r.minY+(1-b.maxY)*r.height)),\(Int(b.width*r.width)),\(Int(b.height*r.height)),\(String(format:"%.2f",k)),\(cut)") } }
      if x+tw>=W {break}; x+=sx }
      if y+th>=H {break}; y+=sy }
  }}
  i+=step }
