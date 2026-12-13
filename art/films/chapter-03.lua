-- Gym. Lock the shoe that's touching the floor during the compression.
-- The far sneaker is in shadow behind the planted foot, then steps out at
-- 82. The contact hand spreads, takes the weight, lifts and swings forward.
local line,shadow,dark,warm,skin,light,rim=palette("211120 51222a 833a25 b46035 dd8246 ee9d56 f7ba74")
local inks={o=line,s=shadow,b=dark,w=warm,m=skin,h=light,l=rim}
local blue,navy,deep,cuff,blueLight,lemon=palette("0d2a4d 0b1b39 070e21 114573 1a5281 d1a250")
local floor=crop(31)
local weight=crop(74)
local release=crop(64)
local up=crop(82)
local empty=crop(177)
local arc=crop(18)
local function copy(base,x1,y1,x2,y2)
  for y=y1,y2 do for x=x1,x2 do pt(x,y,base:getPixel(x,y)) end end
end
local function down(x,y)
  stamp(x,y,{
    "......bmmmw...",".....bwmhhmb..","....bwmhhhhw..","...bwmhhhmmw..",
    "..bwmhhmmmwmb.",".wmhmwwmwbswmw","whmwmmwmb..sbb",
    "bssbwwbmw.....","...ws.bws.....","......bs......"
  },inks)
end
local function lifting(x,y)
  stamp(x,y,{
    "....bmmmw...","...bwmhhmw..","..bwmhhhhw..","..bmhhhmmmw.",
    ".bwhmmmmwbmb",".wmhmwmwbswm","bmwmmwmb..sb","wwbwwbwb....",
    "sb.msbws....","...b..b....."
  },inks)
end
local function swing(x,y)
  stamp(x,y,{
    ".bwmmw...","bwmhhmw..","bwmhhhmw.","bwmmhhhmw",
    "bwmmmmmwb","swmmmmwbw","sbwmwmbsb",".bwwbwb..",
    ".bwwbwb..",".swwbwb..","..wbbs...","..b......"
  },inks)
end
for n=16,81 do
  canvas(n,"Max • contact shadow and anchored feet")
  if n<54 then
    if n==16 or n>=44 then
      copy(release,6,122,23,137)
    end
    if n<24 then
      copy(release,4,125,23,137)
      copy(floor,23,122,39,137)
      copy(floor,39,127,44,137)
      copy(floor,44,130,61,137)
      copy(floor,48,128,59,129)
    end
    -- A sliver of the far shoe, shaded under her bent knee.
    copy(weight,35,122,41,127)
    copy(weight,37,127,44,129)
  else
    -- Preserve the heel behind the knee; light from the floor belongs
    -- under the shoe, never on the trouser leg.
    copy(release,5,119,26,137)
    copy(weight,24,121,27,137)
    copy(weight,27,121,42,137)
    copy(weight,43,126,51,137)
    copy(weight,50,130,65,137)
    if n<77 then
      copy(weight,51,126,52,130)
      copy(empty,53,128,65,130)
      if n>=62 then
        copy(empty,53,120,65,131)
        copy(weight,43,118,52,126)
        shape(navy,{48,114,52,113,57,117,58,122,56,126,51,127})
        shape(deep,{48,122,52,125,56,125,55,128,48,128})
      end
    else
      copy(up,37,117,65,130)
      copy(empty,45,121,65,131)
      ln(44,121,44,126,line)
    end
  end
  canvas(n,"Max • bracing palm and follow-through")
  if n==16 then
    for y=99,116 do for x=10,22 do
      pt(x,y,arc:getPixel(x+2,y+6))
    end end
    path(cuff,{13,100,15,96,16,96,14,100})
    ln(18,95,16,102,hex(0xb79854),2)
    lifting(8,117)
  elseif n<44 then
    down(10,125)
  elseif n<54 then
    lifting(10,124-math.floor((n-44)*.6))
  elseif n<=61 then
    local x=14+rnd((n-54)^1.6*.56)
    copy(release,8,119,x-1,125)
    if n>=58 then
      shape(blue,{x-3,115,x+1,114,x+6,119,x+4,120,x,120})
      ln(x-2,115,x+1,117,hex(0xa58846),2)
      ln(x-4,118,x-1,118,blue)
    end
    path(cuff,{x+1,119,x+5,119})
    ln(x+1,120,x+6,120,navy)
    swing(x+1,120)
  else
    -- The wrist stays inside the dark blue cuff through the arc.
    local keys={{62,31,119},{64,35,119},{67,42,120},{69,47,120},
      {71,52,120},{74,53,118},{78,48,115},{81,43,111}}
    local x,y
    for j=1,#keys-1 do
      local p,q=keys[j],keys[j+1]
      if p[1]<=n and n<=q[1] then
        local t=(n-p[1])/(q[1]-p[1])
        x=rnd(p[2]*(1-t)+q[2]*t)
        y=rnd(p[3]*(1-t)+q[3]*t)
      end
    end
    shape(blue,{x-6,y-6,x,y-7,x+5,y-1,x+1,y+2})
    local x0,y0=x-4,y-6
    if n>=70 then x0,y0=x-4,y-7 end
    ln(x0,y0,x,y-2,hex(0xa88749),2)
    ln(x0+1,y0,x+1,y-2,lemon)
    ln(x,y,x+5,y-2,navy,2)
    swing(x+1,y+1)
  end
end
-- Her free hand drops as she turns to face the hallway. Preserve the
-- splayed silhouette of her raised hand, which reads in every exposure.
local wall=hex(0x100f21)
local clear=crop(46)
for n=0,30 do
  canvas(n,"Eleven • resting hand")
  copy(clear,64,76,79,86)
  if n<26 then
    local d=n<20 and 0 or (n-19)//2
    box(70,78,78,85,wall)
    pt(78,76,wall);pt(79,76,wall)
    stamp(68+d,76,{
      ".....bwmmb.","....bwmhmb.","...bwmhmwb.",
      "..bwmhmwbw.","..wmmwwbsw.",".bwmwbw.sbw",
      ".wwbwbs..sb","bw.bw......","s..bs......"
    },inks)
  end
end

-- A planted foot reads even at the instant she crosses Eleven. Keep
-- separate soles, a firm ankle and one toe on the pushing leg.
local braced=crop(92)
for n=93,105 do
  canvas(n,"Max • push-off")
  copy(braced,52,108,70,132)
end
for n=106,121 do
  local source=canvas(n,"Max • push-off")
  local x,y
  if n<110 then x=53-(n-106);y=120
  elseif n<113 then x=46;y=117
  elseif n<116 then x=45;y=119
  else x=43;y=121 end
  for v=y-1,129 do for u=x-2,67 do
    if app.pixelColor.rgbaR(source:getPixel(u,v))>73 then pt(u,v,empty:getPixel(u,v)) end
  end end
  shape(navy,{x+1,y-3,x+6,y-4,x+6,y+1,x+1,y+1})
  -- The shadowed sneaker is the one already painted in the braced pose.
  for v=0,9 do for u=-1,11 do
    local c=braced:getPixel(55+u,120+v)
    if (v>0 or u<0 or u>6) and (v<8 or u<=10) then pt(x+u,y+v,c) end
  end end
end
for n=126,128 do
  canvas(n,"Max • passing leg behind Eleven")
  -- Her other leg is now occluded by Eleven.
  copy(empty,74,92,94,127)
end
