-- Wake, after the lightning. Keep the near knee over the far leg and
-- track the palm from her lap onto the grass beside the heel.
local seam,denim,blue,tip,night,shade,brown,skin,light,gold,edge=palette(
  "0a1222 101e35 15263f 351c1c 18151a 64331f 8c482c b66638 d38448 785124 97612d")
local tones={s=shade,d=tip,b=brown,m=skin,h=light,c=gold,r=edge}
local plate=crop(141)
for n=114,141 do
  canvas(n,"Knees • dark side of the shoe")
  -- This two-line strip had remained registered to the old foot even
  -- after the heel moved. Carry the adjacent turf beneath the new edge.
  for y=142,143 do for x=108,123 do
    pt(x,y,plate:getPixel(x+11,y-2))
  end end
  if n>=116 and n<=122 then
    local x=n==116 and 90 or n==117 and 89 or 88
    shape(denim,{x,132,x+3,131,x+8,132,x+8,136,x,136})
    path(blue,{x,133,x+3,132,x+6,133})
    path(seam,{x+7,133,x+7,136,x+4,137})
  end
end
for n=119,141 do
  canvas(n,"Hands • palm, wrist and cuff")
  if n<124 then
    local x=({59,67,77,84,93})[n-118]
    local y=({127,127,128,127,128})[n-118]
    stamp(x,y,{
      "...ccrrcc.","..scccrrc.","..bmmmmmb.",
      ".smmhhhmm.","smmhmmmmb.", "bmbmmmbmb.","mbbmbmbmb.",
      "bsdmbmbmb.","s.smbmbsb.","..sbsbs.s.","..s.b.b.."
    },tones)
  else
    local x=n==124 and 96 or n==125 and 98 or n==126 and 100 or 101
    stamp(x,129,{
      ".cccrrc.....","sccrrcc.....",".bbmmmm.....",
      ".bmhhmmm....",".bmmhhhmm...","..bmmbmhhmb.",
      "..bmbsbmmmmb","..bsd.bsbbmb","..s.....sssb"
    },tones)
    if n==127 then
      path(brown,{56,134,60,131,63,130})
      path(skin,{57,134,61,131,62,131})
      path(shade,{55,135,58,135,60,133})
    end
    -- Contact shadow on her sneaker, where the palm leaves the cuff.
    ln(x-1,136,x+1,138,hex(0x50322b))
  end
end

-- Carry the hem of the opening close-up and the rolling shoe right
-- through the last two lines. The reference layer retains the old seam.
for n=0,113 do
  if n<23 or n>=108 then
    local base=canvas(n,"Edge • moving hem and soles")
    local left,right=n<23 and 26 or 87,n<23 and 133 or 136
    for x=left,right do
      pt(x,142,base:getPixel(x,141))
      local dx=0
      if n>=108 and x>=103 then dx=-1
      elseif n>=7 and n<=22 and x<60 then dx=1 end
      pt(x,143,base:getPixel(x+dx,141))
    end
  end
end

-- Sunset. A continuous warm edge keeps the small hands distinct from
-- the moving tree line. The two cuffs rise one or two pixels apart.
local lift={d=hex(0x341c20),s=hex(0x83422a),m=hex(0xd7844b),h=hex(0xffbc75)}
local low,high=crop(23),crop(54)
for _,p in ipairs({{23,87,85},{26,85,84},{28,84,82},{31,82,81},{34,81,79},
    {36,79,78},{39,76,75},{42,73,72},{44,71,70},{46,69,67},{48,67,65},
    {51,63,62},{53,61,60},{54,61,59}}) do
  local n,left,right=table.unpack(p)
  canvas(n,"Rise • knuckles in sunset")
  -- Clear the old dangling fingertips against the still tree canopy.
  for j=left+1,left+7 do for i=58,68 do
    pt(i,j,j<67 and low:getPixel(i-4,j) or high:getPixel(i,j))
  end end
  stamp(n==23 and 61 or 60,left,{
    "...smm.","..mhhms",".mhmmsd",".hmsds.","smsd...","dsd...."
  },lift)
  stamp(n==23 and 96 or 97,right,{
    ".mms...",".mhhm..","dsmhhm.","dsdsmh.","...dsm.","....dd."
  },lift)
end

-- Lucas turns the knuckles up, uncurls the fingers, then reaches
-- beyond the frame. Keep the heel of the palm attached to the cuff.
local o,b,w,m,h=palette("281517 452017 652e1b 843f21 a75a30")
local hand={o=o,b=b,w=w,m=m,h=h}
for _,p in ipairs({{67,47,134},{68,50,123},{69,50,101}}) do
  local n,x,y=table.unpack(p)
  canvas(n,"Reach • turning knuckles")
  stamp(x,y,{
    "......wwwmmmwb...","....wmmhhmmmwmwb.","..wmmhhmmmwwbwmwb",
    ".wmhhmmmwbmwwbmwb","wmmmmmwmwbmmwbwwb","wmwwbmmwwbmmwbwwb",
    "bwmwbmmwwbwmwbbbo","bwmwbbwmwbbwbooo.",".bwwbbwmwbooo....",
    ".bwwb.bwbo.......","..bb...oo........"
  },hand)
end
local sky=crop(58)
local crop71=crop(69)
local function clear_sky(x,y,r,t)
  for j=y,t do for i=x,r do pt(i,j,sky:getPixel(i,j)) end end
end
for _,p in ipairs({{71,51,70},{73,52,49},{74,52,38},{76,51,33}}) do
  local n,x,y=table.unpack(p)
  canvas(n,"Reach • opening fist")
  if n~=71 then clear_sky(x-2,y-3,x+23,y+11)
  else
    for j=63,74 do for i=53,74 do pt(i,j,crop71:getPixel(i,j)) end end
  end
  shape(o,{x,y+8,x+2,y+5,x+16,y+7,x+18,y+12,x+12,y+18,x+4,y+18,x,y+14})
  shape(w,{x+1,y+9,x+13,y+7,x+16,y+12,x+11,y+17,x+5,y+17,x+1,y+14})
  path(m,{x+2,y+10,x+3,y+14,x+6,y+16})
  for i=3,0,-1 do
    stamp(x+i*4,y+({5,2,0,1})[i+1],{
      ".bwwb.","bmhmmw","wmwmmb","bwwmwb","bwmmwb",".bwwbo","..ooo."
    },hand)
  end
  shape(o,{x+9,y+12,x+14,y+9,x+19,y+6,x+21,y+7,x+18,y+11,x+13,y+15})
  path(m,{x+10,y+12,x+15,y+10,x+19,y+7})
  path(w,{x+10,y+13,x+15,y+11,x+19,y+8,x+16,y+12,x+13,y+14})
end
for _,p in ipairs({
  {77,55,42,{{49,26},{53,22},{58,21},{63,23},{70,31}}},
  {79,54,35,{{44,16},{49,10},{54,6},{61,7},{70,20}}},
  {81,53,31,{{41,11},{46,5},{51,1},{59,1},{69,14}}},
  {83,53,31,{{39,12},{45,5},{51,2},{59,1},{70,15}}}
}) do
  local n,x,y,tips=table.unpack(p)
  canvas(n,"Reach • splayed fingers")
  clear_sky(36,0,74,y-3)
  local function fingers(col,width,offset)
    for i,t in ipairs(tips) do
      local base=x+({-4,0,4,8,10})[i]
      local root=y-(i==5 and 6 or 12)
      local bx,tx=base+offset,t[1]+offset
      local steps=math.max(math.abs(tx-bx),root-t[2])
      for j=0,steps do
        local cx,cy=rnd(bx+(tx-bx)*j/steps),rnd(root+(t[2]+2-root)*j/steps)
        for dx=-width,width do for dy=-width,width do
          if dx*dx+dy*dy<=width*width+1 then pt(cx+dx,cy+dy,col) end
        end end
      end
    end
  end
  fingers(o,2,0)
  fingers(m,1,0)
  fingers(w,0,1)
  for _,t in ipairs(tips) do pt(t[1],t[2]+1,h) end
  shape(o,{x-5,y-12,x+8,y-14,x+12,y-9,x+10,y-4,x+7,y+1,x,y+1,x-4,y-5})
  shape(w,{x-5,y-13,x+8,y-14,x+11,y-8,x+9,y-4,x+6,y,x+1,y,x-4,y-6})
  path(m,{x-4,y-11,x+1,y-13,x+6,y-13,x+8,y-11})
  path(m,{x-4,y-10,x+1,y-12,x+5,y-12})
  path(b,{x-1,y-6,x+3,y-9,x+6,y-9})
  path(m,{x+5,y-4,x+7,y-7,x+10,y-9})
end
