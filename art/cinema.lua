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
-- Reuse the cemetery painting and keep the full source study intact.
local study=app.open(root.."/art/Max-Levitation-Cutscene-Editable.ase")
dofile(root.."/art/levitation.lua")(study,root)
dofile(root.."/art/wake.lua")(study,root)
