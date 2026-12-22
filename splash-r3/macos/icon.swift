import AppKit
let fm=FileManager.default
try! fm.createDirectory(atPath:"monitor.iconset",withIntermediateDirectories:true)
for w in [16,32,128,256,512] {
 for s in [1,2] {
 let n=CGFloat(w*s)
 let img=NSImage(size:NSMakeSize(n,n))
 img.lockFocus()
 NSGraphicsContext.current!.imageInterpolation = .high
 let path=NSBezierPath(roundedRect:NSMakeRect(n*0.095,n*0.095,n*0.81,n*0.81),xRadius:n*0.19,yRadius:n*0.19)
 NSGradient(starting:NSColor(srgbRed:0.03,green:0.06,blue:0.12,alpha:1),ending:NSColor(srgbRed:0.12,green:0.22,blue:0.30,alpha:1))!.draw(in:path, angle:64)
 for i in 0..<3 {let g=NSBezierPath();let h=n*(0.32+CGFloat(i)*0.17);g.move(to:NSMakePoint(n*0.19,h));g.line(to:NSMakePoint(n*0.81,h));g.lineWidth=n*0.009;NSColor.white.withAlphaComponent(0.15).setStroke();g.stroke()}
 let line=NSBezierPath();line.lineWidth=0.048*n;line.lineCapStyle = .round;line.lineJoinStyle = .round
 line.move(to:NSMakePoint(n*0.20,n*0.45))
 for (x,y) in [(0.31,0.45),(0.42,0.69),(0.54,0.30),(0.65,0.54),(0.80,0.54)] {line.line(to:NSMakePoint(x*n,y*n))}
 NSColor(srgbRed:0.28,green:0.94,blue:0.79,alpha:1).setStroke();line.stroke();img.unlockFocus()
 let rep=NSBitmapImageRep(data:img.tiffRepresentation!)!
 try! rep.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:"monitor.iconset/icon_\(w)x\(w)"+(s==2 ? "@2x":"")+".png"))
 }}
