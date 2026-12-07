-- The Fourth Chime. All coordinates are pixels on the 160 x 144 LCD.
-- Run from cinema.lua, or load draw.lua and call this function on the source study.
return function(study,root)
local source={}
for _,l in ipairs(study.layers) do source[l.name]=l end
local film=Sprite(160,144,ColorMode.RGB)
local sky=film.layers[1];sky.name="Hawkins sky"
local graves=film:newLayer();graves.name="Gravestones"
local lightning=film:newLayer();lightning.name="Distant lightning"
local torso=film:newLayer();torso.name="Max / jacket and body"
local planes={{file="body",layer=torso}}
for _,plane in ipairs({
 {"hair-back","Max / auburn hair silhouette"},
 {"face","Max / face planes, jaw and neck"},
 {"features","Max / nose and lips"},
 {"eyes","Max / brows, irises and eyelids"},
 {"hair-front","Max / part, fringe and loose strands"}
}) do
 local layer=film:newLayer();layer.name=plane[2]
 planes[#planes+1]={file=plane[1],layer=layer}
end
local collar=film:newLayer();collar.name="Max / jacket collar"
local lucas=film:newLayer();lucas.name="Lucas / reach"
local cap=film:newLayer();cap.name="Cap / hand raised"
local witness=film:newLayer();witness.name="Rust jacket / recoil"
local function canvas() return Image(160,144,ColorMode.RGB) end
local function sourceplate(l,i)
 local cel=source[l]:cel(i)
 local out=canvas()
 if cel then out:drawImage(cel.image,cel.position) end
 return out
end
local function put(l,i,im)
 local existing=l:cel(i)
 if existing then existing.image=im;existing.position=Point(0,0)
 else film:newCel(l,i,im) end
end
local px,py=0,0
local function at(x,y) px=x;py=y end
local function shape(c,p)
 local points={}
 for j=1,#p,2 do points[j]=px+p[j];points[j+1]=py+p[j+1] end
 poly(points,c)
end
local function stroke(c,x,y,u,v,w) ln(px+x,py+y,px+u,py+v,c,w) end
local function dot(c,x,y) pt(px+x,py+y,c) end
local function rect(c,x,y,r,b) box(px+x,py+y,px+r,py+b,c) end
local function strokePath(c,p)
 for j=1,#p-2,2 do stroke(c,p[j],p[j+1],p[j+2],p[j+3]) end
end
-- Indigo jacket outlines and copper tape match the ride palette.
local deep,copper=palette("292238 c36a4d")
local sDeep,sShade,skin,light,glint=palette("884b51 b86d60 e49a77 f4bd90 ffe1ad")
local navy,blue,jacket,denim,rim=palette("292641 3c4068 505983 727da4 a5aec1")
local grass,olive,sage,oliveLight=palette("343545 53564b 787951 9a995f")
local cocoa,umber,bronze,bronzeLit=palette("563744 854a49 b47159 d99770")
local brick,brickMid,brickLit=palette("653d50 945354 c17762")
-- Each source is one static layer or a strip of native, separately drawn keys.
-- Aseprite receives the layers as individual cels so their anatomy stays editable.
local function sheet(file,w,h,count)
 local path=root.."/art/portrait/"..file..".png"
 local image=Image{fromFile=path}
 assert(image and image.height==h and (image.width==w or image.width==w*count),
        "Unexpected native sheet dimensions: "..path)
 return image
end
for _,plane in ipairs(planes) do
 plane.close=sheet(plane.file,160,144,7)
 if plane.layer~=torso then plane.wide=sheet("wide-"..plane.file,32,32,5) end
end
local function celImage(strip,w,h,frame)
 local column=strip.width==w and 0 or frame-1
 return Image(strip,Rectangle(column*w,0,w,h))
end
-- Tapered cloth volumes connect the actual shoulder, elbow and wrist on each key.
local function taper(c,x,y,u,v,ra,rb)
 local d=math.sqrt((u-x)^2+(v-y)^2)
 local nx=(y-v)/d;local ny=(u-x)/d
 local function r(a) return math.floor(a+.5) end
 shape(c,{r(x+nx*ra),r(y+ny*ra),r(u+nx*rb),r(v+ny*rb),r(u-nx*rb),r(v-ny*rb),r(x-nx*ra),r(y-ny*ra)})
end
local function sleeve(x,y,ex,ey,wx,wy,wide,shade,mid,lit)
 taper(shade,x,y,ex,ey+1,wide,wide-1)
 taper(shade,ex,ey-1,wx,wy+1,wide-1,wide-2)
 taper(mid,x-1,y,ex-1,ey,wide-1,wide-2)
 taper(mid,ex-1,ey,wx-1,wy,wide-2,math.max(1,wide-3))
 strokePath(lit,{x,y-2,ex-1,ey-2,wx-1,wy-2})
end
local function wideArm(k,right)
 local e,w
 if right then
  e=({{40,35},{40,35},{41,34},{41,33},{42,33}})[k]
  w=({{44,47},{45,47},{46,46},{48,45},{49,44}})[k]
  sleeve(36,22,e[1],e[2],w[1],w[2],4,navy,jacket,denim)
  strokePath(copper,{37,21,e[1]+2,e[2]-1,w[1]+2,w[2]-2})
  local x,y=w[1],w[2]
  stroke(rim,x-1,y,x+2,y-1)
  shape(sShade,{x-1,y+1,x+2,y,x+3,y+1,x+3,y+4,x+5,y+6,x+4,y+7,x+2,y+6,x+1,y+7,x-1,y+6,x,y+3})
  stroke(skin,x+1,y+1,x+2,y+4);dot(light,x+3,y+5)
 else
  e=({{12,35},{11,35},{10,34},{10,34},{9,33}})[k]
  w=({{7,47},{7,47},{6,46},{5,46},{4,45}})[k]
  sleeve(17,22,e[1],e[2],w[1],w[2],4,navy,jacket,denim)
  strokePath(copper,{15,21,e[1]-2,e[2]-1,w[1]-2,w[2]-2})
  local x,y=w[1],w[2]
  stroke(rim,x-2,y-1,x+1,y)
  shape(sShade,{x-2,y,x+1,y+1,x+1,y+4,x-1,y+6,x-1,y+8,x-3,y+8,x-4,y+6,x-4,y+4})
  stroke(skin,x-2,y+1,x-3,y+5);dot(light,x-2,y+2)
 end
end
-- Hand-placed clusters hold the soles and thumb joins through four-ink quantization.
local function cells(rows,inks,x,y)
 for row,line in ipairs(rows) do
  for col=1,#line do
   local c=inks[line:sub(col,col)]
   if c then dot(c,x+col-1,y+row-1) end
  end
 end
end
local sneakerInk={D=deep,B=brick,C=copper,L=glint,M=light}
local nearShoe={
 ".DDDDD..",".DMMMD..",".DBBBD..",".DCLCD..",".DBCCD..",
 "DCCCLD..","DBLLCBD.","DBBBCCD.","DBBCLLD.","DLLLMLD.",
 ".DDDDDD."
}
local farShoe={
 ".DDDDD.....",".DMMMD.....",".DBBBD.....",".DCLCBD....",".DBCCCDD...",
 ".DCLLBCCD..",".DBBBCCCLD.","..DBCCLLLDD","..DLLLMMMMD","...DDDDDDDD"
}
local function toe(x,y,far)
 cells(far and farShoe or nearShoe,sneakerInk,x-4,y)
end
local function wideBody(k,im)
 -- Keep the study's painted jacket front and upper jeans. The limbs have separate
 -- articulated keys so the toes release, wrists lag, and the jacket keeps its volume.
 wideArm(k,false);wideArm(k,true)
 -- The cloth rolls over a slightly wider shoulder and under the portrait's neck.
 shape(navy,{12,26,12,22,16,18,21,17,25,19,27,25,22,28,16,26})
 shape(jacket,{13,25,14,22,18,19,22,19,25,23,22,26,17,24})
 strokePath(denim,{13,23,16,20,20,19})
 shape(navy,{29,21,32,17,37,18,41,22,41,26,36,25,31,26})
 shape(jacket,{31,21,34,18,37,19,40,22,40,24,36,23,32,25})
 strokePath(denim,{35,18,38,20,39,21})
 for y=14,66 do for x=2,39 do
  local c=im:getPixel(x,y)
  local keep=y>=20 and (y<39 and x>=18 and x<=35 or y>=39 and x>=16 and x<=35)
  if y>=16 and y<20 and x>=18 and x<=35 then
   -- Only the blue collar crosses behind the newly authored neck. All of the
   -- study's skin, hair and old jaw pixels are excluded from the jacket layer.
   keep=app.pixelColor.rgbaB(c)>app.pixelColor.rgbaR(c)+25
  end
  if keep and app.pixelColor.rgbaA(c)>0 then dot(c,x,y) end
 end end
 local ankleX=({21,21,21,20,20})[k];local farX=({29,29,30,31,32})[k]
 taper(navy,21,63,ankleX,83,4,3.5);taper(blue,21,63,ankleX,82,3,2.5)
 strokePath(jacket,{19,68,19,74,ankleX-2,80})
 local farY=({83,83,82,81,80})[k]
 taper(navy,30,60,farX,farY,4,3.5);taper(blue,30,61,farX,farY-1,2.5,2.5)
 strokePath(jacket,{32,66,32,72,farX,77})
 toe(ankleX,82,false);toe(farX,farY-1,true)
end
-- The Pixel Nook portrait adaptations retain native pixels. Each sheet has three
-- 32px head keys: level, looking up and apex. Necks and hands belong to the bodies.
local faces={}
for _,name in ipairs({"lucas","cap","rust"}) do
 faces[name]=Image{fromFile=root.."/art/witnesses/"..name..".png"}
 assert(faces[name].width==96 and faces[name].height==32)
end
local function witnessHead(name,stage,x,y)
 local key=stage>=3 and 2 or stage>0 and 1 or 0
 img:drawImage(Image(faces[name],Rectangle(key*32,0,32,32)),Point(px+x,py+y))
end
local reachHand={
 ".......ll.",".m....lm..",".mm..lm...","..mmmmb.ll",
 "..mmmmlml.","...mmmmm..","...bmms...","..bbms....","..ssm....."
}
local reachInks={s=cocoa,b=umber,m=bronze,l=bronzeLit}
local function leftChild(i)
 local stage=0
 for _,n in ipairs({11,13,15,18,20}) do if i>=n then stage=stage+1 end end
 local lean=stage>2 and 2 or stage>0 and 1 or 0
 at(lean,0)
 shape(cocoa,{10,112,18,110,24,114,21,118,22,122,15,125,9,120,12,117})
 shape(umber,{14,114,20,114,19,118,20,120,15,122,12,120})
 witnessHead("lucas",stage,1,88)
 shape(grass,{-3,144,-2,132,5,125,10,122,12,118,18,117,23,121,29,125,32,131,32,144})
 shape(olive,{-3,144,0,132,6,125,13,123,20,122,24,125,24,143})
 shape(sage,{0,134,6,126,11,123,13,122,16,124,9,128,5,134,2,135})
 shape(oliveLight,{9,122,10,118,16,115,20,116,23,120,20,121,16,119,13,120})
 strokePath(grass,{0,142,6,135,10,132})
 local joints=({{24,135,28,144},{25,135,31,142},{27,134,34,135},{29,131,37,127},{29,131,36,121},{30,129,37,119}})[stage+1]
 local ex,ey,wx,wy=table.unpack(joints)
 sleeve(18,125,ex,ey,wx,wy,5,grass,olive,sage)
 taper(sage,wx,wy,wx-1,wy+2,2.5,2.5)
 if stage<2 then
  shape(umber,{wx-1,wy,wx+2,wy-1,wx+5,wy+3,wx+6,wy+7,wx+3,wy+7,wx,wy+3})
 else
  cells(reachHand,reachInks,wx-3,wy-7)
 end
end
local handInks={s=sShade,b=sDeep,m=skin,h=light}
-- The nearer hand cups toward the cheek. Fingertips form a single tilted cluster;
-- the thumb returns into the palm from the right below the top knuckles.
local cuppedHand={
 ".ss......","shms.....",".shms....",".shmms...","..smhms..",
 "..smhmms.","...smmmms","...smmhms","....smms.","....sss.."
}
local cheekHand={
 "....ss..","...shms.","..shms..",".smmms..","smmmms..",
 "smmhmsh.",".smmmsm.",".smmmms.","..smms..","..sss..."
}
local function capChild(i)
 local st=0
 for _,n in ipairs({14,16,18,20,23}) do if i>=n then st=st+1 end end
 at(0,st>1 and -1 or 0)
 shape(sDeep,{111,113,121,112,124,117,123,121,126,124,119,127,112,124})
 shape(sShade,{114,114,120,114,120,121,122,122,117,124,113,121})
 witnessHead("cap",st,100,90)
 shape(navy,{97,144,101,135,108,127,112,123,115,119,121,119,126,124,131,131,134,144})
 shape(jacket,{100,144,104,135,111,126,117,122,122,122,126,126,129,130,131,144})
 shape(denim,{105,135,107,130,112,126,116,124,120,124,118,127,113,129})
 shape(rim,{115,121,119,118,122,118,125,121,122,124,119,123})
 local j=({{108,136,104,144},{105,136,100,142},{103,135,98,134},{101,134,98,127},{101,133,101,123},{102,132,102,120}})[st+1]
 local ex,ey,wx,wy=table.unpack(j)
 sleeve(112,126,ex,ey,wx,wy,4.5,navy,jacket,denim)
 taper(rim,wx,wy+1,wx,wy-1,2,2)
 if st>1 then
  cells(cuppedHand,handInks,wx-5,wy-8)
 end
end
local function rightChild(i)
 local st=i<17 and 0 or i<20 and 1 or i<22 and 2 or 3
 local recoil=({0,0,1,2})[st+1]
 at(recoil,0)
 shape(sDeep,{136,112,146,112,148,120,151,123,145,126,136,124,139,118})
 shape(sShade,{140,114,146,114,146,121,148,123,143,124,139,121})
 witnessHead("rust",st,127,89)
 shape(brick,{130,144,131,134,135,127,137,122,142,120,147,120,152,124,161,127,164,144})
 shape(brickMid,{132,144,134,135,139,126,146,123,151,125,156,127,162,134,164,144})
 shape(brickLit,{139,126,141,122,145,119,148,120,151,122,149,124,146,123,142,126})
 local j=({{143,137,139,144},{142,136,136,141},{140,135,132,132},{139,134,131,123}})[st+1]
 local ex,ey,wx,wy=table.unpack(j)
 sleeve(146,126,ex,ey,wx,wy,4.5,brick,brickMid,brickLit)
 if st>1 then
  taper(brickLit,wx,wy,wx,wy+2,2.2,2.2)
  cells(cheekHand,handInks,wx-3,wy-8)
 end
end
local horizon=sourceplate("Scenery",1)
-- The stone stands to the left of the girl's sneakers. Leave an open patch of
-- dark trees behind Lucas's palm, and a planted contact shadow under the lift.
local stone=canvas()
img=stone;at(0,0)
local rock,rockMid,rockGlint=palette("453653 665271 92788b")
shape(navy,{44,131,46,128,47,121,50,118,54,116,60,116,63,118,66,121,66,128,69,131,69,133,44,133})
shape(rockMid,{47,128,48,121,51,119,54,118,59,118,63,120,64,122,64,128})
strokePath(rockGlint,{47,125,48,121,52,118,59,117,63,119})
shape(rock,{50,127,50,122,53,120,58,120,62,122,62,127})
stroke(rockGlint,51,124,59,124);stroke(rockMid,53,126,57,126)
rect(rockMid,45,129,67,130);stroke(rockGlint,46,129,61,129)
shape(rock,{31,111,31,105,32,103,35,103,37,105,37,111})
stroke(rockMid,32,104,34,103);rect(navy,30,111,38,112)
shape(rock,{96,111,96,104,98,102,102,102,105,105,105,111});stroke(rockMid,97,104,100,102)
rect(navy,95,111,107,112)
local fork=sourceplate("Distant lightning",14)
local lift={33,33,32,31,30,29,27,25,23,21,19,17,16,15,14,13,12,12,12,12,13,13,13}
local dwell={330,100,105,95,95,105,205,250,105,100,95,95,100,100,100,105,105,110,115,115,120,125,130,95,120,135,150,145,150,740}
for i=1,30 do
 if i>1 then film:newEmptyFrame() end
 film.frames[i].duration=dwell[i]/1000
 put(sky,i,horizon:clone())
 if i<=7 then
  for _,plane in ipairs(planes) do put(plane.layer,i,celImage(plane.close,160,144,i)) end
 else
  local floor=stone:clone();img=floor;at(0,0)
  local shadeWidth=math.max(4,11-math.floor((i-8)/4));oval(78,131,shadeWidth,1,navy)
  put(graves,i,floor)
  if i==24 then put(lightning,i,fork) end
  local n=i-7
  local key=n<4 and 1 or n<8 and 2 or n<13 and 3 or n<18 and 4 or 5
  local studyCel=source.Max:cel(({1,8,11,14,18})[key])
  local x=n<11 and 52 or 51
  img=canvas();at(x,lift[n]);wideBody(key,studyCel.image);put(torso,i,img)
  for _,plane in ipairs(planes) do
   if plane.wide then
    local piece=celImage(plane.wide,32,32,key)
    film:newCel(plane.layer,i,piece,Point(x+10,lift[n]-5))
   end
  end
  img=canvas();at(x,lift[n])
  shape(navy,{21,19,24,20,27,23,30,25,31,28,28,27,24,24,21,22})
  shape(denim,{21,19,24,20,27,23,29,25,26,24,22,21})
  shape(navy,{30,25,32,21,34,19,35,19,34,23,31,27})
  strokePath(denim,{30,25,32,22,34,20});dot(rim,33,21)
  put(collar,i,img)
  img=canvas();leftChild(i);put(lucas,i,img)
  img=canvas();capChild(i);put(cap,i,img)
  img=canvas();rightChild(i);put(witness,i,img)
 end
end
film:saveAs(root.."/art/The Fourth Chime.aseprite")
return film
end
