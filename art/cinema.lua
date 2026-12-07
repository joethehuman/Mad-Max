local root=app.params.root
dofile(root.."/art/draw.lua");glyph=dofile(root.."/build/glyphs.lua")
local function save(s,name) s:saveAs(root.."/art/"..name..".aseprite") end
local ink,night,indigo,mist=palette("25243e 35324d 50455e 89809a")
local cream,sand,peach,rust=palette("ffe6bd edc08f e69a6d a85552")
local aqua,teal,blue,navy=palette("bccdb3 82aaa4 527f89 354c63")
local function screw(x,y) oval(x,y,2,2,night);ln(x-1,y+1,x+1,y-1,mist) end
sprite=Sprite(160,144,ColorMode.RGB);img=sprite.cels[1].image;sprite.layers[1].name="Sleeve"
img:clear(ink)
-- A cassette insert with an offset print edge and diagonal screenprinted bands.
for i=0,6 do poly({86+i*12,0,91+i*12,0,160,69-i*12,160,75-i*12},night) end
box(9,9,10,13,peach);txt(15,8,"SIDE A  /  FOR EMMA",sand)
txt(9,22,"MAD MAX",rust,3);txt(8,20,"MAD MAX",cream,3)
txt(10,46,"CHAPTER 1",aqua);ln(71,49,148,49,blue)
layer("Cassette shell")
poly({19,61,137,61,143,67,143,111,139,116,19,116,14,111,14,67},navy)
poly({17,60,136,60,141,65,141,108,136,113,17,113,12,108,12,65},blue)
ln(17,61,135,61,aqua);ln(14,64,14,107,teal);box(19,66,134,97,cream)
for i=0,2 do box(19,88+i*3,134,90+i*3,({sand,peach,rust})[i+1]) end
txt(24,69,"THE LONG WAY HOME",ink);box(28,80,125,92,navy)
for _,x in ipairs({43,111}) do oval(x,86,9,9,ink);oval(x,86,6,6,sand);oval(x,86,3,3,night)
 for _,p in ipairs({{0,-5},{4,1},{-3,4}}) do box(x+p[1],86+p[2],x+p[1]+1,87+p[2],cream) end end
box(61,83,93,89,night);box(64,84,74,88,rust);box(75,84,91,88,ink)
poly({39,111,42,101,113,101,119,111},navy);ln(42,101,113,101,teal)
for _,x in ipairs({19,134}) do screw(x,64);screw(x,107) end
txt(34,126,"START  /  PLAY",cream);save(sprite,"Side A")
-- Keep the four study layers intact in the original. In this copy, isolate each
-- child's silhouette and offset it about the feet: lean in, flinch, look up.
local study=app.open(root.."/art/Max-Levitation-Cutscene-Editable.ase")
local layers={}
for _,l in ipairs(study.layers) do layers[l.name]=l end
local friends=layers["Friends and gravestones"]
for i=1,#study.frames do
 local cel=friends:cel(i)
 if cel then
  local base=Image(160,144,ColorMode.RGB);base:drawImage(cel.image,cel.position)
  local dst=base:clone()
  -- The outer silhouettes are isolated by their alpha edges in the foreground layer.
  local areas={{0,95,29,143},{101,97,132,143},{130,93,159,143}}
  local shifts={i>=9 and (i>=16 and 4 or 2) or 0,i>=13 and -3 or 0,i>=17 and 3 or 0}
  for j,r in ipairs(areas) do
   if shifts[j]~=0 then
    for yy=r[2],r[4] do local dx=math.floor(shifts[j]*(144-yy)/47+.5)
     for xx=r[1],r[3] do if app.pixelColor.rgbaA(base:getPixel(xx,yy))>0 then dst:drawPixel(xx,yy,0) end end
     for xx=r[1],r[3] do local c=base:getPixel(xx,yy);if xx+dx>=0 and xx+dx<160 and app.pixelColor.rgbaA(c)>0 then dst:drawPixel(xx+dx,yy,c) end end
    end
   end
  end
  img=dst
  if i>=9 then
   local a=math.min(12,(i-8)*3)
   local x,y=24+a,133-a
   ln(18,137,25,140,hex(0x393946),5);ln(24,139,x,y,hex(0x393946),5)
   ln(19,136,25,138,hex(0x75745b),3);ln(25,137,x,y+1,hex(0x75745b),3)
   poly({x-1,y+2,x-1,y-2,x+1,y-4,x+4,y-5,x+4,y-3,x+7,y-5,x+8,y-4,x+4,y,x+2,y+2},hex(0xb36762))
   ln(x+1,y-3,x+4,y-5,hex(0xe5927c))
  end
  if i>=15 then
   local a=math.min(6,(i-14)*2)
   ln(110,138,106,131,hex(0x424365),5);ln(105,130,109,125-a,hex(0x898baa),4)
   ln(110,125-a,109,121-a,hex(0xb36762),3);pt(110,120-a,hex(0xe5927c))
  end
  cel.image=dst;cel.position=Point(0,0)
 end
end
-- Hold one local fork of lightning. The rest of the storm stays dark.
local bolt=layers["Distant lightning"]
for i=1,#study.frames do local c=bolt:cel(i);if c and i~=14 then study:deleteCel(c) end end
save(study,"The Fourth Chime")
-- The reverse side of the same cemetery: reuse the study's skyline.
local base=layers["Scenery"]:cel(1);local plate=Image(160,144,ColorMode.RGB);plate:drawImage(base.image,base.position)
sprite=Sprite(160,144,ColorMode.RGB);img=sprite.cels[1].image;sprite.layers[1].name="Cemetery / cold exposure"
local cold={hex(0x171d31),hex(0x252c47),hex(0x34435d),hex(0x405672),hex(0x605974),hex(0x93657a),hex(0xc88280)}
for y=0,143 do for x=0,159 do local c=plate:getPixel(x,y)
 local l=app.pixelColor.rgbaR(c)*.3+app.pixelColor.rgbaG(c)*.5+app.pixelColor.rgbaB(c)*.2
 img:drawPixel(x,y,cold[math.min(7,math.floor(l/36)+1)])
end end
layer("Roots / Billy's stone")
local black,bark,vein,ember=palette("182033 323649 60516a a96778")
local function rootpath(p,w)
 for j=1,#p-2,2 do ln(p[j],p[j+1],p[j+2],p[j+3],black,w+2);ln(p[j],p[j+1],p[j+2],p[j+3],bark,w);if w>2 then ln(p[j],p[j+1],p[j+2],p[j+3],vein) end end
end
rootpath({-7,143,12,117,15,96,7,75,10,54,4,35},5);rootpath({11,91,25,81,28,65,39,57},2);rootpath({7,71,0,62,-2,52},2)
rootpath({164,134,147,120,140,107,132,105,125,93},5);rootpath({144,112,146,89,152,77,151,61},2)
poly({20,128,20,103,24,97,33,95,41,98,45,104,45,128},black);poly({22,126,22,103,26,99,34,98,41,102,42,126},bark)
ln(25,105,38,105,vein);txt(26,110,"B",mist);box(18,126,47,128,black)
rootpath({0,139,21,135,35,137,51,132,66,135},2);rootpath({100,137,110,132,128,135,143,128,164,131},2)
layer("Airborne ash");math.randomseed(411)
for i=1,43 do local x,y=math.random(0,159),math.random(6,133);pt(x,y,i%4==0 and aqua or mist);if i%5==0 then pt(x+1,y-1,vein) end end
save(sprite,"Side B")
