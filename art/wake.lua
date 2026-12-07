-- The wake uses the same cemetery skyline as the levitation, seen from the ground.
return function(study, root)
local plate=Image(160,144,ColorMode.RGB)
for _,l in ipairs(study.layers) do
    if l.name=="Scenery" then
        local c=l:cel(1)
        plate:drawImage(c.image,c.position)
    end
end
sprite=Sprite(160,144,ColorMode.RGB)
sprite.layers[1].name="Cemetery / after the chime"
img=sprite.cels[1].image
local ink,soil,slate,mist,stone,glow=palette("181c30 282c48 404860 606078 888098 b098a8")
local cold={ink,soil,hex(0x384058),slate,mist,hex(0x986878),hex(0xc88888)}
for y=0,143 do for x=0,159 do
    local p=plate:getPixel(x,y)
    local v=app.pixelColor.rgbaR(p)*.3+app.pixelColor.rgbaG(p)*.5+app.pixelColor.rgbaB(p)*.2
    img:drawPixel(x,y,cold[math.min(7,math.floor(v/36)+1)])
end end

layer("Stone rows and cold earth")
local function marker(x,y,w,h)
    poly({x,y,x,y-h+2,x+2,y-h,x+w-2,y-h,x+w,y-h+2,x+w,y},slate)
    ln(x+2,y-h,x+w-3,y-h,mist)
    ln(x+w-1,y-h+4,x+w-1,y-1,soil)
    ln(x-1,y,x+w+2,y,soil)
end
marker(3,101,6,8);marker(52,102,8,9);marker(70,99,5,7)
marker(99,103,8,12);marker(118,99,6,8);marker(150,102,8,11)
poly({0,111,19,108,39,110,58,107,75,109,93,105,114,106,130,102,160,105,160,144,0,144},soil)
-- A damp, oblique track catches the cold sky behind the feet.
poly({160,109,139,110,129,114,115,115,104,119,83,121,72,125,55,127,34,135,10,140,8,144,0,144,0,136,21,133,39,127,63,122,79,119,98,116,112,112,129,111,149,108,160,107},slate)
for _,p in ipairs({{55,127,62},{71,123,77},{88,119,94},{109,115,114},{134,110,140}}) do
    ln(p[1],p[2],p[3],p[2],mist)
end
for _,p in ipairs({{5,117},{61,113},{108,109},{119,128},{49,138},{139,123}}) do
    ln(p[1],p[2],p[1]-2,p[2]-3,ink);ln(p[1]+1,p[2],p[1]+3,p[2]-2,slate)
end

layer("Billy / carved stone")
poly({15,126,16,104,19,98,25,94,31,92,41,92,50,96,55,102,55,126},ink)
poly({18,124,18,104,21,99,27,96,33,94,40,94,48,97,52,102,52,124},slate)
poly({19,104,21,99,27,96,33,94,40,94,47,96,50,99,43,97,33,97,24,100},stone)
ln(19,104,19,120,mist);ln(51,104,51,123,soil)
ln(23,104,48,104,mist);txt(21,108,"BILLY",stone)
ln(25,118,39,118,soil);ln(26,119,38,119,mist)
ln(44,96,42,100,soil);ln(42,100,44,103,soil)
poly({14,125,55,125,58,128,57,130,13,130},ink)
ln(16,125,53,125,mist);ln(16,126,54,126,slate)

layer("Roots / broken bark")
local bark,vein,ember=palette("383048 684860 986878")
-- Broad curved silhouettes taper into individual twigs. Sparse light catches their upper sides.
poly({0,139,0,122,6,118,11,109,12,100,10,92,4,85,3,78,6,70,8,65,7,55,4,44,6,46,10,56,11,67,8,76,9,82,14,89,16,96,15,107,20,100,23,91,28,86,30,79,31,83,29,90,25,93,23,103,16,114,13,124},ink)
poly({0,128,4,124,11,117,14,109,15,99,13,93,14,101,11,110,7,116,0,123},bark)
ln(7,81,12,89,vein);ln(12,89,14,94,bark);ln(13,107,10,114,vein)
ln(9,67,7,73,bark);ln(21,103,24,95,bark)
poly({4,84,0,78,0,67,2,76,7,80,12,87},ink)
poly({160,134,155,129,151,126,143,122,138,119,133,110,130,107,124,105,119,100,116,98,119,99,125,103,131,104,136,109,142,117,146,118,148,109,147,104,144,96,145,86,150,78,151,71,153,75,152,81,148,88,147,95,150,103,151,112,150,117,155,123,160,125},ink)
ln(137,112,142,118,bark);ln(145,119,153,124,vein);ln(150,110,148,102,bark)
ln(147,91,150,83,vein);ln(124,104,129,106,bark);ln(139,120,146,124,bark)
poly({0,142,11,137,24,135,36,137,44,136,53,131,62,131,66,133,60,132,54,133,45,138,36,140,24,138,13,140,6,144},ink)
ln(15,137,23,136,bark);ln(38,138,44,137,vein);ln(49,135,55,132,bark)
poly({103,144,111,139,119,138,127,135,134,136,142,132,147,132,153,128,159,128,159,131,154,131,149,134,142,135,137,138,127,138,120,141,114,141,111,144},ink)
ln(124,137,129,136,bark);ln(142,133,146,133,vein);pt(145,133,ember)

layer("Cinders")
for _,p in ipairs({{15,19},{39,35},{58,13},{67,57},{42,80},{91,9},{101,52},{127,21},{144,42},{154,13},{112,81},{58,87},{72,37},{27,67},{130,66}}) do
    pt(p[1],p[2],mist)
end
for _,p in ipairs({{23,56},{62,28},{104,32},{140,77},{48,56}}) do
    pt(p[1],p[2],glow);pt(p[1]+1,p[2]-1,mist)
end
sprite:saveAs(root.."/art/Side B.aseprite")
end
